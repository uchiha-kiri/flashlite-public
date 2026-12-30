"""Read-only, account-local merchant results and Beijing-time next slots."""
from datetime import datetime,timedelta
from timetable import MERCHANT_TASKS,minute


def confirmed_market_result(records, job):
    if not job or job['task'] not in MERCHANT_TASKS:return ''
    receipt=records.get(job['key'])
    if isinstance(receipt,dict) and receipt.get('task')==job['task'] and receipt.get('status') in ('finished','settled'):
        return receipt.get('message') or '本时段商人已处理'
    return ''


def next_merchants(rows, now):
    result=[]
    for key in ('black_market','traveling_market'):
        candidates=[]
        for row in rows:
            if row.get('task')!=key or not row.get('available') or not row.get('_monitor_enabled',False):continue
            try:
                start,end=minute(row['start']),minute(row['end'],True)
                for day in range(8):
                    midnight=(now+timedelta(days=day)).replace(hour=0,minute=0,second=0,microsecond=0)
                    if midnight.weekday() not in row.get('days',[]):continue
                    for point in range(start,end,row.get('interval') or 1440):
                        at=midnight+timedelta(minutes=point)
                        if at>now:candidates.append(at)
            except (ValueError,KeyError,TypeError):continue
        if candidates:
            at=min(candidates)
            when=('今日 ' if at.date()==now.date() else '明日 ' if at.date()==(now+timedelta(days=1)).date() else at.strftime('%m-%d '))+at.strftime('%H:%M')
            result.append(dict(label='下次黑市' if key=='black_market' else '下次行脚商人',time=when,state='已启用，到点执行'))
    return result


def account_merchant_status(receipts, current, now):
    rows=[]
    for key,label in (('black_market','黑市'),('traveling_market','行脚商人')):
        candidates=[]
        for item in receipts.get('records',{}).values() if isinstance(receipts.get('records'),dict) else ():
            if not isinstance(item,dict) or item.get('task')!=key:continue
            try:
                at=datetime.fromisoformat(item['at'])
                current_stock=bool(item.get('until') and datetime.fromisoformat(item['until'])>now)
                if at.tzinfo is None or (at.astimezone(now.tzinfo).date()!=now.date() and not current_stock) or at>now:continue
                candidates.append((at,item))
            except (ValueError,KeyError,TypeError):continue
        if candidates:
            at,item=max(candidates,key=lambda pair:pair[0]);status=item.get('status')
            text={'attempting':'处理中／结果尚未确认','retryable':'等待恢复后补买','finished':'已处理','settled':'商人结果已确认，后续待检查','failed':'待检查','uncertain':'结果未确认，不重复购买'}.get(status,'待检查')
            prefix='昨日 ' if at.astimezone(now.tzinfo).date()<now.date() else ''
            rows.append(label+' '+prefix+at.astimezone(now.tzinfo).strftime('%H:%M')+'：'+text+'；'+str(item.get('message',''))[:150])
    if isinstance(current,dict) and current.get('status')=='running' and isinstance(current.get('tick'),(int,float)) and 0<=now.timestamp()-current['tick']<90:
        rows.insert(0,'当前任务：'+str(current.get('label',current.get('key','')))+'；'+str(current.get('message',''))[:100])
    return rows
