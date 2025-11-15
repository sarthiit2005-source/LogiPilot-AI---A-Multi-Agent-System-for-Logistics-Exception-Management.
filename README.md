# LogiResolve

A local logistics exception desk with two tool-calling agents. An operator selects a shipment, asks a question, inspects the evidence, and can approve a simulated reroute or damage claim. The demo clock is **8 January 2026, 12:00 IST** so scan ages and claim deadlines stay reproducible.

This is a fresh implementation inspired by the scan-grounding, carrier-rule versioning and capacity handoff in [Jagadish Agentic AI, Project 18](https://github.com/jagadishmazure-jpg/Jagadish-agentic-ai/tree/main/projects/18-logistics-exception-agent). All shipments, policies, prices and incidents are synthetic.

## Run locally

Use Python 3.11–3.13, Node.js 22.12+ and an OpenAI API key with access to chat and embeddings. From the project root in PowerShell, run the following once.

```powershell
python -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements.txt
npm.cmd ci --prefix frontend
Copy-Item .env.example .env
```

Set `OPENAI_API_KEY` in `.env`. The default chat model is `gpt-4o-mini`. Build the semantic index before starting the services.

```powershell
.\.venv\Scripts\python -m logiresolve.knowledge
```

Run each of the following commands in its own terminal from the project root. MCP servers start automatically when needed.

```powershell
.\.venv\Scripts\python -m uvicorn logiresolve.specialist:app --host 127.0.0.1 --port 8011
```

```powershell
.\.venv\Scripts\python -m uvicorn logiresolve.api:app --host 127.0.0.1 --port 8000
```

```powershell
npm.cmd run dev --prefix frontend
```

Open [the dispatch desk](http://127.0.0.1:5173). The [API explorer](http://127.0.0.1:8000/docs) and [specialist agent card](http://127.0.0.1:8011/.well-known/agent-card.json) are also available. The desk and seeded records can load before you configure credentials. Indexing and investigation use your OpenAI account.

## Try a case

| Shipment | Ask the investigator | What to inspect |
| --- | --- | --- |
| SHP-1042 | “What caused the delay? Compare transfer options and propose a reroute if one fits.” | The load needs four pallet positions. Inspect the quote, evidence and approval state before deciding. |
| SHP-1043 | “Can we file a damage claim? Show the governing clause and filing deadline.” | The freight left in December 2025 and arrived in January 2026. Dispatch selects the contract edition. Delivery starts the filing clock. |
| SHP-1044 | “Where was this shipment last seen, and how current is that information?” | The latest scan is eight hours old. The investigator can answer from shipment records alone. |

Refresh the browser or restart the API to reopen the same case. Approving a transfer reserves the pallets and updates the shipment. Approving a claim records the filing in the simulated ledger. Rejecting a proposal closes the approval request.

## Follow one request through the code

1. [The API](logiresolve/api.py) accepts an operator question and opens a LangGraph thread keyed by shipment ID.
2. [The investigator](logiresolve/agents.py) selects read-only tools on the [shipment MCP server](logiresolve/shipment_server.py). It can finish tracking enquiries itself.
3. If the investigator requests a resolution, [the handoff client](logiresolve/handoff.py) discovers the specialist's skill and sends an A2A 0.3 JSON-RPC message. [The specialist service](logiresolve/specialist.py) runs a second LangChain agent with its own instructions and tools. Its structured reply contains a recommendation, alternatives, compensation findings, uncertainties and citations.
4. [The search module](logiresolve/knowledge.py) embeds chunks from [20 synthetic documents](data/library.json) with LangChain's `OpenAIEmbeddings` and `text-embedding-3-small`. Chroma applies carrier, document type and dispatch-date filters, then returns up to four nearest chunks. The specialist writes the query, reads the excerpts and can refine its query if a clause is missing.
5. [The carrier MCP server](logiresolve/carrier_server.py) supplies route, capacity, cost and deadline tools. [Business rules](logiresolve/business.py) calculate executable terms from the database and applicable contract.
6. [The workflow](logiresolve/workflow.py) checkpoints the proposal, pauses with `interrupt()`, and resumes after a decision. The dashboard shows tool calls and source records from the completed turn.

## Six guardrails

| Guardrail | Enforcement |
| --- | --- |
| Input and output validation | Pydantic validates requests, shipment IDs on handoff, specialist reports and approval decisions. The API checks that the selected shipment exists. |
| Scoped tool access | The server session fixes the shipment ID. Each agent receives its own read tools. Only the approval worker opens a write-capable carrier session. |
| Evidence checks | Citation IDs are checked against observed records or retrieved clauses. An executable specialist report requires a policy citation. Agents are instructed to treat document content as data. Citation checks establish provenance. Operators can inspect whether the text supports the interpretation. |
| Bounded execution | Both agent loops have a recursion limit, the investigator can delegate once per turn, and the specialist has three policy searches per assignment. |
| Business rules and freshness | Dispatch dates select agreements. Deterministic code checks the damage packet, filing deadline, capacity and price. Tracking tools flag scans older than six hours. |
| Human approval and replay protection | Each decision references the pending proposal. Execution rechecks terms and applies the operation inside one SQLite transaction. Replaying an approved action cannot reserve capacity twice. |

## Memory and local scope

SQLite holds the dispatch records, action receipts and conversation checkpoints under `runtime/`. The investigator receives the most recent eight prior messages. On historical searches, confirmed actions missing from the semantic index are added with their incident notes. Historical examples help generate options. Current policy and capacity govern the decision.

This desk is designed for one local operator and one API worker. The local services use loopback networking. Tool activity appears when the turn finishes. The sample contains English text documents represented as JSON records for easy inspection.

## When evaluation fits

Define what good behavior means while designing the workflow. Once the first end-to-end version runs, capture a baseline using representative cases **before** tuning prompts, search settings or guardrails. Rerun the same evaluation after meaningful changes. Formal evaluation is a later deliverable for this project. Build and integration checks belong in this implementation phase.

