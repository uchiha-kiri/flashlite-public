"""Offline CEF login -> two embedded AIR views -> production daily IPC.
Uses a unique test data root and serves every game request on loopback."""
import ctypes as C
import configparser
import itertools
import json
from http.cookies import SimpleCookie
import os
import subprocess
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
DIR=ROOT/'build/air-isolated'
ids=itertools.count(123451)
class Handler(BaseHTTPRequestHandler):
    def log_message(self,*_):pass
    def do_GET(self):
        if self.path.startswith('/test'):
            self.send_response(302);self.send_header('Location','http://game.huoying.qq.com/main.html?zone_id=310');self.end_headers();return
        if self.path.startswith('/main.html'):
            cookie=SimpleCookie(self.headers.get('Cookie',''))
            fake=int(cookie['fixture_slot'].value) if 'fixture_slot' in cookie else next(ids)
            page=('<script>window.web={getUin:()=>'+str(fake)+'};document.cookie="openid=fixture";document.cookie="access_token=fixture";'
                  'window.getCookie=k=>(document.cookie.split("; ").find(x=>x.startsWith(k+"="))||"=").split("=")[1]</script>'
                  '<embed id=entry type="application/x-shockwave-flash" src="http://res.huoying.qq.com/NarutoBeta1.0Build1/entry.swf?zone_id=310&amp;ip=zone.huoying.qq.com">')
            self.send_response(200);self.send_header('Content-Type','text/html');self.send_header('Set-Cookie',f'fixture_slot={fake}; Path=/');self.end_headers();self.wfile.write(page.encode());return
        if self.path.startswith('/NarutoBeta1.0Build1/entry.swf'):
            self.send_response(200);self.send_header('Content-Type','application/x-shockwave-flash');self.end_headers()
            self.wfile.write(bytes.fromhex('46575309100000000800001e01000000'));return
        self.send_error(404)
def children(parent,pid=None):
    result=[]
    def add(w,l):
        owner=C.c_ulong(0);C.windll.user32.GetWindowThreadProcessId(w,C.byref(owner))
        if pid is None or owner.value==pid:
            cls=C.create_unicode_buffer(160);title=C.create_unicode_buffer(160)
            C.windll.user32.GetClassNameW(w,cls,160);C.windll.user32.GetWindowTextW(w,title,160)
            result.append((w,cls.value,title.value))
        return True
    cb=C.WINFUNCTYPE(C.c_int,C.c_void_p,C.c_void_p)(add)
    if parent:C.windll.user32.EnumChildWindows(parent,cb,0)
    else:C.windll.user32.EnumWindows(cb,0)
    return result
def run():
    os.environ['FL_AIR_TEST_PYTHON']=sys.executable
    os.environ['FL_AIR_TEST_PROBE']=str(ROOT/'tests/air_helper_probe.py')
    server=ThreadingHTTPServer(('127.0.0.1',80),Handler)
    threading.Thread(target=server.serve_forever,daemon=True).start()
    tag=str(time.time_ns());profile=Path(os.environ['LOCALAPPDATA'])/('FlashLiteSharedPreviewTests-'+tag)
    for i in range(2):
        p=profile/'profiles'/ (str(i+1)*32);p.mkdir(parents=True)
        (p/'profile.ini').write_text('[Profile]\nName=air-test-'+str(i))
        (p/'preferences.ini').write_text('[Player]\n'+('AirCPU=1\n' if i==0 else 'AirMode=2\n'))
    output=DIR/'helper-result.json';output.unlink(missing_ok=True)
    si=subprocess.STARTUPINFO();si.dwFlags=subprocess.STARTF_USESHOWWINDOW;si.wShowWindow=0
    process=subprocess.Popen([str(DIR/'FlashLite.exe'),'--isolated-test','--test-group='+tag,
        '--shell-test=http://127.0.0.1:80/test','--no-proxy-server',
        '--host-resolver-rules=MAP game.huoying.qq.com 127.0.0.1, MAP res.huoying.qq.com 127.0.0.1, MAP * ~NOTFOUND, EXCLUDE 127.0.0.1'],cwd=DIR,startupinfo=si)
    shell=None;sent=False;deadline=time.monotonic()+65
    try:
        while time.monotonic()<deadline and process.poll() is None:
            shell=next((w for w,c,t in children(None,process.pid) if c.startswith('FlashLiteSharedShell')),0)
            if shell:
                windows=children(shell)
                air=[w for w,c,t in windows if t.startswith('FlashLiteAIR-')]
                if len(air)==2 and not sent:
                    # S_DAILY is the same command as Automation > Daily tasks.
                    time.sleep(5);C.windll.user32.PostMessageW(shell,0x111,227,0);sent=True
            if output.exists():break
            time.sleep(.2)
        assert output.exists(),(sent,'no helper result',str(profile))
        report=json.loads(output.read_text());assert report['passed'],report
        first,other=air
        parent=C.windll.user32.GetParent(first)
        assert parent and C.windll.user32.IsWindow(parent)
        C.windll.user32.SendMessageW(parent,0x8000+71,100,0)
        limit=time.monotonic()+12
        while C.windll.user32.IsWindow(first) and time.monotonic()<limit:time.sleep(.1)
        assert not C.windll.user32.IsWindow(first) and C.windll.user32.IsWindow(other),'account-local fallback'
        off=[]
        for i in range(2):
            config=configparser.ConfigParser()
            config.read(profile/'profiles'/(str(i+1)*32)/'preferences.ini')
            if config.getint('Player','AirMode',fallback=-1)==0:off.append(i)
        assert len(off)==1,off
        C.windll.user32.SendMessageW(parent,0x8000+71,100,off[0]+1)
        limit=time.monotonic()+15
        while time.monotonic()<limit:
            if sum(t.startswith('FlashLiteAIR-') for _,_,t in children(shell))==2:break
            time.sleep(.1)
        assert sum(t.startswith('FlashLiteAIR-') for _,_,t in children(shell))==2
        output.unlink();time.sleep(4);C.windll.user32.PostMessageW(shell,0x111,227,0)
        limit=time.monotonic()+14
        while time.monotonic()<limit and not output.exists():time.sleep(.1)
        assert json.loads(output.read_text())==report,'session identity changed after switching back to AIR'
        print(json.dumps(dict(embedded_accounts=2,round_trip=True,**report)))
    finally:
        if shell:C.windll.user32.PostMessageW(shell,0x10,0,0)
        try:process.wait(timeout=8)
        except subprocess.TimeoutExpired:process.kill();process.wait()
        server.shutdown()
if __name__=='__main__':run()

