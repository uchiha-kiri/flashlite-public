"""Hidden loopback integration test; never opens or controls a real game."""
import ctypes, json, os, pathlib, statistics, subprocess, sys, threading, time
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlsplit, parse_qs
sys.path.append(str(pathlib.Path(sys.base_prefix) / 'Lib/site-packages'))
import psutil

ROOT = pathlib.Path(__file__).resolve().parents[1]
TAGS = ['alpha', 'beta', 'gamma', 'delta', 'epsilon', 'zeta']
SPEEDS = [1, 5, 10, 20, .5, 1]
ZOOMS = [100, 125, 75, 100, 100, 150]
QUALITY = [1, 2, 3, 1, 1, 1]
reports, popups, snapshots, requests, commands = [], [], [], [], {}

HTML = r'''<!doctype html><meta charset=utf-8><title>Shared local fixture</title>
<object id=m type="application/x-shockwave-flash" data="/clock.swf" width=400 height=260>
<param name=movie value="/clock.swf"><param name=allowScriptAccess value=always><param name=wmode value=window></object>
<script>
var args=new URLSearchParams(location.search),tag=args.get('tag'),reopen=args.has('reopen');
var before=document.cookie,stored=localStorage.getItem('fixture');
document.cookie='fixture='+tag+'; path=/';localStorage.setItem('fixture',tag);
var rows=[],prior=null,start=Date.now(),popupOK=false;
window.addEventListener('message',function(e){if(e.origin===location.origin&&e.data==='popup:'+tag)popupOK=true;});
if(tag==='alpha'&&!reopen)setTimeout(function(){window.open('/popup?tag='+tag,'login');},1000);
var timer=setInterval(function(){
 try {var counter=Number(m.GetVariable('counter')),now=performance.now();
 if(!counter||!isFinite(counter))throw Error('not ready');
 if(prior)rows.push((counter-prior[0])/(now-prior[1]));prior=[counter,now];}catch(e){}
 fetch('/command?tag='+tag).then(function(r){return r.json();}).then(function(cmd){
 if(cmd==='report'){
  var quality=null;try{quality=m.TGetProperty('/',19)}catch(e){}
  fetch('/report',{method:'POST',body:JSON.stringify({tag:tag,reopen:reopen,cookie:document.cookie,
   storage:localStorage.getItem('fixture'),before:before,stored:stored,popupOK:popupOK,
   ratios:rows.slice(-6),quality:quality,zoom:devicePixelRatio,age:Date.now()-start})});
 }else if(cmd==='close'){clearInterval(timer);console.log('FLASHLITE_ACCOUNT_TEST PASS');}
 });
},500);
</script>'''
POPUP = r'''<!doctype html><meta charset=utf-8><script>
var tag=new URLSearchParams(location.search).get('tag');
fetch('/popup-report',{method:'POST',body:JSON.stringify({tag:tag,cookie:document.cookie,
storage:localStorage.getItem('fixture'),opener:!!opener})}).then(function(){
 if(opener)opener.postMessage('popup:'+tag,location.origin);window.close();});
</script>'''

class Handler(BaseHTTPRequestHandler):
    def log_message(self,*args): pass
    def do_GET(self):
        path=urlsplit(self.path);args=parse_qs(path.query)
        if path.path=='/command':
            body=json.dumps(commands.pop(args['tag'][0],None)).encode();kind='application/json'
        elif path.path=='/test':body=HTML.encode();kind='text/html';requests.append(self.path)
        elif path.path=='/popup':body=POPUP.encode();kind='text/html';requests.append(self.path)
        elif path.path=='/clock.swf':body=(ROOT/'tests/clock-demo.swf').read_bytes();kind='application/x-shockwave-flash'
        else:self.send_error(404);return
        self.send_response(200);self.send_header('Content-Type',kind);self.send_header('Content-Length',str(len(body)))
        self.end_headers();self.wfile.write(body)
    def do_POST(self):
        data=json.loads(self.rfile.read(min(20000,int(self.headers['Content-Length']))))
        if self.path=='/report':reports.append(data)
        elif self.path=='/popup-report':popups.append(data)
        self.send_response(200);self.end_headers();self.wfile.write(b'OK')

u=ctypes.windll.user32
CALLBACK=ctypes.WINFUNCTYPE(ctypes.c_int,ctypes.c_void_p,ctypes.c_void_p)
u.GetWindowThreadProcessId.argtypes=[ctypes.c_void_p,ctypes.POINTER(ctypes.c_ulong)]
u.GetClassNameW.argtypes=[ctypes.c_void_p,ctypes.c_wchar_p,ctypes.c_int]
u.PostMessageW.argtypes=[ctypes.c_void_p,ctypes.c_uint,ctypes.c_size_t,ctypes.c_ssize_t]
u.SendMessageTimeoutW.argtypes=[ctypes.c_void_p,ctypes.c_uint,ctypes.c_size_t,ctypes.c_ssize_t,ctypes.c_uint,ctypes.c_uint,ctypes.POINTER(ctypes.c_size_t)]
u.EnumWindows.argtypes=[CALLBACK,ctypes.c_void_p];u.EnumChildWindows.argtypes=[ctypes.c_void_p,CALLBACK,ctypes.c_void_p]

def windows(pid,parent=None):
    result={}
    def visit(hwnd,unused):
        found=ctypes.c_ulong();u.GetWindowThreadProcessId(hwnd,ctypes.byref(found))
        if found.value==pid:
            name=ctypes.create_unicode_buffer(256);u.GetClassNameW(hwnd,name,256);result[name.value]=hwnd
        return 1
    if parent:u.EnumChildWindows(parent,CALLBACK(visit),None)
    else:u.EnumWindows(CALLBACK(visit),None)
    return result

def wait_for(check,seconds=10):
    end=time.monotonic()+seconds
    while time.monotonic()<end:
        if check():return True
        if process.poll() is not None:return False
        time.sleep(.1)
    return False

def sample():
    row=[]
    for child in psutil.Process(process.pid).children(recursive=True):
        try:
            cmd=child.cmdline();role=next((a[7:] for a in cmd if a.startswith('--type=')),'host')
            row.append({'pid':child.pid,'role':role,'private_mib':round(child.memory_info().private/1048576,1)})
        except (psutil.NoSuchProcess,psutil.AccessDenied):pass
    snapshots.append(row)

server=ThreadingHTTPServer(('127.0.0.1',0),Handler)
threading.Thread(target=server.serve_forever,daemon=True).start()
base='http://127.0.0.1:%d/test?x=1'%server.server_port
group=str(time.time_ns())[:19]
profile=pathlib.Path(os.environ['LOCALAPPDATA'])/('FlashLiteSharedPreviewTests-'+group)
for i,tag in enumerate(TAGS):
    folder=profile/'profiles'/(str(i+1)*32);folder.mkdir(parents=True)
    (folder/'profile.ini').write_text('[Profile]\nName='+tag+'\n',encoding='utf-8')
    (folder/'preferences.ini').write_text('[Player]\nSpeedPercent=%d\nZoomPercent=%d\nFlashQuality=%d\nManualGC=%d\nHomeUrl=%s&tag=%s&reopen=1\n'%
        (SPEEDS[i]*100,ZOOMS[i],QUALITY[i],int(i<2),base,tag),encoding='utf-8')
startup=subprocess.STARTUPINFO();startup.dwFlags=subprocess.STARTF_USESHOWWINDOW;startup.wShowWindow=0
process=subprocess.Popen([str(ROOT/'FlashLite.exe'),'--isolated-test','--test-group='+group,'--shell-test='+base],cwd=ROOT,startupinfo=startup)
failure=None;checks={};initial=[];later=[]
try:
    assert wait_for(lambda:len(requests)>=6),'six pages did not load'
    time.sleep(5);sample()
    for tag in TAGS:commands[tag]='report'
    assert wait_for(lambda:len(reports)>=6),'six Flash reports missing'
    initial=list(reports)
    base_dpi=next(x['zoom'] for x in initial if x['tag']=='alpha')
    for i,tag in enumerate(TAGS):
        r=next(x for x in initial if x['tag']==tag)
        assert r['cookie']=='fixture='+tag and r['storage']==tag,('storage isolation',r)
        assert r['ratios'] and abs(statistics.mean(r['ratios'])-SPEEDS[i])<SPEEDS[i]*.25,('clock isolation',r)
        assert str(r['quality']).upper()==['LOW','MEDIUM','HIGH'][QUALITY[i]-1],('quality isolation',r)
        assert abs(r['zoom']/base_dpi-ZOOMS[i]/100)<.01,('zoom isolation',r)
    assert len(popups)==1 and popups[0]['opener'] and popups[0]['cookie']=='fixture=alpha' and popups[0]['storage']=='alpha',('popup',popups)
    assert next(x for x in initial if x['tag']=='alpha')['popupOK'],'opener callback lost'
    assert sum(x['role']=='gpu-process' for x in snapshots[0])==1,'GPU not shared'
    assert sum(x['role']=='ppapi' for x in snapshots[0])==6,'Flash processes not separate'
    checks['six_accounts_storage_speed_quality_popup']=True
    shell=next(hwnd for name,hwnd in windows(process.pid).items() if name.startswith('FlashLiteSharedShell.'))
    def account(tag):
        prefix='FlashLiteSharedAccount.'+str(TAGS.index(tag)+1)*32+'.'
        return next((hwnd for name,hwnd in windows(process.pid,shell).items() if name.startswith(prefix)),None)
    for tag in ['alpha','beta','gamma']:
        value=ctypes.c_size_t()
        assert u.SendMessageTimeoutW(account(tag),0x8000+71,13,0,2,2000,ctypes.byref(value)),('GC status query',tag)
        assert value.value&255==(0 if tag=='gamma' else 2),('per-account telemetry',tag,value.value)
    checks['per_account_gc_connections']=True
    old=account('alpha');assert old
    commands['alpha']='close';assert wait_for(lambda:account('alpha') is None),'account did not close'
    time.sleep(.6)
    u.PostMessageW(shell,0x111,1001,0) # Native hidden test command: reopen the first account.
    assert wait_for(lambda:account('alpha') is not None and account('alpha')!=old),'account did not reopen'
    assert wait_for(lambda:any('reopen=1' in p for p in requests)),'reopened page did not load'
    # A reopened account must bind a new clock, not accidentally pass at 1x.
    u.PostMessageW(account('alpha'),0x8000+71,6,2)
    # Change only beta to 20x; every other account must retain its own clock.
    u.PostMessageW(account('beta'),0x8000+71,6,4)
    time.sleep(5);sample();before=len(reports)
    for tag in TAGS:commands[tag]='report'
    assert wait_for(lambda:len(reports)>=before+6),'reopened reports missing'
    later=reports[before:]
    for i,tag in enumerate(TAGS):
        r=next(x for x in later if x['tag']==tag);expected=5 if tag=='alpha' else 20 if tag=='beta' else SPEEDS[i]
        assert r['ratios'] and abs(statistics.mean(r['ratios'])-expected)<expected*.25,('reopen/change clock',r)
        assert r['cookie']=='fixture='+tag and r['storage']==tag,('later storage',r)
        if tag=='alpha':assert r['reopen'] and r['before']=='fixture=alpha' and r['stored']=='alpha',('persistent account',r)
    checks['close_reopen_and_runtime_speed_change']=True
    # Host shutdown covers remaining accounts and leaves no orphaned helpers.
    u.PostMessageW(shell,0x10,0,0);process.wait(timeout=8)
    assert process.returncode==0,('host exit',process.returncode)
    checks['clean_shutdown']=True
except Exception as exc:failure=repr(exc)
finally:
    if process.poll() is None:
        for name,hwnd in windows(process.pid).items():
            if name.startswith('FlashLiteSharedShell.'):u.PostMessageW(hwnd,0x10,0,0)
        try:process.wait(timeout=8)
        except subprocess.TimeoutExpired:
            for child in psutil.Process(process.pid).children(recursive=True):
                try:child.terminate()
                except psutil.NoSuchProcess:pass
            process.terminate();process.wait(timeout=5)
    server.shutdown()
result={'passed':failure is None,'checks':checks,'failure':failure,'profile':str(profile),'exit':process.returncode,
        'initial':initial,'later':later,'popups':popups,'processes':snapshots,'requests':requests}
(ROOT/'build/shared-host-verification.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
print(json.dumps({'passed':failure is None,'checks':checks,'failure':failure,'profile':str(profile)}),flush=True)
sys.exit(1 if failure else 0)
