
"""
YTC Phase 37 - Windows Owner Detection Diagnostic
Checkpoint and Exception Logging Edition

Read-only diagnostic.
Does NOT modify YTC live data, backups, lock directories,
or recovery state.
"""

import json
import os
import platform
import subprocess
import sys
import time
import socket
import traceback
from pathlib import Path

import phase37_crash_recovery as recovery


CHECKPOINTS = []
ERRORS = []


def checkpoint(name, details=None):
    entry = {
        "checkpoint": name,
        "time_unix_ns": time.time_ns(),
        "details": details
    }
    CHECKPOINTS.append(entry)
    print(f"[CHECKPOINT] {name}", flush=True)


def record_exception(stage, exc):
    error = {
        "stage": stage,
        "exception": type(exc).__name__,
        "message": str(exc),
        "traceback": traceback.format_exc()
    }
    ERRORS.append(error)
    print(f"[ERROR] {stage}: {type(exc).__name__}: {exc}", flush=True)
    traceback.print_exc()


def make_owner(pid: int) -> dict:
    return {
        "protocol": recovery.PROTOCOL,
        "claim_id": "diagnostic-" + str(pid),
        "pid": int(pid),
        "hostname": socket.gethostname(),
        "boot_id": None,
        "process_start_ticks": None,
        "liveness_method": "conservative_pid_probe",
        "created_unix_ns": time.time_ns(),
        "recovery_state": "diagnostic_only",
        "quarantine_name": None,
    }


def raw_probe(pid: int) -> dict:
    try:
        os.kill(int(pid), 0)
        return {
            "raw_result": "NO_EXCEPTION",
            "exception": None,
            "errno": None,
            "winerror": None,
            "message": None
        }
    except BaseException as exc:
        return {
            "raw_result": "EXCEPTION",
            "exception": type(exc).__name__,
            "errno": getattr(exc, "errno", None),
            "winerror": getattr(exc, "winerror", None),
            "message": str(exc)
        }


def inspect_case(label: str, pid: int) -> dict:
    checkpoint(f"{label}:START")

    owner = make_owner(pid)
    raw = raw_probe(pid)

    try:
        status = recovery._owner_status(owner)
        status_error = None
    except BaseException as exc:
        record_exception(f"{label}:OWNER_STATUS", exc)
        status = None
        status_error = f"{type(exc).__name__}: {exc}"

    checkpoint(f"{label}:END", {"status": status})

    return {
        "case": label,
        "pid": int(pid),
        "raw_os_kill_zero": raw,
        "ytc_owner_status": status,
        "ytc_status_error": status_error
    }


def main() -> int:
    checkpoint("MAIN_STARTED")

    report = {
        "diagnostic": "YTC Phase 37 Windows Owner Detection",
        "read_only": True,
        "platform": platform.platform(),
        "os_name": os.name,
        "python": sys.version,
        "hostname": socket.gethostname(),
        "cases": [],
        "checkpoints": CHECKPOINTS,
        "errors": ERRORS,
        "notes": [
            "No YTC data or recovery directories are modified.",
            "UNKNOWN is a conservative outcome.",
            "Diagnostic results are observations, not certification."
        ]
    }

    try:
        checkpoint("CURRENT_PROCESS_CHECK_START")
        report["cases"].append(
            inspect_case(
                "current_process_expected_active",
                os.getpid()
            )
        )
        checkpoint("CURRENT_PROCESS_CHECK_END")

        checkpoint("CHILD_PROCESS_START")

        child = subprocess.Popen(
            [sys.executable, "-c", "pass"]
        )

        child_pid = child.pid
        checkpoint("CHILD_PROCESS_CREATED", {"pid": child_pid})

        child.wait(timeout=15)

        checkpoint("CHILD_PROCESS_EXITED", {
            "pid": child_pid,
            "returncode": child.returncode
        })

        report["cases"].append(
            inspect_case(
                "just_exited_child_expected_dead_if_detectable",
                child_pid
            )
        )

        checkpoint("MALFORMED_PID_CHECK_START")

        malformed = make_owner(0)
        malformed["pid"] = "not-a-pid"

        try:
            malformed_status = recovery._owner_status(malformed)
            malformed_error = None
        except BaseException as exc:
            record_exception("MALFORMED_PID_CHECK", exc)
            malformed_status = None
            malformed_error = f"{type(exc).__name__}: {exc}"

        report["cases"].append({
            "case": "malformed_pid_expected_unknown",
            "pid": "not-a-pid",
            "ytc_owner_status": malformed_status,
            "ytc_status_error": malformed_error
        })

        checkpoint("MALFORMED_PID_CHECK_END")

        checkpoint("PERMISSION_DENIED_CHECK_START")

        original_kill = recovery.os.kill

        try:
            def denied_kill(pid, sig):
                raise PermissionError(
                    "diagnostic simulated permission denial"
                )

            recovery.os.kill = denied_kill

            denied_status = recovery._owner_status(
                make_owner(os.getpid())
            )
            denied_error = None

        except BaseException as exc:
            record_exception("PERMISSION_DENIED_CHECK", exc)
            denied_status = None
            denied_error = f"{type(exc).__name__}: {exc}"

        finally:
            recovery.os.kill = original_kill

        report["cases"].append({
            "case": "simulated_permission_denied_expected_unknown",
            "ytc_owner_status": denied_status,
            "ytc_status_error": denied_error
        })

        checkpoint("PERMISSION_DENIED_CHECK_END")

    except BaseException as exc:
        record_exception("MAIN_EXECUTION", exc)

    finally:
        checkpoint("REPORT_GENERATION_START")

        report["checkpoints"] = CHECKPOINTS
        report["errors"] = ERRORS

        try:
            output = json.dumps(
                report,
                indent=2,
                sort_keys=True
            )
            print(output, flush=True)
            checkpoint("JSON_REPORT_GENERATED")

        except BaseException as exc:
            record_exception("JSON_REPORT_GENERATION", exc)
            print("[FATAL] Unable to generate JSON report", flush=True)

    if ERRORS:
        return 1

    return 0



if __name__ == "__main__":
    try:
        exit_code = main()
    except Exception:
        traceback.print_exc()
        exit_code = 2

    raise SystemExit(exit_code)

