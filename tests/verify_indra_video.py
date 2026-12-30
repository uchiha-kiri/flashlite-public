"""Measure the Indra video through FlashLite's actual PPAPI player on loopback."""

import argparse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import threading
import time
from urllib.parse import urlsplit

from verify_local_assets import ROOT, request_close


CLIP = "/NarutoBeta11.30Build301/assets/battle/video/DatongmuYintuoluoSSQL.flv"
PAGE = b'''<!doctype html><meta charset="utf-8"><script>
let readyAt;
function probeReady() {
    readyAt = performance.now();
    setTimeout(() => document.getElementById('probe').playClip(location.origin + 'CLIP'), 2200);
}
function probeEvent(event, timer, media, buffer, dropped, duration) {
    const row = [event, Math.round(performance.now() - readyAt), timer, media, buffer, dropped, duration];
    fetch('/event', {method:'POST', body:JSON.stringify(row)});
}
</script><embed id="probe" src="/probe.swf" width="640" height="360" type="application/x-shockwave-flash" allowScriptAccess="always" wmode="window">'''.replace(b'CLIP', CLIP.encode())


def compile_probe(work: Path) -> bytes:
    imports = ROOT / "tools/asc"
    source = work / "IndraVideoProbe.as"
    shutil.copyfile(Path(__file__).with_name(source.name), source)
    libraries = sorted(imports.glob("playerglobal[0-9]*.abc"), key=lambda item: int(item.stem[12:]))
    java = os.environ.get("FLASHLITE_JAVA") or shutil.which("java")
    command = [java, "-jar", str(imports / "asc.jar"), "-AS3"]
    for library in libraries:
        command.extend(("-import", library.name))
    subprocess.run(command + ["-swf", "IndraVideoProbe,640,360,24", str(source)], cwd=imports, check=True)
    return source.with_suffix(".swf").read_bytes()


def play(executable: Path, work: Path, probe: bytes, reference: Path, speed: int) -> dict:
    finished = threading.Event()
    events, requests = [], []

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *_):
            pass

        def send(self, content: bytes, mime: str):
            self.send_response(200)
            self.send_header("Content-Type", mime)
            self.send_header("Content-Length", str(len(content)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            try:
                self.wfile.write(content)
            except (ConnectionResetError, BrokenPipeError):
                pass

        def do_GET(self):
            path = urlsplit(self.path).path
            if path == "/":
                self.send(PAGE, "text/html")
            elif path == "/probe.swf":
                self.send(probe, "application/x-shockwave-flash")
            elif path == CLIP:
                requests.append(self.headers.get("Range"))
                self.send(reference.read_bytes(), "video/x-flv")
            else:
                self.send_error(404)

        def do_POST(self):
            if self.path != "/event":
                self.send_error(404)
                return
            row = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            events.append(row)
            self.send(b"ok", "text/plain")
            if row[0] == "closed":
                finished.set()

    local = work / "local"
    group = str(time.time_ns())
    profile = local / ("FlashLiteSharedPreviewTests-" + group)
    profile.mkdir(parents=True)
    (profile / "preferences.ini").write_text(f"[Player]\nSpeedPercent={speed * 100}\n", encoding="ascii")
    environment = dict(os.environ, LOCALAPPDATA=str(local), APPDATA=str(local), FLASHLITE_LOCAL_ASSETS_ENABLED="0")
    with ThreadingHTTPServer(("127.0.0.1", 0), Handler) as server:
        threading.Thread(target=server.serve_forever, daemon=True).start()
        show = subprocess.STARTUPINFO()
        show.dwFlags = subprocess.STARTF_USESHOWWINDOW
        process = subprocess.Popen([str(executable), "--isolated-test", f"--test-group={group}",
                                    f"--url=http://127.0.0.1:{server.server_port}/"], env=environment, startupinfo=show)
        try:
            finished.wait(15)
            time.sleep(0.25)
        finally:
            request_close(process.pid, group)
            try:
                process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait(timeout=5)
            server.shutdown()
    log = profile / "battle-background.log"
    console = profile / "prototype.log"
    timing = [line for line in console.read_text(encoding="utf-8").splitlines()
              if " FLASHLITE_INDRA_VIDEO " in line] if console.exists() else []
    return {"speed": speed, "events": sorted(events, key=lambda row: row[1]), "range_requests": requests,
            "log": log.read_text(encoding="utf-8").splitlines() if log.exists() else [],
            "timing": timing, "exit": process.returncode}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--exe", required=True, type=Path)
    parser.add_argument("--reference", required=True, type=Path)
    parser.add_argument("--speeds", type=int, nargs="+", default=(1, 5, 10, 20))
    parser.add_argument("--patched", action="store_true")
    args = parser.parse_args()
    with tempfile.TemporaryDirectory(prefix="fl-indra-") as directory:
        work = Path(directory)
        sample = (ROOT / "build/indra-video-test/probe.swf").read_bytes() if args.patched else compile_probe(work)
        for speed in args.speeds:
            result = play(args.exe.resolve(), work, sample, args.reference.resolve(), speed)
            print(json.dumps(result, ensure_ascii=False), flush=True)
            if args.patched:
                events = result["events"]
                names = [row[0] for row in events]
                assert result["exit"] == 0 and not result["range_requests"]
                assert names.count("closed") == 1 and "first_frame" in names and "game_timeout" not in names
                assert sum("finished reason=NetStream.Play.Stop" in line for line in result["timing"]) == 1
                closed = next(row for row in events if row[0] == "closed")
                requested = next(row for row in events if row[0] == "requested")
                expected = 1.315 if speed >= 10 else 2.648 if speed >= 5 else 5.274
                assert abs(closed[2] - requested[2] - (closed[1] - requested[1]) * speed) < 350
                assert abs(closed[3] - expected) < 0.2 and abs((closed[1] - requested[1]) / 1000 - expected) < 1
