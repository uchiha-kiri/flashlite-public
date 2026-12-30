from pathlib import Path
import subprocess,sys,json
from types import SimpleNamespace as NS
out=Path(__file__).resolve().parent;root=out.parents[1]
sys.path.insert(0,str(root/'src/automation'))
from winbridge import SharedContext,U
from native_bridge import NativeBridge,OPS
cc=str(root/'tools/mingw/bin/gcc.exe')
subprocess.run([cc,'-D_WIN32_WINNT=0x0601','-std=gnu11','-static','-static-libgcc','-I'+str(root/'vendor/cef'),str(out/'test_host.c'),'-o',str(out/'test_host.exe'),'-luser32'],check=True)
p=subprocess.Popen([str(out/'test_host.exe')],stdout=subprocess.PIPE,text=True,creationflags=subprocess.CREATE_NO_WINDOW)
shared=bridge=None;owner=0
try:
 name=p.stdout.readline().strip();shared=SharedContext(name);ctx=shared.read();owner=ctx.owner
 bridge=NativeBridge(NS(shared=shared));rows=[]
 for op in OPS:
  r=bridge.request(op,lambda:None);assert r['code']=='ok' and r['daily']==op.startswith('daily_'),(op,r);rows.append(op)
 bridge.backend.shared=NS(name=name,read=lambda:NS(owner=ctx.owner,target=ctx.target,revision=18))
 r=bridge.request('daily_market',lambda:None);assert r['code']=='context_changed',r
 result={'passed':True,'operations':rows,'wrong_revision_blocked':True}
 (out/'host-verification.json').write_text(json.dumps(result,indent=2));print(json.dumps(result))
finally:
 if bridge:bridge.close()
 if shared:shared.close()
 if owner:U.PostMessageW(owner,0x10,0,0)
 try:p.wait(timeout=3)
 except subprocess.TimeoutExpired:p.terminate();p.wait(timeout=3)
