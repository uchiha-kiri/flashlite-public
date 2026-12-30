import sys,unittest,copy
from pathlib import Path
from datetime import datetime,timedelta
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src/automation'))
from timetable import Plan,defaults,validate,restore_rows
from market_potions import BEIJING
from workflows import TASKS

def now(day=3,h=8,m=4,s=59):return datetime(2026,11,day,h,m,s,tzinfo=BEIJING)
def row(key='home',**kw):
 r=next(r for r in defaults(TASKS) if r['id']==key);r.update(enabled=True,**kw);return r

class TimetableTests(unittest.TestCase):
 def test_escort_is_dispatched_before_other_ready_jobs(self):
  at=now(day=5,h=20,m=30)
  plan=Plan([row('world_boss'),row('black_market_20'),row('home'),row('escort_pm')],at)
  plan.poll(at,True,on_enable=True)
  self.assertEqual([j['task'] for j in plan.pending(at)],['escort','world_boss','black_market','home'])

 def test_boss_resume_and_priority_within_live_window(self):
  at=now(day=12,h=20,m=30)
  rows=[row('world_boss'),row('black_market_20'),row('home')]
  plan=Plan(rows,at)
  plan.poll(at,True,on_enable=True)
  boss=plan.pending(at)[0]
  self.assertEqual(boss['task'],'world_boss')
  boss.update(status='failed',dispatched=True)
  restored=Plan(rows,at,plan.records)
  restored.resume_cat_window(at)
  self.assertEqual(restored.pending(at)[0]['key'],boss['key'])
  self.assertNotIn('world_boss',[job['task'] for job in restored.pending(at.replace(hour=21))])
 def test_missed_boss_start_after_sleep(self):
  at=now(day=12,h=20,m=6)
  plan=Plan([row('world_boss')],at)
  self.assertEqual([j['task'] for j in plan.poll(at+timedelta(minutes=12),True)],['world_boss'])

 def test_enable_restores_only_unstarted_cancelled_rows(self):
  at=now(h=21);p=Plan([row('home'),row('rank')],at)
  jobs=p.poll(at,True,on_enable=True);p.cancel_pending('已暂停')
  jobs[1]['dispatched']=True
  self.assertEqual(p.poll(at,True,on_enable=True),[jobs[0]])
  self.assertEqual(len(p.records),2)
  self.assertFalse(p.poll(at,True,on_enable=True))
 def test_bulk_retry_only_open_failed_accounts_in_current_slots(self):
  from unittest.mock import patch
  at=now(h=21);p=Plan([row('rank'),row('home'),row('escort_am')],at)
  for j in p.poll(at,True,on_enable=True):
   j.update(status='failed',accounts=[dict(profile='A',status='failed'),dict(profile='B',status='finished',completed_tasks=[j['task']]),dict(profile='Closed',status='failed')])
  with patch('task_board.progress_state',return_value={}):
   retried=p.retry_all_failed(at,[('甲','A'),('乙','B')])
   self.assertEqual({j['task'] for j in retried},{'rank','home'})
   self.assertTrue(all(j['retry_profiles']==['A'] and len(j['accounts'])==3 for j in retried))
   self.assertFalse(p.retry_all_failed(at,[('甲','A'),('乙','B')]))
 def test_sleep_and_independent_market_restart_use_current_stock_once(self):
  at=now(h=11,m=30)
  rows=[row('black_market_8'),row('black_market_11'),row('escort_am'),row('home')]
  plan=Plan(rows,at-timedelta(hours=2))
  self.assertEqual({j['row_id'] for j in plan.poll(at,True)},{'black_market_11','escort_am','home'})
  self.assertFalse(plan.poll(at+timedelta(seconds=1),True))
  restored=Plan(rows,at,plan.records)
  self.assertEqual({j['row_id'] for j in restored.pending(at)},{'black_market_11','escort_am','home'})
  plan=Plan(rows,at);plan.initial_checks(at,{'black_market'},False)
  self.assertEqual([j['row_id'] for j in plan.pending(at)],['black_market_11'])
 def test_manual_quiz_outside_hours_keeps_each_accounts_claim_and_uses_five_am_reset(self):
  from tempfile import TemporaryDirectory
  from unittest.mock import patch
  from task_board import Recorder
  from timetable import completed_slot
  at=now(h=0,m=41,s=0);quiz=row('quiz');plan=Plan([quiz,row('home')],at)
  self.assertFalse(plan.poll(at,True,on_enable=True))
  with TemporaryDirectory() as tmp:
   a,b=[str(Path(tmp)/name) for name in ('A','B')]
   for path in (a,b):(Path(path)/'automation').mkdir(parents=True)
   with patch('task_board.now_beijing',return_value=at-timedelta(hours=2)):
    Recorder(a,{}).mark('quiz','completed','忍者测验奖励已领取，已退出测验')
   accounts=[('甲',a),('乙',b)]
   keys,done,total=plan.queue_current(at,accounts)
   job,=plan.pending(at);q=dict(job,plan_row=quiz)
   self.assertEqual((keys,done,total),({job['key']},0,1))
   self.assertEqual(job['until'],now(h=5,m=0,s=0).isoformat())
   self.assertTrue(completed_slot(a,q,at));self.assertIsNone(completed_slot(b,q,at))
   job.update(status='interrupted',accounts=[dict(profile=b,status='interrupted')],dispatched=True)
   self.assertEqual(plan.queue_current(at,accounts)[0],keys)
   self.assertIsNone(completed_slot(b,dict(job,plan_row=quiz),at))
   self.assertEqual(len(plan.records),1)
   after=now(h=5,m=0,s=0)
   plan.queue_current(after,accounts)
   self.assertIsNone(completed_slot(a,dict(plan.pending(after)[0],plan_row=quiz),after))
   for excluded in (dict(quiz,enabled=False),dict(quiz,days=[(at.weekday()+1)%7])):
    self.assertEqual(Plan([excluded],at).queue_current(at,accounts),(set(),0,0))
 def test_manual_quiz_inside_hours_reuses_timer_job_and_can_finish_after_window(self):
  from unittest.mock import patch
  at=now(h=23,m=58,s=55);quiz=row('quiz');p=Plan([quiz],at)
  scheduled,=p.poll(at,True,on_enable=True)
  with patch('task_board.progress_state',return_value={}):
   self.assertEqual(p.queue_current(at,[('甲','A')])[0],{scheduled['key']})
  self.assertEqual(p.pending(at+timedelta(minutes=2)),[scheduled])
  self.assertEqual(len(p.records),1)
 def test_manual_scan_resumes_cancelled_partial_slot_per_account(self):
  from timetable import completed_slot
  from tempfile import TemporaryDirectory
  at=now(h=22,m=11)
  with TemporaryDirectory() as tmp:
   a,b,c=[str(Path(tmp)/v) for v in 'ABC']
   rank=row('rank');p=Plan([rank],at);job,=p.poll(at,True,on_enable=True)
   job.update(status='cancelled',dispatched=True,accounts=[dict(profile=a,status='finished',completed_tasks=['rank'])])
   keys,complete,total=p.queue_current(at,[('甲',a),('乙',b)])
   self.assertEqual((keys,complete,total),({job['key']},0,1))
   q=dict(job,plan_row=rank)
   self.assertEqual(completed_slot(a,q,at)['status'],'finished')
   self.assertIsNone(completed_slot(b,q,at))
   job.update(status='interrupted',dispatched=True,dispatch_profiles=[a,b])
   self.assertEqual(p.queue_current(at,[('甲',a),('乙',b),('丙',c)])[0],keys)
   q=dict(job,plan_row=rank)
   self.assertEqual(completed_slot(b,q,at)['status'],'interrupted')
   self.assertIsNone(completed_slot(c,q,at))
 def test_startup_claims_current_market_and_selected_free_draw_only_once(self):
  at=now(h=12,m=10)
  p=Plan([row('black_market_11'),row('resource_ninja'),dict(row('resource_beast'),enabled=False)],at)
  p.initial_checks(at);p.initial_checks(at)
  self.assertEqual([j['task'] for j in p.pending(at)],['black_market','resource_ninja'])
  p.pending(at)[0]['status']='finished'
  p.initial_checks(at)
  self.assertEqual([j['task'] for j in p.pending(at)],['resource_ninja'])

 def test_retry_targets_only_failed_accounts(self):
  at=now(h=12,m=10)
  r=row('online_rewards');p=Plan([r],at)
  job,=p.poll(at,True,on_enable=True)
  job.update(status='failed',accounts=[{'profile':'A','status':'failed'},{'profile':'B','status':'finished'}])
  self.assertIs(p.retry_failed(r,'B',at,False),job)
  self.assertEqual(job['retry_profiles'],['A'])
  with self.assertRaises(ValueError):p.retry_failed(r,'A',at,True)
 def test_manual_scan_shares_timer_slot_and_only_runs_missing_accounts(self):
  from tempfile import TemporaryDirectory
  from unittest.mock import patch
  from task_board import Recorder
  from timetable import completed_slot
  at=now(day=8,h=12,m=10)
  rows=[row('home'),dict(row('online_rewards'),enabled=False),row('escort_pm')]
  with TemporaryDirectory() as tmp,patch('task_board.now_beijing',return_value=at):
   a,b=(str(Path(tmp)/name) for name in ('A','B'))
   p=Plan(rows,at);scheduled,=p.poll(at,True,on_enable=True)
   Recorder(a,{}).mark('home','completed','已领取')
   accounts=[('甲',a),('乙',b)]
   keys,done,total=p.queue_current(at,accounts)
   self.assertEqual((keys,done,total),({scheduled['key']},0,1))
   self.assertTrue(completed_slot(a,dict(scheduled,plan_row=rows[0]),at))
   self.assertIsNone(completed_slot(b,dict(scheduled,plan_row=rows[0]),at))
   self.assertEqual(p.queue_current(at,accounts)[0],keys)
   self.assertEqual(len(p.records),1)
   Recorder(b,{}).mark('home','completed','已领取')
   self.assertEqual(p.queue_current(at,accounts),(set(),1,1))
   c=str(Path(tmp)/'C')
   self.assertEqual(p.queue_current(at,accounts+[('丙',c)])[0],keys)

 def test_manual_scan_restores_only_undispatched_cancelled_slot(self):
  from tempfile import TemporaryDirectory
  at=now(h=12,m=0);p=Plan([row('rank'),row('home')],at)
  with TemporaryDirectory() as tmp:
   accounts=[('甲',tmp)]
   p.queue_current(at,accounts);first,second=p.records
   first.update(status='interrupted',dispatched=True)
   p.cancel_pending('F8')
   self.assertEqual(p.queue_current(at,accounts)[0],{second['key']})
   self.assertEqual(first['status'],'interrupted')
 def test_manual_scan_rechecks_pending_account_without_replaying_uncertain_one(self):
  from tempfile import TemporaryDirectory
  from timetable import completed_slot
  at=now(h=12,m=0);home=row('home');p=Plan([home],at)
  with TemporaryDirectory() as tmp:
   a,b=str(Path(tmp)/'A'),str(Path(tmp)/'B');accounts=[('甲',a),('乙',b)]
   p.queue_current(at,accounts);job,=p.records
   job.update(status='failed',accounts=[dict(profile=a,status='failed',message='回执超时'),
              dict(profile=b,status='finished',waiting_tasks=['home'])])
   self.assertEqual(p.queue_current(at,accounts)[0],{job['key']})
   self.assertEqual(completed_slot(a,dict(job,plan_row=home),at)['status'],'failed')
   self.assertIsNone(completed_slot(b,dict(job,plan_row=home),at))
 def test_manual_and_timetable_share_only_current_account_receipts(self):
  from tempfile import TemporaryDirectory
  from unittest.mock import Mock,patch
  from types import SimpleNamespace as S
  from task_board import Recorder,scheduled_daily_receipts
  from timetable import completed_slot
  from timetable_ui import Timetable
  from resume_queue import prepare_accounts,new_round
  at=now(day=7,h=16,m=8,s=0);start=at.replace(minute=0)
  task='resource_ninja';resource=row(task);job=dict(task=task,row_id=task,at=start.isoformat(),until=(start+timedelta(minutes=30)).isoformat(),plan_row=resource)
  with TemporaryDirectory() as temp,patch('task_board.now_beijing',return_value=at),patch('resume_queue.now_beijing',return_value=at):
   a,b=[S(name=x,id=x,path=str(Path(temp)/x)) for x in ('A','B')]
   recorder=Recorder(a.path,{'_timetable_row':job});recorder.mark(task,'pending','等待喵问答离场')
   self.assertFalse(scheduled_daily_receipts(a.path,[task],at));self.assertIsNone(completed_slot(a.path,job))
   recorder.mark(task,'resource_cooldown','本时段免费次数处于冷却')
   config={'tasks':{task:{'enabled':True}},'_manual_daily':True}
   config['_checkpoint']=new_round(config,'daily',True,True,a.path)
   _,remaining,_=prepare_accounts(config,[a,b]);self.assertEqual(remaining,{'A':set(),'B':{task}})
   self.assertFalse(scheduled_daily_receipts(a.path,[task],at+timedelta(minutes=30)))
   t=Timetable.__new__(Timetable);t.plan=S(rows=[resource],records=[dict(job,status='queued')]);t.app=Mock();t.safe_save=Mock();t.render=Mock()
   roster=[(x.name,x.path) for x in (a,b)]
   t.reconcile_queued(roster,at);self.assertEqual(t.plan.records[0]['status'],'queued')
   Recorder(b.path,{}).mark(task,'completed','已检查')
   t.reconcile_queued(roster,at);self.assertEqual(t.plan.records[0]['status'],'pending');self.assertEqual(len(t.plan.records[0]['accounts']),2)
 def test_cat_rechecks_interrupted_signup_once_if_still_open(self):
  at=now(day=7,h=15,m=32,s=0)
  plan=Plan([row('cat_quiz_sat')],at)
  plan.resume_cat_window(at)
  job,=plan.pending(at)
  for old in ('cancelled','interrupted'):
   job['status']=old
   plan.resume_cat_window(at)
   self.assertEqual(plan.pending(at),[job])
  job['status']='finished';plan.resume_cat_window(at)
  self.assertEqual(plan.pending(at),[])
  job['status']='cancelled';plan.rows[0]['enabled']=False;plan.resume_cat_window(at)
  self.assertEqual(job['status'],'cancelled')
  plan.rows[0]['enabled']=True;plan.resume_cat_window(at.replace(hour=18))
  self.assertEqual(job['status'],'cancelled')
  self.assertEqual(len(plan.records),1)

 def test_quiz_defers_only_occupied_accounts_and_preserves_pending_on_restart(self):
  from unittest.mock import Mock,patch
  from types import SimpleNamespace as S
  from timetable import completed_slot
  from timetable_ui import Timetable
  at=now(day=7,h=16,m=8,s=0);resource=row('resource_mine')
  p=Plan([resource],at);job,=p.poll(at,True,on_enable=True)
  accounts=[dict(profile='A',name='A',status='finished',quiz_deferred=['resource_mine'],waiting_tasks=['resource_mine']),
            dict(profile='B',name='B',status='failed',message='操作未确认')]
  t=Timetable.__new__(Timetable);t.active=job;t.plan=p;t.enabled=Mock();t.safe_save=Mock();t.render=Mock()
  t.app=S(batch_outcome={'accounts':accounts},stop=Mock());t.app.stop.is_set.return_value=False
  with patch('timetable_ui.now_beijing',return_value=at):t.finished('两账号结束')
  self.assertEqual(job['status'],'queued');self.assertTrue(job['retry_after_quiz'])
  restored=Plan([resource],at,p.records);self.assertFalse(restored.pending(at))
  retry,=restored.pending(at+timedelta(minutes=1))
  self.assertEqual(completed_slot('B',dict(retry,plan_row=resource)),accounts[1])
  self.assertIsNone(completed_slot('A',dict(retry,plan_row=resource)))
 def test_profile_receipts_survive_switch_and_only_skip_that_account_this_slot(self):
  from tempfile import TemporaryDirectory
  from unittest.mock import Mock,patch
  from task_board import Recorder
  from timetable import completed_slot
  from timetable_ui import Timetable
  at=now(day=7,h=12,m=12,s=0);start=at.replace(minute=5)
  weekend=row('weekend_dharma')
  job=dict(task='weekend_dharma',row_id=weekend['id'],at=start.isoformat(),plan_row=weekend)
  with TemporaryDirectory() as tmp,patch('task_board.now_beijing',return_value=at),patch('timetable_ui.now_beijing',return_value=at):
   a,b=Path(tmp)/'one',Path(tmp)/'two'
   for profile,used,status,text in ((a,3,'completed','已领奖'),(b,0,'stopped','等待追击战斗超时')):
    recorder=Recorder(profile,{'_timetable_row':job})
    recorder.note_weekend([(2,used,3)],{} if used else {'2':text})
    recorder.mark(weekend['task'],status,text)
   self.assertTrue(completed_slot(a,job));self.assertIsNone(completed_slot(b,job))
   self.assertIsNone(completed_slot(a,dict(job,at=(start+timedelta(minutes=30)).isoformat())))
   self.assertIsNone(completed_slot(a,dict(job,at=(start+timedelta(days=1)).isoformat())))
   t=Timetable.__new__(Timetable);t.view_profile=None;t.paint_data={};t.paint_stamp=None
   t.plan=Plan([weekend],at);t.render=Mock()
   for profile,phase,used in ((a,'finished',3),(b,'failed',0),(a,'finished',3)):
    t.show_account(profile,'同名')
    self.assertEqual(t.paint_row(weekend,None,at)[0],phase)
    self.assertEqual(t.paint_data['weekend']['rows'],[[2,used,3]])
   t.show_account(Path(tmp)/'new','同名')
   self.assertEqual(t.paint_row(weekend,None,at)[0],'')
 def test_idle_tick_skips_slot_enumeration_but_retry_is_ready_on_time(self):
  from unittest.mock import patch
  at=now(h=18,m=8,s=0)
  p=Plan([row('black_market_17')],at)
  job,=p.poll(at,True,on_enable=True)
  job['not_before']=(at+timedelta(seconds=30)).isoformat()
  with patch('timetable.minute',side_effect=AssertionError('rebuilt slots inside same minute')):
   self.assertEqual(p.poll(at+timedelta(seconds=29),True),[])
   self.assertEqual(p.pending(at+timedelta(seconds=29)),[])
   self.assertEqual(p.poll(at+timedelta(seconds=30),True),[])
   self.assertEqual(p.pending(at+timedelta(seconds=30)),[job])

 def test_only_changed_rows_are_sent_to_treeview(self):
  from timetable_ui import Timetable
  from unittest.mock import Mock
  t=Timetable.__new__(Timetable);t.tree=Mock();t.app=Mock();t._rendered_rows={}
  t.plan=Plan([row(),row('rank')],now())
  t.merchant_watch=set();t.merchant_paused=False;t.enabled=Mock();t.enabled.get.return_value=True
  from market_potions import now_beijing
  at=now_beijing()
  t.message=Mock();t.account_step=Mock();t.view_profile=Path('acct-a');t.view_name='A'
  t.paint_data=dict(day=str(at.date()),records={})
  t.plan.rows=[dict(x,days=list(range(7)),start='00:00',end='24:00',interval=0) for x in t.plan.rows]
  t.render();self.assertEqual(t.tree.insert.call_count,2)
  t.tree.reset_mock();t.render();self.assertEqual(t.tree.mock_calls,[])
  t.paint_data['records']['rank']=dict(status='running',message='开始排位',tick=at.timestamp())
  t.render();t.tree.item.assert_called_once()
  self.assertEqual(t.tree.item.call_args[1]['tags'],('running',))
  t.tree.reset_mock();t.paint_data['records']['rank'].update(status='completed')
  t.render();t.tree.item.assert_called_once()
  self.assertEqual(t.tree.item.call_args[1]['values'][0],'☑')
  self.assertEqual(t.tree.item.call_args[1]['tags'],('finished',))

 def test_enabling_mid_window_enqueues_only_current_slot_once(self):
  at=now(h=9,m=17,s=0)
  plan=Plan([row('survival'),row('resource_mine',start='08:00',end='10:00',interval=30),
             row('rank',start='07:00',end='09:00')],at)
  due=plan.poll(at,True,on_enable=True)
  self.assertEqual({r['task'] for r in due},{'resource_mine','survival'})
  self.assertEqual(next(r for r in due if r['task']=='resource_mine')['at'][11:16],'09:00')
  self.assertFalse(plan.poll(at,True,on_enable=True))
 def test_enabling_after_midnight_sees_previous_evening_inventory(self):
  at=now(h=1,m=0,s=0)
  plan=Plan([row('black_market_23')],at)
  due=plan.poll(at,True,on_enable=True)
  self.assertEqual(len(due),1)
  self.assertEqual(due[0]['at'][:16],'2026-11-02T23:05')
 def test_war_continuous_monitor_and_legacy_migration(self):
  rows=restore_rows([dict(id='guild_war',days=[2,5],start='19:00',end='22:00',interval=5,enabled=True,mode='parallel')],TASKS)
  wars=[r for r in rows if r['task']=='guild_war']
  self.assertEqual([(r['start'],r['end'],r['interval']) for r in wars],[('19:30','21:45',1)])
  self.assertTrue(all(r['enabled'] and r['mode']=='parallel' for r in wars))
  for h,m,expected in [(19,29,0),(19,30,1),(19,39,1),(19,40,1),(20,15,1),(20,25,1),(21,0,1),(21,10,1),(21,44,1),(21,45,0)]:
   at=now(day=4,h=h,m=m,s=0);p=Plan(wars,at-timedelta(seconds=1))
   self.assertEqual(len(p.poll(at,True)),expected)
 def test_war_custom_time_and_per_round_settings_preserved(self):
  rows=restore_rows([dict(id='guild_war',start='19:25',end='19:45',interval=2,enabled=True),dict(id='guild_war_round2',enabled=False,start='20:10',end='20:30')],TASKS)
  wars=[r for r in rows if r['task']=='guild_war']
  self.assertEqual(wars[0]['start'],'19:25');self.assertEqual(wars[1]['start'],'20:10')
  self.assertFalse(wars[1]['enabled']);self.assertEqual(len(wars),2)
 def test_storage_error_retains_monitor_setting_and_pending_records(self):
  from unittest.mock import Mock
  from timetable_ui import Timetable
  table=Timetable.__new__(Timetable)
  table.enabled=Mock();table.merchant_paused=False;table.app=Mock();table.message=Mock();table.plan=Mock()
  table.persist=Mock(side_effect=[OSError('full'),None])
  self.assertFalse(table.safe_save());table.enabled.set.assert_not_called()
  self.assertFalse(table.merchant_paused);table.plan.cancel_pending.assert_not_called()
  self.assertTrue(table.storage_retry)
  self.assertTrue(table.safe_save());self.assertEqual(table.storage_retry,0)
 def test_market_rechecks_only_enabled_failed_profiles_once_per_slot(self):
  from unittest.mock import Mock,patch
  from timetable_ui import Timetable
  import threading
  from types import SimpleNamespace as S
  when=now(m=6)
  rows=[row(key) for key in ('rank','wanted','black_market_8')]
  p=Plan(rows,when);records=p.poll(when,True,on_enable=True)
  rows[1]['enabled']=False
  market=next(j for j in records if j['task']=='black_market')
  for j in records:
   j.update(status='failed',accounts=[dict(profile=name,status='failed',message='失败',tasks={}) for name in ('A','B')])
  table=Timetable.__new__(Timetable);table.plan=p;table.app=S(stop=threading.Event(),log=Mock())
  report=lambda name:dict(profile=name,name=name,completed_tasks=['black_market'])
  with patch('timetable_ui.now_beijing',return_value=when),patch('merchant_priority.Receipt.read',return_value={}),patch('task_board.progress_state',return_value={}):
   table.retry_after_market(market,[report('A')])
   rank=next(j for j in records if j['task']=='rank')
   self.assertEqual(rank['retry_profiles'],['A'])
   table.retry_after_market(market,[report('B')])
   self.assertEqual(rank['retry_profiles'],['A','B'])
   rank['status']='failed'
   table.retry_after_market(market,[report('A'),report('B')])
   self.assertEqual(rank['status'],'failed')
   self.assertEqual(next(j for j in records if j['task']=='wanted')['status'],'failed')
 def test_all_supported_rows_default_parallel_and_old_serial_migrates_once(self):
  from workflows import PARALLEL_TASKS
  rows=defaults(TASKS)
  self.assertTrue(all(r['mode']=='parallel' for r in rows if r['task'] in PARALLEL_TASKS))
  saved=[dict(row('wanted'),mode='serial',start='09:15')]
  migrated=next(r for r in restore_rows(saved,TASKS,migrate_modes=True) if r['id']=='wanted')
  self.assertEqual((migrated['mode'],migrated['start'],migrated['enabled']),('parallel','09:15',True))
  self.assertEqual(next(r for r in restore_rows(saved,TASKS) if r['id']=='wanted')['mode'],'serial')
  plenty=[r for r in rows if r['id']=='hub_plenty']
  self.assertEqual(len(plenty),1);self.assertTrue(plenty[0]['available'])
  self.assertFalse(plenty[0].get('read_only'))
 def test_weekly_not_daily(self):
  r=row('worship_field',start='08:05',end='09:00')
  self.assertFalse(Plan([r],now()).poll(now(s=0,m=5),True)) # Tuesday
  self.assertEqual(len(Plan([r],now(day=2)).poll(now(day=2,s=0,m=5),True)),1)
 def test_duplicate_and_restart_not_replayed(self):
  r=row();p=Plan([r],now());self.assertEqual(len(p.poll(now(m=5,s=0),True)),1)
  self.assertFalse(p.poll(now(m=5,s=1),True))
  p2=Plan([r],now(),p.records);self.assertFalse(p2.poll(now(m=5,s=0),True));self.assertEqual(p2.records[0]['status'],'queued')
  p.records[0].update(status='running',dispatched=True)
  self.assertEqual(Plan([r],now(),p.records).records[0]['status'],'interrupted')
 def test_disabled_or_backwards_time_does_not_catchup(self):
  for at,enabled in ((now(m=5,s=0),False),(now(m=3,s=0),True)):
   self.assertFalse(Plan([row()],now()).poll(at,enabled))
 def test_queue_expires_and_repeat_coalesces(self):
  p=Plan([row(start='08:05',end='10:00',interval=30)],now())
  p.poll(now(m=5,s=0),True);self.assertEqual(len(p.pending(now(m=10))),1)
  self.assertFalse(p.pending(now(m=35)));self.assertEqual(p.records[0]['status'],'expired')
  p.cursor=now(m=34);self.assertEqual(len(p.poll(now(m=35,s=0),True)),1)
 def test_midnight_and_timezone(self):
  r=row(start='00:00',end='24:00');t=datetime(2026,11,2,23,59,59,tzinfo=BEIJING)
  p=Plan([r],t);self.assertEqual(len(p.poll(t+timedelta(seconds=1),True)),1)
 def test_f8_cancels_queue(self):
  p=Plan([row()],now());p.poll(now(m=5,s=0),True);p.cancel_pending('F8')
  self.assertFalse(p.pending(now(m=6)));self.assertEqual(p.records[0]['message'],'F8')
 def test_overnight_daily_receipts_follow_the_account_until_five(self):
  import tempfile
  from completion_history import FINAL_MESSAGES
  from account_run_log import AccountRunLog
  from timetable import completed_slot,row_progress
  from task_board import progress_state
  from workflows import TASKS
  midnight=now(h=0,m=0,s=0);at=midnight+timedelta(minutes=12);previous=midnight-timedelta(hours=1)
  with tempfile.TemporaryDirectory() as folder:
   profile=Path(folder);other=profile/'profiles'/('a'*32)
   (profile/'automation').mkdir();(other/'automation').mkdir(parents=True)
   log=AccountRunLog(profile,'甲').path;log.parent.mkdir(parents=True)
   log.write_text(''.join(f'{previous:%Y-%m-%d %H:%M:%S} | run | {TASKS[k][0]} | {FINAL_MESSAGES[k][0]}\n' for k in ('wanted','rank','spacetime')),encoding='utf8')
   r=row('wanted');job=dict(task='wanted',at=at.isoformat(),until=(at+timedelta(hours=12)).isoformat(),plan_row=r)
   data=progress_state(profile,at)
   self.assertEqual(row_progress(r,None,at,profile,data)[0],'finished')
   self.assertEqual(completed_slot(profile,job,at,data)['status'],'finished')
   self.assertFalse({'rank','spacetime'} & data['confirmed'].keys())
   self.assertIsNone(completed_slot(other,job,at))
   reset=midnight+timedelta(hours=5)
   self.assertIsNone(completed_slot(profile,dict(job,accounts=[dict(profile=str(profile),status='finished',completed_tasks=['wanted'])]),reset))
 def test_order_and_pending_tasks(self):
  rows=defaults(TASKS);self.assertTrue(all(r['enabled']==(r['task'] in ('hub_spring','spacetime_potion')) for r in rows))
  for key in ('escort_am','sage_field','sage_arena'):
   r=next(r for r in rows if r['id']==key);r['enabled']=True
   self.assertTrue(r["available"]);validate(r)
  p=Plan([row('ninja_exam'),row('online_rewards')],now());p.poll(now(m=5,s=0),True)
  self.assertEqual([r['task'] for r in p.pending(now(m=6))],['ninja_exam'])
 def test_spring_is_last_and_rereads_stamina_for_each_new_round(self):
  from unittest.mock import patch
  from timetable import completed_slot
  start=now(h=12);later=start+timedelta(minutes=15)
  spring=row('hub_spring');p=Plan([spring,row('home')],start)
  p.poll(start,True,on_enable=True)
  self.assertEqual([j['task'] for j in p.pending(start)],['home','hub_spring'])
  bath=p.pending(start)[-1]
  bath.update(status='completed',accounts=[dict(profile='A',status='completed')])
  data=dict(day=str(start.date()),records={'hub_spring':dict(status='completed',tick=start.timestamp(),message='当前体力已达到150')})
  with patch('task_board.progress_state',return_value=data):
   keys,_,_=p.queue_current(later,[('A','A'),('B','B')])
  self.assertIn(bath['key'],keys)
  self.assertEqual(bath['spring_check_at'],later.timestamp())
  self.assertIsNone(completed_slot('A',dict(bath,plan_row=spring),later,data))
 def test_half_hour_checks_finish_with_spring_even_without_other_dailies(self):
  start=now(h=12);p=Plan([row('hub_spring'),row('resource_mine')],start)
  jobs=p.poll(start,True,on_enable=True)
  self.assertEqual([j['task'] for j in p.pending(start)],['resource_mine','hub_spring'])
  self.assertFalse(p.poll(start+timedelta(seconds=20),True))
  for job in jobs:job['status']='finished'
  later=start.replace(minute=30,second=0)
  p.cursor=later-timedelta(seconds=1)
  p.poll(later,True)
  self.assertEqual([j['task'] for j in p.pending(later)],['resource_mine','hub_spring'])
 def test_legacy_spring_placeholder_migrates_but_new_opt_out_is_preserved(self):
  for old,expected in ((dict(id='hub_spring',enabled=False,read_only=True),True),(dict(id='hub_spring',enabled=False),False)):
   current=next(r for r in restore_rows([old],TASKS) if r['task']=='hub_spring')
   self.assertEqual(current['enabled'],expected)
 def test_invalid_preferences_cannot_enable_missing_executor(self):
  rows=restore_rows([dict(id='escort_am',enabled=True),dict(id='online_rewards',start='oops'),dict(id='team',days=[])],TASKS)
  for r in rows:validate(r)
  self.assertTrue(next(r for r in rows if r['id']=='escort_am')['enabled'])
 def test_malformed_history_is_ignored(self):
  p=Plan([row()],now(),[{},None,{'key':'bad'}]);self.assertFalse(p.records)
 def test_schedule_selects_single_native_task_without_changing_saved_selection(self):
  # Exercise App.start up through setup without a real host or Tk window.
  import app
  from types import SimpleNamespace as S
  from unittest.mock import Mock,patch
  a=app.App.__new__(app.App);a.busy=lambda:False;a.save=Mock(side_effect=AssertionError('scheduled runs must not save UI'))
  from workflows import default_config
  a.config=default_config();a.config['tasks']['home']['enabled']=True
  a.recent_logs=[];a.stop=Mock();a.profile=Path('C:/profiles/a');a.shared=S(read=lambda:S(path=str(a.profile),allowed=1,name='a',owner=123));a.view_shared=Mock()
  a.log=Mock();a.record_failure=Mock();a.release_hotkey=Mock();a.set_running=Mock();a.states={};a.status=Mock();a.root=Mock()
  job=dict(task='online_rewards',main_path=str(a.profile))
  with patch('app.StopHotkey') as hotkey,patch('app.Backend'),patch('app.begin_run'):
   hotkey.return_value.start.return_value=True
   self.assertTrue(a.start(schedule_job=job))
  self.assertEqual([k for k,v in a.active_config['tasks'].items() if v['enabled']],['online_rewards'])
  self.assertTrue(a.config['tasks']['home']['enabled']);self.assertTrue(a.batch_mode)

if __name__=='__main__':unittest.main()
