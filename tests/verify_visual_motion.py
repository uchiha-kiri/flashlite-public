"""Build the project visual interpolator with a synthetic map and battle.
Run only that SWF in an isolated, silent loopback FlashLite process.
"""
import argparse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import struct
import subprocess
import tempfile
import threading
import time
import zlib

from verify_local_assets import ROOT, request_close


PAGE = b"""<!doctype html><meta charset="utf-8"><script>
function probeResult(result) { fetch('/result',{method:'POST',body:JSON.stringify(result)}); }
</script><embed src="/probe.swf" width="640" height="300"
type="application/x-shockwave-flash" allowScriptAccess="always" wmode="window">"""


def with_title_clip(swf):
    """Bind our synthetic two-frame animated title to probes.TitleBackground."""
    body = zlib.decompress(swf[8:]) if swf[:3] == b'CWS' else swf[8:]
    offset = (5 + 4 * (body[0] >> 3) + 7) // 8 + 4
    while offset < len(body):
        start = offset
        raw, = struct.unpack_from('<H', body, offset)
        offset += 2
        size = raw & 63
        if size == 63:
            size, = struct.unpack_from('<I', body, offset)
            offset += 4
        if raw >> 6 == 76:
            count, = struct.unpack_from('<H', body, offset)
            if count != 1:
                raise ValueError('Unexpected ASC symbol table')
            symbols = (struct.pack('<H', 2) + body[offset+2:offset+size] +
                       struct.pack('<H', 1) + b'probes.TitleBackground\0')
            sprite = struct.pack('<6H', 39 << 6 | 10, 1, 2, 64, 64, 0)
            tag = struct.pack('<HI', 76 << 6 | 63, len(symbols)) + symbols
            body = body[:start] + sprite + tag + body[offset+size:]
            # The actual HUD receiving this ABC is SWF 13, ASC defaults to 10.
            return b'FWS\x0d' + struct.pack('<I', len(body) + 8) + body
        offset += size
    raise ValueError('No symbol table in ASC output')


def compile_probe(work):
    imports = ROOT / 'tools/asc'
    source = work / 'VisualMotionProbe.as'
    source.write_bytes(b'\n'.join((ROOT / name).read_bytes() for name in (
        'build/native-daily/VisualMotion.as', 'build/native-daily/ReducedEffects.as',
        'tests/ReducedEffectsProbe.as', 'tests/VisualMotionProbe.as')))
    cmd = [str(ROOT / 'tools/jdk/bin/java.exe'), '-jar', 'asc.jar', '-AS3']
    for abc in sorted(imports.glob('playerglobal*.abc'), key=lambda p: int(p.stem[12:])):
        cmd.extend(['-import', abc.name])
    cmd.extend(['-swf', 'VisualMotionProbe,640,300,30', str(source)])
    res = subprocess.run(cmd, cwd=imports, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=60)
    if res.returncode or b'bytes written' not in res.stdout:
        raise RuntimeError(res.stdout.decode(errors='replace'))
    return with_title_clip(source.with_suffix('.swf').read_bytes())


def run_fixture(exe, work, data):
    complete = threading.Event()
    result = {}

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *_):
            pass

        def do_GET(self):
            if self.path not in ('/', '/probe.swf'):
                self.send_error(404)
                return
            body, mime = (PAGE, 'text/html') if self.path == '/' else (data, 'application/x-shockwave-flash')
            self.send_response(200)
            self.send_header('Content-Type', mime)
            self.send_header('Content-Length', str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_POST(self):
            if self.path != '/result':
                self.send_error(404)
                return
            result.update(json.loads(self.rfile.read(int(self.headers['Content-Length']))))
            self.send_response(204)
            self.end_headers()
            complete.set()

    with ThreadingHTTPServer(('127.0.0.1', 0), Handler) as server:
        threading.Thread(target=server.serve_forever, daemon=True).start()
        group = str(time.time_ns())
        show = subprocess.STARTUPINFO()
        show.dwFlags = subprocess.STARTF_USESHOWWINDOW
        env = dict(os.environ, LOCALAPPDATA=str(work), APPDATA=str(work), FLASHLITE_LOCAL_ASSETS_ENABLED='0')
        args = [str(exe.resolve()), '--isolated-test', '--test-group=' + group,
                f'--url=http://127.0.0.1:{server.server_port}/']
        proc = subprocess.Popen(args, env=env, startupinfo=show)
        try:
            complete.wait(15)
        finally:
            request_close(proc.pid, group)
            try:
                proc.wait(timeout=8)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait(timeout=5)
            server.shutdown()

    print(json.dumps(result, ensure_ascii=False))
    if not result or proc.returncode or result['errors']:
        raise RuntimeError(f'Flash fixture failed, exit {proc.returncode}')
    return result


def verify(exe, work):
    result = run_fixture(exe, work, compile_probe(work))
    if result['ticks'] != 135 or result['rate'] != 30:
        raise RuntimeError(f'Unexpected game clock in VisualMotion probe: {result}')
    if not 3800 < result['elapsed'] < 6400:
        raise RuntimeError('Expected a 30 Hz native clock over the 135-frame probe')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--exe', type=Path, default=ROOT / 'FlashLite.exe')
    args = parser.parse_args()
    with tempfile.TemporaryDirectory(prefix='FlashLite-motion-') as temp:
        verify(args.exe, Path(temp))
