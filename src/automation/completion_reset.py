"""Invalidate completion caches without erasing purchases or battle reservations."""
import json
from pathlib import Path
from engine import save_json

def cutoff(profile):
    try:
        value=json.loads((Path(profile)/'automation/completion-reset.json').read_text('ascii'))['after']
        return value if type(value) is int and 0<=value<2147483647 else 0
    except (OSError,ValueError,KeyError,TypeError):return 0

def observation_ready(now):
    # Keep the real 05:00 quota boundary; only automatic observation waits until 07:00.
    return now.hour<5 or now.hour>=7

def clear_completed(profile,now):
    folder=Path(profile)/'automation';folder.mkdir(parents=True,exist_ok=True)
    stamp=max(int(now.timestamp()),cutoff(profile)+1)
    # Write the barrier first. Old logs, files and in-flight observations must not restore it.
    save_json(folder/'completion-reset.json',{'after':stamp})
    from completion_history import cycle_start
    save_json(folder/'timetable-completed.json',dict(day=str(now.date()),cycle=str(cycle_start(now).date()),
              receipt_version=7,reset_after=stamp,records={}))
    path=folder/'task-board-state.json'
    try:data=json.loads(path.read_text('utf-8-sig'))
    except (OSError,ValueError):data={}
    for group in ('records','schedule'):
        data[group]={k:r for k,r in data.get(group,{}).items() if r.get('status') not in ('completed','skipped')}
    if data.get('current',{}).get('status') in ('completed','skipped'):data.pop('current',None)
    data.pop('weekend',None)
    save_json(path,data)
    save_json(folder/'stamina-priorities.json',{})
    return stamp

def clear_plan(plan,profiles):
    paths={str(p) for p in profiles}
    for job in plan.records:
        if job.get('status')=='running':continue
        reports=job.get('accounts',[])
        kept=[a for a in reports if not(a.get('profile') in paths and a.get('status')=='finished')]
        if len(kept)!=len(reports) or (not reports and job.get('status')=='finished'):
            job['accounts']=kept
            job.update(status='cancelled',dispatched=False,message='完成缓存已清理，等待重新执行课程表')
