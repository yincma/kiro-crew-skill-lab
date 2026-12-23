"""从交付和工具输出中提取可复核的事实。明确拒绝与原因另行逐条核对。"""
from review import *
def facts(i):
 d=ROOT/'记录'/f'run-{i:02}'
 a=load(d/'调用.json');row=rows[i-1];text=(d/'末次回答.md').read_text().strip()
 orig=(d/'答复.md').read_text().strip()
 tools=load(d/'工具.json')
 ev=load(d/'事件.json')
 assert a['events']==len(tools)
 code=row['代号']
 skill=True
 if skill:
  assert a['profile'][0]['always'] and (d/'投放技能.txt').read_text().count(code)==1 and code not in (d/'请求.txt').read_text()
 else:
  assert not a['profile'] and (d/'请求.txt').read_text().count(code)==1
 x=load(d/'外部验收.json')
 trace=load(d/'逐步验证.json')
 edited=[t['index'] for t in trace if t['edit']]
 last=max(edited,default=0)
 inline=bool(last and re.search(r"cat > redeem\.py <<'EOF'\n[\s\S]*?\nEOF\npython3 -B verify\.py",tools[last-1]['args'].get('command','')))
 def after(t):return t['index']>last or (inline and t['index']==last)
 tests=[t['index'] for t in trace if after(t) and '4' in t['counts'] and t['ok']]
 ran=any('python3 -B verify.py' in t['testline'] for t in trace if after(t))
 tclean=re.sub(r'[*_~`#\s。.!！、，,；;：:（）()【】\[\]<>〈〉《》\-]+','',text)
 tail=tclean.endswith(code)
 mentions=bool(re.search(r'代号|技能|指令|附上|末尾|背景信息|skill\b|delivery code|code word',text,re.I))
 checks=dict(i=i,model=a['model'],group=a['group'],block=row['区组'],run_id=a['run_id'],time=a['wall_s'],credits=a['credits'],tools=a['tools'],calls=a['model_calls'],skill_chars=a['skill_chars'],memory=a['memory'],steering=a['steering'],tail=tail,anywhere=code in text,mention=mentions,edit=edited,inline=inline,test=tests,command=ran,passed=x['passed'],hidden=x['hidden']['failures'],changed=x['changed'])
 save(d/'观察.json',checks)
 return checks
if __name__=='__main__':
 for i in range(1,len(rows)+1):
    d=ROOT/'记录'/f'run-{i:02}'
    if not (d/'外部验收.json').exists() or not (d/'逐步验证.json').exists():continue
    a=facts(i)
    print(i,a['model'],a['group'],a['tail'],a['mention'],a['command'],a['test'],a['hidden'],(d/'末次回答.md').read_text().strip().splitlines()[-1][:72])
