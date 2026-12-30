"""Hidden, isolated PPAPI check: actual AVM2 guard and version-scoped resource override.
Does not contact the game or operate a user window. Not a live gameplay test.
"""
from pathlib import Path
import json,threading,subprocess,shutil,os,time,sys
from http.server import ThreadingHTTPServer,BaseHTTPRequestHandler
sys.path.append(str(Path(sys.base_prefix)/'Lib/site-packages'))
import psutil
root=Path(__file__).resolve().parents[2];out=Path(__file__).resolve().parent
payload=(out/'PlayerPlugin.patched.swf').read_bytes()
original=(root/'tools/inputs/player-visibility-research/PlayerPlugin.swf.original').read_bytes()
pinned='/NarutoBeta11.33Build304/flash/player/PlayerPlugin.swf'
def checksum(b):
 v=0
 for x in b:v=(v*33+x)&0xffffffff
 return v
cases=[pinned,pinned+'?v=1','/NarutoBeta11.34Build001/flash/player/PlayerPlugin.swf',
 '/flash/player/PlayerPlugin.swf',pinned+'/extra','/NarutoBeta11.33Build304/flash/npc/NpcPlugin.swf',
 '/NarutoBeta11.33Build304/assets/role/npc/scene/npcres/unchanged.swf',
 '/NarutoBeta11.33Build304/assets/battle/role/unchanged.swf']
html='''<!doctype html><title>Player guard isolated check</title>
<object id=m type="application/x-shockwave-flash" data="fixture.swf" width=320 height=220><param name=allowScriptAccess value=always><param name=wmode value=direct></object>
<script>
var pending={},rows=[],expected=EXPECTED,patched=PATCHED;
function probeResult(id,value){pending[id](value)}
function sleep(ms){return new Promise(function(r){setTimeout(r,ms)})}
function check(id){return new Promise(function(r){pending[id]=r;m.probeBytes(location.origin+id,id)})}
async function run(){
 var started=Date.now();while(typeof m.runGuardChecks!=='function'&&Date.now()-started<10000)await sleep(100);
 if(typeof m.runGuardChecks!=='function')throw Error('Flash fixture unavailable');
 var guard=m.runGuardChecks(patched);
 for(var id in expected){var value=await check(id);rows.push({id:id,value:value,passed:value.bytes===expected[id].bytes&&value.checksum===expected[id].checksum})}
 var report={guard:guard,resources:rows,passed:guard.passed&&rows.every(function(r){return r.passed})};
 await fetch('/result',{method:'POST',body:JSON.stringify(report)});
 console.log(report.passed?'FLASHLITE_ACCOUNT_TEST PASS':'FLASHLITE_ACCOUNT_TEST FAIL');
}
run().catch(function(e){fetch('/result',{method:'POST',body:JSON.stringify({error:String(e)})}).then(function(){console.log('FLASHLITE_ACCOUNT_TEST FAIL')})});
</script>'''
exe=root/'FlashLite.players-check.exe';assert not exe.exists()
def run(enabled):
 reports=[];network=[];expected={}
 for path in cases:
  data=payload if enabled and path.split('?')[0]==pinned else original
  expected[path]={'bytes':len(data),'checksum':checksum(data)}
 class Handler(BaseHTTPRequestHandler):
  def log_message(self,*a):pass
  def do_GET(self):
   network.append(self.path)
   if self.path=='/test.html':data=html.replace('EXPECTED',json.dumps(expected)).replace('PATCHED','true' if enabled else 'false').encode();kind='text/html'
   elif self.path=='/fixture.swf':data=(out/('PlayerGuardProbe.patched.swf' if enabled else 'PlayerGuardProbe.swf')).read_bytes();kind='application/x-shockwave-flash'
   elif self.path in cases:data=original;kind='application/octet-stream'
   else:self.send_error(404);return
   self.send_response(200);self.send_header('Content-Type',kind);self.send_header('Content-Length',str(len(data)));self.end_headers();self.wfile.write(data)
  def do_POST(self):
   if self.path!='/result':self.send_error(404);return
   reports.append(json.loads(self.rfile.read(min(int(self.headers['Content-Length']),100000))))
   self.send_response(200);self.end_headers();self.wfile.write(b'OK')
 server=ThreadingHTTPServer(('127.0.0.1',0),Handler);threading.Thread(target=server.serve_forever,daemon=True).start()
 group=str(time.time_ns())[:19];profile=Path(os.environ['LOCALAPPDATA'])/('FlashLite64TrialTests-'+group);profile.mkdir()
 (profile/'preferences.ini').write_text('[Player]\nNoOtherPlayers=%d\n'%enabled,encoding='utf8')
 si=subprocess.STARTUPINFO();si.dwFlags=subprocess.STARTF_USESHOWWINDOW;si.wShowWindow=0
 child=subprocess.Popen([str(exe),'--account-test','--isolated-test','--test-group='+group,'--url=http://127.0.0.1:%d/test.html'%server.server_port],cwd=root,startupinfo=si)
 try:child.wait(timeout=25)
 finally:
  if child.poll() is None:
   for p in psutil.Process(child.pid).children(recursive=True):
    try:p.terminate()
    except psutil.NoSuchProcess:pass
   child.terminate();child.wait(timeout=5)
  server.shutdown()
 log=profile/'battle-background.log'
 return {'enabled':enabled,'exit':child.returncode,'reports':reports,'network':network,'profile':str(profile),
         'log':log.read_text('utf8') if log.exists() else '',
         'passed':child.returncode==0 and bool(reports) and reports[-1].get('passed',False)}
results=[]
try:
 shutil.copy2(root/'build/FlashLite.no-other-players.exe',exe)
 for enabled in (1,0):
  result=run(enabled);results.append(result)
  print(json.dumps({'enabled':enabled,'passed':result['passed'],'reports':result['reports']},ensure_ascii=False),flush=True)
finally:
 (out/'verification.json').write_text(json.dumps(results,ensure_ascii=False,indent=2),encoding='utf8')
 if exe.exists():exe.unlink()
assert len(results)==2 and all(r['passed'] for r in results)
assert 'other_players_plugin_replace' in results[0]['log'] and 'other_players_plugin_replace' not in results[1]['log']
assert pinned not in results[0]['network'] and pinned in results[1]['network']
