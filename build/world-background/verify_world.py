"""Exercise the real PPAPI loaders against isolated, loopback-only map fixtures."""
import pathlib, subprocess, os, json, time, threading, sys, shutil, io, xml.etree.ElementTree as ET
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from PIL import Image
sys.path.append(str(pathlib.Path(sys.base_prefix)/'Lib/site-packages'))
import psutil
root=pathlib.Path(__file__).resolve().parents[2];out=pathlib.Path(__file__).resolve().parent
sdk=root/'tools/asc'
args=[str(root/'tools/jdk/bin/java.exe'),'-jar',str(sdk/'asc.jar'),'-AS3']
for p in sorted(sdk.glob('playerglobal*.abc'),key=lambda p:int(p.stem[12:])):args+=['-import',p.name]
args+=['-swf','WorldProbe,320,220,24',str(out/'WorldProbe.as')]
r=subprocess.run(args,cwd=sdk,capture_output=True);(out/'compile-probe.log').write_bytes(r.stdout+r.stderr)
assert r.returncode==0 and (out/'WorldProbe.swf').exists()
evidence=json.loads((out/'resource-evidence.json').read_text('utf-8'))
prefix='/NarutoBeta6.38Build302/'
def checksum(b):
    value=0
    for byte in b:value=(value*33+byte)&0xffffffff
    return value
def green(size):
    b=io.BytesIO();Image.new('RGB',size,(0,255,0)).save(b,format='PNG');return b.getvalue()
resources={};cases=[]
for m in evidence['maps']:
    mid=m['id'];base='assets/scene/map/'+mid+'/'
    tile=ET.parse(out/'originals'/mid/'_scene_bg.xml').find('.//img').get('url')
    for key,dimensions in [(tile,[256,256]),(base+'sceneMap.jpg',m['preview'])]:
        resources[prefix+key]=(green(tuple(dimensions)),'image/png');cases.append({'id':key,'image':True,'world':True,'dimensions':dimensions})
    for filename in ['_scene_mg.cfg','_scene_fg.cfg']:
        key=base+filename;raw=b'\x11\x03\x00\x06\x030\x04\x01'
        resources[prefix+key]=(raw,'application/octet-stream');cases.append({'id':key,'dictionary':True,'world':True,'entries':1,'bytes':len(raw),'checksum':checksum(raw)})
    for filename in ['_scene_bg.cfg','MapInfo.map']:
        key=base+filename;raw=(out/'originals'/mid/filename).read_bytes()
        resources[prefix+key]=(raw,'application/octet-stream');cases.append({'id':key,'dictionary':filename.endswith('.cfg'),'entries':m['tile_count'],'bytes':len(raw),'checksum':checksum(raw)})
for key in ['assets/scene/map/10059/alphaMap.png','assets/scene/map/10059/ImgItem/00000000000000000000000000000000.jpg','assets/scene/map/30041/sceneMap.jpg','assets/battle/scene/10033.jpg','assets/role/npc/unchanged.png']:
    size=(1330,845) if key.startswith('assets/battle/') else (300,300)
    resources[prefix+key]=(green(size),'image/png');cases.append({'id':key,'image':True,'battle':key.startswith('assets/battle/'),'dimensions':list(size)})
html='''<!doctype html><title>World background regression</title>
<object id=m type="application/x-shockwave-flash" data="fixture.swf" width=320 height=220>
<param name=allowScriptAccess value=always><param name=wmode value=direct></object>
<script>
var cases=CASES,rows=[],pending={},started=Date.now(),worldEnabled=ENABLED;
function worldProbeResult(id,result){pending[id](result)}
function sleep(ms){return new Promise(function(resolve){setTimeout(resolve,ms)})}
function check(test){return new Promise(function(resolve){pending[test.id]=resolve;var url=location.origin+'/NarutoBeta6.38Build302/'+test.id;
 if(test.image)m.probeLoad(url,test.id);else m.probeBytes(url,test.id,!!test.dictionary);})}
async function run(){
 while(typeof m.probeBytes!=='function'&&Date.now()-started<10000)await sleep(100);
 if(typeof m.probeBytes!=='function')throw Error('Flash unavailable');
 for(var test of cases){
  var value=await check(test),replaced=test.world&&worldEnabled;
  var passed=!value.error;
  if(test.image)passed=passed&&value.width===test.dimensions[0]&&value.height===test.dimensions[1]&&value.color===((replaced||test.battle)?0:65280);
  else if(replaced)passed=passed&&value.bytes===3&&value.dictionary&&value.entries===0&&value.remaining===0;
  else{passed=passed&&value.bytes===test.bytes&&value.checksum===test.checksum;if(test.dictionary)passed=passed&&value.dictionary&&value.entries===test.entries&&value.remaining===0;}
  rows.push({id:test.id,value:value,passed:passed});
 }
 var passed=rows.every(function(r){return r.passed});
 await fetch('/result',{method:'POST',body:JSON.stringify({rows:rows,passed:passed})});
 console.log(passed?'FLASHLITE_ACCOUNT_TEST PASS':'FLASHLITE_ACCOUNT_TEST FAIL');
}
run().catch(function(e){fetch('/result',{method:'POST',body:JSON.stringify({error:String(e)})}).then(function(){console.log('FLASHLITE_ACCOUNT_TEST FAIL')})});
</script>'''
exe=root/'FlashLite.world-check.exe';assert not exe.exists()
def run(enabled):
    reports=[];network=[]
    class Handler(BaseHTTPRequestHandler):
        def log_message(self,*a):pass
        def do_GET(self):
            network.append(self.path)
            if self.path=='/test.html':data=html.replace('CASES',json.dumps(cases)).replace('ENABLED','true' if enabled else 'false').encode();kind='text/html'
            elif self.path=='/fixture.swf':data=(out/'WorldProbe.swf').read_bytes();kind='application/x-shockwave-flash'
            elif self.path in resources:data,kind=resources[self.path]
            else:self.send_error(404);return
            self.send_response(200);self.send_header('Content-Type',kind);self.send_header('Content-Length',str(len(data)));self.end_headers();self.wfile.write(data)
        def do_POST(self):
            if self.path!='/result':self.send_error(404);return
            reports.append(json.loads(self.rfile.read(min(int(self.headers['Content-Length']),100000))))
            self.send_response(200);self.end_headers();self.wfile.write(b'OK')
    server=ThreadingHTTPServer(('127.0.0.1',0),Handler);threading.Thread(target=server.serve_forever,daemon=True).start()
    group=str(time.time_ns())[:19];profile=pathlib.Path(os.environ['LOCALAPPDATA'])/('FlashLite64TrialTests-'+group);profile.mkdir()
    (profile/'preferences.ini').write_text('[Player]\nBattleBackground=1\nWorldBackground=%d\n'%enabled,encoding='utf8')
    startup=subprocess.STARTUPINFO();startup.dwFlags=subprocess.STARTF_USESHOWWINDOW;startup.wShowWindow=0
    child=subprocess.Popen([str(exe),'--account-test','--isolated-test','--test-group='+group,'--url=http://127.0.0.1:%d/test.html'%server.server_port],cwd=root,startupinfo=startup)
    try:child.wait(timeout=25)
    finally:
        if child.poll() is None:
            for p in psutil.Process(child.pid).children(recursive=True):
                try:p.terminate()
                except psutil.NoSuchProcess:pass
            child.terminate();child.wait(timeout=5)
        server.shutdown()
    log=profile/'battle-background.log'
    return {'enabled':enabled,'exit':child.returncode,'reports':reports,'network':network,'log':log.read_text('utf8') if log.exists() else '',
            'passed':child.returncode==0 and bool(reports) and reports[-1].get('passed',False)}
results=[]
try:
    shutil.copy2(root/'build/FlashLite.world-background.exe',exe)
    for enabled in (1,0):
        result=run(enabled);results.append(result)
        print(json.dumps({'world_enabled':enabled,'passed':result['passed'],'cases':len(result['reports'][0].get('rows',[])) if result['reports'] else 0,'failures':[r for report in result['reports'] for r in report.get('rows',[]) if not r['passed']]},ensure_ascii=False),flush=True)
finally:
    (out/'verification.json').write_text(json.dumps(results,ensure_ascii=False,indent=2),encoding='utf8')
    if exe.exists():exe.unlink()
assert len(results)==2 and all(r['passed'] for r in results)
assert 'world_replace' in results[0]['log'] and 'world_replace' not in results[1]['log']
assert all('replace /assets/battle/scene/10033.jpg' in r['log'] for r in results)
