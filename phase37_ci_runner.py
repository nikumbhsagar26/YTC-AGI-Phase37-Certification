"""Cross-platform Phase 37 CI runner. Captures logs and preserves each test result."""
from __future__ import annotations
import json
import os
from pathlib import Path
import subprocess
import sys
import platform

ROOT = Path(__file__).resolve().parent
ARTIFACTS = ROOT / "phase37_ci_artifacts"
ARTIFACTS.mkdir(exist_ok=True)

COMMANDS = [
    ("compile_changed_modules", [sys.executable, "-m", "compileall", "-q",
     "phase35_migration_validation.py", "phase36_security_hardening.py", "phase37_crash_recovery.py"]),
    ("crash_recovery_tests", [sys.executable, "test_phase37_crash_recovery.py"]),
    ("historical_concurrency_runner", [sys.executable, "run_phase37_tests.py"]),
    ("independent_process_contention", [sys.executable, "phase37_process_contention_certification.py"]),
    ("integration_smoke", [sys.executable, "phase37_integration_smoke.py"]),
]

def main() -> int:
    results = []
    env = os.environ.copy()
    env["PYTHONPATH"] = str(ROOT) + os.pathsep + env.get("PYTHONPATH", "")
    env["PYTHONIOENCODING"] = "utf-8"
    for name, command in COMMANDS:
        proc = subprocess.run(command, cwd=ROOT, env=env, capture_output=True, text=True)
        log = (
            f"COMMAND: {' '.join(command)}\n"
            f"RETURN CODE: {proc.returncode}\n\n"
            f"--- STDOUT ---\n{proc.stdout}\n"
            f"--- STDERR ---\n{proc.stderr}\n"
        )
        (ARTIFACTS / f"{name}.log").write_text(log, encoding="utf-8")
        result = {"name": name, "returncode": proc.returncode,
                  "stdout_tail": proc.stdout[-3000:], "stderr_tail": proc.stderr[-3000:]}
        results.append(result)
        print(f"[{'PASS' if proc.returncode == 0 else 'FAIL'}] {name} (exit={proc.returncode})")
        if proc.stdout:
            print(proc.stdout[-1500:])
        if proc.stderr:
            print(proc.stderr[-1500:], file=sys.stderr)
    summary = {
        "platform": platform.platform(),
        "python": sys.version,
        "executable": sys.executable,
        "results": results,
        "all_passed": all(x["returncode"] == 0 for x in results),
    }
    (ARTIFACTS / "summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"all_passed": summary["all_passed"], "results": [
        {"name": x["name"], "returncode": x["returncode"]} for x in results
    ]}, indent=2))
    return 0 if summary["all_passed"] else 1

if __name__ == "__main__":
    raise SystemExit(main())
