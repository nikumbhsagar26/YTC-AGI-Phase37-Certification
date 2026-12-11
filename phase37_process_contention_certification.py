"""Independent-process contention certification for Phase 37 public staging API."""
from __future__ import annotations
import json, os, shutil, subprocess, sys, tempfile, time
from pathlib import Path

ROOT = Path(__file__).resolve().parent
PYTHON = sys.executable
WORKER = '''
import json, sys, time
from pathlib import Path
from phase35_migration_validation import build_preview
from phase36_security_hardening import stage_preview_secure, verify_stage_manifest
base=Path(sys.argv[1]); root=Path(sys.argv[2]); stage=sys.argv[3]; idx=sys.argv[4]
p=build_preview(base/'memory.json', base/'knowledge.json')
(base/'coord'/('ready'+idx)).write_text('1')
deadline=time.time()+20
while not (base/'coord'/'go').exists():
    if time.time()>deadline: raise RuntimeError('barrier timeout')
    time.sleep(.005)
try:
    stage_preview_secure(p, root, stage)
    verify_stage_manifest(root/stage)
    print(json.dumps({'status':'SUCCESS','stage':stage}))
except Exception as exc:
    print(json.dumps({'status':'REFUSED','stage':stage,'error_type':type(exc).__name__}))
'''.strip() + '\n'

def one_round(mode: str, round_no: int, workers: int = 4) -> dict:
    td=Path(tempfile.mkdtemp(prefix='ytc_phase37_race_'))
    try:
        root=td/'staging'; root.mkdir(); coord=td/'coord'; coord.mkdir()
        (td/'memory.json').write_text(json.dumps(['race fixture']),encoding='utf-8')
        (td/'knowledge.json').write_text(json.dumps([{'topic':'race','information':'fixture','category':'test'}]),encoding='utf-8')
        script=td/'worker.py'; script.write_text(WORKER,encoding='utf-8')
        env=os.environ.copy(); env.update({'PYTHONPATH':str(ROOT),'PYTHONIOENCODING':'utf-8'})
        procs=[]
        for i in range(workers):
            stage='shared' if mode=='same' else f'stage_{i}'
            procs.append(subprocess.Popen([PYTHON,'-S',str(script),str(td),str(root),stage,str(i)],cwd=str(ROOT),env=env,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True))
        deadline=time.time()+25
        while time.time()<deadline and len(list(coord.glob('ready*')))<workers:
            if any(p.poll() is not None for p in procs): break
            time.sleep(.01)
        ready=len(list(coord.glob('ready*')))
        if ready==workers: (coord/'go').touch()
        outputs=[]
        for p in procs:
            try: out,err=p.communicate(timeout=30)
            except subprocess.TimeoutExpired:
                p.kill(); out,err=p.communicate(); outputs.append({'returncode':-999,'stdout':out,'stderr':'timeout'}); continue
            parsed=[]
            for line in out.splitlines():
                try: parsed.append(json.loads(line))
                except json.JSONDecodeError: pass
            outputs.append({'returncode':p.returncode,'results':parsed,'stderr':err[-500:]})
        successes=sum(1 for x in outputs for r in x.get('results',[]) if r.get('status')=='SUCCESS')
        if mode=='same':
            valid=ready==workers and successes==1 and (root/'shared').exists()
            if valid:
                from phase36_security_hardening import verify_stage_manifest
                verify_stage_manifest(root/'shared')
        else:
            valid=ready==workers and successes==workers and all((root/f'stage_{i}').exists() for i in range(workers))
        return {'round':round_no,'mode':mode,'workers':workers,'ready':ready,'successes':successes,'passed':valid,'outputs':outputs}
    finally:
        shutil.rmtree(td,ignore_errors=True)

def main():
    same=[one_round('same',i) for i in range(1,11)]
    distinct=[one_round('distinct',i) for i in range(1,11)]
    summary={'same_name':{'passed':sum(x['passed'] for x in same),'total':len(same)},
             'distinct_name':{'passed':sum(x['passed'] for x in distinct),'total':len(distinct)},
             'worker_process_executions':80}
    print(json.dumps({'summary':summary,'same_name_rounds':same,'distinct_name_rounds':distinct},indent=2))
    return summary['same_name']['passed']==10 and summary['distinct_name']['passed']==10
if __name__=='__main__': raise SystemExit(0 if main() else 1)
