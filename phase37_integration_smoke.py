"""Isolated smoke test for the Phase 35/36/37 migration staging integration."""
from __future__ import annotations
import hashlib, importlib.util, json, tempfile
from pathlib import Path
from phase35_migration_validation import build_preview
from phase36_security_hardening import stage_preview_secure, verify_stage_manifest
from phase37_crash_recovery import inspect_recovery_state

ROOT = Path(__file__).resolve().parent
CORE_PATH = ROOT / "ytc_core.py"

def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()

def run() -> dict:
    checks = {}
    # Load the actual Core source without instantiating it or creating project data.
    spec = importlib.util.spec_from_file_location("ytc_core_phase37_smoke", CORE_PATH)
    core = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(core)
    checks["original_core_loads"] = hasattr(core, "YTCBrain")

    with tempfile.TemporaryDirectory(prefix="ytc_phase37_integration_") as td:
        td = Path(td)
        memory = td / "ytc_memory.json"
        knowledge = td / "ytc_knowledge.json"
        memory.write_text(json.dumps(["smoke memory", "मराठी स्मृती"], ensure_ascii=False), encoding="utf-8")
        knowledge.write_text(json.dumps([{"topic":"smoke","information":"isolated staging fixture","category":"test"}], ensure_ascii=False), encoding="utf-8")
        before = {str(p.name): sha(p) for p in (memory, knowledge)}
        preview = build_preview(memory, knowledge)
        stage_root = td / "isolated_staging_root"
        manifest = stage_preview_secure(preview, stage_root, "phase37_smoke_candidate")
        checks["phase36_public_api_stages"] = manifest.get("phase") == 36
        checks["phase37_manifest_verifies"] = bool(verify_stage_manifest(stage_root / "phase37_smoke_candidate").get("files"))
        state = inspect_recovery_state(stage_root, "phase37_smoke_candidate")
        checks["completed_stage_claim_released"] = state.get("status") in ("NO_CLAIM", "COMPLETED_STAGE_PRESERVED")
        after = {str(p.name): sha(p) for p in (memory, knowledge)}
        checks["source_memory_and_knowledge_unchanged"] = before == after
        checks["staging_is_outside_project_data"] = stage_root.parent == td

    return {"checks": checks, "passed": sum(bool(v) for v in checks.values()), "total": len(checks), "all_passed": all(checks.values()),
            "scope": "Synthetic temporary data only; original ytc_core.py loaded but not instantiated or modified."}

if __name__ == "__main__":
    result = run()
    print(json.dumps(result, ensure_ascii=False, indent=2))
    raise SystemExit(0 if result["all_passed"] else 1)
