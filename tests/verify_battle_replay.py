"""Check the standalone replay renderer using a synthetic record and an isolated profile."""
from pathlib import Path
import argparse
import ctypes
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import os
import shutil
import struct
import subprocess
import tempfile
import threading
import time
from urllib.parse import parse_qs, urlsplit
import zlib

from verify_local_assets import request_close

ROOT = Path(__file__).resolve().parents[1]


def replay_menu(pid, group, command):
    user32 = ctypes.windll.user32
    user32.FindWindowW.argtypes = [ctypes.c_wchar_p, ctypes.c_wchar_p]
    user32.FindWindowW.restype = ctypes.c_void_p
    user32.GetWindowThreadProcessId.argtypes = [ctypes.c_void_p, ctypes.POINTER(ctypes.c_ulong)]
    user32.PostMessageW.argtypes = [ctypes.c_void_p, ctypes.c_uint, ctypes.c_size_t, ctypes.c_ssize_t]
    window = user32.FindWindowW("FlashLiteSharedShell." + group, None)
    owner = ctypes.c_ulong()
    if not window or not user32.GetWindowThreadProcessId(window, ctypes.byref(owner)) or owner.value != pid:
        raise RuntimeError("Isolated replay test window disappeared")
    if not user32.PostMessageW(window, 0x0111, command, 0):
        raise RuntimeError("Could not send command to isolated replay test window")


def replay_payload(file):
    record = file.read_bytes()
    return zlib.decompress(record[16 + int.from_bytes(record[6:8], "big"):])


def check_bridges(executable, timeout, exchange=False, treasure=False):
    with tempfile.TemporaryDirectory(prefix="flashlite-replay-bridges-") as temporary:
        work = Path(temporary)
        imports = ROOT / "tools/asc"
        source = work / "ReplayFeaturesProbe.as"
        sources = [ROOT / "tests/ReplayFeaturesProbe.as", ROOT / "build/native-daily/NinjaAidLabels.as",
                   ROOT / "build/native-daily/ReplayCapture.as"]
        if exchange:
            source = work / "ExchangeInventoryProbe.as"
            sources = [ROOT / "tests/ExchangeInventoryProbe.as", ROOT / "build/native-daily/ExchangeInventory.as"]
        code = "\n".join(file.read_text(encoding="utf-8") for file in sources)
        if treasure:
            source = work / "TreasureProbe.as"
            fragment = (ROOT / "build/native-daily/ActivityRecovery.asinc").read_text("utf8")
            fragment = fragment[fragment.index("private static var treasureCheckAt"):fragment.index("public static function automationBusy")]
            code = (ROOT / "tests/TreasureProbe.as").read_text("utf8").replace("// INSERT_CHECK", fragment)
        source.write_text(code, encoding="utf-8")
        java = os.environ.get("FLASHLITE_JAVA") or shutil.which("java")
        command = [java, "-jar", str(imports / "asc.jar"), "-AS3"]
        for file in sorted(imports.glob("playerglobal[0-9]*.abc"), key=lambda file: int(file.stem[12:])):
            command.extend(("-import", file.name))
        result = subprocess.run(command + ["-swf", source.stem + ",400,300,24", str(source)],
                                cwd=imports, capture_output=True, timeout=30)
        output = source.with_suffix(".swf")
        if result.returncode or not output.is_file():
            raise RuntimeError(result.stdout.decode(errors="replace") + result.stderr.decode(errors="replace"))
        passed = []
        script = b'''<!doctype html><meta charset=utf-8><embed id="flash" src="/probe.swf"
           type="application/x-shockwave-flash" width="400" height="300" allowscriptaccess="always">
           <script>var p=document.getElementById('flash'),timer=setInterval(function(){
           if(typeof p.flashliteAidProbe!=='function')return;
           clearInterval(timer);
           try{var replay='__flashliteReplayCapture',call=function(op,value){return p[replay](op,value)};
           var values=[p.flashliteAidProbe(),call('probe','0'),call('next','0'),call('chunk','2:0'),
             call('chunk','1:0').slice(0,12),call('release','1'),call('next','1')];
           var ok=values[0]===true&&/^2 100\d{3}$/.test(values[1])&&/^1 100\d{3}$/.test(values[2])&&values[3]===''
             &&values[4]==='4e6f7275746f'&&values[5]==='ok'&&values[6]===values[1];
           fetch(ok?'/pass':'/fail?details='+encodeURIComponent(JSON.stringify(values)))}catch(e){fetch('/fail?details='+encodeURIComponent(String(e)))}
           },100);</script>'''

        if exchange:
            script = b'''<!doctype html><meta charset=utf-8><embed id="flash" src="/probe.swf"
             type="application/x-shockwave-flash" width="400" height="300" allowscriptaccess="always">
             <script>var p=document.getElementById('flash'),timer=setInterval(function(){
             if(typeof p.exchangeInventoryProbe!=='function')return;
             clearInterval(timer);
             var ok=p.exchangeInventoryProbe('initial');
             setTimeout(function(){
               var checks=[ok,p.exchangeInventoryProbe('refresh'),p.exchangeInventoryProbe('reuse')];
               fetch(checks.every(Boolean)?'/pass':'/fail?details='+checks.join(','));
             },1600);
             },100);</script>'''

        if treasure:
            script=script.replace(b"exchangeInventoryProbe",b"treasureProbe")
        class Site(BaseHTTPRequestHandler):
            def log_message(self, *_):
                pass

            def do_GET(self):
                route = urlsplit(self.path)
                if route.path in ("/pass", "/fail"):
                    passed.append(self.path == "/pass" or parse_qs(route.query).get("details", ["missing"])[0])
                if route.path == "/":
                    name = "127.0.0.1" if parse_qs(route.query).get("tag") == ["alpha"] else "localhost"
                    data = (f'<object id=decoy></object><script>document.getElementById("decoy")'
                            '.__flashliteReplayCapture=()=>{throw new TypeError("foreign wrapper")};</script>'
                            f'<iframe src="http://{name}:{self.server.server_port}/game"></iframe>').encode()
                else:
                    data = output.read_bytes() if route.path == "/probe.swf" else script
                self.send_response(200)
                self.send_header("Content-Type", "application/x-shockwave-flash" if self.path == "/probe.swf" else "text/html")
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)

        with ThreadingHTTPServer(("127.0.0.1", 0), Site) as server:
            threading.Thread(target=server.serve_forever, daemon=True).start()
            for name in ("local", "roaming", "tmp"):
                (work / name).mkdir()
            env = dict(os.environ, LOCALAPPDATA=str(work / "local"), APPDATA=str(work / "roaming"),
                       TEMP=str(work / "tmp"), TMP=str(work / "tmp"), FLASHLITE_LOCAL_ASSETS_ENABLED="0")
            group = str(time.time_ns())[:19]
            root = work / "local" / ("FlashLiteSharedPreviewTests-" + group)
            root.mkdir()
            library = work / "chosen-replay-library"
            library.mkdir()
            (root / "preferences.ini").write_text(f"[BattleReplay]\nAutomatic=1\nDirectory={library}\n", encoding="utf-8")
            accounts = [root / "profiles" / (str(number) * 32) for number in (1, 2)]
            for account in accounts:
                account.mkdir(parents=True)
                (account / "profile.ini").write_text("[Profile]\nName=Fixture\n", encoding="ascii")
            startup = subprocess.STARTUPINFO()
            startup.dwFlags = subprocess.STARTF_USESHOWWINDOW
            startup.wShowWindow = 0
            process = subprocess.Popen([str(executable), "--isolated-test", "--test-group=" + group,
                                       f"--shell-test=http://127.0.0.1:{server.server_port}/?fixture=1"], env=env, startupinfo=startup)
            saved = [[], []]
            manual_saved = False
            try:
                end = time.monotonic() + timeout
                while process.poll() is None and time.monotonic() < end:
                    saved = [list(library.glob(f"*-{account.name}/*.nbr")) for account in accounts]
                    if len(passed) >= 2 and (exchange or all(len(files) == 2 for files in saved)):
                        break
                    time.sleep(0.1)
                if all(len(files) == 2 for files in saved):
                    latest = next(file for file in saved[1] if replay_payload(file)[0] == 66)
                    replay_menu(process.pid, group, 371)
                    latest.unlink()
                    replay_menu(process.pid, group, 370)
                    end = time.monotonic() + 4
                    while not latest.exists() and time.monotonic() < end and process.poll() is None:
                        time.sleep(0.05)
                    manual_saved = latest.exists()
            finally:
                request_close(process.pid, group)
                try:
                    process.wait(timeout=12)
                except subprocess.TimeoutExpired:
                    process.terminate()
                    process.wait(timeout=5)
                server.shutdown()
        if exchange:
            if passed != [True, True] or process.returncode:
                raise RuntimeError((passed, process.returncode))
            print("Both profiles passed treasure checks" if treasure else "Both profiles passed exchange inventory, refresh, reuse and exclusion checks")
            return
        if passed != [True, True] or process.returncode or any(len(files) != 2 for files in saved) or not manual_saved:
            for account in accounts:
                log = account / "prototype.log"
                for line in log.read_text(encoding="utf-8", errors="replace").splitlines()[-100:] if log.exists() else ():
                    if "REPLAY_SAVE_FAILED" in line:
                        print(line)
            raise SystemExit(f"Replay fixture failed (report={passed}, exit={process.returncode}, saved={[len(files) for files in saved]}, manual={manual_saved})")
        for files in saved:
            payloads = [replay_payload(file) for file in files]
            if sorted((len(payload), payload[0]) for payload in payloads) != [(100000, 33), (100000, 66)]:
                raise SystemExit("Saved replay payload mismatch")
    print("PASS: cross-origin Flash push, two automatic recordings per account in the configured directory, manual save and ninja aid")


def make_record(payload):
    version = b"NarutoBeta11.40Build301"
    compressed = zlib.compress(payload)
    return b"Noruto" + struct.pack(">H", len(version)) + version + struct.pack(">d", len(compressed)) + compressed


def viewer_title(pid):
    user32 = ctypes.windll.user32
    callback_type = ctypes.WINFUNCTYPE(ctypes.c_int, ctypes.c_void_p, ctypes.c_void_p)
    user32.GetWindowThreadProcessId.argtypes = [ctypes.c_void_p, ctypes.POINTER(ctypes.c_ulong)]
    user32.GetClassNameW.argtypes = [ctypes.c_void_p, ctypes.c_wchar_p, ctypes.c_int]
    user32.GetWindowTextW.argtypes = [ctypes.c_void_p, ctypes.c_wchar_p, ctypes.c_int]
    user32.EnumWindows.argtypes = [callback_type, ctypes.c_void_p]
    found = ""

    def visit(window, unused):
        nonlocal found
        owner = ctypes.c_ulong()
        user32.GetWindowThreadProcessId(window, ctypes.byref(owner))
        if owner.value == pid:
            name = ctypes.create_unicode_buffer(64)
            user32.GetClassNameW(window, name, 64)
            if name.value == "FlashLiteBattleReplay":
                title = ctypes.create_unicode_buffer(240)
                user32.GetWindowTextW(window, title, len(title))
                found = title.value
        return 1

    user32.EnumWindows(callback_type(visit), None)
    return found


def renderer_confirmed(trace):
    try:
        return "rendered 144 frames" in trace.read_text(encoding="utf-16-le", errors="replace")
    except OSError:
        return False


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--exe", type=Path, required=True)
    parser.add_argument("--timeout", type=float, default=55)
    parser.add_argument("--bridges-only", action="store_true")
    parser.add_argument("--official-sample", type=Path, help="Read the official bundled NONE-tag sample")
    parser.add_argument("--exchange-only", action="store_true")
    parser.add_argument("--treasure-only", action="store_true")
    options = parser.parse_args()
    if options.treasure_only:
        check_bridges(options.exe.resolve(), options.timeout, exchange=True, treasure=True)
        return
    if options.exchange_only:
        check_bridges(options.exe.resolve(), options.timeout, exchange=True)
        return
    if options.bridges_only:
        check_bridges(options.exe.resolve(), options.timeout)
        return
    # An AMF null must be rejected only after the installed Flash viewer has
    # bootstrapped its original read-only modules and loaded the local .nbr.
    expected = "缺少战斗信息"
    contents = make_record(b"\x01")
    if options.official_sample:
        original = options.official_sample.read_bytes()
        if not original.startswith(b"Noruto\0\x04NONE"):
            parser.error("This check expects the stock sharedBattle.nbr sample with its NONE tag")
        contents = original
        expected = "播放中"
    with tempfile.TemporaryDirectory(prefix="flashlite-replay-fixture-", ignore_cleanup_errors=True) as temp:
        work = Path(temp)
        record = work / "invalid-content.nbr"
        record.write_bytes(contents)
        trace = record.with_suffix(".nbr.log")
        for name in ("local", "roaming", "tmp"):
            (work / name).mkdir()
        env = dict(os.environ, LOCALAPPDATA=str(work / "local"), APPDATA=str(work / "roaming"),
                   TEMP=str(work / "tmp"), TMP=str(work / "tmp"), FLASHLITE_REPLAY_TEST_FILE=str(record),
                   FLASHLITE_LOCAL_ASSETS_ENABLED="0")
        group = str(time.time_ns())[:19]
        startup = subprocess.STARTUPINFO()
        startup.dwFlags = subprocess.STARTF_USESHOWWINDOW
        startup.wShowWindow = 0
        process = subprocess.Popen([str(options.exe.resolve()), "--isolated-test", "--test-group=" + group],
                                   startupinfo=startup, env=env)
        last = ""
        passed = False
        try:
            until = time.monotonic() + options.timeout
            while process.poll() is None and time.monotonic() < until:
                state = viewer_title(process.pid)
                if state and state != last:
                    print(state, flush=True)
                    last = state
                if expected in state and (not options.official_sample or renderer_confirmed(trace)):
                    passed = True
                    break
                time.sleep(0.25)
        finally:
            if process.poll() is None:
                request_close(process.pid, group)
                try:
                    process.wait(timeout=12)
                except subprocess.TimeoutExpired:
                    process.terminate()
                    process.wait(timeout=5)
        if not passed or process.returncode:
            if trace.exists():
                print("\n".join(trace.read_text(encoding="utf-16-le", errors="replace").splitlines()[-25:]))
            raise SystemExit(f"Replay renderer did not produce the expected result (title={last!r}, exit={process.returncode})")
    print("PASS: independent CEF/Flash viewer, official resource bootstrap, local record load and " +
          ("144 rendered frames" if options.official_sample else "invalid AMF handling"))


if __name__ == "__main__":
    main()
