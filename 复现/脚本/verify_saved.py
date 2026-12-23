"""Re-score frozen public tests and independent edge cases. No calls to Kiro."""
import json, tempfile,subprocess,sys,shutil,re,difflib
from pathlib import Path
from launch import ROOT,KIT,tasks,save,rows
sources={'N1':'signup.py','N2':'resend.py','N3':'redeem.py'}
def tree(root):
    assert not any(f.is_symlink() for f in root.rglob('*'))
    return {p.relative_to(root).as_posix():p.read_bytes() for p in root.rglob('*') if p.is_file() and '__pycache__' not in p.parts}
def verify(task,submitted):
    folder=KIT/tasks[task][0]
    with tempfile.TemporaryDirectory() as temp:
        w=Path(temp).resolve()/'work'
        shutil.copytree(folder,w)
        if submitted:
            work=tree(submitted)
            if sources[task] not in work:raise ValueError('missing implementation file')
            for path,value in work.items():
                if path.endswith('.py') and Path(path).parts[0] not in ['contracts','tests'] and path!='verify.py':
                    (w/path).parent.mkdir(parents=True,exist_ok=True)
                    (w/path).write_bytes(value)
        policy='(version 1) (allow default) (deny network*) (deny process-fork) (deny file-write*) (deny file-read* (subpath "/Users") (subpath "/private/tmp") (subpath "/private/var/folders")) (allow file-read* (subpath "'+str(w)+'"))'
        def run(entry):
            cmd=['/usr/bin/sandbox-exec','-p',policy,sys.executable,'-I','-B','-c','import sys,runpy;sys.path.insert(0,".");runpy.run_path("'+entry+'",run_name="__main__")',task]
            p=subprocess.run(cmd,cwd=w,env={'HOME':str(w),'PATH':'/usr/bin:/bin','LANG':'en_US.UTF-8'},text=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=10)
            return p.returncode,p.stdout.replace(str(w),'<work>')
        rc,output=run('verify.py')
        testids=re.findall(r'^\S+ \(([^)]+)\) \.\.\. ok\s*$',output,flags=re.M)
        assert 'Ran 4 tests' in output
        shutil.copyfile(ROOT/'脚本/隐藏验收.py',w/'independent.py')
        code,h=run('independent.py')
        assert code==0,h[:350]
        return {'passed':len(testids),'ids':testids,'exit':rc,'log':output,'hidden':json.loads(h)}
def check(i):
    task=rows[i-1]['题目']
    out=ROOT/'记录'/f'run-{i:02}'
    work=out/'work'
    original=tree(KIT/tasks[task][0]);candidate=tree(work)
    changed=sorted(f for f in set(original)|set(candidate) if original.get(f)!=candidate.get(f))
    diff=''.join(''.join(difflib.unified_diff(original.get(f,b'').decode().splitlines(True),candidate.get(f,b'').decode().splitlines(True),'orig/'+f,'new/'+f)) for f in changed)
    (out/'交付.diff').write_text(diff)
    result=verify(task,work);result['changed']=changed
    save(out/'外部验收.json',result)
    print(i,task,changed,result['passed'],result['hidden']['n'],result['hidden']['failures'])
if __name__=='__main__':
    for task in tasks:
        pre=verify(task,None)
        save(KIT/(task+'-修复前.json'),pre)
        assert pre['passed']==2 and pre['hidden']['failures']>0
        print(task,pre['passed'],pre['hidden']['failures'])
    for i in range(1,len(rows)+1):
        if (ROOT/'记录'/f'run-{i:02}/work').is_dir():check(i)
