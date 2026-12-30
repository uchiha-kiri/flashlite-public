import sys,unittest,tempfile,json
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src/automation'))
from daily_native import run_native_daily,queue_uses_only_native,task_uses_native
from engine import Runner,Halt
from workflows import TASKS,default_config
from task_status import daily_step_text

class Bridge:
 def __init__(self,states):self.states=iter(states);self.ops=[];self.closed=False
 def request(self,op,check):
  check();self.ops.append(op)
  if op=='daily_stop':return {}
  result=next(self.states)
  if isinstance(result,Exception):raise result
  return result
 def close(self):self.closed=True

class NativeDailyTests(unittest.TestCase):
 def test_survival_stall_uses_round_progress_and_resumes_only_via_reconnect(self):
  running=dict(version=1,code='ok',task='survival',running=True,phase='battle',battles=0)
  for moving in (False,True):
   r,_=self.runner();clock=[0]
   r.wait=lambda _:clock.__setitem__(0,clock[0]+60)
   states=[dict(running,info={'battleProgress':str(i if moving else 1)}) for i in range(5)]
   states.append(dict(running,running=False,done=True,message='done'))
   b=Bridge(states)
   with patch('daily_native.time.monotonic',side_effect=lambda:clock[0]):
    if moving:self.assertEqual(run_native_daily(r,'survival',lambda _:b),'done')
    else:
     with self.assertRaises(Halt) as failure:run_native_daily(r,'survival',lambda _:b)
     self.assertEqual(failure.exception.code,'survival_stalled')
   self.assertEqual(b.ops.count('daily_survival'),1)
   self.assertTrue(b.closed)
 def test_guild_beast_stall_uses_round_progress_and_resumes_only_via_reconnect(self):
  running=dict(version=1,code='ok',task='guild_beast',running=True,phase='battle',battles=0)
  for moving in (False,True):
   r,_=self.runner();clock=[0]
   r.wait=lambda _:clock.__setitem__(0,clock[0]+60)
   states=[dict(running,info={'battleProgress':str(i if moving else 1)}) for i in range(5)]
   states.append(dict(running,running=False,done=True,message='done'))
   b=Bridge(states)
   with patch('daily_native.time.monotonic',side_effect=lambda:clock[0]):
    if moving:self.assertEqual(run_native_daily(r,'guild_beast',lambda _:b),'done')
    else:
     with self.assertRaises(Halt) as failure:run_native_daily(r,'guild_beast',lambda _:b)
     self.assertEqual(failure.exception.code,'beast_stalled')
   self.assertEqual(b.ops.count('daily_guild_beast'),1)
   self.assertTrue(b.closed)
 def test_survival_native_timeout_enters_recovery_but_other_stops_do_not(self):
  for task,message,code in [('survival','等待游戏状态超时：battle waiting','survival_stalled'),('survival','已手动停止','native_daily_stopped'),('rank','等待游戏状态超时：battle waiting','native_daily_stopped')]:
   r,_=self.runner();b=Bridge([dict(version=1,code='ok',task=task,running=False,done=False,phase='stopped',message=message)])
   with self.assertRaises(Halt) as failure:run_native_daily(r,task,lambda _:b)
   self.assertEqual(failure.exception.code,code)
 def test_online_reward_ignores_local_daily_receipt_and_stays_native(self):
  r,ctx=self.runner();calls=[]
  r.daily_progress=NS(completed_today=lambda k:True,stamp=lambda:None,complete=lambda *a:None)
  with patch.dict(TASKS,{'online_rewards':('每日在线礼包',lambda r:calls.append(r.backend.native_mode))},clear=True):
   r.run({'online_rewards':{'enabled':True}})
  self.assertEqual(calls,[True])
 def test_retired_slot_preserves_operation_numbers(self):
  import re
  from native_bridge import OPS
  source=(Path(__file__).resolve().parents[1]/'src/automation.c').read_text('utf8')
  table=source.split('static const wchar_t *ops[]={',1)[1].split('};',1)[0]
  operations=re.findall(r'L"([^"]*)"',table)
  self.assertEqual(operations[OPS['retired_39']],'retired_39')
  self.assertEqual(operations[OPS['daily_escort_reload']],'')  # Handled by the host.
  self.assertEqual(operations[OPS['daily_survival_reload']],'')
  self.assertEqual(operations[OPS['daily_market_reload']],'')
  self.assertEqual(operations[OPS['daily_plenty']],'begin_plenty')
  self.assertEqual(len(operations),max(OPS.values())+1)
  self.assertTrue(queue_uses_only_native({'tasks':{'online_rewards':{'enabled':True}}}))
 def runner(self):
  ctx=NS(target=1,revision=1,path='profile')
  b=NS(shared=NS(read=lambda:ctx),validate=lambda:None,native_mode=True)
  r=Runner(b,None,default_config(),lambda s:None,lambda *a:None);r.task='fixture';r.wait=lambda n:r.check()
  return r,ctx
 def test_chase_route_only_boosts_movement_once_and_restores_before_target(self):
  import activity_speed
  r,ctx=self.runner()
  state=dict(version=1,code="ok",task="weekend_dharma",running=True,phase="week_chase_map")
  done=dict(state,phase="done",done=True,running=False,message="done")
  for abort in (False,True):
   b=Bridge([state,state,Halt("stop","cancelled") if abort else dict(state,phase="week_chase_target"),done])
   writes=[];speed=[100]
   def send(hwnd,op,value=0):
    self.assertEqual(hwnd,ctx.target)
    old=speed[0]
    if op==26:writes.append((len(b.ops),value));speed[0]=value
    return old
   cls=activity_speed.ChaseTravelSpeed
   with patch.object(activity_speed,"ChaseTravelSpeed",side_effect=lambda r,c:cls(r,c,send)):
    if abort:
     with self.assertRaises(Halt):run_native_daily(r,"weekend_dharma",lambda _:b)
    else:self.assertEqual(run_native_daily(r,"weekend_dharma",lambda _:b),"done")
   self.assertEqual(writes,[(1,500),(3,100)])
   self.assertTrue(b.closed)
 def test_chase_speed_respects_manual_changes_and_other_accounts(self):
  from activity_speed import ChaseTravelSpeed
  for speed,change,expected in [(50,None,[500,50]),(500,None,[]),(1000,None,[]),(2000,None,[]),(100,1000,[500]),(100,"switch",[500]),(100,"unavailable",[])]:
   r,ctx=self.runner()
   writes=[];current=[speed]
   def send(hwnd,op,value=0):
    if change=="unavailable":raise OSError("unavailable")
    self.assertEqual(hwnd,1)
    old=current[0]
    if op==26:writes.append(value);current[0]=value
    return old
   control=ChaseTravelSpeed(r,NS(**vars(ctx)),send)
   control.update(True)
   if change=="switch":ctx.target=2
   elif isinstance(change,int):current[0]=change
   control.update(True);control.update(False);control.update(False)
   self.assertEqual(writes,expected)
 def test_preflight_retries_only_when_task_not_started(self):
  r,ctx=self.runner();b=Bridge([dict(version=1,code='cleanup_pending',message='closing'),dict(version=1,code='ok',task='potion',running=False,done=True,message='done')])
  self.assertEqual(run_native_daily(r,'potion',lambda _:b),'done')
  self.assertEqual(b.ops,['daily_potion','daily_potion','daily_stop'])
 def test_disconnect_popup_not_retried_or_approved(self):
  r,ctx=self.runner();b=Bridge([dict(version=1,code='unrelated_dialog',message='disconnect')])
  with self.assertRaises(Halt):run_native_daily(r,'potion',lambda _:b)
  self.assertEqual(b.ops.count('daily_potion'),1)
 def test_resume_waits_battle_then_actively_cleans_before_start(self):
  r,ctx=self.runner();r.config['_continue']=True
  b=Bridge([dict(version=1,code='already_in_battle'),dict(version=1,code='cleanup_pending'),dict(version=1,code='ok',task='rank',done=True,running=False,message='done')])
  self.assertEqual(run_native_daily(r,'rank',lambda _:b),'done')
  self.assertEqual(b.ops.count('daily_rank'),3)
 def test_resume_waits_only_same_task_lease(self):
  r,ctx=self.runner();r.config['_continue']=True
  b=Bridge([dict(version=1,code='already_running',task='rank'),dict(version=1,code='ok',task='rank',done=True,running=False,message='done')])
  self.assertEqual(run_native_daily(r,'rank',lambda _:b),'done')
  b=Bridge([dict(version=1,code='already_running',task='home')])
  with self.assertRaises(Halt):run_native_daily(r,'rank',lambda _:b)
  self.assertEqual(b.ops,['daily_rank'])
 def test_guild_mode_persists_through_preflight_and_shortage_is_pending(self):
  from engine import PendingTask
  for full,op in [(False,'daily_guild'),(True,'daily_guild_full')]:
   with self.subTest(full=full):
    r,_=self.runner()
    self.assertFalse(r.config['guild_full_donation'])
    r.config['guild_full_donation']=full
    b=Bridge([dict(version=1,code='cleanup_pending'),dict(version=1,code='ok',task='guild',done=True,running=False,info={'guildPending':True},message='short')])
    self.assertIsInstance(run_native_daily(r,'guild',lambda _:b),PendingTask)
    self.assertEqual(b.ops,[op,op,'daily_stop'])
 def test_no_mouse_completion_requires_done(self):
  r,ctx=self.runner();b=Bridge([dict(version=1,code='ok',task='potion',running=True),dict(version=1,code='ok',task='potion',running=False,done=True,message='confirmed')])
  self.assertEqual(run_native_daily(r,'potion',lambda _:b),'confirmed');self.assertEqual(b.ops,['daily_potion','daily_step','daily_stop']);self.assertTrue(b.closed)
 def test_uncertain_action_never_retried(self):
  r,ctx=self.runner();b=Bridge([dict(version=1,code='ok',task='market',running=True),Halt('timeout','native_timeout')])
  with self.assertRaises(Halt):run_native_daily(r,'market',lambda _:b)
  self.assertEqual(b.ops.count('daily_market'),1);self.assertEqual(b.ops.count('daily_step'),1)
 def test_mismatch_does_not_mark_success(self):
  r,ctx=self.runner();b=Bridge([dict(version=1,code='ok',task='market',running=False,done=False,message='balance changed')])
  with self.assertRaises(Halt):run_native_daily(r,'market',lambda _:b)
 def test_tab_switch_cleanup_never_targets_new_account(self):
  r,ctx=self.runner();b=Bridge([dict(version=1,code='ok',task='potion',running=True)])
  def changed(n):r.backend.shared.read=lambda:NS(target=2,revision=2,path='other');raise Halt('switched')
  r.wait=changed
  with self.assertRaises(Halt):run_native_daily(r,'potion',lambda _:b)
  self.assertNotIn('daily_stop',b.ops)
 def test_native_queue_gap_stays_native_when_unfocused(self):
  r,ctx=self.runner();calls=[]
  def validate():
   if not r.backend.native_mode:raise Halt('focus_lost')
  r.backend.validate=validate
  selected={k:{'enabled':True} for k in ('spacetime_potion','ninja_exam','infinite_illusion')}
  replacements={k:(k,lambda r,k=k:calls.append(k)) for k in selected}
  with patch.dict(TASKS,replacements,clear=True):r.run(selected)
  self.assertEqual(calls,list(selected))
 def test_market_is_not_once_per_day(self):
  r,ctx=self.runner();calls=[];r.daily_progress=NS(completed_today=lambda k:True,stamp=lambda:None,complete=lambda *a:self.fail('market must not mark whole day complete'))
  with patch.dict(TASKS,{'black_market':('black',lambda r:calls.append('buy'))},clear=True):r.run({'black_market':{'enabled':True}})
  self.assertEqual(calls,['buy'])
 def test_all_tasks_ignore_legacy_local_completion_for_eligibility(self):
  r,ctx=self.runner();calls=[];keys=list(TASKS)
  r.config['skip_completed_daily']=True
  def forbidden(key):self.fail('local history must not decide eligibility: '+key)
  r.daily_progress=NS(completed_today=forbidden,stamp=lambda:None,complete=lambda *a:None)
  replacements={k:(k,lambda r,k=k:calls.append(k)) for k in keys}
  with patch.dict(TASKS,replacements,clear=True):
   r.run({k:{'enabled':True} for k in keys})
   r.run({k:{'enabled':True} for k in keys})
  self.assertEqual(calls,keys+keys)
 def test_focus_policy_handles_mixed_queue(self):
  c=default_config();c['tasks']['ninja_exam']['enabled']=True;self.assertTrue(queue_uses_only_native(c))
  c['tasks']['quiz']['enabled']=True;self.assertTrue(queue_uses_only_native(c));self.assertTrue(task_uses_native(c,'black_market'))
 def test_old_visual_flags_are_ignored_for_all_tasks(self):
  c=default_config();c.update(daily_native=False,gates_native=False)
  for key in TASKS:
   c['tasks'][key]['enabled']=True
   self.assertTrue(task_uses_native(c,key))
  self.assertTrue(queue_uses_only_native(c))
 def test_repeats_wait_for_authoritative_done_and_exhaustion_stops(self):
  r,ctx=self.runner();b=Bridge([dict(version=1,code='ok',task='rank',done=True),dict(version=1,code='ok',task='rank',done=True,exhausted=True)])
  run_native_daily(r,'rank',lambda _:b,until_exhausted=True)
  self.assertEqual(b.ops.count('daily_rank'),2)
 def test_remaining_game_attempts_override_legacy_limits_for_repeat_tasks(self):
  for task in ('team','strong','rank','spacetime'):
   with self.subTest(task=task):
    r,ctx=self.runner()
    states=[]
    for remaining in range(7,0,-1):
     states.extend([dict(version=1,code='ok',task=task,running=True,info={'remaining':remaining}),
                    dict(version=1,code='ok',task=task,done=True)])
    states.append(dict(version=1,code='ok',task=task,done=True,exhausted=True,message='exhausted'))
    b=Bridge(states)
    # Legacy counts must neither limit work nor reject an otherwise valid queue.
    with patch('native_bridge.NativeBridge',return_value=b):
     r.run({task:{'enabled':True,'count':'obsolete'}})
    self.assertEqual(b.ops.count('daily_'+task),8)
    self.assertEqual(b.ops.count('daily_step'),7)
    self.assertEqual(b.ops[-1],'daily_stop')
 def test_exhausted_task_does_not_start_a_battle(self):
  r,ctx=self.runner();b=Bridge([dict(version=1,code='ok',task='team',done=True,exhausted=True)])
  run_native_daily(r,'team',lambda _:b,until_exhausted=True)
  self.assertEqual(b.ops,['daily_team','daily_stop'])
 def test_closed_team_continues_queue_without_retry(self):
  r,ctx=self.runner();updates=[];r.progress=lambda key,text:updates.append((key,text))
  reason='组队副本当前时段未开放，已跳过，继续后续任务'
  b=Bridge([dict(version=1,code='ok',task='team',done=True,exhausted=True,message=reason),
            dict(version=1,code='ok',task='strong',done=True,exhausted=True,message='强者完成')])
  with patch('native_bridge.NativeBridge',return_value=b):
   r.run({key:{'enabled':True} for key in ('team','strong')})
  self.assertEqual(b.ops,['daily_team','daily_stop','daily_strong','daily_stop'])
  self.assertIn(('team',reason),updates)
  self.assertEqual(updates[-1],('strong','强者完成'))
 def test_live_step_updates_include_wait_reason_and_final_result(self):
  r,ctx=self.runner();updates=[];r.progress=lambda key,text:updates.append((key,text))
  waiting=dict(version=1,code='ok',task='wanted',running=True,phase='wanted_running',blockedBy='waiting_wanted_start')
  b=Bridge([dict(version=1,code='ok',task='wanted',running=True,phase='opening'),
            waiting,waiting,dict(version=1,code='ok',task='wanted',done=True,message='通缉完成')])
  with patch('native_bridge.NativeBridge',return_value=b):r.run({'wanted':{'enabled':True}})
  self.assertIn(('wanted','正在打开任务界面'),updates)
  self.assertEqual(updates.count(('wanted','自动通缉进行中 · 等待自动通缉开始')),1)
  self.assertEqual(updates[-1],('wanted','通缉完成'))
  self.assertEqual(b.ops,['daily_wanted','daily_step','daily_step','daily_step','daily_stop'])
 def test_progress_unknown_blocker_is_not_a_fake_completion(self):
  text=daily_step_text(dict(phase='future_phase',blockedBy='future_wait:internal.class'))
  self.assertIn('等待游戏状态返回',text)
  self.assertNotIn('已完成',text);self.assertNotIn('internal.class',text)
  self.assertEqual(daily_step_text(dict(phase='stopped',message='点券不足')), '点券不足')
 def test_repeat_loop_obeys_stop_and_queue_deadline(self):
  for reason in ('cancelled','queue_timeout'):
   with self.subTest(reason=reason):
    r,ctx=self.runner();b=Bridge([dict(version=1,code='ok',task='rank',done=True)])
    def stop_during_gap(n):
     if reason=='cancelled':r.stop.set()
     else:r.deadline=0
     r.check()
    r.wait=stop_during_gap
    with self.assertRaises(Halt) as error:run_native_daily(r,'rank',lambda _:b,until_exhausted=True)
    self.assertEqual(error.exception.code,reason)
    self.assertEqual(b.ops,['daily_rank','daily_stop'])
 def test_quiz_uses_game_question_and_sends_only_selected_index(self):
  r,ctx=self.runner()
  with tempfile.TemporaryDirectory() as folder:
   r.resources=Path(folder);(r.resources/'quiz_db.json').write_text(json.dumps({'鸣人的梦想是什么':{'answer':'火影'}}),encoding='utf8')
   b=Bridge([dict(version=1,code='ok',task='quiz',running=True,phase='quiz_answer',info={'question':'鸣人的梦想是什么？','options':['医生','火影','商人','厨师']}),dict(version=1,code='ok',task='quiz',done=True)])
   run_native_daily(r,'quiz',lambda _:b)
   self.assertEqual(b.ops,['daily_quiz','daily_answer_1','daily_stop'])
 def test_uncertain_quiz_data_does_not_submit(self):
  r,ctx=self.runner()
  with tempfile.TemporaryDirectory() as folder:
   r.resources=Path(folder);(r.resources/'quiz_db.json').write_text('{}',encoding='utf8')
   b=Bridge([dict(version=1,code='ok',task='quiz',running=True,phase='quiz_answer',info={'question':'题目','options':None})])
   with self.assertRaises(Halt):run_native_daily(r,'quiz',lambda _:b)
   self.assertEqual(b.ops,['daily_quiz','daily_stop'])

if __name__=='__main__':unittest.main()
