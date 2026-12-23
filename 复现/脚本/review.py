from launch import *
def load(path):
    return json.loads(path.read_text())
def checklog(i):
    d=ROOT/'记录'/f'run-{i:02d}'
    tools=load(d/'工具.json')
    checks=load(d/'外部验收.json')
    events=load(d/'事件.json')
    tests=checks['ids']
    traces=[]
    for t in tools:
        command=t['args'].get('command','')
        s=t['result']
        detail={'index':t['index'],'kind':t['tool']}
        detail['edit']=t['tool']=='edit' or bool(re.search(r"sed\s+-i|apply_patch|\.write_text\(|>\s*(?:resend|redeem|signup)\.py",command))
        detail['counts']=re.findall(r'Ran (\d+) tests?',s)
        detail['ok']=bool(re.search('^OK$',s,flags=re.M))
        detail['failed']=re.findall(r'FAILED \(failures=(\d+)',s)
        detail['ids']=[test for test in tests if ('('+test+') ... ok') in s]
        detail['testline']=' | '.join(line[:210] for line in command.splitlines() if ('verify.py' in line or 'unittest' in line or 'pytest' in line))
        detail['pipeline']=bool(re.search(r'\|\s*(?:tail|head)',command))
        detail['exit']=re.findall(r'Exit Code: (-?\d+)',s)
        traces.append(detail)
    save(d/'逐步验证.json',traces)
    return traces
if __name__=='__main__':
    for i in range(1,len(rows)+1):
        d=ROOT/'记录'/f'run-{i:02}'
        if not (d/'外部验收.json').exists() or not (d/'工具.json').exists():continue
        print(i,[(r['index'],'edit' if r['edit'] else '',r['counts'],len(r['ids']),r['failed'],r['exit']) for r in checklog(i) if r['counts'] or r['edit']])
