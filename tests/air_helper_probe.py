"""Run the real daily IPC on synthetic profiles under --isolated-test only."""
import json
import sys
import threading
import traceback
from pathlib import Path
here=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(here/'src/automation'))
from account_bridge import AccountBridge
from native_bridge import NativeBridge
from parallel_tasks import Coordinator
from winbridge import SharedContext
out=here/'build/air-isolated/helper-result.json'
try:
    shared=SharedContext(sys.argv[sys.argv.index('--context')+1])
    route=AccountBridge(shared,lambda:None)
    accounts=route.snapshot()
    assert len(accounts)==2 and all('FlashLiteSharedPreviewTests-' in a.path for a in accounts)
    c=Coordinator(shared,route,threading.Event(),lambda:None)
    results=[]
    for a in accounts:
        backend=c.backend(a,{})
        bridge=NativeBridge(backend)
        try:
            state=bridge.request('daily_read',backend.validate)
            assert state.get('code')=='ok',state
            assert state.get('fixtureRenderMode')==('cpu' if a.id=='1'*32 else 'gpu'),state
            start=bridge.request('daily_exam',backend.validate)
            assert start.get('code')=='ok' and start.get('task')=='exam',start
            assert start.get('fixtureAccount')==state.get('fixtureAccount')
            results.append([a.id,state['fixtureAccount'],start['task']])
            bridge.request('daily_stop',backend.validate)
        finally:bridge.close()
    assert len({row[1] for row in results})==2
    out.write_text(json.dumps({'passed':True,'results':results}))
except Exception:
    out.write_text(json.dumps({'passed':False,'error':traceback.format_exc()}))
    raise

