"""
YTC Phase 37 - Windows Owner Detection Diagnostic
--------------------------------------------------
Read-only diagnostic. It does NOT touch YTC live data, lock directories,
backup files, or recovery state. Run from the repository root:

    python phase37_windows_owner_diagnostic.py

It imports phase37_crash_recovery.py and reports observed owner-status
behavior. It does not change the implementation or assert a certification pass.
"""
import json
import os
import platform
import subprocess
import sys
import time
import socket
from pathlib import Path

import phase37_crash_recovery as recovery


def make_owner(pid: int) -> dict:
    """Create a diagnostic owner record matching this host and protocol."""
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
        return {"raw_result": "NO_EXCEPTION", "exception": None, "errno": None,
                "winerror": None, "message": None}
    except BaseException as exc:
        return {
            "raw_result": "EXCEPTION",
            "exception": type(exc).__name__,
            "errno": getattr(exc, "errno", None),
            "winerror": getattr(exc, "winerror", None),
            "message": str(exc),
        }


def inspect_case(label: str, pid: int) -> dict:
    owner = make_owner(pid)
    raw = raw_probe(pid)
    try:
        status = recovery._owner_status(owner)
        status_error = None
    except BaseException as exc:
        status = None
        status_error = f"{type(exc).__name__}: {exc}"
    return {
        "case": label,
        "pid": int(pid),
        "raw_os_kill_zero": raw,
        "ytc_owner_status": status,
        "ytc_status_error": status_error,
    }


def main() -> int:
    report = {
        "diagnostic": "YTC Phase 37 Windows Owner Detection",
        "read_only": True,
        "platform": platform.platform(),
        "os_name": os.name,
        "python": sys.version,
        "hostname": socket.gethostname(),
        "cases": [],
        "notes": [
            "No YTC data, recovery directories, or source files are modified.",
            "The exited-child PID is observed immediately after process exit; PID reuse is theoretically possible.",
            "UNKNOWN is a conservative outcome and is not automatically a defect."
        ],
    }

    # Current process should be observable as ACTIVE.
    report["cases"].append(inspect_case("current_process_expected_active", os.getpid()))

    # Observe the exact OS behavior for a process created and then exited here.
    child = subprocess.Popen([sys.executable, "-c", "pass"])
    child_pid = child.pid
    child.wait(timeout=15)
    report["cases"].append(inspect_case("just_exited_child_expected_dead_if_detectable", child_pid))

    # A malformed PID must fail closed as UNKNOWN.
    malformed = make_owner(0)
    malformed["pid"] = "not-a-pid"
    try:
        malformed_status = recovery._owner_status(malformed)
        malformed_error = None
    except BaseException as exc:
        malformed_status = None
        malformed_error = f"{type(exc).__name__}: {exc}"
    report["cases"].append({
        "case": "malformed_pid_expected_unknown",
        "pid": "not-a-pid",
        "ytc_owner_status": malformed_status,
        "ytc_status_error": malformed_error,
    })

    # Confirm permission-denied behavior deterministically without changing OS state.
    # The patch is scoped to this call only.
    original_kill = recovery.os.kill
    try:
        def denied_kill(pid, sig):
            raise PermissionError("diagnostic simulated permission denial")
        recovery.os.kill = denied_kill
        denied_status = recovery._owner_status(make_owner(os.getpid()))
        denied_error = None
    except BaseException as exc:
        denied_status = None
        denied_error = f"{type(exc).__name__}: {exc}"
    finally:
        recovery.os.kill = original_kill
    report["cases"].append({
        "case": "simulated_permission_denied_expected_unknown",
        "ytc_owner_status": denied_status,
        "ytc_status_error": denied_error,
    })

    print(json.dumps(report, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
