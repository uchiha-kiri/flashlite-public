from pathlib import Path
import subprocess,sys,json,time
from types import SimpleNamespace as NS
root=Path(__file__).resolve().parents[2];out=root/'build/native-daily'
sys.path.insert(0,str(root/'src/automation'))
from winbridge import SharedContext,U,K
from account_bridge import AccountBridge
from engine import Halt
cc=str(root/'tools/mingw/bin/gcc.exe')
subprocess.run([cc,'-D_WIN32_WINNT=0x0601','-std=gnu11','-static','-static-libgcc',str(out/'test_account_host.c'),'-o',str(out/'test_account_host.exe'),'-luser32'],check=True)
p=subprocess.Popen([str(out/'test_account_host.exe')],stdout=subprocess.PIPE,text=True,creationflags=subprocess.CREATE_NO_WINDOW)
shared=route=None;owner=0;rows=[]
try:
 name=p.stdout.readline().strip();shared=SharedContext(name);owner=shared.read().owner
 route=AccountBridge(shared,lambda:None);accounts=route.snapshot()
 assert [a.id for a in accounts]==['A','B'];rows.append('host roster layout')
 assert route.select(accounts[1]).id=='B' and str(shared.read().path).endswith('B');rows.append('acknowledged switch')
 assert route.select(accounts[0]).id=='A' and str(shared.read().path).endswith('A');rows.append('return main')
 assert route.request(2,'closed') is None;assert str(shared.read().path).endswith('A');rows.append('closed account never opens')
 # A queued command cancelled before dispatch must never select another view.
 data=route.data;ctx=shared.read();serial=data.request+1
 data.operation=2;data.id='B';data.target=ctx.target;data.revision=ctx.revision;data.tick=K.GetTickCount64();data.expected_epoch=route.epoch
 data.cancel=serial;data.request=serial;U.PostMessageW(owner,0x8000+110,0,0)
 deadline=time.monotonic()+2
 while data.response!=serial and time.monotonic()<deadline:time.sleep(.01)
 assert data.response==serial and data.result==5 and str(shared.read().path).endswith('A');rows.append('cancelled queued switch ignored')
 # Manual navigation advances a separate host epoch, even if the helper has
 # already read the new current-context revision.
 U.PostMessageW(owner,0x8000+111,0,0);time.sleep(.1)
 try:route.snapshot();raise AssertionError('stale epoch accepted')
 except Halt as e:assert e.code=='rotation_interrupted'
 assert str(shared.read().path).endswith('B');rows.append('manual switch aborts without restoring main')
 old=ctx;other=AccountBridge(shared,lambda:None,old)
 try:
  try:other.snapshot();raise AssertionError('countdown context accepted')
  except Halt as e:assert e.code=='rotation_interrupted'
 finally:other.close()
 rows.append('manual switch during countdown rejected')
 result={'passed':True,'checks':rows};(out/'account-host-verification.json').write_text(json.dumps(result,indent=2));print(json.dumps(result))
finally:
 if route:route.close()
 if shared:shared.close()
 if owner:U.PostMessageW(owner,0x10,0,0)
 try:p.wait(timeout=3)
 except subprocess.TimeoutExpired:p.terminate();p.wait(timeout=3)
