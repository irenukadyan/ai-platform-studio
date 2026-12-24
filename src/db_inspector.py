"""
Module: db_inspector.py
Purpose:
    Read-only SQLite state inspector allowing admins to view live Master Entity Index (MPI) links,
    multi-tenant document manifests, role-scoped cache entries, and episodic session summaries.
"""

import sqlite3
from pathlib import Path

def inspect_sqlite_tables(db_path: Path, max_rows: int = 15) -> dict[str, list[dict]]:
    """Returns a dictionary mapping table_name -> list of row dicts from a SQLite database."""
    if not db_path.exists():
        return {}

    conn = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()
    cur.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'")
    tables = [r[0] for r in cur.fetchall()]

    snapshot = {}
    for tbl in tables:
        cur.execute(f"SELECT * FROM {tbl} LIMIT ?", (max_rows,))
        snapshot[tbl] = [dict(row) for row in cur.fetchall()]

    conn.close()
    return snapshot
