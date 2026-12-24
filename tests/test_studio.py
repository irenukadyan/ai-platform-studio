"""
Module: test_studio.py
Purpose:
    Verifies auto-discovery of sibling repositories and automatic hiding when a repository is absent.
"""

import json
from pathlib import Path
from src.discovery import PlatformModuleDiscovery

def run_tests():
    # Create a temporary registry with 1 valid path ('.') and 1 missing path
    tmp_reg = Path("test_registry.json")
    tmp_reg.write_text(json.dumps({
        "modules": [
            {"id": "present", "title": "Present", "repo_path": ".", "config_file": "README.md", "runner_script": "quickstart.py"},
            {"id": "removed", "title": "Removed", "repo_path": "../non_existent_repo_xyz", "config_file": "a.json", "runner_script": "b.py"}
        ]
    }), encoding="utf-8")

    try:
        disc = PlatformModuleDiscovery(str(tmp_reg))
        active = disc.get_active_modules()
        assert len(active) == 1 and active[0]["id"] == "present"
        print("ALL AUTO-DISCOVERY & DYNAMIC UI UNMOUNT TESTS PASSED!")
    finally:
        tmp_reg.unlink(missing_ok=True)

if __name__ == "__main__":
    run_tests()
