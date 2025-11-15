import asyncio
import logging
import os
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException
from langgraph.checkpoint.sqlite.aio import AsyncSqliteSaver
from langgraph.types import Command
from pydantic import BaseModel, Field, StrictBool

from .db import rows, setup
from .settings import DATA, DESK_TIME
from .workflow import build_graph

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app):
    setup()
    async with AsyncSqliteSaver.from_conn_string(str(DATA / "threads.db")) as saver:
        app.state.graph = build_graph(saver)
        app.state.locks = {}
        yield


app = FastAPI(title="LogiResolve dispatch desk", lifespan=lifespan)


class Question(BaseModel):
    text: str = Field(min_length=1, max_length=2000, pattern=r"\S")


class Decision(BaseModel):
    proposal_id: str = Field(min_length=1, max_length=80)
    approved: StrictBool


def config(key):
    if not rows("SELECT id FROM shipments WHERE id=?", key):
        raise HTTPException(404, "Unknown shipment.")
    return {"configurable": {"thread_id": key}}


@app.get("/api/shipments")
def shipments():
    return {"clock": DESK_TIME, "items": rows("SELECT * FROM shipments ORDER BY id")}


@app.get("/api/cases/{key}")
async def case(key: str):
    snapshot = await app.state.graph.aget_state(config(key))
    return snapshot.values


async def run(key, payload):
    try:
        await app.state.graph.ainvoke(payload, config(key))
    except Exception as error:
        logger.exception("Case run failed for %s", key)
        raise HTTPException(503, "Case could not finish. Check the service logs, API key, index and specialist.") from error
    return await case(key)


@app.post("/api/cases/{key}/ask")
async def ask(key: str, question: Question):
    config(key)
    async with app.state.locks.setdefault(key, asyncio.Lock()):
        current = await case(key)
        if current.get("proposal"):
            raise HTTPException(409, "Review the pending proposal first.")
        if not os.getenv("OPENAI_API_KEY"):
            raise HTTPException(503, "Set OPENAI_API_KEY in .env and restart the two Python services.")
        return await run(key, {"shipment": key, "question": question.text})


@app.post("/api/cases/{key}/decision")
async def decide(key: str, decision: Decision):
    config(key)
    async with app.state.locks.setdefault(key, asyncio.Lock()):
        current = await case(key)
        pending = current.get("proposal")
        if not pending or pending["id"] != decision.proposal_id:
            raise HTTPException(409, "This proposal is no longer pending.")
        return await run(key, Command(resume=decision.approved))

