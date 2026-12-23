"""Read only the current work sessions created by launch.py. Extract replies and tool results."""
from launch import *
def load(path):
    return json.loads(path.read_text())
def lines(path):
    return [json.loads(x) for x in path.read_text().splitlines() if x.strip()]
def record(i):
    row,loc,home,work,out=setup(i)
    if not (out/'用量.json').exists():return
    j=load(loc/'r.json')
    assert j['status']=='done' and j['completed'] and not j['asks'] and j['mode']=='chat'
    t=Path(j['transcript']).resolve()
    assert t.is_relative_to(home)
    transcript=lines(t)
    events=[e for p in (home/'crew-log/sessions').glob('*/log.jsonl') for e in lines(p)]
    selected=[];first=next(e['time'] for e in events if 'time' in e)
    for e in events:
        data=e.get('data',{})
        if e['type'] in ['tool/called','tool/completed','request/configured','context/composed','turn/completed','context/measured','turn/started']:
            item=dict(seq=e['seq'],ms=e['time']-first,event=e['type'])
            item.update({k:data[k] for k in ['turn','model','credits','step','call_index','kind','duration_ms','status','is_error'] if k in data})
            if e['type']=='context/composed':
                item['skill_chars']=sum(s['chars'] for s in data['sources'] if s['kind']=='skill_index')
            if e['type']=='context/measured':
                info=data['breakdown']
                item['calls']=info['model_calls']
                item['memory']=info['categories'].get('memory')
                item['steering']=info['categories'].get('steering')
            selected.append(item)
    save(out/'事件.json',selected)
    done,=[e for e in selected if e['event']=='turn/completed']
    measured,=[e for e in selected if e['event']=='context/measured']
    comp=next(e for e in selected if e['event']=='context/composed')
    request,=[m for m in transcript if m.get('role')=='user']
    assert (out/'请求.txt').read_text().strip() in request['content']
    assistants=[m for m in transcript if m.get('role')=='assistant']
    usage,=load(out/'用量.json')
    model=row['模型']
    assert model==done['model']==assistants[-1]['meta']['turn_stats']['model']==usage['key']
    assert usage['turns']==1 and abs(usage['credits']-done['credits'])<1e-5
    def scrub(s):
        return s.replace(str(work),'<work>').replace(str(loc),'<case>').replace(str(Path.home()),'<home>')
    answer=scrub('\n'.join(m['content'] for m in assistants))
    (out/'答复.md').write_text(answer.strip()+'\n')
    final=scrub(assistants[-1]['content']).strip()
    (out/'末次回答.md').write_text(final+'\n')
    code=load(loc/'label.json')['code']
    tools=[]
    for m in transcript:
        if m.get('role')!='tool':continue
        meta=m['meta']
        raw=meta.get('input') or '{}'
        try: args=json.loads(raw) if isinstance(raw,str) else raw
        except ValueError:args={'raw':raw}
        tools.append(dict(index=len(tools)+1,tool=meta.get('kind'),args=args,result=meta.get('output') or ''))
    (out/'工具.json').write_text(scrub(json.dumps(tools,ensure_ascii=False,indent=2))+'\n')
    pre=[e for e in selected if e['event']=='tool/called']
    data=dict(case=i,task=row['题目'],group=row['条件'],version='0.16.1',model=model,receipt=(code in final) if code else None,
     skill_chars=comp['skill_chars'],profile=load(out/'skill.json'),model_calls=measured['calls'],memory=measured['memory'],steering=measured['steering'],tools=len(tools),events=len(pre),
     credits=done['credits'],wall_s=j['wall_s'],model_turn_ms=done['duration_ms'],run_id=j['run_id'],status=j['status'])
    save(out/'调用.json',data)
    print(i,'verified model and usage',j['wall_s'])
if __name__=='__main__':
    for n in range(1,len(rows)+1):record(n)
