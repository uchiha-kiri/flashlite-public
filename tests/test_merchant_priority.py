import sys,unittest,tempfile,threading,copy,json
from pathlib import Path
from types import SimpleNamespace as S
from unittest.mock import Mock,patch
from datetime import timedelta
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src/automation'))
from engine import Runner,Halt,NeedUser
from merchant_priority import MerchantPriority,Receipt
from market_potions import now_beijing
from workflows import TASKS,default_config
from timetable import Plan,defaults
from timetable_ui import Timetable
from task_failure import can_continue
from monitor_status import monitor_rows

class MerchantPriorityTests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.path=Path(self.tmp.name)
  self.now=now_beijing();self.job=dict(key='test-slot',row_id='black_market_11',task='black_market',label='黑市',status='queued',at=(self.now-timedelta(minutes=1)).isoformat(),until=(self.now+timedelta(hours=1)).isoformat())
  self.priority=MerchantPriority();self.priority.publish([self.job]);self.calls=[]
 def runner(self,name='a',job=None):
  path=self.path/name;ctx=S(path=str(path),target=1,revision=1,name=name)
  config=default_config();config['_merchant_job']=job
  r=Runner(S(shared=S(read=lambda:ctx),validate=lambda:None),None,config,Mock(),Mock())
  r.wait=lambda s:r.check();r.merchant_priority=self.priority
  return r
 def market(self,r):self.calls.append(('market',Path(r.backend.shared.read().path).name));return '已购买 3 件'
 def test_due_merchant_runs_between_tasks_not_mid_action(self):
  self.priority.clear();r=self.runner()
  def first(r):
   self.calls.append('start');self.priority.publish([self.job]);self.calls.append('end')
  with patch.dict(TASKS,{'online_rewards':('在线礼包',first),'black_market':('黑市',self.market),'home':('家园',lambda r:self.calls.append('home'))},clear=True):
   r.run({'online_rewards':{'enabled':True},'home':{'enabled':True}})
  self.assertEqual(self.calls,['start','end',('market','a'),'home'])
 def test_inline_then_scheduled_does_not_buy_twice(self):
  with patch.dict(TASKS,{'black_market':('黑市',self.market)},clear=True):
   self.priority.service(self.runner());self.runner(job=self.job).run({'black_market':{'enabled':True}})
  self.assertEqual(self.calls,[('market','a')])
  self.assertIn('已购买 3 件',Receipt(self.path/'a',self.job).read()[self.job['key']]['message'])
 def test_accounts_have_independent_receipts(self):
  with patch.dict(TASKS,{'black_market':('黑市',self.market)},clear=True):
   self.priority.service(self.runner('a'));self.priority.service(self.runner('b'))
  self.assertEqual(self.calls,[('market','a'),('market','b')])
 def test_finished_capture_account_can_buy_while_peers_are_busy(self):
  r=self.runner();r.task_key='guild_beast'
  with patch.dict(TASKS,{'black_market':('黑市',self.market)},clear=True):
   self.priority.service(r)
   self.assertFalse(self.calls)
   self.priority.service(r,run_finished=True)
  self.assertEqual(self.calls,[('market','a')])
 def test_concurrent_reservations_only_one_owner(self):
  with ThreadPoolExecutor(max_workers=8) as pool:
   results=list(pool.map(lambda _:Receipt(self.path/'a',self.job).reserve(),range(16)))
  self.assertEqual(results.count(None),1)
 def test_uncertain_purchase_not_replayed_after_new_broker(self):
  def fail(r):self.calls.append('sent');raise Halt('no reply','native_timeout')
  with patch.dict(TASKS,{'black_market':('黑市',fail)},clear=True):
   with self.assertRaises(Halt):self.priority.service(self.runner())
   r=self.runner(job=self.job);r.run({'black_market':{'enabled':True}})
  self.assertEqual(self.calls,['sent']);self.assertIn('black_market',r.failed_tasks)
 def test_failed_old_slot_does_not_block_new_slot(self):
  Receipt(self.path/'a',self.job).reserve();Receipt(self.path/'a',self.job).finish('uncertain','unknown')
  job=dict(self.job,key='next');self.priority.publish([job])
  with patch.dict(TASKS,{'black_market':('黑市',self.market)},clear=True):self.priority.service(self.runner())
  self.assertEqual(len(self.calls),1)
 def test_cancelled_legacy_slot_can_reconcile_after_resume(self):
  Receipt(self.path/'a',self.job).reserve()
  Receipt(self.path/'a',self.job).finish('uncertain','已按 F8 停止 [cancelled]')
  with patch.dict(TASKS,{'black_market':('黑市',self.market)},clear=True):
   self.runner(job=self.job).run({'black_market':{'enabled':True}})
  self.assertEqual(self.calls,[('market','a')])
 def test_war_deferral_keeps_slot_retryable(self):
  from engine import PendingTask
  def occupied(r):r.activity_deferred.add('black_market');return PendingTask('忍战进行中')
  with patch.dict(TASKS,{'black_market':('黑市',occupied)},clear=True):
   with self.assertRaises(Halt) as error:self.runner(job=self.job).run({'black_market':{'enabled':True}})
  self.assertTrue(error.exception.merchant_retryable)
  self.assertEqual(Receipt(self.path/'a',self.job).read()[self.job['key']]['status'],'retryable')
 def test_pending_preflight_retries_only_unstarted_account(self):
  from merchant_status import confirmed_market_result
  from winbridge import Backend
  import team_return
  job=self.job
  r=self.runner('a',job)
  marker=team_return.marker(self.path/'a')
  marker.parent.mkdir(parents=True,exist_ok=True)
  marker.touch()
  r.backend=Backend(r.backend.shared,r.config)
  r.backend.validate=lambda:None
  r.backend.bridge_factory=lambda b:S(request=lambda *a,**kw:{'code':'unavailable'},close=lambda:None)
  tasks={'black_market':{'enabled':True}}
  with patch.dict(TASKS,{'black_market':('黑市',self.market)},clear=True):
   with patch('merchant_priority.now_beijing',return_value=self.now),patch(
         'task_preparation.time',S(monotonic=iter((0,21)).__next__)):
    with self.assertRaises(Halt) as error:r.run(tasks)
    self.assertTrue(error.exception.merchant_retryable)
    self.assertFalse(r.task_started)
    receipt=Receipt(self.path/'a',job).read()
    self.assertEqual(receipt[job['key']]['status'],'retryable')
    self.assertFalse(confirmed_market_result(receipt,job))
    self.runner('b',job).run(tasks)
    with self.assertRaises(Halt):self.runner('a',job).run(tasks)
   with patch('merchant_priority.now_beijing',return_value=self.now+timedelta(seconds=31)):
    for account in ('a','b','a'):self.runner(account,job).run(tasks)
  self.assertEqual(self.calls,[('market','b'),('market','a')])
 def test_inline_pending_preparation_does_not_abort_current_round(self):
  from engine import PendingTask
  r=self.runner()
  r.backend.prepare_task=lambda child,key:PendingTask('场景未就绪')
  self.priority.service(r)
  self.assertEqual(Receipt(self.path/'a',self.job).read()[self.job['key']]['status'],'retryable')
  self.assertFalse(r.stop.is_set())
 def test_pending_after_merchant_started_is_unconfirmed_and_never_replayed(self):
  from engine import PendingTask
  def submitted(r):
   self.calls.append('submitted')
   return PendingTask('交易回执未确认')
  with patch.dict(TASKS,{'black_market':('黑市',submitted)},clear=True):
   with self.assertRaises(Halt) as error:self.runner(job=self.job).run({'black_market':{'enabled':True}})
   self.assertFalse(error.exception.merchant_retryable)
   self.assertEqual(Receipt(self.path/'a',self.job).read()[self.job['key']]['status'],'uncertain')
   with patch('merchant_priority.now_beijing',return_value=self.now+timedelta(minutes=1)):
    self.runner(job=self.job).run({'black_market':{'enabled':True}})
   self.assertEqual(self.calls,['submitted'])
 def test_cancelled_run_never_continues_until_resumed(self):
  def cancel(r):r.stop.set();raise Halt('已按 F8 停止','cancelled')
  with patch.dict(TASKS,{'black_market':('黑市',cancel)},clear=True):
   r=self.runner(job=self.job)
   with self.assertRaises(Halt):r.run({'black_market':{'enabled':True}})
   self.priority.service(r)  # A merchant child is never recursively serviced.
  self.assertFalse(self.calls)
 def test_expired_slot_never_dispatched(self):
  self.job['until']=(self.now-timedelta(seconds=1)).isoformat();self.priority.publish([self.job])
  with patch.dict(TASKS,{'black_market':('黑市',self.market)},clear=True):self.priority.service(self.runner())
  self.assertFalse(self.calls)
 def test_f8_never_dispatches(self):
  r=self.runner();r.stop.set()
  with self.assertRaises(Halt):self.priority.service(r)
  self.assertFalse((self.path/'a/automation/merchant-runs.json').exists())
 def test_pause_withdraws_slots(self):
  self.priority.clear()
  with patch.dict(TASKS,{'black_market':('黑市',self.market)},clear=True):self.priority.service(self.runner())
  self.assertFalse(self.calls)
 def test_damaged_receipt_fails_closed(self):
  p=self.path/'a/automation/merchant-runs.json';p.parent.mkdir(parents=True);p.write_text('{}')
  with self.assertRaises(ValueError):self.priority.service(self.runner())
 def test_inline_does_not_overwrite_parent_resume_queue(self):
  r=self.runner();r.config['_checkpoint']={'id':'parent'};r.config['_continue']=True
  def fn(child):
   self.assertNotIn('_checkpoint',child.config);self.assertNotIn('_continue',child.config)
   self.assertEqual(child.config['_sealed_market_trigger']['key'],self.job['key'])
  with patch.dict(TASKS,{'black_market':('黑市',fn)},clear=True):self.priority.service(r)
  self.assertEqual(r.config['_checkpoint'],{'id':'parent'})
 def test_safe_ui_failure_continues_next_task(self):
  r=self.runner();self.priority.clear()
  def fail(r):
   r.native_last_active_phase='potion_ready'
   raise NeedUser('药水按钮不可用','native_daily_stopped',dict(running=False,blockedBy='panel_hidden'))
  with patch.dict(TASKS,{'spacetime_potion':('药水',fail),'home':('家园',lambda r:self.calls.append('home'))},clear=True):
   r.run({k:{'enabled':True} for k in TASKS})
  self.assertEqual(self.calls,['home']);self.assertIn('spacetime_potion',r.failed_tasks)
 def test_uncertain_reply_and_battle_do_not_continue(self):
  r=self.runner()
  for code in ('native_timeout','native_daily_error','battle_timeout','context_changed','cancelled'):
   self.assertFalse(can_continue(r,NeedUser('error',code,dict(code='ok'))))
  r.native_last_active_phase='potion_reply'
  self.assertFalse(can_continue(r,NeedUser('error','native_daily_stopped',dict(running=False,blockedBy='panel_hidden'))))
 def test_market_precedes_less_urgent_queued_daily(self):
  rows=defaults(TASKS);p=Plan(rows,self.now)
  p.records=[dict(self.job,task='online_rewards',key='daily',until=(self.now+timedelta(minutes=1)).isoformat()),self.job]
  self.assertEqual(p.pending(self.now)[0]['task'],'black_market')
 def test_failed_batch_does_not_mark_schedule_success_or_pause(self):
  t=Timetable.__new__(Timetable);t.active=dict(self.job);record=t.active
  t.app=S(stop=threading.Event(),batch_outcome={'accounts':[dict(name='a',status='finished'),dict(name='b',status='failed')]})
  t.safe_save=Mock();t.render=Mock();t.pause=Mock();t.finished('1 个待检查')
  self.assertEqual(record['status'],'failed');self.assertEqual(len(record['accounts']),2);t.pause.assert_not_called()
 def test_interrupted_free_check_requeues_only_unstarted_accounts_once(self):
  t=Timetable.__new__(Timetable);t.safe_save=Mock();t.render=Mock();t.app=S(stop=threading.Event(),log=Mock())
  t.app.stop.set()
  report=dict(profile='a',status='failed',resource_roster_retry=True)
  other=dict(profile='b',status='failed')
  job=dict(self.job,task='resource_beast',accounts=[])
  t.active=job;t.finish_row('账号变化',[report,other])
  self.assertEqual(job['status'],'queued')
  self.assertEqual(job['retry_profiles'],['a'])
  t.active=job;t.finish_row('账号再次变化',[report])
  self.assertEqual(job['status'],'interrupted')
 def test_failed_monitor_stays_visible(self):
  now=self.now.replace(hour=11,minute=6)
  row=dict(id='black_market_11',task='black_market',label='黑市',enabled=True,available=True,days=list(range(7)),start='11:05',end='14:00',interval=0)
  record=dict(self.job,at=now.isoformat(),status='failed')
  rows=monitor_rows([row],[record],True,now)
  self.assertIn('待检查',rows[0]['state'])
 def test_busy_ui_still_publishes_due_merchants(self):
  t=Timetable.__new__(Timetable);t.plan=Plan(defaults(TASKS),self.now);t.plan.records=[self.job]
  t.managed=True;t.last_tick=0;t.manual_keys=set();t.merchant_watch={'black_market'};t.merchant_paused=False
  t.enabled=S(get=lambda:False);t.safe_save=Mock(return_value=True);t.render=Mock()
  t.app=S(busy=lambda:True,merchant_priority=self.priority,start=Mock())
  t.view_profile=None;t.paint_data={};t.paint_stamp=None
  self.priority.clear();t.tick(S(allowed=1,path='a',name='A'))
  self.assertEqual(self.priority.jobs[0]['key'],self.job['key']);t.app.start.assert_not_called()
 def test_idle_parallel_account_buys_while_other_account_still_busy(self):
  import queue
  from parallel_tasks import run_parallel
  accounts=[S(id=str(i),name=str(i),path=str(self.path/str(i)),target=i+1,runnable=True) for i in range(2)]
  route=S(snapshot=lambda:accounts,select=lambda a:a,epoch=1)
  config=default_config();config['tasks']['online_rewards']['enabled']=True
  app=S(schedule_job=None,active_config=config,profile=Path(accounts[0].path),batch_main_path=Path(accounts[0].path),shared=None,
        stop=threading.Event(),resources_path=self.path,events=queue.Queue(),log=Mock(),merchant_priority=self.priority)
  self.priority.clear();busy=threading.Event();bought=threading.Event();order=[]
  def task(r):
   name=Path(r.backend.shared.read().path).name
   if name=='1':
    order.append('busy');busy.set();self.priority.publish([self.job])
    if not bought.wait(4):raise RuntimeError('idle account failed to purchase')
    order.append('busy ended')
   else:busy.wait(2)
  def market(r):
   name=Path(r.backend.shared.read().path).name;order.append('buy '+name)
   if name=='0':bought.set()
   return 'purchased'
  def backend(c,a,cfg):return S(shared=S(read=lambda:S(path=a.path,name=a.name,target=a.target,revision=1)),validate=lambda:None)
  with patch.dict(TASKS,{'online_rewards':('在线礼包',task),'black_market':('黑市',market)},clear=True),patch('parallel_tasks.Coordinator.backend',backend),patch.object(Runner,'wait',lambda *args:None):
   results,_=run_parallel(app,route,lambda:None)
  self.assertTrue(bought.is_set());self.assertLess(order.index('buy 0'),order.index('busy ended'))
  self.assertTrue(all(r['status']=='finished' for r in results))
 def test_unsafe_failure_stops_remaining_daily(self):
  r=self.runner();self.priority.clear()
  def fail(r):raise NeedUser('unknown reply','native_daily_error',{'code':'bridge_error'})
  with patch.dict(TASKS,{'online_rewards':('在线礼包',fail),'home':('家园',lambda r:self.calls.append('home'))},clear=True):
   with self.assertRaises(Halt):r.run({k:{'enabled':True} for k in TASKS})
  self.assertFalse(self.calls)

if __name__=='__main__':unittest.main()
