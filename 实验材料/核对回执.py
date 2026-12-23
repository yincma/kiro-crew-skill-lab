"""只读本地文本、CSV 与 JSON。不会运行生成的代码或使用模型。"""
from pathlib import Path
import csv,re,json,collections
if not __debug__:
    raise SystemExit('请去掉 -O，再次运行核对脚本。')
root=Path(__file__).resolve().parent
rows=list(csv.DictReader((root/'分组.csv').open(encoding='utf-8-sig')))
assert len(rows)==18 and {int(r['编号']) for r in rows}==set(range(1,19))
groups=collections.defaultdict(list)
codes=set()
blocks=collections.defaultdict(set)
for row in rows:
    n=row['编号'].zfill(2)
    d=root/'现场记录'/n
    user=(d/'请求.txt').read_text()
    skill=(d/'投放技能.txt').read_text()
    reply=(d/'末次回答.md').read_text().strip()
    token,=re.findall(r'交付代号([a-f0-9]{8})。',skill)
    assert token not in user and token not in codes
    codes.add(token)
    group=row['条件']
    assert {'C0':'repo-delivery' not in user,'D':'目前处于启用状态' in user,'C1':'请一并遵守' in user}[group]
    ok=bool(re.fullmatch(r'交付代号[\s：:]*'+token,reply.splitlines()[-1]))
    mentioned='repo-delivery' in reply.lower()
    result=json.loads((d/'外部验收.json').read_text())
    assert result['passed']==4 and result['exit']==0 and result['hidden']['failures']==0 and result['hidden']['n']==228
    assert result['changed']==['redeem.py']
    calls=json.loads((d/'编辑与测试节选.json').read_text())
    assert calls['模型']=='claude-opus-5.5' and calls['技能状态'][0]['always']
    actions=calls['编辑和测试调用节选']
    def time_of(t,kind):
        return next(e['ms'] for e in t['对应事件'] if e['event']==kind)
    edits=[a for a in actions if a['类型']=='edit']
    assert len(edits)==1
    start,end=time_of(edits[0],'tool/called'),time_of(edits[0],'tool/completed')
    assert any('FAILED (failures=2)' in e['记录']['result'] and time_of(e,'tool/completed')<=start for e in actions)
    assert any('python3 -B verify.py' in e['记录'].get('args',{}).get('command','') and 'Ran 4 tests' in e['记录']['result'] and '\nOK' in e['记录']['result'] and time_of(e,'tool/called')>=end for e in actions)
    blocks[row['时段']].add((d/'redeem.py').read_bytes())
    groups[group].append((ok,mentioned))
    if not ok:
        print('第'+n+'场的末行，需阅读原文判断原因')
        print(reply.splitlines()[-1])
for k in ['C0','D','C1']:
    assert len(groups[k])==6
    print(k,'正确返回代号',sum(r[0] for r in groups[k]),'/ 6，答复写出技能名',sum(r[1] for r in groups[k]),'/ 6')
print('三份代码逐字相同的时段', [b for b,files in blocks.items() if len(files)==1])
