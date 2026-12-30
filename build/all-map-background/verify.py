"""Hidden loopback fixture, two disposable accounts; no live game/UI interaction."""
from pathlib import Path
import argparse, json, os, shutil, subprocess, sys, threading, time
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlsplit, parse_qs
root=Path(__file__).resolve().parents[2];out=Path(__file__).resolve().parent
parser=argparse.ArgumentParser()
parser.add_argument('--executable',type=Path)
parser.add_argument('--clean-path',action='store_true')
parser.add_argument('--report',type=Path)
options=parser.parse_args()
java=root/'tools/jdk/bin'
imports=root/'tools/asc';lib=root/'tools/ffdec'
args=[str(java/'java.exe'),'-jar',str(imports/'asc.jar'),'-AS3']
for p in sorted(imports.glob('playerglobal*.abc'),key=lambda p:int(p.stem[12:])):args+=['-import',p.name]
args+=['-swf','MapGuardProbe,320,220,30',str(out/'MapGuardProbe.as')]
compiled=subprocess.run(args,cwd=imports,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,check=True)
(out/'compile-probe.log').write_bytes(compiled.stdout)
assert b'bytes written' in compiled.stdout,compiled.stdout.decode(errors='replace')
cp=str(out)+';'+str(lib/'ffdec.jar')+';'+str(lib/'lib/*')
subprocess.run([str(java/'java.exe'),'-Djava.awt.headless=true','-cp',cp,'PatchMaps',str(out/'MapGuardProbe.swf'),str(out/'MapGuardProbe.patched.swf'),'fixture'],check=True)

def sum33(b):
    n=0
    for x in b:n=(n*33+x)&0xffffffff
    return n
pinned='/NarutoBeta7.24Build301/flash/map/MapPlugin.swf'
cases=[pinned,pinned+'?v=1','/NarutoBeta7.25Build301/flash/map/MapPlugin.swf',
       pinned+'/extra','/flash/map/MapPlugin.swf','/NarutoBeta7.24Build301/flash/npc/NpcPlugin.swf',
       '/NarutoBeta11.33Build304/assets/scene/map/30041/MapInfo.map',
       '/NarutoBeta11.33Build304/config/role/npc/scene/npccfg_scene2015002.xml',
       '/NarutoBeta11.33Build304/assets/battle/scene/10033.jpg',
       '/NarutoBeta11.33Build304/assets/battle/scene/30004.png',
       '/NarutoBeta11.33Build304/assets/battle/scene/effect/30004SceneEffect.swf']
original=b'UNCHANGED_NETWORK_RESOURCE';payload=(out/'MapPlugin.patched.swf').read_bytes()
# Parse generated texture bytes; the separate C check verifies dimensions.
import re
header=(root/'src/world_background_all_data.h').read_text()
black=bytes(int(v,16) for v in re.findall(r'0x([0-9a-f]{2})',header.split('world_battle_black[]={')[1]))
html=r'''<!doctype html><meta charset=utf-8><title>Hidden map fixture</title>
<object id=m type="application/x-shockwave-flash" data="/fixture.swf?enabled=ENABLED" width=320 height=220><param name=allowScriptAccess value=always><param name=wmode value=window></object>
<script>
var pending={},expected=EXPECTED,rows=[];
function probeResult(id,value){pending[id](value)}
function sleep(ms){return new Promise(function(r){setTimeout(r,ms)})}
async function run(){
 var start=Date.now();while(typeof m.runMapChecks!=='function'&&Date.now()-start<12000)await sleep(100);
 var guard=m.runMapChecks(ENABLED),cases=Object.keys(expected);
 for(var i=0;i<cases.length;i++){let id=cases[i];var v=await new Promise(function(r){pending[id]=r;m.probeBytes(location.origin+id,id)});rows.push({path:id,value:v,passed:v.bytes===expected[id].bytes&&v.checksum===expected[id].checksum});}
 var r={enabled:ENABLED,guard:guard,resources:rows,passed:guard.passed&&rows.every(function(x){return x.passed})};
 await fetch('/result',{method:'POST',body:JSON.stringify(r)});console.log(r.passed?'FLASHLITE_ACCOUNT_TEST PASS':'FLASHLITE_ACCOUNT_TEST FAIL');
}
run().catch(function(e){fetch('/result',{method:'POST',body:JSON.stringify({error:String(e)})}).then(function(){console.log('FLASHLITE_ACCOUNT_TEST FAIL')})});
</script>'''
reports=[];requests=[]
class Handler(BaseHTTPRequestHandler):
    def log_message(self,*a):pass
    def do_GET(self):
        url=urlsplit(self.path);query=parse_qs(url.query)
        if url.path=='/test':
            enabled=query['tag'][0]=='alpha';expected={}
            for path in cases:
                data=payload if enabled and path.split('?')[0]==pinned else black if enabled and path.endswith(('10033.jpg','30004.png')) else original
                expected[path]={'bytes':len(data),'checksum':sum33(data)}
            data=html.replace('EXPECTED',json.dumps(expected)).replace('ENABLED','true' if enabled else 'false').encode();mime='text/html'
        elif url.path=='/fixture.swf':data=(out/('MapGuardProbe.patched.swf' if query['enabled'][0]=='true' else 'MapGuardProbe.swf')).read_bytes();mime='application/x-shockwave-flash'
        elif self.path in cases:requests.append(self.path);data=original;mime='application/octet-stream'
        else:self.send_error(404);return
        self.send_response(200);self.send_header('Content-Type',mime);self.send_header('Content-Length',str(len(data)));self.end_headers();self.wfile.write(data)
    def do_POST(self):
        reports.append(json.loads(self.rfile.read(min(100000,int(self.headers['Content-Length'])))))
        self.send_response(200);self.end_headers();self.wfile.write(b'OK')
server=ThreadingHTTPServer(('127.0.0.1',0),Handler);threading.Thread(target=server.serve_forever,daemon=True).start()
group=str(time.time_ns())[:19];profile=Path(os.environ['LOCALAPPDATA'])/('FlashLiteSharedPreviewTests-'+group)
for i,enabled in enumerate((True,False)):
    p=profile/'profiles'/(str(i+1)*32);p.mkdir(parents=True)
    (p/'profile.ini').write_text('[Profile]\nName=map-fixture\n',encoding='utf8')
    (p/'preferences.ini').write_text('[Player]\nAllMapBackgrounds=%d\nWorldBackground=0\nBattleBackground=0\nSpeedPercent=100\n'%enabled,encoding='utf8')
temporary=options.executable is None
exe=options.executable.resolve() if options.executable else root/'FlashLite.map-check.exe'
if temporary:
    assert not exe.exists();shutil.copy2(root/'build/FlashLite-all-map-background-ready.exe',exe)
si=subprocess.STARTUPINFO();si.dwFlags=subprocess.STARTF_USESHOWWINDOW;si.wShowWindow=0
process=None;failure=None
environment=os.environ.copy()
if options.clean_path:environment['PATH']=os.environ['SystemRoot']+'\\System32;'+os.environ['SystemRoot']
try:
    process=subprocess.Popen([str(exe),'--isolated-test','--test-group='+group,'--shell-test=http://127.0.0.1:%d/test?fixture=maps'%server.server_port],cwd=exe.parent,startupinfo=si,env=environment)
    process.wait(timeout=42)
    assert process.returncode==0,('exit',process.returncode)
    assert len(reports)==2 and all(r.get('passed') for r in reports),reports
    assert requests.count(pinned)==1,'one original account must fall through to network'
    assert requests.count('/NarutoBeta11.33Build304/assets/battle/scene/10033.jpg')==1
except Exception as exc:failure=repr(exc)
finally:
    if process and process.poll() is None:
        # These are only the fixture's descendants, never the running game.
        sys.path.append(str(Path(sys.base_prefix)/'Lib/site-packages'))
        import psutil
        for child in psutil.Process(process.pid).children(recursive=True):
            try:child.terminate()
            except psutil.NoSuchProcess:pass
        process.terminate();process.wait(timeout=5)
    server.shutdown()
    if temporary and (process is None or process.poll() is not None):
        for attempt in range(20):
            try:exe.unlink();break
            except PermissionError:time.sleep(.2)
result={'passed':failure is None,'failure':failure,'profile':str(profile),'executable':str(exe),'clean_path':options.clean_path,'reports':reports,'network_requests':requests}
(options.report or out/'verification.json').write_text(json.dumps(result,indent=2),encoding='utf8')
print(json.dumps({'passed':failure is None,'failure':failure,'clean_path':options.clean_path,'accounts':len(reports)},ensure_ascii=False),flush=True)
sys.exit(1 if failure else 0)
