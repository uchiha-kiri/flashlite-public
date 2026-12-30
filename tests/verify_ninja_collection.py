"""Exercise collection controls and training with synthetic data in the local player."""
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

from verify_local_assets import ROOT, request_close


def compile_fixture(work: Path) -> bytes:
    native = ROOT / "build/native-daily"
    asc = ROOT / "tools/asc"
    for path in [*native.glob("NinjaCollection*.asinc"), native / "AwakeMaterials.asinc",
                 ROOT / "tests/fixtures/CollectionProbe.as"]:
        shutil.copyfile(path, work / path.name)
    args = [str(ROOT / "tools/jdk/bin/java.exe"), "-jar", "asc.jar", "-AS3"]
    for f in sorted(asc.glob("playerglobal*.abc"), key=lambda p: int(p.stem[12:])):
        args += ["-import", f.name]
    r = subprocess.run(args + ["-swf", "CollectionProbe,800,600,30", str(work / "CollectionProbe.as")],
                       cwd=asc, capture_output=True)
    if r.returncode or not (work / "CollectionProbe.swf").is_file():
        raise RuntimeError((r.stdout + r.stderr).decode("utf-8", "replace"))
    return (work / "CollectionProbe.swf").read_bytes()


def run(exe: Path) -> None:
    done = threading.Event()
    result = {}

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *_):
            pass

        def do_GET(self):
            if self.path == "/":
                body = b"""<!doctype html><script>
                function statsResult(ok,detail){fetch('/result',{method:'POST',body:JSON.stringify({ok,detail})})}
                </script><embed src="/probe.swf" width="800" height="600"
                type="application/x-shockwave-flash" allowScriptAccess="always" wmode="window">"""
                mime = "text/html"
            elif self.path == "/probe.swf":
                body, mime = probe, "application/x-shockwave-flash"
            else:
                self.send_error(404)
                return
            self.send_response(200)
            self.send_header("Content-Type", mime)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_POST(self):
            if self.path != "/result":
                self.send_error(404)
                return
            result.update(json.loads(self.rfile.read(int(self.headers["Content-Length"]))))
            self.send_response(204)
            self.end_headers()
            done.set()

    with tempfile.TemporaryDirectory(prefix="fl-collection-") as temp, ThreadingHTTPServer(("127.0.0.1", 0), Handler) as server:
        probe = compile_fixture(Path(temp))
        threading.Thread(target=server.serve_forever, daemon=True).start()
        group = str(time.time_ns())
        startup = subprocess.STARTUPINFO()
        startup.dwFlags = subprocess.STARTF_USESHOWWINDOW
        env = dict(os.environ, LOCALAPPDATA=temp, APPDATA=temp, FLASHLITE_LOCAL_ASSETS_ENABLED="0")
        p = subprocess.Popen([str(exe), "--isolated-test", f"--test-group={group}",
                              f"--url=http://127.0.0.1:{server.server_port}/"], env=env, startupinfo=startup)
        try:
            done.wait(15)
        finally:
            request_close(p.pid, group)
            try:
                p.wait(timeout=8)
            except subprocess.TimeoutExpired:
                p.terminate()
                p.wait(timeout=5)
            server.shutdown()
        if p.returncode or not result.get("ok"):
            raise RuntimeError(f"exit={p.returncode} result={result}")
        print(result["detail"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--exe", type=Path, default=ROOT / "FlashLite.exe")
    run(parser.parse_args().exe.resolve())
