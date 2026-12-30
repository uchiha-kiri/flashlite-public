"""Build the mail attachment button from the archived official module."""

import argparse
import hashlib
import os
from pathlib import Path
import shutil
import tempfile

from daily_tools import ffdec_dir, java_bin
from prepare_replay import run
from refresh_modules import normalize_swf


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
STOCK = Path("NarutoBeta8.13Build304/flash/mail/MailPlugin.swf")
STOCK_SHA256 = "75411fb7ab5f2c0fb9e6de803e44bb56adf948e7b7e8466375135de7309bd4cf"
OUTPUT = ROOT / "assets/mail-without-sun.swf"
STAMP = OUTPUT.with_suffix(".sha256")


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def build(archive, probe):
    src = archive / STOCK
    if digest(src) != STOCK_SHA256:
        raise ValueError("Mail module fingerprint changed")
    compiler = ROOT / "tools/asc"
    sdk = java_bin()
    ffdec = ffdec_dir()
    classpath = os.pathsep.join(map(str, (ffdec / "ffdec.jar", ffdec / "lib/*")))
    with tempfile.TemporaryDirectory(prefix="flashlite-mail-") as temporary:
        stage = Path(temporary)
        input_swf = stage / "stock.swf"
        input_swf.write_bytes(normalize_swf(src.read_bytes()))
        bridge = stage / "MailWithoutSun.as"
        shutil.copyfile(HERE / bridge.name, bridge)
        compiler_args = [sdk / "java.exe", "-jar", compiler / "asc.jar", "-AS3"]
        for lib in sorted(compiler.glob("playerglobal[0-9]*.abc"), key=lambda p: int(p.stem[12:])):
            compiler_args.extend(("-import", lib.name))
        run(compiler_args + ["-swf", "flashlite.mail.MailWithoutSun,64,64,24", bridge], compiler, b"bytes written")
        run([sdk / "javac.exe", "-d", stage, "-cp", classpath, HERE / "PatchDaily.java", HERE / "PatchReplay.java"])
        runtime = [sdk / "java.exe", "-Djava.awt.headless=true", "-cp", str(stage) + os.pathsep + classpath, "PatchReplay"]
        output = stage / OUTPUT.name
        run(runtime + ["mail-without-sun", input_swf, output, bridge.with_suffix(".swf")])
        if probe:
            fixture = stage / "MailWithoutSunProbe.as"
            shutil.copyfile(ROOT / "tests" / fixture.name, fixture)
            run(compiler_args + ["-swf", "MailWithoutSunProbe,600,200,24", fixture], compiler, b"bytes written")
            run(runtime + ["mail-without-sun-probe", fixture.with_suffix(".swf"), probe, bridge.with_suffix(".swf")])
        shutil.copyfile(output, OUTPUT)
        STAMP.write_text(digest(OUTPUT) + "\n", encoding="ascii")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", type=Path, default=ROOT / "tools/inputs/archive")
    parser.add_argument("--probe", type=Path)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    if args.check:
        if digest(OUTPUT) != STAMP.read_text(encoding="ascii").strip():
            raise SystemExit("Mail module hash mismatch")
        print("Mail module verified")
    else:
        build(args.archive, args.probe)
