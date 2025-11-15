from typing import TypedDict
from uuid import uuid4

from langchain_core.tools import ToolException

from langgraph.graph import END, START, StateGraph
from langgraph.types import interrupt

from .agents import investigate
from .business import preview
from .connections import tool_session


class Case(TypedDict, total=False):
    shipment: str
    question: str
    history: list
    trace: list
    evidence: dict
    report: dict | None
    proposal: dict | None


async def investigate_case(state):
    key = state["shipment"]
    history = state.get("history", [])[-8:]
    answer, evidence, trace, report = await investigate(key, history, state["question"])
    proposal = None
    if report and report["action"] != "advice":
        try:
            details = preview(key, report["action"], report["target"])
            proposal = {"id": "ACT-" + uuid4().hex, "shipment": key, "kind": report["action"],
                        "target": report["target"], "details": details}
            trace.append("Dispatch · proposal validated")
        except ValueError as error:
            answer += "\nProposal held for review. " + str(error)
            trace.append("Dispatch · business rule blocked proposal")
    history = [*history, {"role": "user", "content": state["question"]},
               {"role": "assistant", "content": answer}]
    return {"history": history, "evidence": evidence, "trace": trace,
            "report": report, "proposal": proposal}


async def approval(state):
    approved = interrupt(state["proposal"])
    receipt = "Operator rejected the proposal."
    if approved is True:
        async with tool_session("carrier", state["shipment"], "approved") as tools:
            writer = next(tool for tool in tools if tool.name == "execute_approved_action")
            try:
                result = await writer.ainvoke({"proposal": state["proposal"]})
                receipt = result if isinstance(result, str) else result[0]["text"]
            except ToolException as error:
                receipt = "Action blocked during final validation. " + str(error)
    return {"proposal": None, "history": [*state["history"], {"role": "assistant", "content": receipt}],
            "trace": [*state["trace"], receipt]}


def next_step(state):
    if state["proposal"]:
        return "approval"
    return END


def build_graph(checkpointer):
    graph = StateGraph(Case)
    graph.add_node("investigate", investigate_case)
    graph.add_node("approval", approval)
    graph.add_edge(START, "investigate")
    graph.add_conditional_edges("investigate", next_step)
    graph.add_edge("approval", END)
    return graph.compile(checkpointer=checkpointer)

