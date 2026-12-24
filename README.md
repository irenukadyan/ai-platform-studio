# ai-platform-studio

A self-assembling **Control Plane GUI (Streamlit) & Production API Gateway (FastAPI)** for the 4-repository Enterprise Document Intelligence & Agentic AI Platform.

## How Auto-Integration & Auto-Removal Work
* **Zero-Wiring Discovery (`src/discovery.py`):** Scans sibling directories defined in `configs/registry.json` at startup and mounts UI tabs, JSON config editors, execution runners, and read-only SQLite state inspectors **only** for repositories present on disk.
* **Automatic Removal:** Deleting or unregistering any repository folder automatically hides its UI tab and skips it in the chained execution flow with zero frontend edits.
* **Streamlit vs. FastAPI Architecture:**
  * **`studio_app.py` (Streamlit):** Internal Admin Control Plane for editing JSON configs, streaming logs, and inspecting SQLite databases (`master_entities`, `role_scoped_cache`, `session_summaries`).
  * **`api_server.py` (FastAPI):** High-concurrency async REST API with Pydantic validation and `x-user-role` RBAC enforcement for production integrations.

## Quickstart
```bash
pip install -r requirements.txt
python -m tests.test_studio

# Launch the Self-Assembling Control Plane UI
streamlit run studio_app.py

# Or launch the Production FastAPI Server
uvicorn api_server:app --host 0.0.0.0 --port 8000
```
