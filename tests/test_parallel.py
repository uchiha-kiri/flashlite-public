import sys,unittest,threading,queue,tempfile
from pathlib import Path
from types import SimpleNamespace as S
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src/automation'))
from parallel_tasks import run_parallel,account_config
from workflows import default_config
from engine import save_json, Runner, SkippedTask

class ParallelTests(unittest.TestCase):
 def test_escort_roster_epoch_change_leaves_scheduler_available_for_retry(self):
  from engine import Halt
  from parallel_tasks import BoundBridge,Coordinator
  def snapshot():
   raise Halt('账号或页面校验发生变化','rotation_interrupted',{'expected_epoch':1,'actual_epoch':2})
  coordinator=Coordinator(None,S(epoch=1,snapshot=snapshot),threading.Event(),lambda:None)
  coordinator.escort=True
  bridge=BoundBridge.__new__(BoundBridge);bridge.coordinator=coordinator
  with self.assertRaises(Halt) as rejected:
   bridge.request('daily_step',lambda:None)
  self.assertEqual(rejected.exception.code,'account_epoch_changed')
  self.assertFalse(coordinator.stop.is_set())

 def test_escort_keeps_retry_id_when_epoch_blocks_main_account_restore(self):
  from datetime import timedelta
  from engine import Halt
  from market_potions import now_beijing
  with tempfile.TemporaryDirectory() as folder:
   account=S(id='a',name='a',path=folder,target=1,runnable=True)
   def select(_):
    raise Halt('账号或页面校验发生变化','rotation_interrupted',{'expected_epoch':1,'actual_epoch':2})
   def run(r,tasks):
    r.task_key='escort';r.escort_retry_id=123
    raise Halt('检测到账号操作变化','native_daily_error')
   route=S(snapshot=lambda:[account],select=select,epoch=1)
   config=default_config();config['tasks']['escort']['enabled']=True
   app=S(schedule_job={'task':'escort','until':(now_beijing()+timedelta(minutes=5)).isoformat()},
         active_config=config,profile=Path(folder),batch_main_path=Path(folder),shared=None,
         stop=threading.Event(),resources_path=folder,events=queue.Queue(),log=lambda _:None)
   with patch('parallel_tasks.Coordinator.backend',return_value=S()),patch.object(Runner,'run',run):
    reports,returned=run_parallel(app,route,lambda:None)
   self.assertFalse(returned);self.assertEqual(reports[0]['escort_retry_id'],123)
   self.assertFalse(app.stop.is_set())

 def test_skipped_group_task_is_reported_failed_but_next_task_runs(self):
  with tempfile.TemporaryDirectory() as folder:
   a=S(id='a',name='a',path=folder,target=1,runnable=True)
   config=default_config();config['tasks']['team']['enabled']=True;config['tasks']['strong']['enabled']=True;config['tasks']['hub_spring']['enabled']=False
   route=S(snapshot=lambda:[a],select=lambda a:a,epoch=1)
   app=S(schedule_job=None,active_config=config,profile=Path(folder),batch_main_path=Path(folder),shared=None,
         stop=threading.Event(),resources_path=folder,events=queue.Queue(),log=lambda s:None)
   seen=[]
   def execute_group(manager,account,runner,key,fn):
    seen.append(key)
    return SkippedTask('注册邀请监听失败') if key=='team' else '成功'
   with patch('parallel_tasks.Coordinator.backend',lambda self,a,c:S(native_mode=True,validate=lambda:None)),patch('group_tasks.GroupTasks.run',execute_group),patch.object(Runner,'wait',lambda *args:None):
    results,returned=run_parallel(app,route,lambda:None)
   self.assertEqual(seen,['team','strong']);self.assertEqual(results[0]['status'],'failed')
   self.assertEqual(results[0]['failed_tasks'],{'team':'注册邀请监听失败'})
   self.assertIn('未完成，待检查',results[0]['message'])
   log=next(Path(folder).rglob('*.log')).read_text('utf8')
   self.assertIn('本轮待检查',log);self.assertNotIn('本轮完成',log)
 def test_skipped_preparation_releases_only_this_group_task(self):
  import time
  from engine import PendingTask,Halt
  from resume_queue import new_round
  for mode in ('skipped','pending','reconnect'):
   with self.subTest(mode=mode),tempfile.TemporaryDirectory() as folder:
    accounts=[S(id=n,name=n,path=str(Path(folder)/n),target=i,runnable=True) for i,n in enumerate(('A','B'),1)]
    cfg=default_config()
    cfg['tasks']={key:{'enabled':True} for key in ('jinchuuriki','rebel')}
    cfg['_checkpoint']=new_round(cfg,'activities',True,True,accounts[0].path)
    if mode=='reconnect':cfg['_recover_schedule_daily']=True
    route=S(snapshot=lambda:accounts,select=lambda a:a,epoch=1)
    app=S(schedule_job=None,active_config=cfg,profile=Path(accounts[0].path),batch_main_path=Path(accounts[0].path),
          shared=None,stop=threading.Event(),resources_path=folder,events=queue.Queue(),log=lambda s:None)
    teams={};attempts=[]
    def backend(coordinator,account,config):
     def prepare(runner,key):
      if account.id=='A' and key=='jinchuuriki':
       attempts.append(key)
       if mode=='skipped':return SkippedTask('准备阶段跳过')
       if mode=='pending':return PendingTask('等待活动结束')
       if len(attempts)==1:raise Halt('等待重连','target_reconnecting')
     return S(shared=S(read=lambda:account),validate=lambda:None,prepare_task=prepare)
    def lead(manager,state,key,function):
     teams[key]=[a.id for a in state['members']]
     with manager.condition:
      state.update(phase='done',result='完成')
      manager.condition.notify_all()
     return '完成'
    # Exercise the real group wait, bounding the old 15-minute timeout to 2s.
    clock=S(monotonic=lambda:time.monotonic()*450)
    with patch('parallel_tasks.Coordinator.backend',backend),patch.object(Runner,'wait',lambda *args:None),patch(
          'group_tasks.time',clock),patch('group_tasks.GroupTasks.lead',lead),patch(
          'group_tasks.GroupTasks.follow',return_value='完成'),patch('session_recovery.DailyConnection.recover',return_value=True):
     results,_=run_parallel(app,route,lambda:None)
    self.assertEqual(teams,{'jinchuuriki':['A','B'] if mode=='reconnect' else ['B'],'rebel':['A','B']})
    self.assertEqual(len(attempts),2 if mode=='reconnect' else 1)
    self.assertTrue(all('rebel' in r['completed_tasks'] for r in results))

 def test_accounts_start_before_first_finishes_and_one_failure_is_local(self):
  with tempfile.TemporaryDirectory() as folder:
   root=Path(folder);accounts=[S(id=str(i),name=str(i),path=str(root/str(i)),target=i+1,runnable=True) for i in range(2)]
   route=S(snapshot=lambda:accounts,select=lambda a:a,epoch=7)
   config=default_config();config['tasks']['online_rewards']['enabled']=True
   app=S(schedule_job=None,active_config=config,profile=Path(accounts[0].path),batch_main_path=Path(accounts[0].path),
         shared=None,stop=threading.Event(),resources_path=root,events=queue.Queue(),log=lambda s:None)
   both=threading.Barrier(2);started=[];finished=[]
   class FakeRunner:
    def __init__(self,backend,*args):self.account=backend;self.task_key='online_rewards';self.pending_tasks=[]
    def completion_message(self):return '本次任务队列完成'
    def run(self,tasks):
     started.append(self.account.id);both.wait(2)
     if self.account.id=='0':raise RuntimeError('isolated account failure')
     finished.append(self.account.id)
    def diagnostic(self,e):return {'reason':str(e)}
   with patch('parallel_tasks.Coordinator.backend',lambda self,a,c:a),patch('parallel_tasks.Runner',FakeRunner):
    results,returned=run_parallel(app,route,lambda:None)
   self.assertEqual(set(started),{'0','1'});self.assertEqual(finished,['1']);self.assertTrue(returned)
   self.assertEqual({r['status'] for r in results},{'finished','failed'});self.assertFalse(app.stop.is_set())
   logs=list(root.rglob('*.log'));self.assertEqual(len(logs),2)
   self.assertTrue(any('本轮异常' in p.read_text('utf8') and 'isolated account failure' in p.read_text('utf8') for p in logs))
   self.assertTrue(any('本轮完成' in p.read_text('utf8') for p in logs))
 def test_schedule_accounts_advance_independently_and_wait_only_for_party(self):
  from datetime import timedelta
  from market_potions import now_beijing
  from account_bridge import Account
  with tempfile.TemporaryDirectory() as folder:
   root=Path(folder)
   accounts=[Account(str(i),str(i),str(root/str(i)),i+1,True) for i in range(2)]
   config=default_config();config['tasks']['rank']['enabled']=True
   now=now_beijing()
   jobs=[dict(task=key,key=key,row_id=key,at=now.isoformat(),until=(now+timedelta(hours=1)).isoformat(),
              mode='parallel',plan_row={'task':key,'interval':0}) for key in ('rank','wanted','team')]
   route=S(snapshot=lambda:accounts,select=lambda a:a,epoch=1)
   advanced=threading.Event();arrived=threading.Barrier(2);calls=[]
   def run(r,tasks):
    key=next(iter(tasks));r.task_key=key;calls.append((r.account.id,key))
    if r.account.id=='1' and key=='rank':
     if not advanced.wait(2):raise RuntimeError('fast account blocked by slow account')
    if r.account.id=='0' and key=='wanted':advanced.set()
    if key=='team':r.group_executor(r,key,lambda _:None)
    r.completed_tasks={key}
   class FakeRunner:
    def __init__(self,backend,resources,config,log,*args):
     self.account=backend;self.log=log;self.pending_tasks=[];self.task_key=None
    def completion_message(self):return '完成'
    def diagnostic(self,error):return {'reason':str(error)}
   FakeRunner.run=run
   def event(message):
    if message[0]=='batch_account' and len(message)==5:
     ticket=message[-1];ticket['ok']=True;ticket['event'].set()
   app=S(schedule_job=dict(jobs[0],daily_batch=jobs),active_config=config,profile=Path(accounts[0].path),
         batch_main_path=Path(accounts[0].path),shared=None,stop=threading.Event(),daily_pause=threading.Event(),
         resources_path=root,events=S(put=event),log=lambda _:None)
   with patch('parallel_tasks.Coordinator.backend',lambda self,a,c:a),patch('parallel_tasks.Runner',FakeRunner),patch(
           'timetable.completed_slot',return_value=None),patch('group_tasks.GroupTasks.run',lambda *args:arrived.wait(2)):
    reports,returned=run_parallel(app,route,lambda:None)
   self.assertTrue(returned)
   self.assertEqual([r['status'] for r in reports],['finished','finished'])
   for a in accounts:self.assertEqual([k for ident,k in calls if ident==a.id],['rank','wanted','team'])
 def test_partial_schedule_receipts_preserve_original_trios_on_retry(self):
  from datetime import timedelta
  from market_potions import now_beijing
  from timetable import defaults
  from workflows import TASKS
  with tempfile.TemporaryDirectory() as folder:
   root=Path(folder)
   accounts=[S(id=str(i),name=str(i),path=str(root/str(i)),target=i,runnable=True) for i in range(1,7)]
   route=S(snapshot=lambda:accounts,select=lambda a:a,epoch=1)
   cfg=default_config()
   cfg['tasks']={'team':{'enabled':True}}
   now=now_beijing()
   row=next(row for row in defaults(TASKS) if row['task']=='team')
   job=dict(task='team',key='team',row_id='team',at=now.isoformat(),until=(now+timedelta(minutes=15)).isoformat(),
            plan_row=row,accounts=[dict(profile=accounts[1].path,status='finished',completed_tasks=['team'])])
   app=S(schedule_job=job,active_config=cfg,profile=root/'1',batch_main_path=root/'1',
         shared=None,stop=threading.Event(),resources_path=root,events=queue.Queue(),log=lambda s:None)
   def group(manager,account,runner,key,fn):
    seen[account.id]=tuple(a.id for a in manager.by_id[account.id])
    return '本轮完成'
   for targets,expected in ((None,[('1','3'),('4','5','6')]),(('1','3','5','6'),[('1','3'),('5','6')])):
    if targets:job['retry_profiles']=[str(root/name) for name in targets]
    seen={}
    with patch('parallel_tasks.Coordinator.backend',lambda self,a,c:S(native_mode=True,validate=lambda:None)),patch(
          'group_tasks.GroupTasks.run',group),patch.object(Runner,'wait',lambda *args:None):
     reports,_=run_parallel(app,route,lambda:None)
    self.assertEqual(seen,{name:trio for trio in expected for name in trio})
    self.assertCountEqual([r['profile'] for r in reports],[a.path for a in accounts])

 def test_each_account_uses_own_preset(self):
  with tempfile.TemporaryDirectory() as folder:
   base=default_config();base['arena_teams']={'selected':0,'teams':['A']}
   account=S(path=folder)
   save_json(Path(folder)/'automation/settings.json',{'arena_teams':{'selected':1,'teams':['B','C']}})
   result=account_config(base,account,folder+'/source')
   self.assertEqual(result['arena_teams']['teams'],['B','C']);self.assertEqual(base['arena_teams']['teams'],['A'])
 def test_f8_does_not_restore_or_launch_remaining_actions(self):
  with tempfile.TemporaryDirectory() as folder:
   a=S(id='a',name='a',path=folder,target=1,runnable=True)
   config=default_config();config['tasks']['online_rewards']['enabled']=True
   stop=threading.Event();stop.set()
   def check():
    if stop.is_set():raise RuntimeError('F8')
   route=S(snapshot=lambda:[a],epoch=1,select=lambda a:self.fail('must not switch after F8'))
   app=S(schedule_job=None,active_config=config,profile=Path(folder),batch_main_path=Path(folder),shared=None,stop=stop,events=queue.Queue(),log=lambda s:None)
   results,returned=run_parallel(app,route,check)
   self.assertFalse(returned);self.assertEqual(results[0]['status'],'failed')

if __name__=='__main__':unittest.main()
