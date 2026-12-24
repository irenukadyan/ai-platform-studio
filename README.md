# ai-platform-studio

A self-assembling **Control Plane UI (Streamlit) & Production Conversational API (FastAPI)** for the 4-repository Enterprise Document Intelligence & Agentic AI Platform.

Instead of hardcoding a monolithic frontend that breaks every time a microservice is added or removed, `ai-platform-studio` dynamically inspects which platform repositories are present on disk and **automatically mounts or unmounts** their configuration editors, execution runners, SQLite state inspectors, and conversational endpoints.

---

## 1. What Problem Does This Solve?

In modular AI platforms, teams rarely deploy every component in every environment—one client might run the full 4-repo stack, while another brings their own Markdown files and skips Repo 1 (`multimodal-doc-ingest`). Hardcoded admin portals require frontend code rewrites whenever modules change.

**`ai-platform-studio` solves this with three capabilities:**
1. **Zero-Wiring Auto-Discovery (`configs/registry.json` + `src/discovery.py`):** Scans sibling folders at startup and dynamically renders UI tabs and pipeline steps *only* for installed repositories. Removing a repository folder automatically hides its tab and bypasses it in end-to-end chained execution.
2. **Live Config Validation & Observability (`studio_app.py`):** Lets engineers edit JSON configs (`default.json`, `rag_config.json`, `healthcare_hipaa.json`, `agents.json`) with instant syntax validation, trigger single-module or chained runs with enforced UTF-8 log streaming, and inspect live SQLite state tables (`master_entities`, `role_scoped_cache`, `session_summaries`).
3. **Production FastAPI & SSE Streaming Gateway (`api_server.py`):** Exposes high-concurrency REST and Server-Sent Events (SSE) endpoints (`/v1/chat`, `/v1/chat/stream`, `/v1/modules/run`) with Pydantic validation and `x-user-role` / `x-tenant-id` RBAC enforcement.

---

## 2. Architecture: Why Both Streamlit and FastAPI?

```text
                    [ai-platform-studio (Repo 5)]
                       │                    │
       ┌───────────────┴──────┐      ┌──────┴────────────────┐
       ▼                      ▼      ▼                       ▼
[studio_app.py]         [api_server.py]              [src/discovery.py]
 (Streamlit UI)         (FastAPI Async)               (Auto-Discovery)
       │                      │                              │
       │  • Internal Admin    │  • End-User Chat (/v1/chat)  │  • Scans sibling repos
       │  • JSON Config Edit  │  • SSE Token Streaming       │  • Mounts/Unmounts UI
       │  • SQLite Inspector  │  • RBAC Header Enforcement   │  • Chains UTF-8 runs
       └──────────────────────┴──────────────────────────────┘
                                     │
         ┌───────────────────────────┼───────────────────────────┐
         ▼                           ▼                           ▼
[1. multimodal-doc-ingest]  [2. adaptive-hybrid-rag]  [3. llm-guardrail-gateway]  [4. mcp-domain-agents]
```

| Layer | Technology | Role in Production |
| :--- | :--- | :--- |
| **Internal Control Plane** | **Streamlit** (`studio_app.py`) | Zero-JavaScript operator console for editing JSON configs, monitoring live execution logs, and inspecting SQLite/Postgres state tables. |
| **External Conversational & Batch API** | **FastAPI** (`api_server.py`) | High-concurrency ASGI backend serving real-time SSE token streams and stateful multi-turn RAG sessions to React/Next.js or mobile clients. |

---

## 3. Repository Structure

* `configs/registry.json` — Declarative manifest mapping each modular repository (`ingest`, `rag`, `gateway`, `agents`) to its config file, runner script, and state databases.
* `src/discovery.py` — Auto-discovers installed sibling repositories and executes module workflows with enforced `PYTHONIOENCODING=utf-8` log capture.
* `src/db_inspector.py` — Read-only SQLite inspector rendering live rows from `master_entities`, `ingested_docs`, `role_scoped_cache`, and `memory.db`.
* `studio_app.py` — Self-assembling Streamlit Control Plane UI.
* `api_server.py` — Production FastAPI server exposing `/health`, `/v1/modules`, `/v1/modules/run`, `/v1/chat`, and `/v1/chat/stream`.
* `tests/test_studio.py` — Automated unit tests verifying dynamic module mounting and automatic UI unmounting when a repo is absent.

---

## 4. Quickstart & Verification

```bash
# 1. Install lightweight dependencies
pip install -r requirements.txt

# 2. Run automated auto-discovery unit tests
python -m tests.test_studio

# 3. Launch the Self-Assembling Control Plane UI (opens http://localhost:8505)
streamlit run studio_app.py --server.port 8505

# 4. Or launch the Production FastAPI Server (Swagger UI at http://127.0.0)
uvicorn api_server:app --reload --port 8090
```

---

## 5. Complete 5-Repository Ecosystem
1. **[`multimodal-doc-ingest`](https://github.com/irenukadyan/multimodal-doc-ingest)** — Multimodal PDF/VLM ingestion, 300-DPI chart splicing, table stitching & Master Entity Resolution.
2. **[`adaptive-hybrid-rag`](https://github.com/irenukadyan/adaptive-hybrid-rag)** — 20k-token Direct-vs-RAG router, row-atomic chunking, Hybrid RRF + Reranker, GraphRAG & 4-layer memory.
3. **[`llm-guardrail-gateway`](https://github.com/irenukadyan/llm-guardrail-gateway)** — Polyglot Rust (`Axum`) + Python 6-layer AI security proxy, dynamic ABAC/RBAC & role-scoped cache.
4. **[`mcp-domain-agents`](https://github.com/irenukadyan/mcp-domain-agents)** — Config-driven multi-agent Supervisor, JSON-RPC MCP plugin server & progressive skill playbooks.
5. **[`ai-platform-studio`](https://github.com/irenukadyan/ai-platform-studio)** — Self-assembling Streamlit Control Plane & FastAPI conversational gateway.


## 6. Enterprise Production Hardening Checklist
* **SSO & Role Authentication:** Place `studio_app.py` behind **OAuth2 Proxy / Nginx SSO** and verify signed **JWT Bearer tokens** in `api_server.py` instead of trusting raw `x-user-role` headers.
* **GitOps Config Auditing:** Persist config edits made in the Control Plane to a versioned database or Git PR workflow with user audit trails (`who changed what and when`) and one-click rollback.
* **HITL Approval Queue Tab:** Add a dedicated tab in `studio_app.py` to review and approve/reject `PENDING_HITL` records from `ingest_catalog.db` and `dlq_errors.jsonl`.
