"""Index the synthetic document library with python -m logiresolve.knowledge."""
import json
from functools import lru_cache

from langchain_chroma import Chroma
from langchain_core.documents import Document
from langchain_openai import OpenAIEmbeddings
from langchain_text_splitters import RecursiveCharacterTextSplitter

from .db import rows, setup
from .settings import DATA, ROOT

LIBRARY = json.loads((ROOT / "data/library.json").read_text(encoding="utf-8"))


@lru_cache
def store():
    return Chroma(collection_name="dispatch_library", persist_directory=str(DATA / "chroma"),
                  embedding_function=OpenAIEmbeddings(model="text-embedding-3-small"))


def index(records):
    splitter = RecursiveCharacterTextSplitter(chunk_size=700, chunk_overlap=80)
    chunks = []
    ids = []
    for record in records:
        metadata = dict(record)
        body = metadata.pop("body")
        parts = splitter.split_text(record["title"] + "\n" + body)
        for number, part in enumerate(parts, start=1):
            citation = f"{record['id']}#{number}"
            chunks.append(Document(page_content=part, metadata={**metadata, "citation": citation}))
            ids.append(citation)
    if chunks:
        store().add_documents(chunks, ids=ids)


def sync_history():
    for action in rows("SELECT * FROM actions"):
        if store().get(ids=[action["id"] + "#1"])["ids"]:
            continue
        incidents = rows("SELECT note FROM incidents WHERE shipment=?", action["shipment"])
        notes = " ".join(row["note"] for row in incidents)
        index([{"id": action["id"], "kind": "history", "carrier": "All",
                "start": 20260108, "end": 20991231, "title": "Confirmed dispatch action",
                "body": notes + " " + action["detail"]}])


def search(query, freight, history=False, kind=""):
    if not store().get(ids=["MER-25#1"])["ids"]:
        raise ValueError("Index the demo library with python -m logiresolve.knowledge first.")
    if history:
        sync_history()
        filters = {"kind": "history"}
    else:
        day = int(freight["dispatch"].replace("-", ""))
        filters = {"$and": [{"carrier": {"$in": ["All", freight["carrier"]]}},
                            {"start": {"$lte": day}}, {"end": {"$gte": day}},
                            {"kind": kind if kind else {"$ne": "history"}}]}
    hits = store().similarity_search(query, k=4, filter=filters)
    return [{"citation": doc.metadata["citation"], "text": doc.page_content} for doc in hits]


if __name__ == "__main__":
    setup()
    index(LIBRARY)
    print(f"Indexed {len(LIBRARY)} synthetic documents.")

