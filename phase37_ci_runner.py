"""Cross-platform Phase 37 CI runner with bounded execution and durable evidence."""
from __future__ import annotations

import json
import os
import platform
import signal
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent
ARTIFACTS = ROOT / "phase37_ci_artifacts"
ARTIFACTS.mkdir(exist_ok=True)

COMMANDS = [
    ("compile_changed_modules", [sys.executable, "-m", "compileall", "-q",
     "phase35_migration_validation.py", "phase36_security_hardening.py",
     "phase37_crash_recovery.py", "ytc_core.py"], 60),
    ("crash_recovery_tests", [sys.executable, "-u", "test_phase37_crash_recovery.py"], 180),
    ("historical_concurrency_runner", [sys.executable, "-u", "run_phase37_tests.py"], 180),
    ("independent_process_contention", [sys.executable, "-u", "phase37_process_contention_certification.py"], 300),
    ("integration_smoke", [sys.executable, "-u", "phase37_integration_smoke.py"], 120),
]


def terminate_process_tree(proc: subprocess.Popen) -> None:
    """Best-effort termination of the command and its descendants."""
    if proc.poll() is not None:
        return
    if os.name == "nt":
        try:
            subprocess.run(
                ["taskkill", "/PID", str(proc.pid), "/T", "/F"],
                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                timeout=10, check=False,
            )
        except Exception:
            try:
                proc.kill()
            except Exception:
                pass
    else:
        try:
            os.killpg(proc.pid, signal.SIGKILL)
        except Exception:
            try:
                proc.kill()
            except Exception:
                pass


def main() -> int:
    results = []
    env = os.environ.copy()
    env["PYTHONPATH"] = str(ROOT) + os.pathsep + env.get("PYTHONPATH", "")
    env["PYTHONIOENCODING"] = "utf-8"
    interrupted = False

    for name, command, timeout_seconds in COMMANDS:
        log_path = ARTIFACTS / f"{name}.log"
        started = time.monotonic()
        returncode = None
        status = "FAILED"
        error = None
        print(f"[START] {name}; timeout={timeout_seconds}s", flush=True)

        # Redirect directly to the artifact file so partial output survives a hang,
        # timeout, or CI cancellation. Do not hold child output only in memory.
        with log_path.open("w", encoding="utf-8", errors="replace") as log:
            log.write(f"COMMAND: {' '.join(command)}\n")
            log.write(f"TIMEOUT_SECONDS: {timeout_seconds}\n")
            log.flush()
            proc = None
            try:
                popen_kwargs = {}
                if os.name == "nt":
                    popen_kwargs["creationflags"] = getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0)
                else:
                    popen_kwargs["start_new_session"] = True
                proc = subprocess.Popen(
                    command, cwd=ROOT, env=env,
                    stdout=log, stderr=subprocess.STDOUT,
                    text=True, **popen_kwargs,
                )
                try:
                    returncode = proc.wait(timeout=timeout_seconds)
                    status = "PASS" if returncode == 0 else "FAILED"
                except subprocess.TimeoutExpired:
                    error = f"TIMEOUT after {timeout_seconds} seconds"
                    terminate_process_tree(proc)
                    try:
                        proc.wait(timeout=10)
                    except Exception:
                        pass
                    returncode = 124
                    status = "TIMEOUT"
                    log.write(f"\n\n{error}\n")
                except KeyboardInterrupt:
                    error = "KeyboardInterrupt received by CI runner"
                    terminate_process_tree(proc)
                    try:
                        proc.wait(timeout=10)
                    except Exception:
                        pass
                    returncode = 130
                    status = "INTERRUPTED"
                    interrupted = True
                    log.write(f"\n\n{error}\n")
            except Exception as exc:
                error = f"Runner exception: {type(exc).__name__}: {exc}"
                returncode = 125
                status = "RUNNER_ERROR"
                log.write(f"\n\n{error}\n")
            finally:
                elapsed = round(time.monotonic() - started, 3)
                log.write(f"\nSTATUS: {status}\nRETURN_CODE: {returncode}\nELAPSED_SECONDS: {elapsed}\n")
                log.flush()

        # Emit a short tail to Actions logs without duplicating full test output.
        try:
            lines = log_path.read_text(encoding="utf-8", errors="replace").splitlines()
            tail = "\n".join(lines[-18:])
            if tail:
                print(tail, flush=True)
        except Exception:
            pass

        results.append({
            "name": name,
            "status": status,
            "returncode": returncode,
            "elapsed_seconds": elapsed,
            "timeout_seconds": timeout_seconds,
            "error": error,
            "log_file": log_path.name,
        })
        print(f"[{status}] {name} (exit={returncode}, elapsed={elapsed}s)", flush=True)
        if interrupted:
            break

    summary = {
        "schema": "ytc.phase37.ci-summary.v2",
        "platform": platform.platform(),
        "os_name": os.name,
        "python": sys.version,
        "executable": sys.executable,
        "results": results,
        "interrupted": interrupted,
        "all_passed": len(results) == len(COMMANDS) and all(x["status"] == "PASS" for x in results),
    }
    summary_path = ARTIFACTS / "summary.json"
    summary_path.write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({
        "all_passed": summary["all_passed"],
        "interrupted": interrupted,
        "results": [{"name": x["name"], "status": x["status"], "returncode": x["returncode"]} for x in results],
    }, indent=2), flush=True)
    return 0 if summary["all_passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
