"""Prepare the inventory display for the known official exchange UI module."""
import argparse
import os
from pathlib import Path
import shutil
import tempfile
import urllib.request

from daily_tools import ffdec_dir, java_bin
from prepare_replay import ROOT, run, sha
from refresh_modules import normalize_swf

HERE = Path(__file__).resolve().parent
ASSET = "NarutoBeta11.42Build301/flash/core/naruto.exui.swf"
SOURCE_SHA = "e202b50a500333e423bafc944e8f3aea615b43b6a4e552db78c2e4413d879a38"
OUTPUT = ROOT / "assets/exchange-inventory.swf"
ORIGIN = "https://res.huoying.qq.com/"


def read_original(archive, path, fingerprint):
    candidate = archive / path if archive else None
    if candidate and candidate.is_file():
        data = candidate.read_bytes()
    else:
        url = ORIGIN + path
        with urllib.request.urlopen(url, timeout=15) as response:
            if response.geturl() != url:
                raise ValueError("Official UI asset redirected")
            data = response.read(8 << 20)
    if sha(data) != fingerprint:
        raise ValueError("Official UI asset fingerprint changed: " + path)
    return data


NORMALIZED_SHA = "ae6551b3e92052c2311dd5455aa4b9b3189ffc1b24a81ab3de179600c2f953fc"


def build_exchange(original, reference=OUTPUT):

    sdk = java_bin()
    compiler = ROOT / "tools/asc"
    libraries = ffdec_dir()
    classpath = os.pathsep.join(map(str, (libraries / "ffdec.jar", libraries / "lib/*")))
    java = str(sdk / "java.exe")
    with tempfile.TemporaryDirectory(prefix="flashlite-exchange-") as temp:
        stage = Path(temp)
        command = [java, "-jar", compiler / "asc.jar", "-AS3"]
        for library in sorted(compiler.glob("playerglobal[0-9]*.abc"), key=lambda p: int(p.stem[12:])):
            command.extend(("-import", library.name))
        source = stage / "ExchangeInventory.as"
        shutil.copyfile(HERE / source.name, source)
        run(command + ["-swf", "flashlite.exchange.ExchangeInventory,64,64,24", source], compiler, b"bytes written")
        run([sdk / "javac.exe", "-d", stage, "-cp", classpath, HERE / "PatchDaily.java", HERE / "PatchReplay.java", HERE / "CheckDailyUpgrade.java"])
        vanilla, patched = stage / "exchange.swf", stage / OUTPUT.name
        vanilla.write_bytes(normalize_swf(original))
        run([java, "-Djava.awt.headless=true", "-cp", str(stage) + os.pathsep + classpath,
             "PatchReplay", "exchange", vanilla, patched, source.with_suffix(".swf")])
        payload = patched.read_bytes()
        if reference:
            run([java, "-Djava.awt.headless=true", "-cp", str(stage) + os.pathsep + classpath,
                 "CheckDailyUpgrade", "verify-exchange", patched, reference])
        return payload


def prepare(archive):
    original = normalize_swf(read_original(archive, ASSET, SOURCE_SHA))
    if sha(original) != NORMALIZED_SHA:
        raise ValueError("Exchange normalized fingerprint mismatch")
    payload = build_exchange(original, OUTPUT if OUTPUT.exists() else None)
    OUTPUT.write_bytes(payload)
    OUTPUT.with_suffix(".sha256").write_text(sha(payload) + "\n", encoding="ascii")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", type=Path, default=ROOT / "tools/inputs/archive")
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    if not args.check:
        prepare(args.archive)
    if sha(OUTPUT.read_bytes()) != OUTPUT.with_suffix(".sha256").read_text("ascii").strip():
        raise ValueError("Exchange inventory payload changed")
    print("Exchange inventory payload verified")
