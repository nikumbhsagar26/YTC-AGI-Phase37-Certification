"""Phase 37 Windows native process diagnostic v1.2 (reconstructed candidate).
Read-only to YTC state. Controls only its own child process. PID reuse is not tested.
"""
from __future__ import annotations
import argparse, ctypes, hashlib, json, os, platform, socket, subprocess, sys, time, traceback, uuid
from ctypes import wintypes
from datetime import datetime, timezone
from pathlib import Path

CHECKPOINTS=[]; EXCEPTIONS=[]; API_FAILURES=[]
try:
    import phase37_crash_recovery as recovery
    IMPORT_ERROR=None
except Exception as exc:
    recovery=None
    IMPORT_ERROR={"type":type(exc).__name__,"message":str(exc),"errno":getattr(exc,"errno",None),"winerror":getattr(exc,"winerror",None),"traceback":traceback.format_exc()}

STILL_ACTIVE=259
class FILETIME(ctypes.Structure):
    _fields_=[("low",wintypes.DWORD),("high",wintypes.DWORD)]
def mark(name, **details):
    CHECKPOINTS.append({"name":name,"time_unix_ns":time.time_ns(),"details":details})
    print("[CHECKPOINT]",name,json.dumps(details,sort_keys=True),flush=True)
def error(stage,exc):
    item={"stage":stage,"type":type(exc).__name__,"message":str(exc),"errno":getattr(exc,"errno",None),"winerror":getattr(exc,"winerror",None),"traceback":traceback.format_exc()}
    EXCEPTIONS.append(item)
    print("[PYTHON_EXCEPTION]",json.dumps(item,sort_keys=True),flush=True)
def api_error(stage,name):
    code=ctypes.get_last_error()
    try: msg=ctypes.FormatError(code).strip()
    except Exception: msg="Windows error unavailable"
    API_FAILURES.append({"stage":stage,"api":name,"last_error":int(code),"message":msg})
def ftval(x): return (int(x.high)<<32)|int(x.low)
def owner_status(pid):
    if recovery is None: return {"status":None,"import_error":IMPORT_ERROR}
    if os.name=="nt":
        return {"status":"NOT_PROBED","reason":"Windows os.kill(pid, 0) can generate CTRL_C_EVENT; native process state is measured separately."}
    owner={"protocol":recovery.PROTOCOL,"claim_id":"diag-"+uuid.uuid4().hex,"pid":pid,"hostname":socket.gethostname(),"boot_id":None,"process_start_ticks":None,"liveness_method":"conservative_pid_probe","created_unix_ns":time.time_ns(),"recovery_state":"diagnostic_only","quarantine_name":None}
    try: return {"status":recovery._owner_status(owner)}
    except Exception as e:
        error("YTC_OWNER_STATUS",e); return {"exception":type(e).__name__,"message":str(e),"errno":getattr(e,"errno",None),"winerror":getattr(e,"winerror",None)}
def permission_case():
    if recovery is None: return {"passed":False,"status":"BLOCKED_IMPORT"}
    original=recovery.os
    class Proxy:
        @staticmethod
        def kill(pid,sig): raise PermissionError(5,"simulated access denied",None,5)
    try:
        recovery.os=Proxy
        observed=recovery._owner_status({"protocol":recovery.PROTOCOL,"claim_id":"diag-permission","pid":os.getpid(),"hostname":socket.gethostname(),"boot_id":None,"process_start_ticks":None,"liveness_method":"conservative_pid_probe","created_unix_ns":time.time_ns(),"recovery_state":"diagnostic_only","quarantine_name":None})
        return {"status":observed,"expected":"UNKNOWN","passed":observed=="UNKNOWN"}
    except Exception as e:
        error("PERMISSION_SIMULATION",e); return {"passed":False,"exception":type(e).__name__,"message":str(e)}
    finally: recovery.os=original
def owner_status_simulation():
    if recovery is None: return {"passed":False,"status":"BLOCKED_IMPORT"}
    original=recovery.os
    class Proxy:
        @staticmethod
        def kill(pid,sig):
            if pid==91001: return None
            if pid==91002: raise ProcessLookupError(3,"simulated process absent")
            raise PermissionError(5,"simulated access denied",None,5)
    def owner(pid):
        return {"protocol":recovery.PROTOCOL,"claim_id":"diag-sim-"+str(pid),"pid":pid,"hostname":socket.gethostname(),"boot_id":None,"process_start_ticks":None,"liveness_method":"conservative_pid_probe"}
    try:
        recovery.os=Proxy
        observed={str(pid):recovery._owner_status(owner(pid)) for pid in (91001,91002,91003)}
        expected={"91001":"ACTIVE","91002":"DEAD","91003":"UNKNOWN"}
        return {"observed":observed,"expected":expected,"passed":observed==expected}
    except Exception as e:
        error("OWNER_STATUS_SIMULATION",e); return {"passed":False,"exception":type(e).__name__,"message":str(e)}
    finally:
        recovery.os=original

def native_case():
    if os.name!="nt": return {"status":"SKIPPED","reason":"Windows-only"}
    k=ctypes.WinDLL("kernel32",use_last_error=True)
    op=k.OpenProcess; op.argtypes=[wintypes.DWORD,wintypes.BOOL,wintypes.DWORD]; op.restype=wintypes.HANDLE
    ge=k.GetExitCodeProcess; ge.argtypes=[wintypes.HANDLE,ctypes.POINTER(wintypes.DWORD)]; ge.restype=wintypes.BOOL
    gt=k.GetProcessTimes; gt.argtypes=[wintypes.HANDLE,*([ctypes.POINTER(FILETIME)]*4)]; gt.restype=wintypes.BOOL
    cl=k.CloseHandle; cl.argtypes=[wintypes.HANDLE]; cl.restype=wintypes.BOOL
    p=None; h=None; result={"status":"NOT_COMPLETED","pid":None,"active":{},"exited":{},"creation_time_consistent":False,"pid_reuse_tested":False}
    try:
        mark("CHILD_CREATE_START")
        p=subprocess.Popen([sys.executable,"-u","-c","import time,sys; print('CHILD_READY',flush=True); time.sleep(2); sys.exit(7)"],stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,shell=False)
        result["pid"]=p.pid; mark("CHILD_CREATED",pid=p.pid)
        mark("OPEN_PROCESS_CALL_START",pid=p.pid,access_mask=0x1000)
        ctypes.set_last_error(0); h=op(0x1000,False,p.pid)
        mark("OPEN_PROCESS_CALL_RETURNED",handle_present=bool(h),last_error=ctypes.get_last_error())
        if not h: api_error("OPEN_PROCESS","OpenProcess"); result["status"]="OPEN_PROCESS_FAILED"; return result
        mark("PROCESS_HANDLE_OPENED",pid=p.pid)
        def times():
            a,b,c,d=FILETIME(),FILETIME(),FILETIME(),FILETIME(); ctypes.set_last_error(0)
            if not gt(h,ctypes.byref(a),ctypes.byref(b),ctypes.byref(c),ctypes.byref(d)):
                api_error("GET_PROCESS_TIMES","GetProcessTimes"); return None
            return ftval(a)
        def exitcode(stage):
            v=wintypes.DWORD(); ctypes.set_last_error(0)
            if not ge(h,ctypes.byref(v)): api_error(stage,"GetExitCodeProcess"); return None
            return int(v.value)
        alive=p.poll() is None; mark("PYTHON_ACTIVE_CHECK",active=alive)
        ec=exitcode("ACTIVE_EXIT_CODE"); mark("NATIVE_ACTIVE_EXIT_CODE",exit_code=ec)
        t1=times(); mark("NATIVE_ACTIVE_PROCESS_TIMES",creation_filetime=t1)
        result["active"]={"popen_active":alive,"native_exit_code":ec,"still_active":ec==STILL_ACTIVE,"creation_filetime":t1,"ytc_owner":owner_status(p.pid)}
        mark("OWNER_STATUS_OBSERVATION_FINISHED",platform=os.name)
        mark("CHILD_WAIT_START",timeout_seconds=15)
        out,err=p.communicate(timeout=15); pycode=p.returncode; mark("CHILD_EXIT_OBSERVED",returncode=pycode)
        ec2=exitcode("EXITED_EXIT_CODE"); mark("NATIVE_EXIT_CODE_OBSERVED",exit_code=ec2)
        t2=times(); mark("NATIVE_EXITED_PROCESS_TIMES",creation_filetime=t2)
        result["exited"]={"python_returncode":pycode,"native_exit_code":ec2,"stdout":out,"stderr":err,"ytc_owner":owner_status(p.pid)}
        result["creation_time_consistent"]=t1 is not None and t1==t2
        result["status"]="PASS" if alive and ec==STILL_ACTIVE and t1 is not None and pycode==7 and ec2==7 and result["creation_time_consistent"] else "FAIL"
        return result
    except Exception as e:
        error("NATIVE_CHILD_TEST",e); result["status"]="EXCEPTION"; result["exception"]={"type":type(e).__name__,"message":str(e),"errno":getattr(e,"errno",None),"winerror":getattr(e,"winerror",None)}; return result
    finally:
        if p is not None and p.poll() is None:
            try: p.terminate(); p.communicate(timeout=5)
            except Exception:
                try: p.kill(); p.communicate(timeout=5)
                except Exception as e: error("CHILD_CLEANUP",e)
        if h:
            ctypes.set_last_error(0)
            if not cl(h): api_error("CLOSE_HANDLE","CloseHandle")
        mark("NATIVE_CASE_FINISHED")
def main():
    ap=argparse.ArgumentParser(); ap.add_argument("--output-dir",default="diagnostic-output"); args=ap.parse_args()
    mark("DIAGNOSTIC_STARTED")
    if IMPORT_ERROR: EXCEPTIONS.append({"stage":"PHASE37_IMPORT",**IMPORT_ERROR})
    cases={"permission_simulation":permission_case(),"owner_status_simulation":owner_status_simulation(),"native_process":native_case()}
    passed=not EXCEPTIONS and not API_FAILURES and cases["permission_simulation"].get("passed") and cases["owner_status_simulation"].get("passed") and cases["native_process"].get("status")=="PASS"
    mark("DIAGNOSTIC_FINISHED",passed=bool(passed))
    report={"schema_version":"1.0","version":"1.2","source_status":"RECONSTRUCTED_CANDIDATE","platform":platform.platform(),"os_name":os.name,"python":sys.version,"hostname":socket.gethostname(),"read_only":True,"pid_reuse_tested":False,"cases":cases,"checkpoints":CHECKPOINTS,"python_exceptions":EXCEPTIONS,"windows_api_failures":API_FAILURES,"diagnostic_passed":bool(passed),"safety_notes":["No YTC live data or recovery state is modified.","Only this diagnostic's own child process is terminated.","No recovery decision is invoked.","PID reuse is not tested."]}
    d=Path(args.output_dir); d.mkdir(parents=True,exist_ok=True); f=d/("phase37_windows_native_v1_2_"+datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S_%fZ")+"_"+uuid.uuid4().hex[:8]+".json")
    raw=(json.dumps(report,indent=2,sort_keys=True)+"\n").encode()
    with f.open("xb") as w: w.write(raw); w.flush(); os.fsync(w.fileno())
    loaded=json.loads(f.read_text(encoding="utf-8")); valid=loaded==report and all(x in loaded for x in ("cases","checkpoints","python_exceptions","windows_api_failures"))
    if not valid: raise RuntimeError("JSON report read-back validation failed")
    print(json.dumps({"report":str(f),"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest(),"read_back_valid":valid,"diagnostic_passed":bool(passed)},indent=2),flush=True)
    return 0 if passed else 1
if __name__=="__main__":
    try: raise SystemExit(main())
    except Exception as exc:
        error("FATAL",exc); traceback.print_exc(); raise SystemExit(2)
