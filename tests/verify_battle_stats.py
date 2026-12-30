"""Check the battle attributes UI and hooks in the bundled Flash runtime."""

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


PAGE = b'''<!doctype html><meta charset="utf-8"><script>
function statsResult(ok,result){fetch('/result',{method:'POST',body:JSON.stringify({ok,result})});}
</script><embed src="/probe.swf" flashvars="mode=MODE" width="1920" height="929" type="application/x-shockwave-flash" allowScriptAccess="always" wmode="window">'''


def offline_artwork(path: Path) -> bytes:
    movie = path.read_bytes()
    signature = movie[:3]
    if signature not in (b"FWS", b"CWS"):
        raise ValueError("Expected a normalized Flash module")
    body = zlib.decompress(movie[8:]) if signature == b"CWS" else movie[8:]
    offset = (5 + 4 * (body[0] >> 3) + 7) // 8 + 4
    retained = bytearray(body[:offset])
    selector = b"ui.battle.SelectorNinjaItem"
    while offset < len(body):
        start = offset
        tag, = struct.unpack_from("<H", body, offset)
        offset += 2
        size = tag & 63
        if size == 63:
            size, = struct.unpack_from("<I", body, offset)
            offset += 4
        tag_id = tag >> 6
        content = body[offset:offset + size]
        offset += size
        # The official module has an empty dependency with zero imported symbols.
        # Drop that one request so the Flash probe only uses loopback.
        if tag_id == 71 and content == b"https://res.huoying.qq.com/empty.swf\x00\x01\x00\x00\x00":
            continue
        if tag_id in (57, 71):
            raise ValueError("Unexpected external asset in the portrait probe")
        # Keep the official portrait symbol and its artwork. The rest of this
        # module refers to UI classes available only in a running game.
        if tag_id == 82 and content[4:].split(b"\x00", 1)[0] != selector.replace(b".", b"/"):
            continue
        if tag_id in (4, 5, 26, 28, 70, 72, 94):
            continue
        if tag_id == 76:
            tagged = content.find(selector + b"\x00")
            if tagged >= 2:
                filtered = b"\x01\x00" + content[tagged-2:tagged] + selector + b"\x00"
                retained.extend(struct.pack("<H", (76 << 6) | len(filtered)) + filtered)
            continue
        retained.extend(body[start:offset])
    return b"FWS" + movie[3:4] + struct.pack("<I", len(retained) + 8) + retained


def verify(executable: Path, mode: str, native_ui: Path) -> None:
    probe = (ROOT / "build/battle-stats-test/probe.swf").read_bytes()
    artwork = offline_artwork(native_ui)
    done = threading.Event()
    result = {}
    requests = []

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *_):
            pass

        def send(self, data: bytes, mime: str):
            self.send_response(200)
            self.send_header("Content-Type", mime)
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def do_GET(self):
            requests.append(self.path)
            if self.path == "/":
                self.send(PAGE.replace(b"MODE",mode.encode("ascii")), "text/html")
            elif self.path == "/probe.swf":
                self.send(probe, "application/x-shockwave-flash")
            elif self.path == "/native-portraits.swf":
                self.send(artwork, "application/x-shockwave-flash")
            else:
                self.send_error(404)

        def do_POST(self):
            if self.path != "/result":
                self.send_error(404)
                return
            result.update(json.loads(self.rfile.read(int(self.headers["Content-Length"]))))
            self.send(b"ok", "text/plain")
            done.set()

    with tempfile.TemporaryDirectory(prefix="fl-stats-") as temp, ThreadingHTTPServer(("127.0.0.1",0), Handler) as server:
        threading.Thread(target=server.serve_forever, daemon=True).start()
        group = str(time.time_ns())
        show = subprocess.STARTUPINFO()
        show.dwFlags = subprocess.STARTF_USESHOWWINDOW
        env = dict(os.environ, LOCALAPPDATA=temp, APPDATA=temp, FLASHLITE_LOCAL_ASSETS_ENABLED="0")
        process = subprocess.Popen([str(executable),"--isolated-test",f"--test-group={group}",
                                    f"--url=http://127.0.0.1:{server.server_port}/"], env=env,startupinfo=show)
        try:
            done.wait(15)
        finally:
            request_close(process.pid, group)
            try:
                process.wait(timeout=8)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait(timeout=5)
            server.shutdown()
        log = (Path(temp) / f"FlashLiteSharedPreviewTests-{group}" / "prototype.log").read_text(encoding="utf-8")
        if process.returncode != 0 or not result.get("ok"):
            diagnostic = "\n".join(line for line in log.splitlines() if "FLASHLITE_BATTLE_STATS " in line)
            raise RuntimeError(f"FlashLite exit={process.returncode}; battle panel result={result}; requests={requests}\n{diagnostic}")
        expected = ["speed_sync pos=101 before=1001 after=1234",
                    "skill_buff pos=101 id=40600145 action=1 layers=2 order=1234",
                    "skill_buff pos=101 id=40600145 action=3 layers=7 order=1234",
                    "skill_buff pos=101 id=40400212 action=2 layers=0 order=1234",
                    "fight_property source=round type=73 side=0 bodyAttackPercent=12 bodyAttackConstant=250 ninjaAttackPercent=12",
                    "fight_property source=action type=73 side=1 bodyDefensePercent=-8 ninjaDefensePercent=-15 ninjaDefenseRate=700",
                    "fight_property source=action type=73 side=absent speedPercent=0",
                    "fight_properties=3",
                    "攻击  +12%、-12%/层×2 | 防御  -8%/层×2 | 忍术  +12%、+10%/层×2 | 抗性  -8%、-10%/层×2、-15%",
                    "modifier_display pos=101 cause=effects value=none",
                    "attribute_proc pos=101 buff=40600930 count=2 values=6:14,7:5",
                    "attribute_proc pos=101 buff=40600930 count=3 values=6:14,7:5",
                    "attribute_proc pos=101 buff=40600925 count=1 values=6:8,7:5",
                    "attribute_proc pos=101 buff=40620130 count=2 values=4:25",
                    "attribute_proc pos=101 buff=40600289 count=1 values=5:-2,7:-2",
                    "神威·虚空转移 · 本场×2 | 单次 攻击 +25%",
                    "直伤指数 116.7（第2次＝100）",
                    "直伤指数 119.4（第8次＝100）",
                    "录像拟合 · 雷狱·炎袭 / 目标黑炎同步",
                    "attribute_proc pos=101 buff=21411824 count=1 values=4:6,6:6",
                    "attribute_proc pos=100 buff=40630016 count=1 values=5:5",
                    "追打次数  +2次（2级暴走）",
                    "锁到面板 60%（衰弱）",
                    "skill_desc_unavailable buff=40600145" if mode == "changed-description" else
                    "skill_desc buff=40600145 step=2 cap=10"]
        missing = [line for line in expected if line not in log]
        if missing:
            raise RuntimeError(f"Missing battle diagnostics: {missing}")
        if "speedPercent=99" in log or "speedConstant=999" in log:
            raise RuntimeError("Battle diagnostics logged a replay or a field absent from the message")
        if any(marker in log for marker in ("buff=40600930 count=11", "buff=40620130 count=4", "buff=21411824 count=2", "pos=100 buff=21411824",
                                             "成长乘算估算", "已识别效果乘算估算")):
            raise RuntimeError("Duplicate growth event or an unsupported composite percentage")
    print(f"PASS ({mode}): live values, skill percentages, diagnostics, portraits, selection, cleanup ({result['result']})")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--exe", type=Path, required=True)
    parser.add_argument("--native-ui", type=Path, required=True, help="Normalized original BattleStartUI.swf")
    args = parser.parse_args()
    executable = args.exe.resolve()
    for mode in ("cold","warm","changed-description"):
        verify(executable, mode, args.native_ui)
