"""Two hidden local workers address different accounts through production IPC."""
import sys,subprocess,threading,time,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src/automation'))
from winbridge import SharedContext,U
from account_bridge import AccountBridge
from parallel_tasks import Coordinator,BoundBridge
from engine import Halt
from dataclasses import replace
root=Path(__file__).resolve().parents[1]
host=subprocess.Popen([str(root/'build/native-daily/parallel-host.exe')],stdout=subprocess.PIPE,text=True,creationflags=subprocess.CREATE_NO_WINDOW)
shared=None;route=None
try:
 name=host.stdout.readline().strip();assert name.startswith('Local\\')
 shared=SharedContext(name);route=AccountBridge(shared,lambda:None);accounts=route.snapshot()
 coordinator=Coordinator(shared,route,threading.Event(),lambda:None)
 before=shared.read();barrier=threading.Barrier(2);answers=[];errors=[]
 def worker(index):
  bridge=None
  try:
   backend=coordinator.backend(accounts[index],{});bridge=BoundBridge(backend)
   barrier.wait(3)
   for _ in range(8):
    reply=bridge.request('daily_read',backend.validate);assert reply['account']==index
    answers.append(index);time.sleep(.02)
  except Exception as error:errors.append(repr(error))
  finally:
   if bridge:bridge.close()
 threads=[threading.Thread(target=worker,args=(i,)) for i in range(2)]
 for t in threads:t.start()
 for t in threads:t.join(10)
 assert not any(t.is_alive() for t in threads) and not errors,errors
 assert answers.count(0)==answers.count(1)==8 and len(set(answers[:8]))==2,answers
 after=shared.read();assert (after.target,after.path,after.revision)==(before.target,before.path,before.revision)
 # Unknown targets and stale epochs must never route an action.
 invalid=coordinator.backend(replace(accounts[1],target=0),{});invalid_bridge=BoundBridge(invalid)
 assert invalid_bridge.request('daily_read',lambda:None)['code']=='target_closed'
 invalid_bridge.close()
 backend=coordinator.backend(accounts[1],{});bridge=BoundBridge(backend)
 U.PostMessageW(before.owner,0x8000+120,0,0);time.sleep(.1)
 reply=bridge.request('daily_read',lambda:None);assert reply['code']=='account_epoch_changed',reply
 bridge.close()
 print(json.dumps(dict(passed=True,requests=len(answers),independent_accounts=True,no_tab_switch=True,stale_epoch_rejected=True)))
finally:
 if shared:
  try:U.PostMessageW(shared.read().owner,0x10,0,0)
  except Exception:pass
 if route:route.close()
 if shared:shared.close()
 try:host.wait(5)
 except subprocess.TimeoutExpired:host.kill();host.wait()
