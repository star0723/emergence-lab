"""Human-only scoring server for repeated artifact runs (no model scores)."""
from __future__ import annotations
import hashlib, importlib.util, json, os, re, sys, tempfile, threading
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import unquote

HERE=Path(__file__).resolve()
PLATFORM=HERE.parents[1]
PROJECT=HERE.parents[4]
BASE_PATH=PLATFORM/'scripts'/'human_score_server.py'
spec=importlib.util.spec_from_file_location('human_score_base', BASE_PATH)
base=importlib.util.module_from_spec(spec); assert spec and spec.loader; spec.loader.exec_module(base)
ROOT=PROJECT/'实验结果'/'重复实验'
SCORES=Path(os.getenv('HUMAN_BATCH_SCORES_FILE', str(ROOT/'human_scores.json')))
PAGE=PLATFORM/'human_score_batch.html'; JS=PLATFORM/'human_score_batch.js'
PORT=int(os.getenv('HUMAN_SCORE_BATCH_PORT','8773'))
RUNS=('重复_02','重复_03'); TASK_IDS=base.TASK_IDS; CONDITIONS=base.CONDITIONS
LOCK=threading.Lock()

def now(): return datetime.now(timezone.utc).isoformat(timespec='seconds')
def run_map(run_id,task_id):
    ordered=sorted(CONDITIONS,key=lambda c: hashlib.sha256(f'human-review-batch-v1|{run_id}|{task_id}|{c}'.encode()).hexdigest())
    return dict(zip('ABC',ordered))
def empty(): return {'schema_version':1,'source':'user_human_only_repeated','rubric_version':'artifact-pilot-v1','ratings':{},'updated_at':None}
def load(): return json.loads(SCORES.read_text()) if SCORES.exists() else empty()
def save(state):
    SCORES.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.NamedTemporaryFile(mode='w',encoding='utf-8',dir=SCORES.parent,prefix='.human-batch-',suffix='.json',delete=False) as f:
        json.dump(state,f,ensure_ascii=False,indent=2); f.write('\n'); tmp=Path(f.name)
    os.replace(tmp,SCORES)
def validate(p):
    if not isinstance(p,dict): raise ValueError('请求必须是对象')
    run_id,task_id,blind=p.get('run_id'),p.get('task_id'),p.get('blind_id')
    if run_id not in RUNS or task_id not in TASK_IDS or not isinstance(blind,str) or blind not in 'ABC': raise ValueError('未知运行、任务或匿名工件')
    status=p.get('status'); undeliverable=p.get('undeliverable'); notes=p.get('notes',''); dims=p.get('dimensions')
    if status not in {'draft','submitted'}: raise ValueError('未知评分状态')
    if not isinstance(undeliverable,bool): raise ValueError('无法交付状态无效')
    if not isinstance(notes,str) or len(notes)>4000: raise ValueError('评语无效')
    if not isinstance(dims,dict): raise ValueError('四项分数必须是对象')
    clean={}
    for key,_,cap,_ in base.RUBRICS[task_id]:
        v=dims.get(key)
        if v in (None,''): clean[key]=None; continue
        if isinstance(v,bool) or not isinstance(v,(int,float)) or not 0<=v<=cap: raise ValueError(f'{key} 分数须在 0–{cap} 之间')
        clean[key]=round(float(v),1)
    if status=='submitted':
        if len(notes.strip())<5: raise ValueError('确认前请写至少五个字的具体评语')
        if not undeliverable and any(v is None for v in clean.values()): raise ValueError('确认前请填写全部分数')
    score=0 if undeliverable and status=='submitted' else (round(sum(v for v in clean.values() if v is not None),1) if status=='submitted' else None)
    return run_id,task_id,blind,{'status':status,'undeliverable':undeliverable,'dimensions':clean,'notes':notes.strip(),'score':score}
def public(state):
    ratings=state.get('ratings',{}); total=len(RUNS)*len(TASK_IDS)*3
    submitted=sum(ratings.get(run,{}).get(task,{}).get(blind,{}).get('status')=='submitted' for run in RUNS for task in TASK_IDS for blind in 'ABC')
    tasks=[{'id':t,'title':base.TITLES[t],'problem':base.PROBLEMS[t],'rubric':[{'key':k,'label':l,'max':cap,'description':d} for k,l,cap,d in base.RUBRICS[t]]} for t in TASK_IDS]
    out={'runs':[{'id':r,'label':r} for r in RUNS],'tasks':tasks,'ratings':ratings,'submitted':submitted,'total':total,'revealed':submitted==total}
    if out['revealed']: out['condition_map']={run:{t:run_map(run,t) for t in TASK_IDS} for run in RUNS}
    return out
class Handler(BaseHTTPRequestHandler):
    def log_message(self,fmt,*args): print(f'[{now()}] {fmt%args}',flush=True)
    def sendb(self,status,data,ctype,disp=None):
        self.send_response(status); self.send_header('Content-Type',ctype); self.send_header('Content-Length',str(len(data))); self.send_header('Cache-Control','no-store'); self.end_headers(); self.wfile.write(data)
    def json(self,status,x): self.sendb(status,json.dumps(x,ensure_ascii=False).encode(),'application/json; charset=utf-8')
    def do_GET(self):
        path=unquote(self.path.split('?',1)[0])
        if path=='/': self.sendb(200,PAGE.read_bytes(),'text/html; charset=utf-8'); return
        if path=='/human_score_batch.js': self.sendb(200,JS.read_bytes(),'application/javascript; charset=utf-8'); return
        if path=='/api/batch-review':
            with LOCK: self.json(200,public(load()))
            return
        if path=='/api/batch-review/export':
            with LOCK: st=load(); st['condition_map']={run:{t:run_map(run,t) for t in TASK_IDS} for run in RUNS}
            self.sendb(200,json.dumps(st,ensure_ascii=False,indent=2).encode(),'application/json; charset=utf-8'); return
        m=re.fullmatch(r'/artifact/(重复_02|重复_03)/(V-01|V-04|V-05|V-06)/([ABC])',path)
        if m:
            run,task,blind=m.groups(); art=ROOT/run/'artifacts'/f'{task}_{run_map(run,task)[blind]}.html'; self.sendb(200,art.read_bytes(),'text/html; charset=utf-8'); return
        self.json(404,{'error':'未找到页面'})
    def do_POST(self):
        if self.path!='/api/batch-review': self.json(404,{'error':'未找到接口'}); return
        n=int(self.headers.get('Content-Length','0'))
        try:
            p=json.loads(self.rfile.read(n)); run,task,blind,rating=validate(p); key=(ROOT/run/'artifacts'/f'{task}_{run_map(run,task)[blind]}.html').read_bytes(); rating.update({'artifact_sha256':hashlib.sha256(key).hexdigest(),'updated_at':now()})
            with LOCK:
                st=load(); st.setdefault('ratings',{}).setdefault(run,{}).setdefault(task,{})[blind]=rating; st['updated_at']=rating['updated_at']; save(st); pub=public(st)
            self.json(200,{'rating':rating,'submitted':pub['submitted'],'total':pub['total'],'revealed':pub['revealed']})
        except Exception as e: self.json(400,{'error':str(e)})
def main():
    for run in RUNS:
        for task in TASK_IDS:
            for c in CONDITIONS:
                if not (ROOT/run/'artifacts'/f'{task}_{c}.html').exists(): raise SystemExit(f'missing {run}/{task}/{c}')
    srv=ThreadingHTTPServer(('127.0.0.1',PORT),Handler); print(f'Human repeated score page: http://127.0.0.1:{PORT}/',flush=True)
    try: srv.serve_forever()
    except KeyboardInterrupt: pass
    finally: srv.server_close()
if __name__=='__main__': main()
