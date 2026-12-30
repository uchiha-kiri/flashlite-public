import sys, unittest
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src/automation'))
from daily_native import run_native_daily
from engine import Runner, Halt
from workflows import default_config

class Bridge:
 def __init__(self,replies):self.replies=iter(replies);self.ops=[];self.closed=False
 def request(self,op,check,payload=None):
  check();self.ops.append((op,payload))
  return {} if op=='daily_stop' else next(self.replies)
 def close(self):self.closed=True

class WorshipRestartTests(unittest.TestCase):
 def runner(self):
  ctx=NS(target=1,revision=1,path='profile')
  r=Runner(NS(shared=NS(read=lambda:ctx),validate=lambda:None,native_mode=True),None,default_config(),lambda s:None,lambda *a:None)
  r.config['worship_teams']['teams'][0]=[{'sequence':i,'location':s} for i,s in enumerate((0,3,6,1))]
  r.task='斗祭';r.wait=lambda n:r.check();return r
 def test_expired_lock_recovered_then_waits_existing_battle(self):
  r=self.runner();b=Bridge([dict(code='already_running',task='worship'),dict(code='ok'),
   dict(code='already_in_battle'),dict(code='already_in_battle'),dict(code='ok',version=1,task='worship',done=True,message='done')])
  self.assertEqual(run_native_daily(r,'worship',lambda _:b),'done')
  self.assertEqual([o for o,p in b.ops],['daily_worship_team']*2+['daily_worship']*3+['daily_stop'])
  self.assertEqual(b.ops[0][1],'0:0,1:3,2:6,3:1');self.assertTrue(b.closed)
 def test_other_active_task_never_forced_to_stop(self):
  r=self.runner();b=Bridge([dict(code='already_running',task='home')])
  with self.assertRaises(Halt):run_native_daily(r,'worship',lambda _:b)
  self.assertEqual([o for o,p in b.ops],['daily_worship_team'])
 def test_field_recovers_own_session_and_uses_own_team(self):
  r=self.runner();r.config['worship_field_teams']['teams'][0]=[{'sequence':i+4,'location':s} for i,s in enumerate((0,3,6,1))]
  b=Bridge([dict(code='already_running',task='worship_field'),dict(code='ok'),dict(code='already_in_battle'),dict(code='ok',version=1,task='worship_field',done=True,message='done')])
  self.assertEqual(run_native_daily(r,'worship_field',lambda _:b),'done')
  self.assertEqual([o for o,p in b.ops],['daily_worship_field_team']*2+['daily_worship_field']*2+['daily_stop'])
  self.assertEqual(b.ops[0][1],'4:0,5:3,6:6,7:1')
 def test_cancel_while_waiting_lease_does_not_clear_other_session(self):
  r=self.runner();b=Bridge([dict(code='already_running',task='worship')])
  def cancel(n):raise Halt('cancel','cancelled')
  r.wait=cancel
  with self.assertRaises(Halt):run_native_daily(r,'worship',lambda _:b)
  self.assertEqual([o for o,p in b.ops],['daily_worship_team'])
 def test_window_revision_change_records_specific_fields(self):
  from winbridge import Backend
  old=NS(target=1,target_pid=2,revision=3,path='same',owner=4)
  new=NS(target=1,target_pid=2,revision=4,path='same',owner=4)
  b=Backend(NS(read=lambda:old),{})
  b.shared=NS(read=lambda:new)
  with patch('winbridge.U.IsIconic',return_value=1):
   with self.assertRaises(Halt) as caught:b.validate()
  self.assertIn('运行环境已重置',str(caught.exception))
  self.assertTrue(caught.exception.details['owner_minimized'])
  self.assertEqual(caught.exception.details['changed_fields'],['revision'])
  self.assertNotIn('path',caught.exception.details['before'])

if __name__=='__main__':unittest.main()
