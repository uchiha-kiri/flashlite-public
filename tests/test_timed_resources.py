from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import patch
import sys,unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src/automation'))
from timed_resources import HalfHourPlan,select_resources,ResourceSchedule
from workflows import default_config,RESOURCE_TASKS,DAILY_TASKS,resource
from daily_native import run_native_daily
from engine import Runner,Halt,NeedUser,UnconfirmedTask
from test_daily_native import Bridge

class TimedResourcesTests(unittest.TestCase):
 def test_half_hour_real_time_and_no_clock_jump(self):
  p=HalfHourPlan(10000,500)
  self.assertFalse(p.due(2299.99));self.assertTrue(p.due(2300))
  # There is no wall-clock polling dependency after initialization.
  p.claim(50000,2300);self.assertFalse(p.due(2301));self.assertTrue(p.due(4100))
 def test_offline_period_coalesces_once_and_persists_before_run(self):
  p=HalfHourPlan(10000,500,next_at=1000);self.assertTrue(p.due(500))
  p.claim(10000,500);self.assertFalse(p.due(501))
  restored=HalfHourPlan(10001,2,p.next_at)
  self.assertFalse(restored.due(1800));self.assertTrue(restored.due(1801))
 def test_future_clock_is_bounded(self):
  p=HalfHourPlan(10000,0,900000);self.assertTrue(p.due(1800))
 def test_snapshot_filters_activities_and_preserves_forge_choice(self):
  c=default_config()
  for v in c['tasks'].values():v['enabled']=True
  select_resources(c,('resource_forge','resource_ninja','gates'),2)
  self.assertEqual([k for k,v in c['tasks'].items() if v['enabled']],['resource_ninja','resource_forge'])
  self.assertEqual(c['forge_kind'],2);self.assertEqual(default_config()['forge_kind'],4)
  self.assertEqual(DAILY_TASKS[-7:],('infinite_illusion','skill_books','ninja_exam','activity_rewards','training_record','hub_spring','spacetime_potion'))
 def test_old_profile_missing_new_tasks_is_migrated(self):
  c=default_config();c['tasks']={'gates':{'enabled':True}}
  select_resources(c,RESOURCE_TASKS,4)
  self.assertFalse(c['tasks']['gates']['enabled']);self.assertEqual(set(k for k,t in c['tasks'].items() if t['enabled']),set(RESOURCE_TASKS))
 def test_stamina_tail_checks_bath_after_materials_but_preserves_active_exam(self):
  from workflows import stamina_tail
  from engine import PendingTask
  from unittest.mock import Mock
  for material in ('体力低于60，跳过觉醒材料','材料扫荡结束'):
   with patch('workflows.run_native_daily',side_effect=[material,'已在泡温泉']) as run:
    self.assertEqual(stamina_tail(Mock()),'已在泡温泉')
    self.assertEqual([c.args[1] for c in run.call_args_list],['awake_materials','spring'])
  with patch('workflows.run_native_daily',return_value='已有忍考扫荡，直接衔接忍考收尾') as run:
   self.assertIsInstance(stamina_tail(Mock()),PendingTask)
   self.assertEqual(run.call_count,1)
 def runner(self):
  ctx=NS(target=1,revision=1,path='fixture')
  r=Runner(NS(shared=NS(read=lambda:ctx),validate=lambda:None,native_mode=True),None,default_config(),lambda s:None,lambda *a:None)
  r.task='resource_forge';r.task_key='resource_forge';r.wait=lambda s:r.check();return r
 def test_native_forge_choice_reaches_correct_operation(self):
  for kind in (1,2,3,4):
   r=self.runner();r.config['forge_kind']=kind
   b=Bridge([dict(version=1,code='ok',task='resource_forge',done=True,message='confirmed')])
   self.assertEqual(run_native_daily(r,'resource_forge',lambda _:b),'confirmed')
   self.assertEqual(b.ops,['daily_resource_forge_'+str(kind),'daily_stop'])
 def test_resource_rejection_continues_but_cancellation_does_not(self):
  r=self.runner()
  with patch('workflows.run_native_daily',side_effect=NeedUser('rejected','native_daily_stopped')):
   result=resource(r);self.assertIsInstance(result,UnconfirmedTask);self.assertIn('待检查',result.message)
  with patch('workflows.run_native_daily',side_effect=Halt('stop','cancelled')):
   with self.assertRaises(Halt):resource(r)
 def test_mine_timeout_counts_as_failure_and_next_task_runs(self):
  r=self.runner();later=[]
  with patch('workflows.TASKS',{'resource_mine':('矿洞',resource),'resource_forge':('打造',lambda runner:later.append(True) or '完成')}),patch('workflows.run_native_daily',side_effect=NeedUser('等待四个矿洞超时','native_daily_stopped')):
   r._run({key:{'enabled':True} for key in ('resource_mine','resource_forge')})
  self.assertIn('resource_mine',r.failed_tasks)
  self.assertNotIn('resource_mine',r.completed_tasks|r.skipped_tasks)
  self.assertEqual(later,[True]);self.assertIn('待检查',r.completion_message())
 def test_busy_does_not_claim_or_start_timer(self):
  s=ResourceSchedule.__new__(ResourceSchedule);s.last_tick=0;s.plan=HalfHourPlan(10000,0,1)
  s.render=lambda:None;s.enabled=NS(get=lambda:True);s.app=NS(busy=lambda:True)
  with patch('timed_resources.time.monotonic',return_value=10):s.tick(NS(allowed=True,path='x'))
  self.assertTrue(s.plan.due(10))
 def test_failed_ledger_save_never_launches(self):
  s=ResourceSchedule.__new__(ResourceSchedule);s.last_tick=0;s.plan=HalfHourPlan(10000,0,1);s.preferences={'tasks':list(RESOURCE_TASKS)};s.path='fixture';s.render=lambda:None
  changed=[];s.enabled=NS(get=lambda:True,set=changed.append);calls=[]
  s.app=NS(busy=lambda:False,log=lambda s:None,start=lambda **kwargs:calls.append(kwargs))
  with patch('timed_resources.time.monotonic',return_value=10),patch('timed_resources.save_json',side_effect=OSError('disk full')):s.tick(NS(allowed=True,path='x'))
  self.assertEqual(calls,[]);self.assertEqual(changed,[False])
 def test_idle_due_tick_claims_once_before_starting_all_accounts(self):
  s=ResourceSchedule.__new__(ResourceSchedule);s.last_tick=0;s.plan=HalfHourPlan(10000,0,1);s.preferences={'tasks':list(RESOURCE_TASKS)};s.path='fixture';s.render=lambda:None
  s.enabled=NS(get=lambda:True);events=[]
  s.app=NS(busy=lambda:False,log=lambda s:None,start=lambda **kwargs:events.append(('start',kwargs)))
  with patch('timed_resources.time.monotonic',side_effect=[10,11]),patch('timed_resources.time.time',return_value=10000),patch('timed_resources.save_json',side_effect=lambda *args:events.append(('saved',args[1]['next_at']))):
   s.tick(NS(allowed=True,path='x'));s.tick(NS(allowed=True,path='x'))
  self.assertEqual(events,[('saved',11800),('start',{'group':'resources','resource_scheduled':True})])

if __name__=='__main__':unittest.main()
