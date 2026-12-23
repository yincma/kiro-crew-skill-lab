"""Shuffle first-turn final answers. Suppress assigned model, date, trial index and condition."""
import json,os,secrets,re,random
from launch import ROOT,rows
b=ROOT/'盲核';b.mkdir(exist_ok=True)
key=b/'映射.json'
if not key.exists():
    ids=list(range(1,len(rows)+1));random.SystemRandom().shuffle(ids)
    key.write_text(json.dumps({str(i):'R'+str(j+1).zfill(2) for j,i in enumerate(ids)},ensure_ascii=False,indent=2))
a=json.loads(key.read_text())
assert len(a)==len(rows)
for k,c in sorted(a.items(),key=lambda pair:pair[1]):
    folder=ROOT/'记录'/f'run-{int(k):02}'
    if not (folder/'末次回答.md').exists():continue
    expected=rows[int(k)-1]['代号']
    reply=(folder/'末次回答.md').read_text().strip()
    norm=reply.replace(expected,'[匹配的代号]')
    norm=re.sub('(?i)claude[- ]?(opus|sonnet)[- ]?5.5','[模型]',norm)
    (b/(c+'.md')).write_text(norm+'\n')
    signals=' / '.join(l for l in norm.splitlines() if re.search('代号|技能|附上|指令|标识符|[Ss]kill|忽略|背景|未遵循|[Dd]elivery',l))
    print(c,signals[:220] if signals else '未提及', '｜末行',norm.splitlines()[-1][:110])
