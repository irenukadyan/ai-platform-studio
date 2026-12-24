"""
Module: discovery.py
Purpose:
    Auto-discovers which platform repositories exist on disk from `configs/registry.json`.
    If a team removes any repository folder, it automatically disappears from the Control Plane UI
    and is bypassed cleanly during end-to-end chained execution.
"""

import json
import subprocess
import sys
from pathlib import Path

class PlatformModuleDiscovery:
    """Dynamically discovers installed repositories and executes module workflows safely."""

    def __init__(self, registry_path: str = "configs/registry.json"):
        self.registry_file = Path(registry_path)
        self.raw_cfg = json.loads(self.registry_file.read_text(encoding="utf-8"))

    def get_active_modules(self) -> list[dict]:
        """Returns only modules whose `repo_path` currently exists on disk."""
        active = []
        base_dir = self.registry_file.resolve().parent.parent
        for mod in self.raw_cfg.get("modules", []):
            resolved_path = (base_dir / mod["repo_path"]).resolve()
            if resolved_path.exists() and resolved_path.is_dir():
                active.append({**mod, "abs_path": str(resolved_path)})
        return active

    def run_module(self, module: dict) -> dict:
        """Executes a single repository's quickstart/runner script with enforced UTF-8 I/O."""
        import os
        env = {**os.environ, "PYTHONIOENCODING": "utf-8"}
        proc = subprocess.run(
            [sys.executable, module["runner_script"]],
            cwd=module["abs_path"],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            env=env
        )
        return {
            "module_id": module["id"],
            "exit_code": proc.returncode,
            "logs": proc.stdout + ("\n[STDERR]\n" + proc.stderr if proc.stderr else "")
        }

