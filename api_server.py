"""
Script: api_server.py
Purpose:
    Production FastAPI server providing:
      1. Health & dynamic module discovery (`/health`, `/v1/modules`, `/v1/modules/run`)
      2. Stateful multi-turn Conversational Agent API (`/v1/chat` and `/v1/chat/stream`)
         enforcing `x-tenant-id` and `x-user-role` RBAC headers.
"""

import json
from pathlib import Path
from fastapi import FastAPI, Header, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
import src
from src.discovery import PlatformModuleDiscovery

from dotenv import load_dotenv
load_dotenv()

# Dynamically extend `src.__path__` so Repo 2 (`adaptive-hybrid-rag/src`) imports cleanly
REPO2_PATH = Path("../adaptive-hybrid-rag").resolve()
AdaptiveHybridRAGEngine = None
if REPO2_PATH.exists():
    src.__path__.append(str(REPO2_PATH / "src"))
    from src.rag_engine import AdaptiveHybridRAGEngine

app = FastAPI(title="Enterprise AI Platform & Conversational Agent API", version="1.0.0")
discovery = PlatformModuleDiscovery("configs/registry.json")

rag_engine = None
if AdaptiveHybridRAGEngine:
    rag_engine = AdaptiveHybridRAGEngine(
        config_path=str(REPO2_PATH / "configs/rag_config.json"),
        output_dir=str(REPO2_PATH / "output")
    )
    ext_db = Path("../multimodal-doc-ingest/output/ingest_catalog.db").resolve()
    if ext_db.exists():
        rag_engine.sync_from_ingest_catalog(ext_db)
    elif (REPO2_PATH / "samples").exists():
        rag_engine.sync_from_samples_dir(REPO2_PATH / "samples")



ACTIVE_SESSIONS = {}

class RunRequest(BaseModel):
    module_id: str

class ChatRequest(BaseModel):
    session_id: str
    entity_id: str
    message: str
    domain_id: str = "healthcare"

@app.get("/health")
def health():
    return {
        "status": "healthy",
        "active_modules": [m["id"] for m in discovery.get_active_modules()],
        "conversational_rag_ready": rag_engine is not None
    }

@app.get("/v1/modules")
def list_discovered_modules():
    """Returns all auto-discovered platform repositories currently present on disk."""
    return {"modules": discovery.get_active_modules()}

@app.post("/v1/modules/run")
def execute_module(req: RunRequest, x_user_role: str = Header(default="guest")):
    """Triggers a module's pipeline workflow with RBAC enforcement."""
    if x_user_role not in {"admin", "auditor", "physician"}:
        raise HTTPException(status_code=403, detail=f"Role '{x_user_role}' not authorized to trigger pipeline runs.")

    active = {m["id"]: m for m in discovery.get_active_modules()}
    if req.module_id not in active:
        raise HTTPException(status_code=404, detail=f"Module '{req.module_id}' not installed.")

    return discovery.run_module(active[req.module_id])

@app.post("/v1/chat")
def chat_turn(
    req: ChatRequest,
    x_tenant_id: str = Header(default="default_tenant"),
    x_user_id: str = Header(default="SYSTEM_AUDITOR"),
    x_user_role: str = Header(default="auditor"),
    x_purpose_of_use: str = Header(default="TREATMENT"),
    x_break_glass_reason: str = Header(default="")
):
    """Stateful multi-turn conversational endpoint backed by 4-Layer Memory & 4-Tier ABAC/RBAC."""
    if not rag_engine:
        raise HTTPException(status_code=503, detail="adaptive-hybrid-rag module not installed.")

    sess_key = f"{req.session_id}_{x_user_id}_{x_user_role}_{x_purpose_of_use}"
    if sess_key not in ACTIVE_SESSIONS:
        ACTIVE_SESSIONS[sess_key] = rag_engine.create_session(sess_key, user_role=x_user_role)

    session = ACTIVE_SESSIONS[sess_key]
    result = rag_engine.ask(
        session=session,
        master_id=req.entity_id,
        question=req.message,
        tenant_id=x_tenant_id,
        domain_id=req.domain_id,
        user_id=x_user_id,
        purpose_of_use=x_purpose_of_use,
        break_glass_reason=x_break_glass_reason
    )
    return {"session_id": req.session_id, "user_id": x_user_id, "role": x_user_role, "purpose": x_purpose_of_use, **result}


@app.post("/v1/chat/stream")
def chat_stream(
    req: ChatRequest,
    x_tenant_id: str = Header(default="default_tenant"),
    x_user_role: str = Header(default="auditor")
):
    """Server-Sent Events (SSE) streaming endpoint for real-time token delivery to frontends."""
    res = chat_turn(req, x_tenant_id=x_tenant_id, x_user_role=x_user_role)

    def event_generator():
        yield f"data: {json.dumps({'route': res['route'], 'rewritten_query': res['rewritten_query']})}\n\n"
        for word in res["answer"].split(" "):
            yield f"data: {json.dumps({'token': word + ' '})}\n\n"
        yield "data: [DONE]\n\n"

    return StreamingResponse(event_generator(), media_type="text/event-stream")
