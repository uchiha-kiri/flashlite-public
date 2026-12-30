"""Hidden Flash scene-graph fixture; never visits or operates the live game."""
from pathlib import Path
import argparse, json, os, shutil, subprocess, sys, threading, time
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
root=Path(__file__).resolve().parents[2];out=Path(__file__).resolve().parent
parser=argparse.ArgumentParser();parser.add_argument('--cross-domain',action='store_true');parser.add_argument('--game-domains',action='store_true');parser.add_argument('--report',type=Path);parser.add_argument('--executable',type=Path);parser.add_argument('--host-pulse-only',action='store_true');parser.add_argument('--bridge-source',type=Path);options=parser.parse_args()
java=root/'tools/jdk/bin'
imports=root/'tools/asc';lib=root/'tools/ffdec'
args=[str(java/'java.exe'),'-jar',str(imports/'asc.jar'),'-AS3']
for p in sorted(imports.glob('playerglobal*.abc'),key=lambda p:int(p.stem[12:])):args+=['-import',p.name]
args+=['-swf','NativeGatesProbe,320,220,30',str(out/'NativeGatesProbe.as')]
r=subprocess.run(args,cwd=imports,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,check=True)
(out/'compile-probe.log').write_bytes(r.stdout)
assert b'bytes written' in r.stdout,r.stdout.decode(errors='replace')
cp=str(out)+';'+str(lib/'ffdec.jar')+';'+str(lib/'lib/*')
bridge=out/'GatesBridge.swf'
if options.host_pulse_only:
 fixture_dir=out/'host-pulse-fixture';fixture_dir.mkdir(exist_ok=True)
 source=(options.bridge_source or out/'GatesBridge.as').read_text(encoding='utf8')
 assert source.count('autoTimer.start();')==1
 source=source.replace('autoTimer.start();','')
 source=source.replace('if(operation=="pulse"){','if(operation=="pulse"){var fault:Class=getDefinitionByName("fixture.PulseFault") as Class;if(fault["remaining"]>0){fault["remaining"]--;throw new Error("fixture temporary callback failure");}')
 (fixture_dir/'GatesBridge.as').write_text(source,encoding='utf8')
 compile_args=args[:-3]+['-swf','flashlite.GatesBridge,1,1,1',str(fixture_dir/'GatesBridge.as')]
 compiled=subprocess.run(compile_args,cwd=imports,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,check=True)
 assert b'bytes written' in compiled.stdout,compiled.stdout.decode(errors='replace')
 bridge=fixture_dir/'GatesBridge.swf'
subprocess.run([str(java/'java.exe'),'-Djava.awt.headless=true','-cp',cp,'PatchGates',str(out/'NativeGatesProbe.swf'),str(bridge),str(out/'NativeGatesProbe.patched.swf'),'fixture'],check=True)
html=r'''<!doctype html><meta charset=utf-8>
<object id=m type="application/x-shockwave-flash" data="/fixture.swf" width=320 height=220><param name=allowScriptAccess value=always><param name=wmode value=window></object><script>
function sleep(ms){return new Promise(function(r){setTimeout(r,ms)})}
async function run(){
 var t=Date.now();while(typeof m.__flashliteGatesV1!=='function'&&Date.now()-t<12000)await sleep(100);
 var rows=[],id=0;function call(op,serial){return m.__flashliteGatesV1(serial||String(++id),op)}
 function test(name,value){rows.push({name:name,passed:!!value});if(!value)throw new Error(name)}
 var r=call('read');test('attached and live model',r.open&&r.version===1&&r.npcs[0]===3&&r.occupied===2&&!r.busy);
 test('auto-sell required',call('summon').code==='auto_sell_off');
 test('auto-sell event',call('auto_sell').autoSell);
 r=call('summon','first-action');test('summon through transparent hit area',r.code==='sent'&&r.busy);
 test('serial replay deduplication',call('summon','first-action').code==='sent'&&m.fixtureStep('stats').summons===1);
 test('busy prevents second summon',call('summon').code==='busy'&&m.fixtureStep('stats').summons===1);
 test('selected NPC',m.fixtureStep('stats').clicked===3);
 m.fixtureStep('toggle_auto');test('native auto refuses a busy panel',!call('read').autoRunning&&m.fixtureStep('stats').originalAutoCalls===0);
 m.fixtureStep('summon_reply');r=call('read');test('response hook and idle',r.replies===1&&!r.busy&&!r.error);
 m.fixtureStep('cover');test('modal overlay blocks action',call('summon').code==='covered');m.fixtureStep('uncover');
 if(!BASELINE){m.fixtureStep('modal_state',1);test('modal manager blocks without rendered hit geometry',call('summon').code==='covered');m.fixtureStep('modal_state',0);}
 if(!BASELINE){
  m.fixtureStep('loading_state',1);test('active loading object blocks action',call('summon').code==='covered');m.fixtureStep('loading_state',0);
  m.fixtureStep('layer_state',4);m.fixtureStep('modal_state',1);test('registered error dialog still blocks on system_error layer',call('summon').code==='covered');m.fixtureStep('modal_state',0);
 }
 test('merge original event',call('merge').code==='sent'&&m.fixtureStep('stats').merges===1);
 m.fixtureStep('layer_state',0);
 test('automatic merge confirms exact dialog once',m.fixtureStep('stats').dialogs===0&&call('read').mergeConfirmations===1);
 m.fixtureStep('merge_reply');test('merge reply hook',call('read').replies===2);
 m.fixtureStep('manual_merge');test('manual merge still asks',m.fixtureStep('stats').dialogs===1&&m.fixtureStep('stats').merges===1);
 m.fixtureStep('fill',2);m.fixtureStep('wrong_merge_dialog',1);
 test('unrelated prompt not confirmed',call('merge').code==='merge_confirmation_or_noop'&&m.fixtureStep('stats').merges===1&&m.fixtureStep('stats').dialogs===2);
 m.fixtureStep('wrong_merge_dialog',0);
 m.fixtureStep('fill',20);test('full bag blocks summon',call('summon').code==='full');
 m.fixtureStep('fill',1);test('empty merge no-op',call('merge').code==='nothing_to_merge');
 var b=m.fixtureStep('stats');
 test('original auto button visible in original position and size, no overlay',b.nativeButton&&!b.overlay);
 await sleep(1600);
 m.fixtureStep('auto_hidden',1);m.fixtureStep('toggle_auto');test('hidden auto refuses start',!call('read').autoRunning);m.fixtureStep('auto_hidden',0);
 m.fixtureStep('modal_state',1);m.fixtureStep('toggle_auto');test('modal blocks auto start',!call('read').autoRunning);m.fixtureStep('modal_state',0);
 m.fixtureStep('focus_shield');m.fixtureStep('layer_state',4);m.fixtureStep('blur');if(!BASELINE&&HOST_PULSE_ONLY)m.fixtureStep('pulse_error',1);
 b=m.fixtureStep('click_child');test('child click routed to native auto exactly once',call('read').autoRunning&&b.originalAutoCalls===0);
 test('active tooltip on intact native control',b.nativeButton&&!b.overlay&&b.tipText.indexOf('F8')>=0);
 test('helper cannot double-drive',call('summon').code==='in_game_auto_running');
 var startMerge=m.fixtureStep('stats').merges,deadline=Date.now()+12000;
 while(Date.now()<deadline){
  r=call('read');if(r.autoCount>=21)break;
  var f=m.fixtureStep('stats');if(f.pending)m.fixtureStep(f.pending==='summon'?'summon_reply':'merge_reply');
  await sleep(50);
 }
 test('in-game continuous loop',r.autoRunning&&r.autoCount>=21);
 test('system_error Sprite and deactivation do not block automation',r.autoRunning&&r.autoCount>=21);m.fixtureStep('uncover');m.fixtureStep('layer_state',0);
 test('in-game merges after 19',m.fixtureStep('stats').merges-startMerge===1);
 test('in-game confirms merge and resumes',r.mergeConfirmations===2&&m.fixtureStep('stats').dialogs===2);
 if(HOST_PULSE_ONLY)test('Windows host drives with Flash timer disabled',r.hostPulses>0);
 if(!BASELINE&&HOST_PULSE_ONLY)test('temporary callback error does not disable host pulses',m.fixtureStep('stats').pulseFaults===0&&r.autoCount>=21);
 call('stop');test('host stop without helper',!call('read').autoRunning);
 await sleep(250);var f=m.fixtureStep('stats');if(f.pending)m.fixtureStep(f.pending==='summon'?'summon_reply':'merge_reply');
 m.fixtureStep('toggle_auto');test('button restarts',call('read').autoRunning);
 b=m.fixtureStep('toggle_auto');test('same click stops and restores native tooltip',!call('read').autoRunning&&b.tipText==='自动进行查克拉修炼'&&b.nativeButton&&!b.overlay);
 m.fixtureStep('toggle_auto');m.fixtureStep('key_stop');test('F8 stage stop',!call('read').autoRunning);
 test('no original auto action leaked',m.fixtureStep('stats').originalAutoCalls===0);
 test('second summon',call('summon').code==='sent');m.fixtureStep('summon_reply',77);r=call('read');test('game error exposed',r.error===77&&r.errorText==='fixture failure');
 m.fixtureStep('close');test('destroy releases model',!call('read').open&&call('summon').code==='panel_closed');
 await fetch('/result',{method:'POST',body:JSON.stringify({passed:true,rows:rows})});console.log('FLASHLITE_ACCOUNT_TEST PASS');
}
run().catch(function(e){var state;try{state=m.__flashliteGatesV1('failure-'+Date.now(),'read')}catch(ignore){}fetch('/result',{method:'POST',body:JSON.stringify({passed:false,error:String(e),state:state})}).then(function(){console.log('FLASHLITE_ACCOUNT_TEST FAIL')})});
</script>'''
reports=[]
class Handler(BaseHTTPRequestHandler):
 def log_message(self,*a):pass
 def do_GET(self):
  if options.game_domains and self.path.startswith('/test'):
   self.send_response(302);self.send_header('Location','http://game.huoying.qq.com:%d/origin'%server.server_port+self.path[5:]);self.end_headers();return
  if self.path.startswith(('/test','/origin')):
   domain='res.huoying.qq.com' if options.game_domains else 'localhost'
   page=html.replace('data="/fixture.swf"','data="http://%s:%d/fixture.swf"'%(domain,server.server_port)) if options.cross_domain or options.game_domains else html
   data=page.replace('HOST_PULSE_ONLY','true' if options.host_pulse_only else 'false').replace('BASELINE','true' if options.bridge_source else 'false').encode();mime='text/html'
  elif self.path=='/fixture.swf':data=(out/'NativeGatesProbe.patched.swf').read_bytes();mime='application/x-shockwave-flash'
  else:self.send_error(404);return
  self.send_response(200);self.send_header('Content-Type',mime);self.send_header('Content-Length',str(len(data)));self.end_headers();self.wfile.write(data)
 def do_POST(self):
  reports.append(json.loads(self.rfile.read(min(100000,int(self.headers['Content-Length'])))));self.send_response(200);self.end_headers();self.wfile.write(b'OK')
server=ThreadingHTTPServer(('127.0.0.1',0),Handler);threading.Thread(target=server.serve_forever,daemon=True).start()
group=str(time.time_ns())[:19];profile=Path(os.environ['LOCALAPPDATA'])/('FlashLiteSharedPreviewTests-'+group)
for i in range(2):
 p=profile/'profiles'/(str(i+1)*32);p.mkdir(parents=True)
 (p/'profile.ini').write_text('[Profile]\nName=native-gates-fixture\n',encoding='utf8')
 (p/'preferences.ini').write_text('[Player]\nAllMapBackgrounds=0\nWorldBackground=0\nBattleBackground=0\nSpeedPercent=100\n',encoding='utf8')
exe=root/'FlashLite.native-gates-check.exe';assert not exe.exists();shutil.copy2(options.executable or root/'build/FlashLite-native-gates-ready.exe',exe)
si=subprocess.STARTUPINFO();si.dwFlags=subprocess.STARTF_USESHOWWINDOW;si.wShowWindow=0
process=None;failure=None
try:
 launch=[str(exe),'--isolated-test','--test-group='+group,'--shell-test=http://127.0.0.1:%d/test?fixture=gates'%server.server_port]
 if options.game_domains:launch+=['--no-proxy-server','--host-resolver-rules=MAP game.huoying.qq.com 127.0.0.1, MAP res.huoying.qq.com 127.0.0.1']
 process=subprocess.Popen(launch,cwd=root,startupinfo=si)
 process.wait(timeout=40)
 assert process.returncode==0,('exit',process.returncode)
 assert len(reports)==2 and all(r.get('passed') for r in reports),reports
except Exception as exc:failure=repr(exc)
finally:
 if process and process.poll() is None:
  sys.path.append(str(Path(sys.base_prefix)/'Lib/site-packages'));import psutil
  for child in psutil.Process(process.pid).children(recursive=True):
   try:child.terminate()
   except psutil.NoSuchProcess:pass
  process.terminate();process.wait(timeout=5)
 server.shutdown()
 for attempt in range(20):
  try:exe.unlink();break
  except PermissionError:time.sleep(.2)
result={'passed':failure is None,'cross_domain':options.cross_domain,'game_domains':options.game_domains,'host_pulse_only':options.host_pulse_only,'failure':failure,'profile':str(profile),'reports':reports}
(options.report or out/'verification.json').write_text(json.dumps(result,indent=2),encoding='utf8')
print(json.dumps(result,ensure_ascii=False),flush=True);sys.exit(1 if failure else 0)
