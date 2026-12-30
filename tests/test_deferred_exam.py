from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import patch
import sys,unittest,time
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src/automation'))
from engine import Runner,DeferredTask,Halt
from daily_native import run_native_daily
from workflows import default_config
from rotation import AccountRotation
from test_daily_native import Bridge
from test_account_rotation import Route

class DeferredExamTests(unittest.TestCase):
 def runner(self):
  cfg=default_config();cfg['_defer_exam']=True
  ctx=NS(target=1,revision=1,path='fixture')
  r=Runner(NS(shared=NS(read=lambda:ctx),validate=lambda:None,native_mode=True),None,cfg,lambda s:None,lambda *a:None)
  r.task='exam';r.wait=lambda s:r.check();return r
 def test_start_click_does_not_yield_until_game_acknowledges(self):
  r=self.runner();base=dict(version=1,code='ok',task='exam',running=True,phase='exam_sweeping')
  b=Bridge([dict(base,sweepRunning=False),dict(base,sweepRunning=True)])
  result=run_native_daily(r,'exam',lambda _:b)
  self.assertIsInstance(result,DeferredTask)
  self.assertEqual(b.ops,['daily_exam','daily_step','daily_stop'])
 def test_normal_single_run_waits_for_completion(self):
  r=self.runner();r.config['_defer_exam']=False
  b=Bridge([dict(version=1,code='ok',task='exam',running=True,phase='exam_sweeping',sweepRunning=True),dict(version=1,code='ok',task='exam',done=True,message='finished')])
  self.assertEqual(run_native_daily(r,'exam',lambda _:b),'finished')
  self.assertIsNotNone(r.deadline)
 def test_deferred_is_not_saved_as_daily_completion(self):
  r=self.runner();saved=[];r.daily_progress=NS(stamp=lambda:1,completed_today=lambda k:False,complete=lambda *a:saved.append(a))
  with patch('workflows.TASKS',{'ninja_exam':('exam',lambda _:DeferredTask('pending'))}):r.run({'ninja_exam':{'enabled':True}})
  self.assertEqual(r.deferred_tasks,['ninja_exam']);self.assertEqual(saved,[])
 def test_all_accounts_start_before_first_collection_and_preserve_results(self):
  accounts=[NS(id=n,name=n,path=n,runnable=True) for n in 'ABC'];route=Route(accounts);calls=[]
  def execute(a,s):
   calls.append('start'+a.name)
   return {'status':'pending','pending':['ninja_exam'],'tasks':{'home':'done','ninja_exam':'pending'}}
  def resume(a,t):
   calls.append('finish'+a.name);self.assertEqual(t,['ninja_exam'])
   return {'status':'finished','tasks':{'ninja_exam':'done'}}
  r=AccountRotation(route,lambda:None,execute,resume=resume);results=r.run('A')
  self.assertEqual(calls,['startA','startB','startC','finishA','finishB','finishC'])
  self.assertEqual(route.switches,['A','B','C','A','B','C','A'])
  self.assertTrue(all(x['tasks']=={'home':'done','ninja_exam':'done'} for x in results))
 def test_closed_pending_account_is_not_reopened(self):
  accounts=[NS(id=n,name=n,path=n,runnable=True) for n in 'AB'];route=Route(accounts);calls=[]
  def execute(a,s):
   if a.name=='B':route.accounts=route.accounts[1:]
   return {'status':'pending','pending':['ninja_exam']}
  r=AccountRotation(route,lambda:None,execute,resume=lambda a,t:(calls.append(a.name) or {'status':'finished'}))
  results=r.run('A');self.assertEqual(calls,['B']);self.assertEqual(results[0]['status'],'skipped');self.assertFalse(r.returned)
 def test_stop_during_start_pass_prevents_all_collections(self):
  accounts=[NS(id=n,name=n,path=n,runnable=True) for n in 'AB'];route=Route(accounts);stopped=[False]
  def check():
   if stopped[0]:raise Halt('stop')
  def execute(a,s):stopped[0]=True;return {'status':'pending','pending':['ninja_exam']}
  with self.assertRaises(Halt):AccountRotation(route,check,execute,resume=lambda *a:self.fail('resumed after stop')).run('A')
  self.assertEqual(route.switches,['A'])

if __name__=='__main__':unittest.main()
