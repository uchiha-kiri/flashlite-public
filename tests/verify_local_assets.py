"""Hidden end-to-end CEF + Flash local-asset regression, using only loopback.

Run with tools/python/python.exe tests/verify_local_assets.py
after building FlashLite.exe. --prepare-only compiles the self-authored AS3
fixture and writes a synthetic archive without starting the application.
No game account, existing profile, or official game endpoint is used.
"""
from __future__ import annotations

import argparse
from collections import Counter
import ctypes
import hashlib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import threading
import time
from urllib.parse import parse_qs, quote, urlsplit


ROOT = Path(__file__).resolve().parents[1]
VERSION = "/NarutoBeta11.39Build302"
FLASH_ASSET = VERSION + "/assets/flash_url_loader.bin"
FLASH_LOCAL = b"LOCAL-FLASH-URLLOADER\x00\x01\x7f\x80\xff"
FLASH_ONLINE = b"ONLINE-FLASH-URLLOADER\x00\xff"
INDEX_MIME = "application/octet-stream"
LEARNED_ASSET = VERSION + "/assets/learned.bin"
LEARNED_BYTES = b"\x00\x01\x7f\x80\xffcache" * 5000
ENABLED_MODES = {"enabled", "learn-cold", "learn-warm"}
HIT_MODES = {"enabled", "learn-warm"}


HTML = r'''<!doctype html><meta charset="utf-8"><title>Local assets isolated fixture</title>
<style>body{margin:0;background:#fff}</style><script>
"use strict";
var config=__CONFIG__, round=config.round, failures=[], responses=[];
function hex(buffer){return Array.from(new Uint8Array(buffer)).map(function(x){return ('0'+x.toString(16)).slice(-2)}).join('')}
function asciiHex(text){return Array.from(text).map(function(x){return ('0'+x.charCodeAt(0).toString(16)).slice(-2)}).join('')}
async function checkCase(item){
 var abort=new AbortController(), timer=setTimeout(function(){abort.abort()},12000);
 try{
  var headers={'X-FlashLite-Case':item.id,'X-FlashLite-Round':String(round)};
  if(item.range)headers.Range='bytes=0-7';
  var options={method:item.method,headers:headers,cache:'no-store',signal:abort.signal};
  if(item.method==='POST')options.body='synthetic-post-only';
  var response=await fetch(item.url,options), actual=hex(await response.arrayBuffer());
  var local=config.enabled&&item.local, online='ONLINE|'+item.method+'|'+item.id+'|'+round;
  if(item.range)online=online.slice(0,8);
 var expected=item.method==='HEAD'?'':local||item.fixed?item.hex:asciiHex(online);
  var mark=response.headers.get('X-FlashLite-Online'), expectedStatus=item.range?206:200;
  var ok=actual===expected&&response.status===expectedStatus&&(local?mark!== '1':mark==='1');
  var row={id:item.id,ok:ok,status:response.status,localExpected:!!local,actual:actual,expected:expected,
    onlineHeader:mark,mime:response.headers.get('Content-Type')};
  responses.push(row);if(!ok)failures.push(item.id);
 }catch(error){responses.push({id:item.id,ok:false,error:String(error)});failures.push(item.id)}
 finally{clearTimeout(timer)}
}
function flashCheck(){return new Promise(function(resolve){
 var done=false,token=config.mode+'-'+round;
 var timeout=setTimeout(function(){finish({ok:false,error:'Flash URLLoader timed out'})},18000);
 function finish(row){if(done)return;done=true;clearTimeout(timeout);resolve(row)}
 window.flashAssetResult=function(returnedToken,loaded,actual,error){
  if(returnedToken!==token)return;
  var expected=config.enabled?config.flashLocal:config.flashOnline;
  finish({ok:loaded===true&&actual===expected,loaded:loaded,actual:actual,expected:expected,error:error});
 };
 var object=document.createElement('object');object.id='flashAssetProbe';
 object.type='application/x-shockwave-flash';object.data='/probe.swf';object.width='64';object.height='64';
 var values={movie:'/probe.swf',allowScriptAccess:'always',allowNetworking:'all',wmode:'opaque',
  FlashVars:'token='+encodeURIComponent(token)+'&asset='+encodeURIComponent(location.origin+config.flashPath+'?v='+(round+100))};
 Object.keys(values).forEach(function(key){var p=document.createElement('param');p.name=key;p.value=values[key];object.appendChild(p)});
 document.body.appendChild(object);
})}
window.addEventListener('load',async function(){
 var flashPromise=flashCheck();
 await Promise.all(config.cases.map(checkCase));
 var flash=await flashPromise;if(!flash.ok)failures.push('flash-url-loader');
 await fetch('/report',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({
  mode:config.mode,round:round,passed:failures.length===0,failures:failures,responses:responses,flash:flash})});
 if(round+1<config.rounds)setTimeout(function(){location.replace('/test?mode='+config.mode+'&round='+(round+1))},150);
});
</script><body><p>Isolated synthetic local asset fixture.</p></body>'''


def make_archive(work: Path) -> tuple[Path, Path, list[dict]]:
    archive = work / "archive"
    entries: dict[str, dict] = {}
    cases = []

    def resource(path: str, content: bytes, *, disk: bytes | None = None,
                 missing: bool = False, directory: bool = False, wrong_size: bool = False):
        target = archive / "files" / path.lstrip("/")
        target.parent.mkdir(parents=True, exist_ok=True)
        if directory:
            target.mkdir()
        elif not missing:
            target.write_bytes(content if disk is None else disk)
        entries[path] = {"size": len(content) + (7 if wrong_size else 0),
                         "sha": hashlib.sha256(content).hexdigest(), "content": content}

    def case(identifier: str, path: str, *, local: bool = True, query: str = "", method: str = "GET", range_: bool = False):
        url = quote(path, safe="/%") + query
        cases.append({"id": identifier, "url": url, "method": method, "local": local,
                      "hex": entries[path]["content"].hex() if path in entries else "", "range": range_})

    paths = {
        "hit": VERSION + "/assets/ordinary.bin",
        "unicode": VERSION + "/assets/中文 素材.bin",
        "double-dot-name": VERSION + "/assets/lingshexianrui..swf",
        "package-bytes": VERSION + "/flash/archives/synthetic.pkg",
        "battle-background-off": VERSION + "/assets/battle/scene/10003.jpg",
        "world-background-off": VERSION + "/assets/scene/map/10003/sceneMap.jpg",
        "world-tile-off": VERSION + "/assets/scene/map/10003/ImgItem/045e526695ab5764ebd73ff32beb35ae.jpg",
    }
    for name, path in paths.items():
        resource(path, b"LOCAL|" + name.encode() + (b"\x00\x80\xffPKG" if name == "package-bytes" else b""))
        case(name, path)
    for identifier, query in (("cache-v", "?v=101"), ("cache-t", "?t=102"),
                              ("cache-underscore", "?_=103"), ("cache-combined", "?v=101&t=102&_=103"),
                              ("cache-bare-number", "?104")):
        case(identifier, paths["hit"], query=query)
    case("unknown-query", paths["hit"], local=False, query="?session=synthetic")
    case("non-numeric-cache-query", paths["hit"], local=False, query="?v=unexpected")
    case("head", paths["hit"], local=False, method="HEAD")
    case("post", paths["hit"], local=False, method="POST")
    case("range", paths["hit"], local=False, range_=True)
    for name, options in (("missing", {"missing": True}), ("hash-mismatch", {"disk": b"BAD-BYTES"}),
                          ("size-mismatch", {"wrong_size": True}), ("directory-replacement", {"directory": True})):
        path = VERSION + "/assets/" + name + ".bin"
        resource(path, b"GOOD-DATA" if name == "hash-mismatch" else b"LOCAL|" + name.encode(), **options)
        case(name, path, local=False)
    case("unindexed", VERSION + "/assets/not-in-index.bin", local=False)
    case("unknown-version", "/NarutoBeta99.99Build999/assets/ordinary.bin", local=False)
    for name, tail in (("flash-module", "/flash/modules/SyntheticPlugin.swf"),
                       ("resource-manifest", "/resource.cfg"), ("crossdomain", "/assets/crossdomain.xml"),
                       ("version-script", "/config/version.js"), ("minigame-entry", "/assets/miniGame/MiniGameEntry.swf")):
        path = VERSION + tail
        resource(path, b"SHOULD-NEVER-REPLACE|" + name.encode())
        case(name, path, local=False)
    trap = VERSION + "/outside.bin"
    resource(trap, b"PATH-TRAVERSAL-MUST-NOT-READ")
    for name, encoded in (("traversal-slash", "%2e%2e%2foutside.bin"),
                           ("traversal-backslash", "%5c..%5coutside.bin"),
                           ("double-encoded-traversal", "%252e%252e%252foutside.bin")):
        case(name, VERSION + "/assets/" + encoded, local=False)
    for number in range(3):
        resource(VERSION + f"/assets/concurrent-{number}.bin", f"LOCAL-CONCURRENT-{number}".encode())
    for number in range(24):
        case(f"concurrent-{number:02}", VERSION + f"/assets/concurrent-{number % 3}.bin", query=f"?v={number+200}")
    resource(FLASH_ASSET, FLASH_LOCAL)
    lines = [f"FLASSET1\t{len(entries)}"]
    for path in sorted(entries, key=lambda value: value.encode("utf-8")):
        item = entries[path]
        lines.append(f"{path}\t{item['size']}\t{item['sha']}\t{INDEX_MIME}")
    index = archive / "assets.index"
    index.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    return archive, index, cases


def compile_flash_fixture(work: Path) -> Path:
    imports = ROOT / "tools/asc"
    compiler = imports / "asc.jar"
    libraries = sorted(imports.glob("playerglobal[0-9]*.abc"), key=lambda item: int(item.stem[12:]))
    if not compiler.is_file() or not libraries:
        raise RuntimeError("Missing tools/asc dependencies; run scripts/prepare_dependencies.py first")
    private = ROOT / "tools/jdk/bin/java.exe"
    java = str(private) if private.is_file() else os.environ.get("FLASHLITE_JAVA")
    if not java:
        home = os.environ.get("JAVA_HOME")
        candidate = Path(home) / "bin/java.exe" if home else None
        java = str(candidate) if candidate and candidate.is_file() else shutil.which("java")
    if not java:
        raise RuntimeError("Java is required to compile the URLLoader fixture (JAVA_HOME, FLASHLITE_JAVA or PATH)")
    source = work / "LocalAssetsProbe.as"
    shutil.copyfile(ROOT / "tests/LocalAssetsProbe.as", source)
    command = [java, "-jar", str(compiler), "-AS3"]
    for library in libraries:
        command += ["-import", library.name]
    command += ["-swf", "LocalAssetsProbe,64,64,24", str(source)]
    result = subprocess.run(command, cwd=imports, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=45)
    swf = source.with_suffix(".swf")
    if result.returncode or not swf.is_file() or b"bytes written" not in result.stdout:
        raise RuntimeError("AS3 fixture compilation failed: " + result.stdout.decode(errors="replace")[-4000:])
    return swf


class State:
    def __init__(self, swf: Path, cases: list[dict]):
        self.swf = swf.read_bytes()
        self.cases = cases
        self.mode = "enabled"
        self.rounds = 3
        self.lock = threading.Lock()
        self.requests: list[dict] = []
        self.reports: list[dict] = []


def handler_type(state: State):
    class Handler(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"

        def log_message(self, *_):
            pass

        def respond(self, body: bytes, mime: str, status: int = 200, extra: dict | None = None,
                    cache_control: str = "no-store, max-age=0"):
            self.send_response(status)
            self.send_header("Content-Type", mime)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", cache_control)
            self.send_header("Connection", "close")
            for name, value in (extra or {}).items():
                self.send_header(name, str(value))
            self.end_headers()
            if self.command != "HEAD":
                try:
                    self.wfile.write(body)
                except (BrokenPipeError, ConnectionResetError):
                    pass

        def route(self):
            parsed = urlsplit(self.path)
            if parsed.path == "/report" and self.command == "POST":
                size = int(self.headers.get("Content-Length", "0"))
                if not 0 < size <= 256000:
                    self.respond(b"bad report", "text/plain", 400)
                    return
                report = json.loads(self.rfile.read(size))
                with state.lock:
                    state.reports.append(report)
                print(f"{state.mode}: round {report.get('round')} reported "
                      f"{'PASS' if report.get('passed') else 'FAIL'}", flush=True)
                self.respond(b"OK", "text/plain")
                return
            with state.lock:
                state.requests.append({"mode": state.mode, "method": self.command, "path": self.path,
                    "case": self.headers.get("X-FlashLite-Case"), "round": self.headers.get("X-FlashLite-Round"),
                    "range": self.headers.get("Range")})
            if parsed.path == "/test":
                arguments = parse_qs(parsed.query)
                config = {"mode": state.mode, "enabled": state.mode in HIT_MODES, "rounds": state.rounds,
                    "round": int(arguments.get("round", ["0"])[0]), "cases": state.cases,
                    "flashPath": FLASH_ASSET, "flashLocal": (FLASH_ONLINE if state.mode.startswith("learn-") else FLASH_LOCAL).hex(),
                    "flashOnline": FLASH_ONLINE.hex()}
                body = HTML.replace("__CONFIG__", json.dumps(config, ensure_ascii=True)).encode()
                self.respond(body, "text/html; charset=utf-8", extra={
                    "Content-Security-Policy": "default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'unsafe-inline'; object-src 'self'; connect-src 'self'"})
            elif parsed.path == "/probe.swf":
                self.respond(state.swf, "application/x-shockwave-flash")
            elif parsed.path == "/crossdomain.xml":
                self.respond(b'<?xml version="1.0"?><cross-domain-policy><allow-access-from domain="127.0.0.1" /></cross-domain-policy>', "text/xml")
            else:
                if self.command == "POST":
                    self.rfile.read(min(int(self.headers.get("Content-Length", "0")), 65536))
                identifier = self.headers.get("X-FlashLite-Case", "unlabelled")
                round_number = self.headers.get("X-FlashLite-Round", "0")
                bodies = {FLASH_ASSET: FLASH_ONLINE, LEARNED_ASSET: LEARNED_BYTES}
                body = bodies.get(parsed.path, f"ONLINE|{self.command}|{identifier}|{round_number}".encode())
                status = 206 if self.headers.get("Range") else 200
                extra = {"X-FlashLite-Online": "1"}
                if status == 206:
                    total = len(body)
                    body = body[:8]
                    extra["Content-Range"] = f"bytes 0-{len(body)-1}/{total}"
                cache_control = "public, max-age=0" if state.mode.startswith("learn-") and parsed.path in bodies else "no-store"
                self.respond(body, INDEX_MIME, status, extra, cache_control)

        do_GET = route
        do_HEAD = route
        do_POST = route

    return Handler


def request_close(pid: int, group: str):
    user32 = ctypes.windll.user32
    callback_type = ctypes.WINFUNCTYPE(ctypes.c_int, ctypes.c_void_p, ctypes.c_void_p)
    user32.GetWindowThreadProcessId.argtypes = [ctypes.c_void_p, ctypes.POINTER(ctypes.c_ulong)]
    user32.GetClassNameW.argtypes = [ctypes.c_void_p, ctypes.c_wchar_p, ctypes.c_int]
    user32.PostMessageW.argtypes = [ctypes.c_void_p, ctypes.c_uint, ctypes.c_size_t, ctypes.c_ssize_t]
    user32.EnumWindows.argtypes = [callback_type, ctypes.c_void_p]

    def visit(window, unused):
        found = ctypes.c_ulong()
        user32.GetWindowThreadProcessId(window, ctypes.byref(found))
        if found.value == pid:
            name = ctypes.create_unicode_buffer(256)
            user32.GetClassNameW(window, name, 256)
            if name.value == "FlashLiteSharedShell." + group:
                user32.PostMessageW(window, 0x10, 0, 0)
        return 1

    user32.EnumWindows(callback_type(visit), None)


def run_process(executable: Path, work: Path, archive: Path, index: Path,
                state: State, server: ThreadingHTTPServer, mode: str, timeout: float) -> dict:
    import psutil
    state.mode = mode
    state.rounds = 3 if mode == "enabled" else 1
    group = str(time.time_ns())[:19]
    sandbox = work / mode
    for name in ("local", "roaming", "temp"):
        (sandbox / name).mkdir(parents=True, exist_ok=True)
    environment = dict(os.environ, LOCALAPPDATA=str(sandbox / "local"), APPDATA=str(sandbox / "roaming"),
        TEMP=str(sandbox / "temp"), TMP=str(sandbox / "temp"), FLASHLITE_LOCAL_ASSETS_ROOT=str(archive),
        FLASHLITE_LOCAL_ASSETS_INDEX=str(index), FLASHLITE_LOCAL_ASSETS_ENABLED="1" if mode in ENABLED_MODES else "0",
        FLASHLITE_LOCAL_ASSETS_LEARN="1" if mode.startswith("learn-") else "0")
    startup = subprocess.STARTUPINFO()
    startup.dwFlags = subprocess.STARTF_USESHOWWINDOW
    startup.wShowWindow = 0
    url = f"http://127.0.0.1:{server.server_port}/test?mode={mode}&round=0"
    print(f"Starting hidden {mode} run ({state.rounds} page rounds)...", flush=True)
    process = subprocess.Popen([str(executable), "--isolated-test", "--test-group=" + group, "--url=" + url],
        cwd=ROOT, env=environment, startupinfo=startup, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    owner = psutil.Process(process.pid)
    children = {}
    failure = None
    forced = False
    started = time.monotonic()
    try:
        while time.monotonic() - started < timeout:
            if process.poll() is not None:
                failure = f"Host exited before completing reports (exit {process.returncode})"
                break
            try:
                for child in owner.children(recursive=True):
                    children[(child.pid, child.create_time())] = child
            except psutil.NoSuchProcess:
                pass
            with state.lock:
                done = [item for item in state.reports if item.get("mode") == mode]
            if len(done) == state.rounds:
                if mode != "learn-cold" or len(list((archive / "FlashLiteCache").glob("*.flasset"))) >= 2:
                    break
            time.sleep(0.1)
        else:
            failure = f"Timed out after {timeout:g}s waiting for CEF/Flash reports"
    except Exception as exc:
        failure = str(exc)
    finally:
        if process.poll() is None:
            request_close(process.pid, group)
            try:
                process.wait(timeout=8)
            except subprocess.TimeoutExpired:
                forced = True
                for child in children.values():
                    try:
                        if child.is_running():
                            child.terminate()
                    except (psutil.NoSuchProcess, psutil.AccessDenied):
                        pass
                process.terminate()
                try:
                    process.wait(timeout=4)
                except subprocess.TimeoutExpired:
                    process.kill()
                    process.wait(timeout=4)
        remaining = [child for child in children.values() if child.is_running()]
        _, remaining = psutil.wait_procs(remaining, timeout=3)
        if remaining:
            forced = True
            for child in remaining:
                try:
                    child.kill()
                except (psutil.NoSuchProcess, psutil.AccessDenied):
                    pass
            psutil.wait_procs(remaining, timeout=3)
    with state.lock:
        reports = [item for item in state.reports if item.get("mode") == mode]
        requests = [item for item in state.requests if item["mode"] == mode]
    checks = {"all_rounds_reported": len(reports) == state.rounds,
              "cef_response_bytes": len(reports) == state.rounds and all(
                  len(item.get("responses", [])) == len(state.cases) and all(row.get("ok") for row in item["responses"]) for item in reports),
              "flash_urlloader_bytes": len(reports) == state.rounds and all(item.get("flash", {}).get("ok") for item in reports),
              "clean_process_shutdown": process.returncode == 0 and not forced}
    count = Counter(item["case"] for item in requests if item["case"])
    expect_local = mode in HIT_MODES
    expected = {case["id"]: 0 if expect_local and case["local"] else state.rounds for case in state.cases}
    checks["http_requests_match_fallback_policy"] = all(count[name] == number for name, number in expected.items())
    checks["flash_http_hit_or_fallback"] = sum(urlsplit(item["path"]).path == FLASH_ASSET for item in requests) == (0 if expect_local else state.rounds)
    checks["loopback_pages_refreshed"] = sum(urlsplit(item["path"]).path == "/test" for item in requests) == state.rounds
    mismatches = {name: {"expected": number, "actual": count[name]} for name, number in expected.items() if count[name] != number}
    if not all(checks.values()) and not failure:
        failure = "Failed checks: " + ", ".join(name for name, passed in checks.items() if not passed)
    result = {"mode": mode, "passed": failure is None and all(checks.values()), "failure": failure, "checks": checks,
        "exit": process.returncode, "forced_cleanup": forced, "seconds": round(time.monotonic() - started, 2),
        "profile_root": str(sandbox), "requests": requests, "request_count_mismatches": mismatches, "reports": reports}
    print(json.dumps({"mode": mode, "passed": result["passed"], "checks": checks, "failure": failure}), flush=True)
    return result


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--exe", type=Path, default=ROOT / "FlashLite.exe")
    parser.add_argument("--timeout", type=float, default=80, help="Maximum seconds for each isolated host run")
    parser.add_argument("--prepare-only", action="store_true", help="Compile/generate synthetic fixtures without starting FlashLite")
    arguments = parser.parse_args(argv)
    if os.name != "nt":
        parser.error("This native CEF/Flash regression requires Windows")
    if arguments.timeout <= 0:
        parser.error("--timeout must be positive")
    work = ROOT / "build" / ("local-assets-test-" + str(time.time_ns())[:19])
    work.mkdir(parents=True)
    result = {"passed": False, "work": str(work), "network_scope": "127.0.0.1 only", "runs": []}
    server = None
    try:
        archive, index, cases = make_archive(work)
        swf = compile_flash_fixture(work)
        result["fixture"] = {"archive": str(archive), "index": str(index), "swf_bytes": swf.stat().st_size,
                             "cases_per_round": len(cases), "self_authored_flash": True}
        if arguments.prepare_only:
            print(json.dumps({"prepared": True, "executed": False, **result["fixture"]}), flush=True)
            return 0
        if not arguments.exe.is_file():
            raise RuntimeError("FlashLite.exe is missing; build the product before running this regression")
        state = State(swf, cases)
        server = ThreadingHTTPServer(("127.0.0.1", 0), handler_type(state))
        server.daemon_threads = True
        threading.Thread(target=server.serve_forever, daemon=True).start()
        for mode in ("enabled", "disabled"):
            result["runs"].append(run_process(arguments.exe.resolve(), work, archive, index, state, server, mode, arguments.timeout))
        fresh = work / "empty-shared-cache"
        fresh.mkdir()
        state.cases = [
            {"id": "learned", "url": LEARNED_ASSET + "?v=1", "method": "GET", "local": True, "fixed": True,
             "hex": LEARNED_BYTES.hex(), "range": False},
            {"id": "no-store", "url": VERSION + "/assets/no-store.bin", "method": "GET", "local": False, "range": False},
        ]
        result["runs"].append(run_process(arguments.exe.resolve(), work, fresh, fresh / "no-index.tsv", state, server, "learn-cold", arguments.timeout))
        state.cases[0]["url"] = LEARNED_ASSET + "?v=2"
        result["runs"].append(run_process(arguments.exe.resolve(), work, fresh, fresh / "no-index.tsv", state, server, "learn-warm", arguments.timeout))
        result["runs"].append(run_process(arguments.exe.resolve(), work, fresh, fresh / "no-index.tsv", state, server, "learn-disabled", arguments.timeout))
        result["cache_files"] = len(list((fresh / "FlashLiteCache").glob("*.flasset")))
        result["passed"] = all(run["passed"] for run in result["runs"])
        result["passed"] = result["passed"] and result["cache_files"] == 2
    except Exception as exc:
        result["failure"] = str(exc)
    finally:
        if server:
            server.shutdown()
            server.server_close()
    report = ROOT / "build/local-assets-verification.json"
    report.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"passed": result["passed"], "report": str(report), "failure": result.get("failure")}), flush=True)
    return 0 if result["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
