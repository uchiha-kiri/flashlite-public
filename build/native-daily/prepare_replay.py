"""Build the replay and ninja aid edits from hash-pinned original public modules."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import urllib.request
import zlib

from daily_tools import ffdec_dir, java_bin
from refresh_modules import normalize_swf

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
DEST = ROOT / "assets/replay"
ORIGIN = "https://res.huoying.qq.com/"
ENTRY = "NarutoBeta11.40Build301/entry.swf"
BATTLE = "NarutoBeta11.43Build301/flash/battle/BattlePlugin.swf"
AID = "NarutoBeta10.28Build301/flash/ninjaAid/NinjaAidPlugin.swf"
CONFIG = "NarutoBeta9.33Build300/flash/battle/BattleConfig.xml"
PINS = {
    ENTRY: "dce5907fb01cc28acfc4330c934da47f7905b1bc6a8dab4fb64647d62cc1983f",
    BATTLE: "d4efc7ce6764a6a61b77467538df6f5ccabfc11fe8e43d59f36604407dad4946",
    AID: "a41eb84eb5ccddb29368c64eac2565510b7ef081a0835ebfcce8f52fe582292c",
    CONFIG: "12f6cde4902e06999b7f6bbebc49cab1c0eb0eaab269473462b473ba376279f1",
}
PAYLOADS = ("capture.swf", "viewer.swf", "battle.swf", "aid.swf", "battle.xml")


def sha(data):
    return hashlib.sha256(data).hexdigest()


def run(command, cwd=None, require=None):
    result = subprocess.run(command, cwd=cwd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=90)
    if result.returncode or (require and require not in result.stdout):
        raise RuntimeError(result.stdout.decode(errors="replace"))


def original(path, archive):
    local = archive / path if archive else None
    if local and local.is_file():
        data = local.read_bytes()
    else:
        with urllib.request.urlopen(ORIGIN + path, timeout=15) as response:
            if response.geturl() != ORIGIN + path:
                raise ValueError("Original asset redirected")
            data = response.read(8 << 20)
    if sha(data) != PINS[path]:
        raise ValueError("Original asset fingerprint changed: " + path)
    return data


def build(archive):
    compiler = ROOT / "tools/asc"
    imports = sorted(compiler.glob("playerglobal[0-9]*.abc"), key=lambda p: int(p.stem[12:]))
    sdk = java_bin()
    java = str(sdk / "java.exe")
    libraries = ffdec_dir()
    classpath = os.pathsep.join(str(p) for p in (libraries / "ffdec.jar", libraries / "lib/*"))
    with tempfile.TemporaryDirectory(prefix="flashlite-replay-") as temp:
        stage = Path(temp)
        run([str(sdk / "javac.exe"), "-d", stage, "-cp", classpath, HERE / "PatchDaily.java", HERE / "PatchReplay.java"])
        source_paths = {}
        for path in (ENTRY, BATTLE, AID):
            source = stage / Path(path).name
            source.write_bytes(normalize_swf(original(path, archive)))
            source_paths[path] = source
        bridge_paths = {}
        for namespace, name in (("flashlite.replay", "ReplayCapture"), ("flashlite.replay", "ReplayViewer"),
                                ("flashlite.replay", "ReplayBattleSetup"), ("flashlite.aid", "NinjaAidLabels")):
            source = stage / (name + ".as")
            shutil.copyfile(HERE / source.name, source)
            command = [java, "-jar", compiler / "asc.jar", "-AS3"]
            for library in imports:
                command.extend(("-import", library.name))
            run(command + ["-swf", f"{namespace}.{name},64,64,24", source], compiler, b"bytes written")
            bridge_paths[name] = source.with_suffix(".swf")
        runtime = [java, "-Djava.awt.headless=true", "-cp", str(stage) + os.pathsep + classpath, "PatchReplay"]
        for mode, stock, output, bridge in (
            ("capture", BATTLE, "capture.swf", "ReplayCapture"),
            ("viewer", ENTRY, "viewer.swf", "ReplayViewer"),
            ("player", BATTLE, "battle.swf", "ReplayBattleSetup"),
            ("aid", AID, "aid.swf", "NinjaAidLabels"),
        ):
            run(runtime + [mode, source_paths[stock], stage / output] + ([bridge_paths[bridge]] if bridge else []))
        config = original(CONFIG, archive)
        try:
            xml, packed = zlib.decompress(config), True
        except zlib.error:
            xml, packed = config, False
        if xml.count(b"</resource>") != 1:
            raise ValueError("Unexpected BattleConfig resource block")
        xml = xml.replace(b"</resource>", b'<link name="flashlite.replay.largeMme" missionType="5" url="config/user/NinjaLargeMmeCFG.cfg"/></resource>')
        (stage / "battle.xml").write_bytes(zlib.compress(xml) if packed else xml)
        DEST.mkdir(parents=True, exist_ok=True)
        fingerprints = {}
        for name in PAYLOADS:
            content = (stage / name).read_bytes()
            fingerprints[name] = sha(content)
            (DEST / name).write_bytes(content)
        (DEST / "manifest.json").write_text(json.dumps(fingerprints, indent=2) + "\n", encoding="ascii")


def check():
    fingerprints = json.loads((DEST / "manifest.json").read_text("ascii"))
    if set(fingerprints) != set(PAYLOADS) or any(sha((DEST / name).read_bytes()) != fingerprints[name] for name in PAYLOADS):
        raise ValueError("Replay module bundle is incomplete or changed")
    print("Replay and ninja aid payloads verified")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", type=Path, default=ROOT / "tools/inputs/archive")
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    if not args.check:
        build(args.archive)
    check()
