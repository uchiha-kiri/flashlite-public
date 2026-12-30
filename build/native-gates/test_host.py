from pathlib import Path
import subprocess,sys,json
root=Path(__file__).resolve().parents[2];out=Path(__file__).resolve().parent
sys.path.insert(0,str(root/'src/automation'))
from types import SimpleNamespace
from winbridge import SharedContext,U
from native_bridge import NativeBridge
compiler=root/'tools/mingw/bin/gcc.exe'
subprocess.run([str(compiler),'-D_WIN32_WINNT=0x0601','-std=gnu11','-static','-static-libgcc','-I'+str(root/'vendor/cef'),str(out/'test_host.c'),'-o',str(out/'test_host.exe'),'-luser32'],check=True)
p=subprocess.Popen([str(out/'test_host.exe')],stdout=subprocess.PIPE,text=True)
shared=bridge=None;owner=0
try:
 name=p.stdout.readline().strip();shared=SharedContext(name);ctx=shared.read();owner=ctx.owner
 bridge=NativeBridge(SimpleNamespace(shared=shared));rows=[]
 for op in ('read','open','auto_sell','summon','merge'):
  r=bridge.request(op,lambda:None);assert r.get('hostScript'),r;rows.append(op)
 bridge.backend.shared=SimpleNamespace(name=name,read=lambda:SimpleNamespace(owner=ctx.owner,target=ctx.target,revision=18))
 r=bridge.request('summon',lambda:None);assert r['code']=='context_changed',r
 print(json.dumps({'passed':True,'operations':rows,'wrong_revision_blocked':True}))
finally:
 if bridge:bridge.close()
 if shared:shared.close()
 if owner:U.PostMessageW(owner,0x10,0,0)
 try:p.wait(timeout=3)
 except subprocess.TimeoutExpired:p.terminate();p.wait(timeout=3)
