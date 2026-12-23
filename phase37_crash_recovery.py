"""
Phase 37 crash-recovery protocol for Phase 36 candidate staging.

Safety model:
- A claim directory is atomically created before staging begins.
- The owner record binds the claim to PID + host + boot ID + Linux process start ticks.
- Unknown/ambiguous owners are never auto-recovered.
- Recovery uses an atomic per-stage lock directory.
- Valid completed stages are preserved; incomplete stages are atomically quarantined.
- Quarantine state is deterministic and recovery is idempotent.
- Linux uses boot ID + process start ticks. Other platforms use a conservative PID probe:
  PID reuse may block recovery, but cannot cause an unsafe automatic DEAD decision.
"""
from __future__ import annotations

import json
import os
import socket
import time
import uuid
from pathlib import Path
from typing import Any

import phase36_security_hardening as phase36
from phase35_migration_validation import Phase35Error, canonical_bytes

CLAIMS_DIR = ".ytc_claims"
LOCKS_DIR = ".ytc_recovery_locks"
QUARANTINE_DIR = ".ytc_quarantine"
OWNER_FILE = "owner.json"
PROTOCOL = "ytc-phase37-crash-recovery-v1"


class RecoveryError(Phase35Error):
    pass


def _fsync_dir(path: Path) -> bool:
    """Best-effort directory-entry durability; returns False where unsupported."""
    try:
        fd = os.open(path, os.O_RDONLY)
        try:
            os.fsync(fd)
        finally:
            os.close(fd)
        return True
    except OSError:
        return False


def _safe_name(name: str) -> str:
    if (not isinstance(name, str) or not name or name in (".", "..")
            or "/" in name or "\\" in name or "\x00" in name):
        raise RecoveryError("Stage name must be one safe path component")
    return name


def _linux_boot_id() -> str:
    p = Path("/proc/sys/kernel/random/boot_id")
    if not p.is_file():
        raise RecoveryError("Automatic recovery unsupported: Linux boot identity unavailable")
    return p.read_text(encoding="ascii").strip()


def _proc_start_ticks(pid: int) -> int:
    raw = Path(f"/proc/{pid}/stat").read_text(encoding="ascii")
    # comm is parenthesized and may itself contain spaces or ')'; split after final ')'.
    tail = raw[raw.rfind(")") + 2:].split()
    # tail[0] is field 3 (state); field 22 (starttime) is tail[19].
    return int(tail[19])


def _windows_process_info_diagnostic(pid: int) -> tuple[str, int | None, dict[str, Any]]:
    """Return liveness, creation FILETIME, and safe per-API diagnostics.

    Diagnostics identify the failing Windows API stage and capture GetLastError
    immediately after a failed API call. Ambiguous results remain UNKNOWN.
    """
    diagnostic: dict[str, Any] = {"api": "input_validation", "winerror": None}
    try:
        import ctypes
        from ctypes import wintypes

        # Windows process IDs are DWORD values. Reject bools and coercible
        # strings rather than silently accepting malformed owner identities.
        if type(pid) is not int or pid <= 0 or pid > 0xFFFFFFFF:
            diagnostic.update({"api": "input_validation", "result": "invalid_pid"})
            return "UNKNOWN", None, diagnostic

        diagnostic["api"] = "ctypes.WinDLL"
        kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
        kernel32.OpenProcess.argtypes = (wintypes.DWORD, wintypes.BOOL, wintypes.DWORD)
        kernel32.OpenProcess.restype = wintypes.HANDLE
        kernel32.GetExitCodeProcess.argtypes = (wintypes.HANDLE, ctypes.POINTER(wintypes.DWORD))
        kernel32.GetExitCodeProcess.restype = wintypes.BOOL
        kernel32.WaitForSingleObject.argtypes = (wintypes.HANDLE, wintypes.DWORD)
        kernel32.WaitForSingleObject.restype = wintypes.DWORD
        kernel32.GetProcessTimes.argtypes = (
            wintypes.HANDLE,
            ctypes.POINTER(wintypes.FILETIME),
            ctypes.POINTER(wintypes.FILETIME),
            ctypes.POINTER(wintypes.FILETIME),
            ctypes.POINTER(wintypes.FILETIME),
        )
        kernel32.GetProcessTimes.restype = wintypes.BOOL
        kernel32.CloseHandle.argtypes = (wintypes.HANDLE,)
        kernel32.CloseHandle.restype = wintypes.BOOL

        # Query rights are needed for GetExitCodeProcess/GetProcessTimes;
        # SYNCHRONIZE is additionally required by WaitForSingleObject.
        process_query_limited_information = 0x1000
        synchronize = 0x00100000
        access = process_query_limited_information | synchronize
        diagnostic["api"] = "OpenProcess"
        diagnostic["requested_access"] = access
        handle = kernel32.OpenProcess(access, False, pid)
        if not handle:
            error = ctypes.get_last_error()
            diagnostic.update({"api": "OpenProcess", "winerror": error})
            # ERROR_INVALID_PARAMETER is the documented invalid-PID result.
            # All other failures (including access denied) remain UNKNOWN.
            return ("DEAD", None, diagnostic) if error == 87 else ("UNKNOWN", None, diagnostic)

        result: tuple[str, int | None] = ("UNKNOWN", None)
        close_ok = False
        try:
            diagnostic["api"] = "WaitForSingleObject"
            wait_result = int(kernel32.WaitForSingleObject(handle, 0))
            diagnostic["wait_result"] = wait_result
            if wait_result == 0:  # WAIT_OBJECT_0: process has terminated
                result = ("DEAD", None)
            elif wait_result != 258:  # WAIT_TIMEOUT: process is still running
                error = ctypes.get_last_error() if wait_result == 0xFFFFFFFF else None
                diagnostic.update({"api": "WaitForSingleObject", "winerror": error})
            else:
                diagnostic["api"] = "GetExitCodeProcess"
                exit_code = wintypes.DWORD()
                if not kernel32.GetExitCodeProcess(handle, ctypes.byref(exit_code)):
                    error = ctypes.get_last_error()
                    diagnostic.update({"api": "GetExitCodeProcess", "winerror": error})
                else:
                    diagnostic["exit_code"] = int(exit_code.value)
                    if exit_code.value != 259:  # STILL_ACTIVE
                        diagnostic.update({"api": "GetExitCodeProcess", "result": "unexpected_exit_code"})
                    else:
                        diagnostic["api"] = "GetProcessTimes"
                        creation = wintypes.FILETIME()
                        exit_time = wintypes.FILETIME()
                        kernel_time = wintypes.FILETIME()
                        user_time = wintypes.FILETIME()
                        if not kernel32.GetProcessTimes(
                            handle,
                            ctypes.byref(creation),
                            ctypes.byref(exit_time),
                            ctypes.byref(kernel_time),
                            ctypes.byref(user_time),
                        ):
                            error = ctypes.get_last_error()
                            diagnostic.update({"api": "GetProcessTimes", "winerror": error})
                        else:
                            filetime = (int(creation.dwHighDateTime) << 32) | int(creation.dwLowDateTime)
                            if filetime <= 0 or filetime > 0xFFFFFFFFFFFFFFFF:
                                diagnostic.update({"api": "GetProcessTimes", "result": "invalid_creation_filetime"})
                            else:
                                diagnostic.update({"api": "complete", "creation_filetime": filetime})
                                result = ("ACTIVE", filetime)
        finally:
            # Cleanup must never return from finally: doing so would suppress an
            # in-flight KeyboardInterrupt/SystemExit or another exception.
            try:
                close_ok = bool(kernel32.CloseHandle(handle))
                diagnostic["close_handle"] = close_ok
            except Exception as exc:
                # Preserve any exception already propagating from the inspection.
                close_ok = False
                diagnostic.update({
                    "close_handle": False,
                    "close_handle_exception_type": type(exc).__name__,
                    "close_handle_exception_message": str(exc)[:240],
                })
            if not close_ok:
                try:
                    diagnostic["close_handle_winerror"] = ctypes.get_last_error()
                except Exception:
                    diagnostic["close_handle_winerror"] = None

        if not close_ok:
            # Incomplete native inspection must remain UNKNOWN.
            return "UNKNOWN", None, diagnostic
        return result[0], result[1], diagnostic
    except (ValueError, TypeError, OverflowError) as exc:
        diagnostic.update({
            "api": diagnostic.get("api", "input_validation"),
            "exception_type": type(exc).__name__,
            "exception_message": str(exc)[:240],
        })
        return "UNKNOWN", None, diagnostic
    except Exception as exc:
        # Native API/ctypes failures must never be interpreted as proof of death.
        diagnostic.update({
            "api": diagnostic.get("api", "unknown"),
            "exception_type": type(exc).__name__,
            "exception_message": str(exc)[:240],
        })
        return "UNKNOWN", None, diagnostic


def _windows_process_info(pid: int) -> tuple[str, int | None]:
    """Compatibility wrapper; ambiguous native API outcomes remain UNKNOWN."""
    status, creation_filetime, _diagnostic = _windows_process_info_diagnostic(pid)
    return status, creation_filetime


def _owner_identity() -> dict[str, Any]:
    process_creation_time = None
    if os.name == "nt":
        method = "windows_native_process"
        boot_id = None
        start_ticks = None
        status, process_creation_time, diagnostic = _windows_process_info_diagnostic(os.getpid())
        if status != "ACTIVE" or process_creation_time is None:
            # Include the failing API stage/error for CI diagnostics. This does not
            # relax the fail-closed decision or persist diagnostic data in owner files.
            raise RecoveryError(
                "Cannot establish native Windows process identity; refusing staging; "
                f"diagnostic={json.dumps(diagnostic, sort_keys=True)}"
            )
    elif Path("/proc").is_dir() and Path("/proc/sys/kernel/random/boot_id").is_file():
        method = "linux_proc_start_ticks"
        boot_id = _linux_boot_id()
        start_ticks = _proc_start_ticks(os.getpid())
    else:
        # Conservative portable fallback: PID reuse can only cause a false ACTIVE
        # result (recovery is refused), never an unsafe DEAD result.
        method = "conservative_pid_probe"
        boot_id = None
        start_ticks = None
    return {
        "protocol": PROTOCOL,
        "claim_id": uuid.uuid4().hex,
        "pid": os.getpid(),
        "hostname": socket.gethostname(),
        "boot_id": boot_id,
        "process_start_ticks": start_ticks,
        "process_creation_time_filetime": process_creation_time,
        "liveness_method": method,
        "created_unix_ns": time.time_ns(),
        "recovery_state": "staging",
        "quarantine_name": None,
    }


def _owner_status(owner: dict[str, Any]) -> str:
    """Return ACTIVE, DEAD, or UNKNOWN. Never guess when identity is incomplete."""
    required = ("protocol", "pid", "hostname", "liveness_method", "claim_id")
    if not isinstance(owner, dict) or any(k not in owner for k in required):
        return "UNKNOWN"
    if owner.get("protocol") != PROTOCOL:
        return "UNKNOWN"
    if owner.get("hostname") != socket.gethostname():
        return "UNKNOWN"
    method = owner.get("liveness_method")
    if method == "linux_proc_start_ticks":
        if not owner.get("boot_id") or owner.get("process_start_ticks") is None:
            return "UNKNOWN"
        try:
            current_boot = _linux_boot_id()
        except Exception:
            return "UNKNOWN"
        if owner.get("boot_id") != current_boot:
            return "DEAD"
        try:
            current_start = _proc_start_ticks(int(owner["pid"]))
        except FileNotFoundError:
            return "DEAD"
        except ProcessLookupError:
            return "DEAD"
        except (PermissionError, ValueError, OSError, IndexError):
            return "UNKNOWN"
        return "ACTIVE" if current_start == int(owner["process_start_ticks"]) else "DEAD"
    if method == "windows_native_process":
        expected_creation = owner.get("process_creation_time_filetime")
        pid = owner.get("pid")
        # bool is an int subclass in Python; require exact JSON integer types.
        if type(expected_creation) is not int or not (0 < expected_creation <= 0xFFFFFFFFFFFFFFFF):
            return "UNKNOWN"
        if type(pid) is not int or not (0 < pid <= 0xFFFFFFFF):
            return "UNKNOWN"
        status, actual_creation = _windows_process_info(pid)
        if status != "ACTIVE":
            return status
        if actual_creation is None:
            return "UNKNOWN"
        return "ACTIVE" if actual_creation == expected_creation else "DEAD"
    if method == "conservative_pid_probe":
        if os.name == "nt":
            # Backward compatibility for pre-native owner records. Without a stored
            # creation FILETIME, a live PID is conservatively ACTIVE (PID reuse may
            # delay recovery); importantly, never call os.kill(pid, 0) on Windows.
            pid = owner.get("pid")
            if type(pid) is not int or not (0 < pid <= 0xFFFFFFFF):
                return "UNKNOWN"
            status, _ = _windows_process_info(pid)
            return status
        try:
            os.kill(int(owner["pid"]), 0)
            return "ACTIVE"
        except ProcessLookupError:
            return "DEAD"
        except PermissionError:
            return "UNKNOWN"
        except OSError as exc:
            # ESRCH means definitely absent; all other errors fail closed.
            import errno
            return "DEAD" if exc.errno == errno.ESRCH else "UNKNOWN"
        except (ValueError, TypeError):
            return "UNKNOWN"
    return "UNKNOWN"


def _write_new_owner(claim_dir: Path, owner: dict[str, Any]) -> None:
    path = claim_dir / OWNER_FILE
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL
    if hasattr(os, "O_NOFOLLOW"):
        flags |= os.O_NOFOLLOW
    fd = os.open(path, flags, 0o600)
    with os.fdopen(fd, "wb") as f:
        f.write(canonical_bytes(owner) + b"\n")
        f.flush()
        os.fsync(f.fileno())
    try:
        dfd = os.open(claim_dir, os.O_RDONLY)
        try:
            os.fsync(dfd)
        finally:
            os.close(dfd)
    except OSError:
        # Directory fsync is not available on every filesystem; do not hide payload fsync.
        pass


def _read_owner(claim_dir: Path) -> dict[str, Any]:
    owner_path = claim_dir / OWNER_FILE
    if owner_path.is_symlink() or not owner_path.is_file():
        raise RecoveryError("Claim owner record missing or unsafe; manual review required")
    st = owner_path.stat()
    if hasattr(os, "getuid") and st.st_uid != os.getuid():
        raise RecoveryError("Claim owner record has unexpected OS owner; manual review required")
    if os.name == "posix" and (st.st_mode & 0o077):
        raise RecoveryError("Claim owner record permissions are too broad; manual review required")
    try:
        owner = json.loads(owner_path.read_text(encoding="utf-8"))
    except Exception as exc:
        raise RecoveryError("Claim owner record is malformed; manual review required") from exc
    if not isinstance(owner, dict) or owner.get("protocol") != PROTOCOL:
        raise RecoveryError("Claim owner record protocol mismatch; manual review required")
    return owner


def _mkdir_control_dir(root: Path, name: str) -> Path:
    path = root / name
    if path.is_symlink():
        raise RecoveryError(f"Unsafe symlink control directory: {name}")
    path.mkdir(mode=0o700, exist_ok=True)
    if path.is_symlink() or not path.is_dir():
        raise RecoveryError(f"Unsafe control directory: {name}")
    st = path.stat()
    if hasattr(os, "getuid") and st.st_uid != os.getuid():
        raise RecoveryError(f"Control directory has unexpected OS owner: {name}")
    if os.name == "posix" and (st.st_mode & 0o077):
        raise RecoveryError(f"Control directory permissions are too broad: {name}")
    return path


def _remove_claim(claim_dir: Path) -> None:
    if claim_dir.is_symlink() or not claim_dir.is_dir():
        raise RecoveryError("Refusing to remove unsafe claim directory")
    owner_path = claim_dir / OWNER_FILE
    tmp_path = claim_dir / (OWNER_FILE + ".tmp")
    entries = {p.name for p in claim_dir.iterdir()}
    if not entries.issubset({OWNER_FILE, OWNER_FILE + ".tmp"}):
        raise RecoveryError("Claim directory contains unexpected files; manual review required")

    owner_data = None
    for candidate in (owner_path, tmp_path):
        if candidate.exists():
            if candidate.is_symlink() or not candidate.is_file():
                raise RecoveryError("Refusing unsafe owner record path")
            try:
                data = json.loads(candidate.read_text(encoding="utf-8"))
            except Exception as exc:
                raise RecoveryError("Owner record is malformed; manual review required") from exc
            if not isinstance(data, dict) or not data.get("claim_id"):
                raise RecoveryError("Owner record identity missing; manual review required")
            if owner_data is not None and data.get("claim_id") != owner_data.get("claim_id"):
                raise RecoveryError("Owner records disagree; manual review required")
            owner_data = data

    for candidate in (owner_path, tmp_path):
        if candidate.exists():
            candidate.unlink()
    claim_dir.rmdir()


def stage_preview_recoverable(
    preview: dict[str, Any],
    trusted_root: str | Path,
    stage_name: str,
    *,
    fault_at: str | None = None,
) -> dict[str, Any]:
    """Stage with a durable ownership claim; cleans claim after successful completion."""
    name = _safe_name(stage_name)
    root = phase36._safe_root(trusted_root)
    claims = _mkdir_control_dir(root, CLAIMS_DIR)
    claim_dir = claims / name
    try:
        claim_dir.mkdir(mode=0o700)
        _fsync_dir(claims)
    except FileExistsError as exc:
        raise RecoveryError("A staging claim already exists; inspect/recover it before retry") from exc

    try:
        owner = _owner_identity()
        _write_new_owner(claim_dir, owner)
        manifest = phase36._stage_preview_secure_unclaimed(preview, root, name, fault_at=fault_at)
        # Successful manifest verification is required before releasing the claim.
        phase36.verify_stage_manifest(root / name)
        _remove_claim(claim_dir)
        return manifest
    except BaseException:
        # This block runs only for ordinary Python exceptions/signals, not SIGKILL or
        # abrupt process death. The Phase 36 primitive performs its own best-effort
        # cleanup. Never infer ownership of an existing stage from its name alone.
        # Preserve every stage path and release only this invocation's claim.
        try:
            if claim_dir.exists():
                _remove_claim(claim_dir)
        except Exception:
            # A malformed/ambiguous claim is left for manual review; no stage is deleted.
            pass
        raise


def recover_abandoned_stage(trusted_root: str | Path, stage_name: str) -> dict[str, Any]:
    """
    Recover one abandoned claim.
    ACTIVE/UNKNOWN owners are refused. A valid stage is preserved; an incomplete
    stage is atomically moved to a deterministic quarantine name.
    """
    name = _safe_name(stage_name)
    root = phase36._safe_root(trusted_root)
    claims = _mkdir_control_dir(root, CLAIMS_DIR)
    locks = _mkdir_control_dir(root, LOCKS_DIR)
    quarantine = _mkdir_control_dir(root, QUARANTINE_DIR)
    claim_dir = claims / name

    lock_dir = locks / name
    try:
        lock_dir.mkdir(mode=0o700)
    except FileExistsError as exc:
        raise RecoveryError("Recovery already in progress or stale recovery lock exists; manual review required") from exc

    try:
        if not claim_dir.exists():
            return {"status": "NO_CLAIM", "stage_name": name}
        if claim_dir.is_symlink() or not claim_dir.is_dir():
            raise RecoveryError("Claim path is unsafe")
        owner_path = claim_dir / OWNER_FILE
        if not owner_path.exists() and not owner_path.is_symlink():
            # A crash may occur after owner unlink but before claim-dir rmdir.
            # Only a fully verified completed stage can be preserved/cleaned this way.
            stage_without_owner = root / name
            completed_manifest = phase36.verify_stage_manifest(stage_without_owner)
            if list(claim_dir.iterdir()):
                raise RecoveryError("Ownerless claim contains files; manual review required")
            claim_dir.rmdir()
            _fsync_dir(claims)
            return {
                "status": "COMPLETED_STAGE_PRESERVED_OWNER_RECORD_LOST",
                "stage_name": name,
                "manifest_phase": completed_manifest.get("phase"),
            }
        owner = _read_owner(claim_dir)
        liveness = _owner_status(owner)
        if liveness == "ACTIVE":
            return {"status": "ACTIVE_OWNER", "stage_name": name}
        if liveness != "DEAD":
            return {"status": "UNKNOWN_OWNER", "stage_name": name}

        stage = root / name
        qname = owner.get("quarantine_name") or f"{name}.{owner['claim_id']}"
        qname = _safe_name(qname)
        qpath = quarantine / qname
        if qpath.is_symlink():
            raise RecoveryError("Quarantine destination is a symlink; manual review required")
        if qpath.exists() and not qpath.is_dir():
            raise RecoveryError("Quarantine destination exists but is not a directory")

        # A completed stage must never be quarantined merely because the process
        # died between manifest commit and claim release.
        if stage.exists():
            try:
                manifest = phase36.verify_stage_manifest(stage)
                _remove_claim(claim_dir)
                return {
                    "status": "COMPLETED_STAGE_PRESERVED",
                    "stage_name": name,
                    "manifest_phase": manifest.get("phase"),
                }
            except Exception:
                pass

        # Idempotent recovery: if the rename already happened before a crash,
        # recognize the deterministic quarantine destination and finish cleanup.
        if stage.exists() and not qpath.exists():
            owner["recovery_state"] = "quarantining"
            owner["quarantine_name"] = qname
            tmp = claim_dir / (OWNER_FILE + ".tmp")
            with open(tmp, "xb") as f:
                f.write(canonical_bytes(owner) + b"\n")
                f.flush()
                os.fsync(f.fileno())
            os.replace(tmp, claim_dir / OWNER_FILE)
            os.rename(stage, qpath)  # same trusted root/filesystem: atomic directory rename
            _fsync_dir(root)
            _fsync_dir(quarantine)
        elif not stage.exists() and not qpath.exists():
            _remove_claim(claim_dir)
            return {"status": "CLAIM_CLEANED_NO_STAGE", "stage_name": name}
        elif stage.exists() and qpath.exists():
            raise RecoveryError("Both stage and quarantine exist; ambiguous state requires manual review")

        if qpath.exists():
            # Receipt is written once; it records the claim and quarantine identity.
            receipt = qpath / "phase37_quarantine_receipt.json"
            if not receipt.exists():
                payload = {
                    "protocol": PROTOCOL,
                    "stage_name": name,
                    "claim_id": owner["claim_id"],
                    "quarantined_unix_ns": time.time_ns(),
                    "reason": "abandoned_incomplete_staging",
                    "live_core_integration": False,
                }
                fd = os.open(receipt, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
                with os.fdopen(fd, "wb") as f:
                    f.write(canonical_bytes(payload) + b"\n")
                    f.flush()
                    os.fsync(f.fileno())
                _fsync_dir(qpath)
            _remove_claim(claim_dir)
            return {
                "status": "INCOMPLETE_STAGE_QUARANTINED",
                "stage_name": name,
                "quarantine_path": str(qpath),
                "claim_id": owner["claim_id"],
            }
        raise RecoveryError("Recovery reached an unexpected state; manual review required")
    finally:
        # Lock cleanup is safe only for this invocation's lock directory.
        try:
            if lock_dir.exists() and not lock_dir.is_symlink():
                for child in list(lock_dir.iterdir()):
                    if child.is_file() and not child.is_symlink():
                        child.unlink()
                lock_dir.rmdir()
        except OSError:
            # Fail closed: a stale lock may require manual operator review.
            pass


def inspect_recovery_state(trusted_root: str | Path, stage_name: str) -> dict[str, Any]:
    """Read-only status inspection; never changes claims or stage folders."""
    name = _safe_name(stage_name)
    root = phase36._safe_root(trusted_root)
    claim_dir = root / CLAIMS_DIR / name
    stage = root / name
    if not claim_dir.exists():
        return {"status": "NO_CLAIM", "stage_exists": stage.exists()}
    owner = _read_owner(claim_dir)
    return {
        "status": "CLAIM_PRESENT",
        "owner_status": _owner_status(owner),
        "stage_exists": stage.exists(),
        "claim_id": owner.get("claim_id"),
        "recovery_state": owner.get("recovery_state"),
    }
