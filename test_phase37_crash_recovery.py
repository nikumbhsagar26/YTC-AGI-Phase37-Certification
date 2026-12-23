
import json, os, shutil, subprocess, sys, tempfile, textwrap, time, unittest
from unittest.mock import patch
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
import phase36_security_hardening as p36
import phase37_crash_recovery as cr
from phase35_migration_validation import build_preview, Phase35Error

PY = sys.executable
ENV = os.environ.copy()
ENV.update({"PYTHONPATH": str(ROOT), "PYTHONIOENCODING": "utf-8"})

def create_symlink_or_skip(testcase, link, target, *, target_is_directory=False):
    try:
        link.symlink_to(target, target_is_directory=target_is_directory)
    except (OSError, NotImplementedError) as exc:
        testcase.skipTest(f"Symlink creation unavailable on this runner: {exc}")

def fixture(td):
    td=Path(td)
    m=td/"memory.json"; k=td/"knowledge.json"
    m.write_text(json.dumps(["crash-recovery-fixture"]),encoding="utf-8")
    k.write_text(json.dumps([{"topic":"phase37","information":"fixture"}]),encoding="utf-8")
    return build_preview(m,k)

def launch_paused(td, pause_mode):
    td=Path(td); root=td/"root"; root.mkdir()
    (td/"memory.json").write_text(json.dumps(["crash-recovery-fixture"]),encoding="utf-8")
    (td/"knowledge.json").write_text(json.dumps([{"topic":"phase37","information":"fixture"}]),encoding="utf-8")
    signal=td/"signal"
    script=td/"worker.py"
    script.write_text(textwrap.dedent(f"""
        import sys,time
        from pathlib import Path
        import phase36_security_hardening as p36
        import phase37_crash_recovery as cr
        td=Path(sys.argv[1]); root=td/'root'; signal=td/'signal'
        preview=cr.phase36  # keep module loaded
        from phase35_migration_validation import build_preview
        p=build_preview(td/'memory.json',td/'knowledge.json')
        mode={pause_mode!r}
        if mode=='after_claim_before_stage':
            def paused(*a,**k):
                signal.write_text('paused')
                while True: time.sleep(1)
            p36._stage_preview_secure_unclaimed=paused
        elif mode=='after_stage_dir':
            def paused(preview, trusted_root, stage_name, **kwargs):
                (Path(trusted_root)/stage_name).mkdir(mode=0o700)
                signal.write_text('paused')
                while True: time.sleep(1)
            p36._stage_preview_secure_unclaimed=paused
        elif mode in ('after_first_payload_fsync','after_second_payload_fsync'):
            original_stage=p36._stage_preview_secure_unclaimed
            original_fsync=p36.os.fsync
            target_count=1 if mode=='after_first_payload_fsync' else 2
            counter=[0]
            def pause_fsync(fd):
                result=original_fsync(fd)
                counter[0]+=1
                if counter[0]==target_count:
                    signal.write_text('paused')
                    while True: time.sleep(1)
                return result
            def staged(*a,**k):
                p36.os.fsync=pause_fsync
                return original_stage(*a,**k)
            p36._stage_preview_secure_unclaimed=staged
        elif mode=='after_complete_before_claim_release':
            original=p36.verify_stage_manifest
            def paused(stage):
                result=original(stage)
                signal.write_text('paused')
                while True: time.sleep(1)
            p36.verify_stage_manifest=paused
        cr.stage_preview_recoverable(p,root,'target')
    """),encoding="utf-8")
    proc=subprocess.Popen([PY,"-S",str(script),str(td)],cwd=str(ROOT),env=ENV,
                          stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
    deadline=time.time()+20
    while time.time()<deadline and not signal.exists() and proc.poll() is None:
        time.sleep(.01)
    if not signal.exists():
        out,err=proc.communicate(timeout=5)
        raise RuntimeError(f"worker failed before pause: {out} {err}")
    return proc, root

class CrashRecoveryTests(unittest.TestCase):
    def test01_normal_recoverable_stage_success_releases_claim(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td)/"root"
            manifest=cr.stage_preview_recoverable(fixture(td),root,"ok")
            self.assertEqual(manifest["phase"],36)
            self.assertTrue(p36.verify_stage_manifest(root/"ok"))
            self.assertFalse((root/cr.CLAIMS_DIR/"ok").exists())

    def test02_injected_failure_cleans_claim_and_allows_retry(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td)/"root"; p=fixture(td)
            with self.assertRaises(OSError):
                cr.stage_preview_recoverable(p,root,"retry",fault_at="ytc_knowledge_v2.json")
            self.assertFalse((root/"retry").exists())
            self.assertFalse((root/cr.CLAIMS_DIR/"retry").exists())
            cr.stage_preview_recoverable(p,root,"retry")
            p36.verify_stage_manifest(root/"retry")

    def test03_active_owner_is_never_recovered(self):
        with tempfile.TemporaryDirectory() as td:
            proc,root=launch_paused(td,"after_claim_before_stage")
            try:
                result=cr.recover_abandoned_stage(root,"target")
                self.assertEqual(result["status"],"ACTIVE_OWNER")
                self.assertTrue((root/cr.CLAIMS_DIR/"target").exists())
            finally:
                proc.kill(); proc.communicate(timeout=5)
            result=cr.recover_abandoned_stage(root,"target")
            self.assertEqual(result["status"],"CLAIM_CLEANED_NO_STAGE")

    def test04_crash_after_claim_before_stage_cleans_claim(self):
        with tempfile.TemporaryDirectory() as td:
            proc,root=launch_paused(td,"after_claim_before_stage")
            proc.kill(); proc.communicate(timeout=5)
            result=cr.recover_abandoned_stage(root,"target")
            self.assertEqual(result["status"],"CLAIM_CLEANED_NO_STAGE")
            self.assertFalse((root/cr.CLAIMS_DIR/"target").exists())

    def test05_crash_after_directory_creation_quarantines_incomplete_stage(self):
        with tempfile.TemporaryDirectory() as td:
            proc,root=launch_paused(td,"after_stage_dir")
            proc.kill(); proc.communicate(timeout=5)
            result=cr.recover_abandoned_stage(root,"target")
            self.assertEqual(result["status"],"INCOMPLETE_STAGE_QUARANTINED")
            q=Path(result["quarantine_path"])
            self.assertTrue(q.is_dir())
            self.assertTrue((q/"phase37_quarantine_receipt.json").is_file())
            self.assertFalse((root/"target").exists())
            self.assertFalse((root/cr.CLAIMS_DIR/"target").exists())
            # Once the incomplete attempt is quarantined, the original stage name is retryable.
            cr.stage_preview_recoverable(fixture(td),root,"target")
            p36.verify_stage_manifest(root/"target")

    def test06_crash_after_valid_manifest_preserves_completed_stage(self):
        with tempfile.TemporaryDirectory() as td:
            proc,root=launch_paused(td,"after_complete_before_claim_release")
            proc.kill(); proc.communicate(timeout=5)
            result=cr.recover_abandoned_stage(root,"target")
            self.assertEqual(result["status"],"COMPLETED_STAGE_PRESERVED")
            p36.verify_stage_manifest(root/"target")
            self.assertFalse((root/cr.CLAIMS_DIR/"target").exists())

    def test07_quarantine_recovery_is_idempotent_no_second_move(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td)/"root"; root.mkdir()
            claims=cr._mkdir_control_dir(root,cr.CLAIMS_DIR)
            claim=claims/"target"; claim.mkdir()
            owner=cr._owner_identity()
            owner["pid"]=99999999
            cr._write_new_owner(claim,owner)
            stage=root/"target"; stage.mkdir()
            (stage/"partial.tmp").write_text("partial")
            result=cr.recover_abandoned_stage(root,"target")
            self.assertEqual(result["status"],"INCOMPLETE_STAGE_QUARANTINED")
            q=Path(result["quarantine_path"])
            self.assertTrue((q/"partial.tmp").is_file())
            second=cr.recover_abandoned_stage(root,"target")
            self.assertEqual(second["status"],"NO_CLAIM")
            self.assertTrue(q.exists())

    def test08_unknown_or_malformed_owner_fails_closed(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td)/"root"; root.mkdir(); claims=cr._mkdir_control_dir(root,cr.CLAIMS_DIR)
            claim=claims/"target"; claim.mkdir()
            (claim/cr.OWNER_FILE).write_text("{bad-json",encoding="utf-8")
            stage=root/"target"; stage.mkdir()
            (stage/"keep.txt").write_text("keep")
            with self.assertRaises(cr.RecoveryError):
                cr.recover_abandoned_stage(root,"target")
            self.assertTrue(stage.exists())
            self.assertTrue((stage/"keep.txt").exists())

    def test09_existing_completed_stage_without_claim_is_untouched(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td)/"root"; p=fixture(td)
            p36.stage_preview_secure(p,root,"existing")
            before=sorted(x.name for x in (root/"existing").iterdir())
            result=cr.recover_abandoned_stage(root,"existing")
            self.assertEqual(result["status"],"NO_CLAIM")
            self.assertEqual(sorted(x.name for x in (root/"existing").iterdir()),before)
            p36.verify_stage_manifest(root/"existing")

    def test10_symlink_claim_is_refused(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td)/"root"; root.mkdir()
            claims=root/cr.CLAIMS_DIR; claims.mkdir()
            target=Path(td)/"external"; target.mkdir()
            create_symlink_or_skip(self, claims/"target", target, target_is_directory=True)
            with self.assertRaises(cr.RecoveryError):
                cr.recover_abandoned_stage(root,"target")
            self.assertTrue(target.exists())

    def test11_process_identity_detects_pid_reuse_or_dead_process(self):
        owner=cr._owner_identity()
        owner["pid"]=99999999
        self.assertEqual(cr._owner_status(owner),"DEAD")

    def _run_fake_windows_process_info(
        self, *, open_result=1234, open_error=5, wait_result=258,
        exit_ok=True, exit_code=259, times_ok=True, close_ok=True,
        wait_exception=None,
    ):
        import ctypes

        class FakeFunction:
            def __init__(self, callback):
                self.callback = callback
                self.argtypes = None
                self.restype = None

            def __call__(self, *args):
                return self.callback(*args)

        def set_exit_code(_handle, output):
            output._obj.value = exit_code
            return exit_ok

        def set_process_times(_handle, creation, _exit, _kernel, _user):
            creation._obj.dwLowDateTime = 123456789
            creation._obj.dwHighDateTime = 1
            return times_ok

        class FakeKernel32:
            pass

        kernel = FakeKernel32()
        kernel.OpenProcess = FakeFunction(lambda *_: open_result)
        def wait_for_single_object(*_):
            if wait_exception is not None:
                raise wait_exception
            return wait_result

        kernel.WaitForSingleObject = FakeFunction(wait_for_single_object)
        kernel.GetExitCodeProcess = FakeFunction(set_exit_code)
        kernel.GetProcessTimes = FakeFunction(set_process_times)
        kernel.CloseHandle = FakeFunction(lambda *_: close_ok)

        with patch.object(ctypes, "WinDLL", return_value=kernel, create=True), patch.object(
            ctypes, "get_last_error", return_value=open_error, create=True
        ):
            return cr._windows_process_info_diagnostic(1234)

    def test11e_windows_owner_identity_rejects_malformed_pid_and_filetime_types(self):
        base = {
            "protocol": cr.PROTOCOL, "pid": 1234, "hostname": cr.socket.gethostname(),
            "liveness_method": "windows_native_process", "claim_id": "strict-types",
            "process_creation_time_filetime": 987654321,
        }
        with patch.object(cr, "_windows_process_info", return_value=("ACTIVE", 987654321)) as probe:
            for bad_pid in (True, False, "1234", 0, -1, 0x100000000):
                owner = dict(base, pid=bad_pid)
                self.assertEqual(cr._owner_status(owner), "UNKNOWN", repr(bad_pid))
            for bad_time in (True, False, "987654321", 0, -1, 0x10000000000000000):
                owner = dict(base, process_creation_time_filetime=bad_time)
                self.assertEqual(cr._owner_status(owner), "UNKNOWN", repr(bad_time))
            probe.assert_not_called()

    def test11f_windows_native_close_handle_failure_forces_unknown(self):
        status, creation, diagnostic = self._run_fake_windows_process_info(close_ok=False)
        self.assertEqual((status, creation), ("UNKNOWN", None))
        self.assertFalse(diagnostic["close_handle"])
        self.assertIn("close_handle_winerror", diagnostic)

    def test11f1_windows_close_failure_does_not_suppress_keyboard_interrupt(self):
        with self.assertRaises(KeyboardInterrupt):
            self._run_fake_windows_process_info(
                close_ok=False,
                wait_exception=KeyboardInterrupt("simulated inspection interrupt"),
            )

    def test11g_windows_native_wait_api_failures_are_unknown(self):
        status, creation, diagnostic = self._run_fake_windows_process_info(wait_result=0xFFFFFFFF)
        self.assertEqual((status, creation), ("UNKNOWN", None))
        self.assertEqual(diagnostic["api"], "WaitForSingleObject")
        status, creation, diagnostic = self._run_fake_windows_process_info(wait_result=123)
        self.assertEqual((status, creation), ("UNKNOWN", None))
        self.assertEqual(diagnostic["api"], "WaitForSingleObject")

    def test11h_windows_native_exit_code_api_failures_are_unknown(self):
        status, creation, diagnostic = self._run_fake_windows_process_info(exit_ok=False)
        self.assertEqual((status, creation), ("UNKNOWN", None))
        self.assertEqual(diagnostic["api"], "GetExitCodeProcess")
        status, creation, diagnostic = self._run_fake_windows_process_info(exit_code=123)
        self.assertEqual((status, creation), ("UNKNOWN", None))
        self.assertEqual(diagnostic["result"], "unexpected_exit_code")

    def test11i_windows_native_process_times_failure_is_unknown(self):
        status, creation, diagnostic = self._run_fake_windows_process_info(times_ok=False)
        self.assertEqual((status, creation), ("UNKNOWN", None))
        self.assertEqual(diagnostic["api"], "GetProcessTimes")

    def test11j_windows_native_open_process_errors_are_classified_safely(self):
        status, creation, diagnostic = self._run_fake_windows_process_info(open_result=0, open_error=5)
        self.assertEqual((status, creation), ("UNKNOWN", None))
        self.assertEqual(diagnostic["winerror"], 5)
        status, creation, diagnostic = self._run_fake_windows_process_info(open_result=0, open_error=87)
        self.assertEqual((status, creation), ("DEAD", None))
        self.assertEqual(diagnostic["winerror"], 87)

    def test11k_windows_native_valid_process_and_terminated_process(self):
        status, creation, diagnostic = self._run_fake_windows_process_info()
        self.assertEqual(status, "ACTIVE")
        self.assertEqual(creation, (1 << 32) | 123456789)
        self.assertTrue(diagnostic["close_handle"])
        status, creation, diagnostic = self._run_fake_windows_process_info(wait_result=0)
        self.assertEqual((status, creation), ("DEAD", None))
        self.assertTrue(diagnostic["close_handle"])

    def test11d_windows_owner_identity_diagnostic_is_reported_fail_closed(self):
        diagnostic = {"api": "OpenProcess", "winerror": 5}
        with patch.object(cr.os, "name", "nt"), patch.object(
            cr, "_windows_process_info_diagnostic",
            return_value=("UNKNOWN", None, diagnostic),
        ):
            with self.assertRaisesRegex(cr.RecoveryError, '"api": "OpenProcess"'):
                cr._owner_identity()

    def test11a_windows_native_owner_creation_time_match_and_pid_reuse(self):
        owner = {
            "protocol": cr.PROTOCOL, "pid": 1234, "hostname": cr.socket.gethostname(),
            "liveness_method": "windows_native_process", "claim_id": "test-claim",
            "process_creation_time_filetime": 987654321,
        }
        with patch.object(cr, "_windows_process_info", return_value=("ACTIVE", 987654321)):
            self.assertEqual(cr._owner_status(owner), "ACTIVE")
        with patch.object(cr, "_windows_process_info", return_value=("ACTIVE", 987654322)):
            self.assertEqual(cr._owner_status(owner), "DEAD")

    def test11b_windows_native_owner_unknown_is_fail_closed(self):
        owner = {
            "protocol": cr.PROTOCOL, "pid": 1234, "hostname": cr.socket.gethostname(),
            "liveness_method": "windows_native_process", "claim_id": "test-claim",
            "process_creation_time_filetime": 987654321,
        }
        with patch.object(cr, "_windows_process_info", return_value=("UNKNOWN", None)):
            self.assertEqual(cr._owner_status(owner), "UNKNOWN")
        owner.pop("process_creation_time_filetime")
        self.assertEqual(cr._owner_status(owner), "UNKNOWN")

    def test11c_windows_legacy_owner_never_uses_os_kill(self):
        owner = {
            "protocol": cr.PROTOCOL, "pid": 1234, "hostname": cr.socket.gethostname(),
            "liveness_method": "conservative_pid_probe", "claim_id": "legacy-claim",
        }
        with patch.object(cr.os, "name", "nt"), patch.object(cr, "_windows_process_info", return_value=("ACTIVE", 123)):
            with patch.object(cr.os, "kill", side_effect=AssertionError("os.kill must not run")):
                self.assertEqual(cr._owner_status(owner), "ACTIVE")

    def test12_invalid_stage_name_rejected(self):
        with tempfile.TemporaryDirectory() as td:
            for name in ("../escape","a/b","a\\\\b",".",""):
                with self.assertRaises(cr.RecoveryError):
                    cr.recover_abandoned_stage(Path(td)/"root",name)

    def test13_simultaneous_recovery_has_one_quarantine_action(self):
        from concurrent.futures import ThreadPoolExecutor
        with tempfile.TemporaryDirectory() as td:
            root=Path(td)/"root"; root.mkdir()
            claims=cr._mkdir_control_dir(root,cr.CLAIMS_DIR)
            claim=claims/"target"; claim.mkdir()
            owner=cr._owner_identity(); owner["pid"]=99999999
            cr._write_new_owner(claim,owner)
            stage=root/"target"; stage.mkdir(); (stage/"partial").write_text("partial")
            def recover():
                try:
                    return cr.recover_abandoned_stage(root,"target")["status"]
                except cr.RecoveryError:
                    return "LOCKED_OR_REFUSED"
            with ThreadPoolExecutor(max_workers=2) as pool:
                outcomes=list(pool.map(lambda _:recover(),range(2)))
            self.assertEqual(outcomes.count("INCOMPLETE_STAGE_QUARANTINED"),1,outcomes)
            self.assertTrue(any(x in ("NO_CLAIM","LOCKED_OR_REFUSED") for x in outcomes))
            self.assertEqual(len(list((root/cr.QUARANTINE_DIR).iterdir())),1)

    def test14_recovery_resumes_after_atomic_rename_before_receipt(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td)/"root"; root.mkdir()
            claims=cr._mkdir_control_dir(root,cr.CLAIMS_DIR)
            quarantine=cr._mkdir_control_dir(root,cr.QUARANTINE_DIR)
            claim=claims/"target"; claim.mkdir()
            owner=cr._owner_identity(); owner["pid"]=99999999
            owner["recovery_state"]="quarantining"
            owner["quarantine_name"]="target."+owner["claim_id"]
            cr._write_new_owner(claim,owner)
            stage=root/"target"; stage.mkdir(); (stage/"partial").write_text("partial")
            os.rename(stage,quarantine/owner["quarantine_name"])
            result=cr.recover_abandoned_stage(root,"target")
            self.assertEqual(result["status"],"INCOMPLETE_STAGE_QUARANTINED")
            self.assertTrue((quarantine/owner["quarantine_name"]/"phase37_quarantine_receipt.json").is_file())
            self.assertFalse(claim.exists())

    def test15_stale_recovery_lock_fails_closed(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td)/"root"; root.mkdir()
            claims=cr._mkdir_control_dir(root,cr.CLAIMS_DIR)
            claim=claims/"target"; claim.mkdir()
            owner=cr._owner_identity(); owner["pid"]=99999999
            cr._write_new_owner(claim,owner)
            stage=root/"target"; stage.mkdir(); (stage/"partial").write_text("partial")
            locks=cr._mkdir_control_dir(root,cr.LOCKS_DIR)
            (locks/"target").mkdir()
            with self.assertRaises(cr.RecoveryError):
                cr.recover_abandoned_stage(root,"target")
            self.assertTrue(stage.exists())
            self.assertTrue(claim.exists())

    def test16_ownerless_claim_with_valid_completed_stage_is_preserved(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td)/"root"; p=fixture(td)
            p36.stage_preview_secure(p,root,"complete")
            claims=cr._mkdir_control_dir(root,cr.CLAIMS_DIR)
            (claims/"complete").mkdir()
            result=cr.recover_abandoned_stage(root,"complete")
            self.assertEqual(result["status"],"COMPLETED_STAGE_PRESERVED_OWNER_RECORD_LOST")
            p36.verify_stage_manifest(root/"complete")
            self.assertFalse((claims/"complete").exists())

    def test17_phase36_public_api_uses_crash_recoverable_protocol(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td)/"root"; p=fixture(td)
            manifest=p36.stage_preview_secure(p,root,"public")
            self.assertEqual(manifest["phase"],36)
            p36.verify_stage_manifest(root/"public")
            self.assertFalse((root/cr.CLAIMS_DIR/"public").exists())

    def test18_crash_after_first_payload_fsync_quarantines_partial_stage(self):
        with tempfile.TemporaryDirectory() as td:
            proc,root=launch_paused(td,"after_first_payload_fsync")
            proc.kill(); proc.communicate(timeout=5)
            result=cr.recover_abandoned_stage(root,"target")
            self.assertEqual(result["status"],"INCOMPLETE_STAGE_QUARANTINED")
            q=Path(result["quarantine_path"])
            self.assertTrue((q/"ytc_memory_v2.json").exists())
            self.assertFalse((q/"phase35_staging_manifest.json").exists())

    def test19_crash_after_second_payload_fsync_quarantines_uncommitted_stage(self):
        with tempfile.TemporaryDirectory() as td:
            proc,root=launch_paused(td,"after_second_payload_fsync")
            proc.kill(); proc.communicate(timeout=5)
            result=cr.recover_abandoned_stage(root,"target")
            self.assertEqual(result["status"],"INCOMPLETE_STAGE_QUARANTINED")
            q=Path(result["quarantine_path"])
            self.assertTrue((q/"ytc_memory_v2.json").exists())
            self.assertTrue((q/"ytc_knowledge_v2.json").exists())
            self.assertFalse((q/"phase35_staging_manifest.json").exists())

    def test20_quarantine_symlink_destination_is_refused(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td)/"root"; root.mkdir()
            claims=cr._mkdir_control_dir(root,cr.CLAIMS_DIR)
            quarantine=cr._mkdir_control_dir(root,cr.QUARANTINE_DIR)
            claim=claims/"target"; claim.mkdir()
            owner=cr._owner_identity(); owner["pid"]=99999999
            qname="target."+owner["claim_id"]
            owner["quarantine_name"]=qname
            cr._write_new_owner(claim,owner)
            stage=root/"target"; stage.mkdir(); (stage/"partial").write_text("keep")
            external=Path(td)/"external"; external.mkdir()
            create_symlink_or_skip(self, quarantine/qname, external, target_is_directory=True)
            # Isolate the quarantine-symlink guard from platform-specific PID
            # liveness behavior. The owner is treated as DEAD only for this test.
            with patch.object(cr, "_owner_status", return_value="DEAD"):
                with self.assertRaises(cr.RecoveryError):
                    cr.recover_abandoned_stage(root,"target")
            self.assertTrue((stage/"partial").exists())
            self.assertFalse((external/"phase37_quarantine_receipt.json").exists())

    def test21_linux_pid_reuse_mismatch_is_dead(self):
        if not Path("/proc").is_dir():
            self.skipTest("Linux /proc not available")
        owner=cr._owner_identity()
        owner["process_start_ticks"] = int(owner["process_start_ticks"]) + 1
        self.assertEqual(cr._owner_status(owner),"DEAD")

if __name__=="__main__":
    unittest.main(verbosity=2)
