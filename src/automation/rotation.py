"""Bounded open-account rounds and per-profile merchant receipts."""
from pathlib import Path
import json
import threading
import re
from engine import Halt, save_json
from market_potions import day_slots, now_beijing
from datetime import timedelta

def profile_root(path):
    path=Path(path)
    return path.parent.parent if path.parent.name.lower()=='profiles' and re.fullmatch('[0-9a-f]{32}',path.name) else path

def ordered_accounts(accounts,main_path):
    accounts=list(accounts)
    for i,a in enumerate(accounts):
        if Path(a.path)==Path(main_path):return accounts[i:]+accounts[:i]
    return accounts

def slot_expired(slot,now=None):
    now=now or now_beijing()
    future=day_slots(slot.at)+day_slots(slot.at+timedelta(days=1))
    expiry=next(s.refresh_at for s in future if s.merchant==slot.merchant and s.at>slot.at)
    return now>=expiry

_ledger_lock=threading.RLock()
class MerchantReceipt:
    def __init__(self,directory):self.path=Path(directory)/'market-state.json'
    def read(self):
        try:
            data=json.loads(self.path.read_text('utf8'))
            if isinstance(data,dict) and isinstance(data.get('handled'),list) and isinstance(data.get('records'),list):return data
        except (OSError,ValueError):pass
        return {'handled':[],'records':[]}
    def reserve(self,slot):
        with _ledger_lock:
            data=self.read()
            if slot.key in data['handled']:return False
            data['handled']=(data['handled']+[slot.key])[-64:]
            data['records']=(data['records']+[{'slot':slot.key,'scheduled_at':slot.at.isoformat(),'status':'attempting',
                'message':'已预记本账号本时段；结果不明时不重复购买'}])[-32:]
            save_json(self.path,data);return True
    def finish(self,slot,result):
        with _ledger_lock:
            data=self.read()
            for row in data['records']:
                if row.get('slot')==slot.key:row.update(result,completed_at=now_beijing().isoformat())
            save_json(self.path,data)

class AccountRotation:
    def __init__(self,route,check,execute,progress=lambda *args:None,next_slot=lambda:None,slot_done=lambda *args:None,resume=None,retry_offline=False,recover_daily=False,prior_result=None):
        self.route,self.check,self.execute,self.progress=route,check,execute,progress
        self.next_slot,self.slot_done=next_slot,slot_done
        self.resume=resume
        self.retry_offline=retry_offline
        self.recover_daily=recover_daily
        self.prior_result=prior_result
        self.results=[]
        self.returned=False

    def one(self,account,index,total,slot,pending=None):
        self.check()
        if not slot and not pending and self.prior_result:
            previous=self.prior_result(account)
            if previous:return dict(previous,name=account.name)
        if slot and slot_expired(slot):return {'name':account.name,'status':'expired','message':'已到下一刷新周期，跳过旧时点'}
        current=self.route.select(account)
        if not current or not current.runnable and not (self.recover_daily and not slot and getattr(current,"reconnecting",False)):
            result={'name':account.name,'profile':str(account.path),'status':'skipped','message':'账号已关闭、掉线或尚未进入游戏',
                    'not_ready':current is not None}
            if current is not None and self.retry_offline:result.update(status='waiting_connection',message='账号尚未恢复游戏连接，保留本时段待购买')
            self.progress(account,index,total,result['message']);return result
        self.progress(account,index,total,'忍考扫荡收尾' if pending else '定时购买' if slot else '日常任务')
        receipt=MerchantReceipt(Path(account.path)/'automation') if slot else None
        if receipt and not receipt.reserve(slot):return {'name':account.name,'status':'skipped','message':'本账号此时段已有执行记录'}
        try:result=self.resume(current,pending) if pending else self.execute(current,slot)
        except Exception as error:
            if receipt:receipt.finish(slot,{'status':'stopped','message':str(error)})
            raise
        result=dict(result,name=account.name)
        result['profile']=str(account.path)
        if receipt:receipt.finish(slot,result)
        return result

    def restore(self,main):
        self.check()
        if main is not None:
            selected=self.route.select(main)
            self.returned=selected is not None
            self.progress(main,0,0,'已切回主账号' if selected else '主账号已关闭，未自动打开')

    def merchant_round(self,slot,main_path):
        accounts=ordered_accounts(self.route.snapshot(),main_path)
        main=next((a for a in accounts if Path(a.path)==Path(main_path)),None)
        results=[self.one(a,i+1,len(accounts),slot) for i,a in enumerate(accounts)]
        self.restore(main);self.slot_done(slot,results);return results

    def run(self,main_path,slot=None):
        if slot is not None:
            self.results=self.merchant_round(slot,main_path);return self.results
        accounts=ordered_accounts(self.route.snapshot(),main_path)
        if not accounts:raise Halt('没有已打开的账号','rotation_interrupted')
        main=next((a for a in accounts if Path(a.path)==Path(main_path)),None)
        pending=[]
        for i,account in enumerate(accounts):
            self.results.append(self.one(account,i+1,len(accounts),None))
            if self.results[-1].get('pending'):
                pending.append((i,account,self.results[-1]['pending']))
            # Purchasing waits for this account's daily queue to finish; it
            # never interrupts a battle or resumes an uncertain native action.
            while not pending:
                due=self.next_slot()
                if due is None:break
                self.merchant_round(due,main_path)
        # Every open account gets its daily work/start-sweep pass first. Stop
        # only detached the helper; the game's sweep keeps running per account.
        for index,account,tasks in pending:
            if self.resume is None:raise Halt('缺少后台扫荡收尾处理','deferred_resume_missing')
            previous=self.results[index]
            result=self.one(account,index+1,len(accounts),None,tasks)
            result['tasks']={**previous.get('tasks',{}),**result.get('tasks',{})}
            self.results[index]=result
        while True:
            due=self.next_slot()
            if due is None:break
            self.merchant_round(due,main_path)
        self.restore(main);return self.results
