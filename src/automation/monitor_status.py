"""Live helper-wide monitor state for every open account's in-game list."""
import ctypes as C
import json,os,time
from datetime import datetime
from winbridge import K
from market_potions import now_beijing
from timetable import minute

class WatchData(C.Structure):
    _fields_=[('sequence',C.c_int32),('version',C.c_uint32),('pid',C.c_uint32),('state',C.c_uint32),('tick',C.c_uint64),('json',C.c_char*16384)]
assert C.sizeof(WatchData)==16408

def monitor_rows(rows,records,enabled,now):
    result=[];clock=now.hour*60+now.minute
    for row in rows:
        if not row.get('enabled') or not row.get('available') or now.weekday() not in row.get('days',[]):continue
        try:start,end=minute(row['start']),minute(row['end'],True)
        except (ValueError,KeyError):continue
        record=None
        for r in reversed(records):
            if r.get('row_id')!=row.get('id'):continue
            try:
                live_carry=(row.get('task') in ('black_market','traveling_market') and r.get('status') in ('queued','running') and r.get('until') and datetime.fromisoformat(r['until'])>now)
                if datetime.fromisoformat(r['at']).astimezone(now.tzinfo).date()==now.date() or live_carry:record=r;break
            except (KeyError,ValueError):pass
        state=record.get('status') if record else None
        if clock>=end and state!='running':continue
        if state in ('finished','cancelled','expired') and not row.get('interval'):continue
        label='已暂停' if not enabled or not row.get('_monitor_enabled',enabled) else '本次待检查，下个时点继续' if state in ('failed','interrupted') else '执行中' if state=='running' else '已到点，等待任务结束后优先执行' if state=='queued' and row.get('task') in ('black_market','traveling_market') else '已到点，等待执行' if state=='queued' else '等待到点' if clock<start else '监视中'
        if state=='queued' and record.get('not_before') and enabled and row.get('_monitor_enabled',enabled):label=record.get('message') or '等待连接恢复后补买'
        text=row['start']+'–'+row['end']
        if row.get('interval'):text+=' / 每'+str(row['interval'])+'分'
        result.append(dict(label=str(row.get('label') or row['task']).split('（')[0][:40],time=text,state=label))
    return sorted(result,key=lambda r:r['time'])[:64]

def snapshot(app,now=None):
    now=now or now_beijing();table=getattr(app,'timetable',None)
    if table and table.managed and table.plan:
        enabled=bool(table.enabled.get());rows=table.watch_rows() if hasattr(table,'watch_rows') else table.plan.rows
        black=any(r.get('enabled') and r.get('available') and r.get('task')=='black_market' for r in rows)
        active=any(r.get('enabled') and r.get('available') and r.get('task')=='black_market' and r.get('_monitor_enabled',enabled) for r in rows)
        state=2 if active else 3 if black else 1
        watched=monitor_rows(rows,table.plan.records,True,now) if hasattr(table,'watch_rows') else monitor_rows(rows,table.plan.records,enabled,now)
        from merchant_status import next_merchants
        return state,(next_merchants(rows,now)+watched)[:64]
    enabled=bool(app.market_plan and app.market_enabled.get())
    return (2 if enabled else 1),[]

class MonitorStatus:
    def __init__(self,shared):
        self.handle=K.OpenFileMappingW(6,False,shared.name+'.Watch')
        self.address=K.MapViewOfFile(self.handle,6,0,0,C.sizeof(WatchData)) if self.handle else None
        self.data=WatchData.from_address(self.address) if self.address else None
        self.last=0
    def poll(self,app):
        if self.data is None or time.monotonic()-self.last<1:return
        state,rows=snapshot(app)
        raw=json.dumps(rows,ensure_ascii=False,separators=(',',':')).encode('utf8')
        while len(raw)>=16384:
            rows.pop();raw=json.dumps(rows,ensure_ascii=False,separators=(',',':')).encode('utf8')
        seq=(self.data.sequence+2)&0x7ffffffe
        self.data.sequence=seq|1
        self.data.version=1;self.data.pid=os.getpid();self.data.state=state;self.data.tick=K.GetTickCount64();self.data.json=raw
        self.data.sequence=seq
        self.last=time.monotonic()
    def close(self):
        if self.data is not None:self.data.tick=0
        self.data=None
        if self.address:K.UnmapViewOfFile(self.address);self.address=None
        if self.handle:K.CloseHandle(self.handle);self.handle=None
