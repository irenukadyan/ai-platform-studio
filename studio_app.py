"""
Script: studio_app.py
Purpose:
    Self-assembling Streamlit Control Plane for the Enterprise AI Platform.
    Auto-mounts tabs for installed repositories, validates and saves JSON configs,
    streams execution logs, and inspects live SQLite state tables.
"""

import json
from pathlib import Path
import streamlit as st
from src.discovery import PlatformModuleDiscovery
from src.db_inspector import inspect_sqlite_tables

st.set_page_config(page_title="AI Platform Control Plane", layout="wide")

discovery = PlatformModuleDiscovery("configs/registry.json")
active_modules = discovery.get_active_modules()

st.title("Enterprise Agentic Document Intelligence — Control Plane")
st.caption(
    f"Auto-Discovered Modules: **{len(active_modules)}** active "
    "(Add or remove any sibling repository folder and refresh to auto-adapt the UI)"
)

if not active_modules:
    st.warning("No sibling repositories found. Clone at least one module repo next to `ai-platform-studio`.")
    st.stop()

# Sidebar: Dynamic End-to-End Pipeline Runner
with st.sidebar:
    st.header("End-to-End Orchestration")
    for idx, mod in enumerate(active_modules, 1):
        st.markdown(f"**Step {idx}:** `{Path(mod['abs_path']).name}`")

    if st.button("Run Active Pipeline Chain", type="primary", width="stretch"):
        for mod in active_modules:
            with st.status(f"Executing {mod['title']}...", expanded=True):
                result = discovery.run_module(mod)
                st.code(result["logs"], language="text")

# Dynamic Tabs: Only renders tabs for repositories present on disk
tabs = st.tabs([m["title"] for m in active_modules])

for tab, mod in zip(tabs, active_modules):
    with tab:
        repo_dir = Path(mod["abs_path"])
        col_left, col_right = st.columns([1, 1])

        # Left Pane: Validated JSON Configuration Editor
        with col_left:
            st.subheader(f"Live Config (`{mod['config_file']}`)")
            cfg_path = repo_dir / mod["config_file"]
            if cfg_path.exists():
                raw_text = cfg_path.read_text(encoding="utf-8")
                updated_text = st.text_area("JSON Configuration", value=raw_text, height=340, key=f"txt_{mod['id']}")
                if st.button("Validate & Save Config", key=f"btn_save_{mod['id']}"):
                    try:
                        json.loads(updated_text)
                        cfg_path.write_text(updated_text, encoding="utf-8")
                        st.success("Valid JSON saved!")
                    except json.JSONDecodeError as exc:
                        st.error(f"Invalid JSON: {exc}")

        # Right Pane: Single-Module Execution Logs & Live SQLite State Viewer
        with col_right:
            st.subheader("Execution Logs & State Inspector")
            if st.button(f"Run {repo_dir.name}", key=f"btn_run_{mod['id']}"):
                with st.spinner("Running module..."):
                    res = discovery.run_module(mod)
                    st.session_state[f"logs_{mod['id']}"] = res["logs"]

            st.code(st.session_state.get(f"logs_{mod['id']}", "Click 'Run' to view live stdout/stderr logs."), language="text")

            for rel_db in mod.get("sqlite_dbs", []):
                db_file = repo_dir / rel_db
                if db_file.exists():
                    with st.expander(f"Inspect SQLite State: `{rel_db}`"):
                        tables = inspect_sqlite_tables(db_file)
                        for tbl_name, rows in tables.items():
                            st.markdown(f"**Table: `{tbl_name}`** ({len(rows)} rows shown)")
                            st.dataframe(rows, width="stretch")

# --- Interactive Conversational RAG & Memory Sandbox ---
st.divider()
st.header("Interactive Conversational Agent & Memory Sandbox")

repo2_dir = Path("../adaptive-hybrid-rag").resolve()
if not repo2_dir.exists():
    st.info("Install `adaptive-hybrid-rag` alongside this repo to enable the live conversational chat tab.")
else:
    import src
    if str(repo2_dir / "src") not in src.__path__:
        src.__path__.append(str(repo2_dir / "src"))
    from src.rag_engine import AdaptiveHybridRAGEngine

    @st.cache_resource
    def get_rag_engine():
        eng = AdaptiveHybridRAGEngine(
            config_path=str(repo2_dir / "configs/rag_config.json"),
            output_dir=str(repo2_dir / "output")
        )
        ext_db = repo2_dir / "../multimodal-doc-ingest/output/ingest_catalog.db"
        if ext_db.exists():
            eng.sync_from_ingest_catalog(ext_db)
        else:
            eng.sync_from_samples_dir(repo2_dir / "samples")
        return eng

    rag = get_rag_engine()

    c1, c2, c3 = st.columns([1, 1, 1])
    role = c1.selectbox("Active User Role (Dynamic RBAC)", ["auditor", "physician", "receptionist"], key="chat_role")
    entity_id = c2.text_input("Target Master Entity ID", value="ME-001", key="chat_entity")
    session_id = c3.text_input("Session ID", value="STUDIO_CHAT_01", key="chat_sess")

    sess_key = f"{session_id}_{role}"
    if sess_key not in st.session_state:
        st.session_state[sess_key] = rag.create_session(sess_key, user_role=role)
        st.session_state[f"msgs_{sess_key}"] = []

    session_obj = st.session_state[sess_key]

    for m in st.session_state[f"msgs_{sess_key}"]:
        with st.chat_message(m["role"]):
            st.markdown(m["content"])
            if "meta" in m:
                st.caption(m["meta"])

    if prompt := st.chat_input("Ask a multi-turn question (e.g., 'What was the CPT code for that test?')..."):
        st.session_state[f"msgs_{sess_key}"].append({"role": "user", "content": prompt})
        with st.chat_message("user"):
            st.markdown(prompt)

        with st.chat_message("assistant"):
            with st.spinner("Routing & retrieving..."):
                res = rag.ask(session_obj, master_id=entity_id, question=prompt)
                meta_str = f"Route: `{res['route']}` | Rewritten Query: `{res['rewritten_query']}`"
                st.markdown(res["answer"])
                st.caption(meta_str)
                st.session_state[f"msgs_{sess_key}"].append({"role": "assistant", "content": res["answer"], "meta": meta_str})

    with st.expander("Inspect Live 4-Layer Conversational Memory State"):
        st.json({
            "pinned_entity_state": session_obj.entity_state,
            "rolling_summary": session_obj.rolling_summary,
            "short_term_buffer_turns": len(session_obj.recent_messages) // 2
        })
