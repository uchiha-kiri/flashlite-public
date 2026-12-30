"""Drive the production entry against the genuine public puzzle, on isolated profiles."""
import json
import os
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import shutil
import subprocess
import sys
import threading
import time
from urllib.parse import urlsplit

from refresh_modules import download

ROOT = Path(__file__).resolve().parents[2]
CDN = "https://res.huoying.qq.com/NarutoBeta6.38Build302/assets/miniGame/"
assets = {"/board.swf":download(CDN+"800034.swf", 4<<20), "/1.jpg":download(CDN+"800034/1.jpg", 1<<20)}
reports = []
page = """<!DOCTYPE html><body><div id="game"></div><script>
const totals=[4,5,6], runs=[];let score=0;let n=0, timer;
function play(){
 let token=String(Date.now())+'123';
 window.__flPuzzleRun={time:Date.now(),token:token,status:'loading',placed:0};
 clearInterval(timer);timer=setInterval(()=>window.__flPuzzleRun.time=Date.now(),250);
 let base=location.origin, entry='/NarutoBeta6.38Build302/assets/miniGame/MiniGameEntry.swf';
 let args='?id=800034&result=miniGameResult&finish=miniGameFinish&path='+base+'/unused-video.swf&flBoardPath='+encodeURIComponent(base+'/board.swf')+'&url='+base+'/1.jpg&num='+totals[n]+'&time=120&oftx=0&ofty=0&flPuzzle='+token;
 game.innerHTML='<object width="1000" height="600" type="application/x-shockwave-flash" data="'+entry+args+'"><param name="allowScriptAccess" value="always"></object>';
}
function miniGameResult(id,s){if(id==800034) score=s;}
function miniGameFinish(){
 let a=window.__flPuzzleRun;runs.push({num:totals[n],placed:a.placed,score:score,status:a.status});
 game.innerHTML='';score=0;
 if(a.placed!==totals[n]**2||runs[n].score<=0||a.status!=='finished'){end(false);return;}
 if(++n===totals.length)end(true);else setTimeout(play,200);
}
function miniGameQuit(){end(false);}
async function end(ok){
 await fetch('/result',{method:'POST',body:JSON.stringify({ok,runs,state:window.__flPuzzleRun})});
 console.log('FLASHLITE_ACCOUNT_TEST '+(ok?'PASS':'FAIL'));
}
setTimeout(()=>end(false),85000);play();
</script>"""

class Handler(BaseHTTPRequestHandler):
    def log_message(self,*unused):pass
    def do_GET(self):
        path=urlsplit(self.path).path
        if path not in assets and path!='/test':
            self.send_error(404);return
        data=assets.get(path,page.encode())
        self.send_response(200)
        self.send_header("Content-Type","text/html" if path=='/test' else "image/jpeg" if path.endswith(".jpg") else "application/x-shockwave-flash")
        self.send_header("Content-Length",str(len(data)));self.end_headers();self.wfile.write(data)
    def do_POST(self):
        reports.append(json.loads(self.rfile.read(int(self.headers['Content-Length']))))
        self.send_response(200);self.end_headers()

group=str(time.time_ns())[:19]
profile=Path(os.environ['LOCALAPPDATA'])/('FlashLiteSharedPreviewTests-'+group)
for i in range(2):
    folder=profile/'profiles'/(str(i+1)*32);folder.mkdir(parents=True)
    (folder/'profile.ini').write_text('[Profile]\nName=puzzle-fixture\n')
    (folder/'preferences.ini').write_text('[Player]\nSpeedPercent=100\n')
server=ThreadingHTTPServer(('127.0.0.1',0),Handler)
threading.Thread(target=server.serve_forever,daemon=True).start()
exe=ROOT/('FlashLite.puzzle-test-'+group+'.exe')
shutil.copy2(sys.argv[1],exe)
try:
    startup=subprocess.STARTUPINFO()
    startup.dwFlags=subprocess.STARTF_USESHOWWINDOW;startup.wShowWindow=0
    cmd=[str(exe),'--isolated-test','--test-group='+group,
         '--shell-test=http://127.0.0.1:%d/test?fixture=puzzle'%server.server_port,'--no-proxy-server']
    result=subprocess.run(cmd,cwd=ROOT,startupinfo=startup,timeout=115)
    print(json.dumps(reports),flush=True)
    if result.returncode or len(reports)!=2 or not all(row['ok'] for row in reports):
        raise SystemExit('Puzzle fixture failed')
finally:
    server.shutdown()
    for i in range(20):
        try:exe.unlink();break
        except PermissionError:time.sleep(.25)
