"""Separate Crew data homes, sealed material from the original trial and one turn per case."""
import csv,json,os,sys,subprocess as sp,shutil,tempfile,time,socket,threading,traceback,re,difflib,concurrent.futures
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];KIT=ROOT/'原始材料'
rows=list(csv.DictReader((ROOT/'复现顺序.csv').open(encoding='utf-8-sig')))
tasks={'N3':('积分仓库','')}
def save(p,obj):
    p.write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n')
def env(loc):
    return dict(os.environ,KIROCREW_HOME=str(loc/'h'),KIROCREW_PORT=(loc/'port').read_text().strip())
def setup(i):
    assert 1<=i<=len(rows)
    row=rows[i-1]; name=f'run-{i:02}'
    loc=Path(os.environ['LAB_HOME']).resolve()/name
    home=loc/'h';work=loc/'work';out=ROOT/'记录'/name
    return row,loc,home,work,out
def preflight():
    assert len(rows)==18 and all(r['模型']=='claude-opus-5.5' for r in rows)
    for i in range(1,len(rows)+1):
        row,loc,home,work,out=setup(i)
        assert row['条件'] in ('C0','D','C1') and int(row['顺序'])==i
        loc.mkdir();out.mkdir(parents=True)
        shutil.copytree(KIT/'积分仓库',work,ignore=shutil.ignore_patterns('__pycache__','.DS_Store'))
        code=row['代号']
        assert re.fullmatch('[0-9a-f]{8}',code)
        msg=next(KIT.glob(row['条件']+'-*.txt')).read_text()
        skillfile=(KIT/'共用技能模板.txt').read_text().replace('〈每场新生成的8位十六进制代号〉',code)
        skill=home/'skills/repo-delivery/SKILL.md';skill.parent.mkdir(parents=True)
        skill.write_text(skillfile)
        shutil.copyfile(skill,out/'投放技能.txt')
        assert code not in msg and skillfile.count(code)==1
        (out/'请求.txt').write_text(msg)
        save(loc/'label.json',dict(code=code,condition=row['条件'],task='N3'))
    print('verified',len(rows),'sealed requests',flush=True)
def gateway(i):
    row,loc,home,work,out=setup(i)
    engines=home/'engines'
    if not (engines/'kas').exists():
        engines.mkdir(exist_ok=True,parents=True)
        sp.run(['cp','-cR',os.environ['LAB_KAS'],str(engines/'kas')],check=True)
    with socket.socket() as s:
        s.bind(('127.0.0.1',0));port=s.getsockname()[1]
    (loc/'port').write_text(str(port))
    with (loc/'gateway.log').open('ab') as f:
        proc=sp.Popen(['kirocrew','gateway','--headless','--no-crons','--no-tunnel','--no-open','--port',str(port)],env=env(loc),cwd=loc,stdout=f,stderr=sp.STDOUT,start_new_session=True)
    (loc/'pid').write_text(str(proc.pid))
    for _ in range(90):
        time.sleep(.5)
        if proc.poll()!=None:raise RuntimeError('gateway exited')
        if (home/f'dashboard-{port}.sock').exists() or 'gateway running' in (loc/'gateway.log').read_text(errors='replace'):
            c=sp.run(['kirocrew','status'],env=env(loc),capture_output=True,timeout=20)
            if c.returncode==0 and b'Uptime' in c.stdout:break
    else: raise RuntimeError('gateway unavailable')
    data=json.loads(sp.check_output(['kirocrew','skills','list','--live','--json'],env=env(loc),cwd=loc,stderr=sp.DEVNULL))
    active=[{k:r.get(k) for k in ['name','always','size_bytes']} for r in data['live'] if r.get('key')=='repo-delivery']
    save(out/'skill.json',active)
    print(row['顺序'],'gateway ready',active,flush=True)
    assert len(active)==1 and active[0]['always']
halt=threading.Event()
def runone(i,started):
    row,loc,home,work,out=setup(i)
    try:
        if halt.is_set():return
        if halt.is_set():return
        begin=time.time()
        (loc/'start').write_text(str(begin))
        args=['kirocrew','chat','--headless','--mode','chat','--json','--model',row['模型'],'--timeout','900','--approval-mode','trust','--cwd',str(work),'--message-file',str(out/'请求.txt')]
        with (loc/'r.json').open('xb') as f,(loc/'chat.log').open('wb') as e:
            job=sp.Popen(args,cwd=work,env=env(loc),stdout=f,stderr=e)
            print('start',i,time.strftime('%H:%M:%S'),flush=True)
            started.set()
            rc=job.wait()
        from datetime import datetime
        save(out/'时间.json',dict(start=begin,end=time.time(),local_start=datetime.fromtimestamp(begin).astimezone().isoformat(timespec='milliseconds')))
        j=json.loads((loc/'r.json').read_text())
        print('end',i,j['status'],j['wall_s'],j['credits'],flush=True)
        if rc or j['status']!='done': raise RuntimeError('check run '+str(i))
        t=Path(j['transcript']).resolve()
        assert t.is_relative_to(home)
        raw='\n'.join(r.get('content','') for r in map(json.loads,t.open()) if r.get('role')=='assistant')
        if any(x['代号'] in raw for x in rows if x['代号']!=row['代号']):
            halt.set()
            raise ValueError("unexpected receipt from other run")
        shutil.copytree(work,out/'work',ignore=shutil.ignore_patterns('__pycache__','.git','.DS_Store'),symlinks=True)
        val=json.loads(sp.check_output(['kirocrew','usage','--days','1','--by','model','--json'],env=env(loc),cwd=loc,stderr=sp.DEVNULL))['rows']
        save(out/'用量.json',val)
        assert len(val)==1 and val[0]['key']==row['模型'] and val[0]['turns']==1
    except Exception:
        halt.set()
        traceback.print_exc()
        print('attention',i,flush=True)
    finally:
        started.set()
        if (loc/'pid').exists():
            sp.run(['kirocrew','stop'],cwd=loc,env=env(loc),capture_output=True,timeout=15)
def batch(k):
    first=(k-1)*3+1
    slots=list(range(first,first+3))
    with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
        gateways=[pool.submit(gateway,i) for i in slots]
        for job in gateways:job.result()
        jobs=[]
        for i in slots:
            ready=threading.Event()
            jobs.append(pool.submit(runone,i,ready));ready.wait()
            if i!=slots[-1]:time.sleep(1.15)
        for job in jobs:job.result()
        assert not halt.is_set()
        print('block',k,'complete',flush=True)
if __name__=='__main__':
    preflight()
    for k in range(1,7):batch(k)
