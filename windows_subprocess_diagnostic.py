"""
YTC Independent Windows Subprocess Diagnostic
Version: 1.0

Purpose:
- Verify Python subprocess creation independently of YTC Phase 37.
- Verify child process execution and exit code.
- Capture stdout, stderr, exceptions and timeouts.
- Standard library only.

This diagnostic does NOT modify YTC source files,
memory, knowledge, backups, locks, or recovery state.
"""

import json
import os
import platform
import subprocess
import sys
import time
import traceback


REPORT = {
    "diagnostic": "YTC Independent Windows Subprocess Diagnostic",
    "read_only": True,
    "platform": platform.platform(),
    "os_name": os.name,
    "python": sys.version,
    "python_executable": sys.executable,
    "parent_pid": os.getpid(),
    "checkpoints": [],
    "results": [],
    "errors": [],
}


def checkpoint(name, details=None):
    item = {
        "name": name,
        "time_unix_ns": time.time_ns(),
        "details": details,
    }
    REPORT["checkpoints"].append(item)
    print("[CHECKPOINT]", name, flush=True)


def record_error(stage, exc):
    item = {
        "stage": stage,
        "exception": type(exc).__name__,
        "message": str(exc),
        "traceback": traceback.format_exc(),
    }
    REPORT["errors"].append(item)
    print("[ERROR]", stage, type(exc).__name__, str(exc), flush=True)


def test_python_executable():
    checkpoint("PYTHON_EXECUTABLE_CHECK_START")

    executable = sys.executable

    if not executable or not os.path.isfile(executable):
        raise RuntimeError(
            f"Python executable not found: {executable!r}"
        )

    result = {
        "test": "python_executable",
        "passed": True,
        "executable": executable,
    }

    REPORT["results"].append(result)
    checkpoint("PYTHON_EXECUTABLE_CHECK_PASS")
    return result


def test_popen_child_process():
    checkpoint("POPEN_TEST_START")

    child_code = (
        "import os, sys; "
        "print('YTC_SUBPROCESS_CHILD_OK', flush=True); "
        "print('CHILD_PID=' + str(os.getpid()), flush=True); "
        "sys.exit(0)"
    )

    process = None
    stdout_text = ""
    stderr_text = ""
    return_code = None
    timed_out = False

    try:
        checkpoint("POPEN_CREATE_CALL")

        process = subprocess.Popen(
            [sys.executable, "-u", "-c", child_code],
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            encoding="utf-8",
            errors="replace",
            shell=False,
        )

        checkpoint(
            "POPEN_CHILD_CREATED",
            {"child_pid": process.pid},
        )

        try:
            stdout_text, stderr_text = process.communicate(
                timeout=15
            )
        except subprocess.TimeoutExpired:
            timed_out = True
            checkpoint("CHILD_TIMEOUT_TERMINATE")

            process.terminate()

            try:
                stdout_text, stderr_text = process.communicate(
                    timeout=5
                )
            except subprocess.TimeoutExpired:
                checkpoint("CHILD_TIMEOUT_KILL")
                process.kill()
                stdout_text, stderr_text = process.communicate()

        return_code = process.returncode

        checkpoint(
            "CHILD_PROCESS_FINISHED",
            {"returncode": return_code},
        )

        marker_found = "YTC_SUBPROCESS_CHILD_OK" in stdout_text

        passed = (
            not timed_out
            and return_code == 0
            and marker_found
        )

        result = {
            "test": "popen_child_process",
            "passed": passed,
            "child_pid": process.pid,
            "returncode": return_code,
            "timed_out": timed_out,
            "marker_found": marker_found,
            "stdout": stdout_text,
            "stderr": stderr_text,
        }

        REPORT["results"].append(result)

        checkpoint(
            "POPEN_TEST_PASS" if passed else "POPEN_TEST_FAIL"
        )

        return result

    except BaseException as exc:
        record_error("POPEN_CHILD_PROCESS", exc)

        if process is not None and process.poll() is None:
            try:
                process.kill()
                process.communicate(timeout=5)
            except BaseException as cleanup_exc:
                record_error("CHILD_CLEANUP", cleanup_exc)

        result = {
            "test": "popen_child_process",
            "passed": False,
            "timed_out": timed_out,
            "returncode": return_code,
            "stdout": stdout_text,
            "stderr": stderr_text,
        }

        REPORT["results"].append(result)
        return result


def main():
    checkpoint("DIAGNOSTIC_STARTED")

    try:
        test_python_executable()
    except BaseException as exc:
        record_error("PYTHON_EXECUTABLE_CHECK", exc)

    try:
        test_popen_child_process()
    except BaseException as exc:
        record_error("POPEN_TEST_UNEXPECTED_FAILURE", exc)

    REPORT["passed"] = (
        len(REPORT["errors"]) == 0
        and all(item["passed"] for item in REPORT["results"])
    )

    checkpoint(
        "DIAGNOSTIC_FINISHED",
        {"passed": REPORT["passed"]},
    )

    print(
        "=== YTC SUBPROCESS DIAGNOSTIC REPORT ===",
        flush=True,
    )

    print(
        json.dumps(REPORT, indent=2, sort_keys=True),
        flush=True,
    )

    return 0 if REPORT["passed"] else 1



if __name__ == "__main__":
    try:
        exit_code = main()
    except Exception:
        traceback.print_exc()
        exit_code = 2

    raise SystemExit(exit_code)
