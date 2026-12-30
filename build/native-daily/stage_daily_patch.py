"""Reapply a daily patch to a staged official SWF, without touching installed game files."""
import argparse
import hashlib
import json
import os
import shutil
from pathlib import Path
import subprocess
import tempfile
import zlib

from prepare_broadcast_filter import c_array, unpack
from daily_tools import ffdec_dir, java_bin


HERE = Path(__file__).resolve().parent
JAVA = java_bin()
MAX_SWF = 64 * 1024 * 1024


def read_swf(path):
    if not 8 <= path.stat().st_size <= MAX_SWF:
        raise ValueError(f"Unexpected SWF length: {path.name}")
    data = path.read_bytes()
    size = int.from_bytes(data[4:8], "little")
    if data[:3] not in (b"FWS", b"CWS", b"ZWS") or not 8 < size <= MAX_SWF:
        raise ValueError(f"Invalid SWF envelope: {path.name}")
    if data[:3] == b"CWS":
        stream = zlib.decompressobj()
        decoded = stream.decompress(data[8:], size - 7)
        if len(decoded) != size - 8 or not stream.eof or stream.unused_data:
            raise ValueError(f"Invalid compressed SWF: {path.name}")
    elif data[:3] == b"ZWS":
        if len(data) < 17 or int.from_bytes(data[13:17], "little") > MAX_SWF:
            raise ValueError(f"Invalid LZMA header: {path.name}")
        unpack(data)  # This decoder limits output to the declared SWF length.
    elif len(data) != size:
        raise ValueError(f"Invalid uncompressed SWF: {path.name}")
    return data


def digest(data):
    return hashlib.sha256(data).hexdigest()


def run(args):
    result = subprocess.run(args, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=180,
                            encoding="utf-8", errors="replace", check=False)
    if result.returncode:
        raise ValueError("Daily patch compatibility check failed: " + result.stdout[-3000:].strip())
    return result.stdout.strip()


def stage_daily_patch(mode, original, destination, *, baseline=None):
    """Create one new candidate daily SWF; fail closed if it cannot reproduce the current patch.

    Slot types, callbacks, original method retention and injected accessors are checked against
    the known release. For modules with other selectable variants the caller must also stage
    those variants before accepting the package. No live paths or version tables are updated.
    """
    official = {Path(row["path"]).stem: row for row in
                json.loads((HERE / "payload.json").read_text(encoding="utf8"))}
    if mode not in official:
        raise ValueError(f"No installed daily patch baseline for {mode!r}")
    row = official[mode]
    baseline = Path(baseline) if baseline is not None else HERE / f"{mode}.swf"
    destination = Path(destination)
    if destination.exists() or destination.is_symlink():
        raise FileExistsError(f"Staging output already exists: {destination}")
    original_data = read_swf(Path(original))
    baseline_data = read_swf(baseline)
    patched = HERE / f"{mode}.patched.swf"
    if patched.exists():
        known_patch = read_swf(patched)
    else:
        # Clean checkouts carry the same locked payload in the client header.
        header = HERE.parents[1] / "src/native_daily_data.h"
        known_patch = c_array(header.read_text("ascii"), "native_daily_" + mode)
    if digest(baseline_data) != row["source_sha256"] or digest(known_patch) != row["patched_sha256"]:
        raise ValueError(f"{mode}: installed patch baseline does not match payload.json")
    if mode == "RankingStorePlugin" and original_data != baseline_data:
        raise ValueError("RankingStorePlugin: changed purchasing code requires a review of currency selection and confirmation")

    ffdec = ffdec_dir()
    libraries = os.pathsep.join([str(ffdec / "ffdec.jar"), str(ffdec / "lib/*")])
    with tempfile.TemporaryDirectory(prefix="daily-patch-", dir=destination.parent) as tmp:
        work = Path(tmp)
        source, base, known = work / "source.swf", work / "base.swf", work / "known.swf"
        source.write_bytes(original_data)
        base.write_bytes(baseline_data)
        known.write_bytes(known_patch)
        run([JAVA / "javac.exe", "-encoding", "UTF-8", "-d", work, "-cp", libraries,
             HERE / "PatchDaily.java", HERE / "CheckDailyUpgrade.java"])
        java = [JAVA / "java.exe", "-Djava.awt.headless=true", "-Xmx1024m", "-cp",
                str(work) + os.pathsep + libraries]
        bridges = []
        names = ("CouponGuard",) if mode == "RankingStorePlugin" else ("DailyBridge",)
        if mode == "HudPlugin":
            names += ("GameTasks", "ResourceTasks", "TaskGift")
        bridge_dir = HERE
        if not all((HERE / (name + ".swf")).is_file() for name in names):
            # Build all linked bridges together, without changing the working tree.
            from rebuild_pinned import compile_bridges
            bridge_dir = work / "bridges"
            bridge_dir.mkdir()
            for pattern in ("*.as", "*.asinc"):
                for source_file in HERE.glob(pattern):
                    shutil.copyfile(source_file, bridge_dir / source_file.name)
            compile_bridges(bridge_dir)
        for name in names:
            target = work / (name + ".swf")
            target.write_bytes(read_swf(bridge_dir / target.name))
            bridges.append(target)

        def patch(src, dst):
            run(java + ["PatchDaily", src, bridges[0], dst, mode] + bridges[1:])

        replay, candidate = work / "replay.swf", work / "candidate.swf"
        patch(base, replay)
        replay_bytes = read_swf(replay)
        if replay_bytes[3:8] != known_patch[3:8] or unpack(replay_bytes) != unpack(known_patch):
            raise ValueError(f"{mode}: patch recipe cannot reproduce the installed payload, manual rebase required")
        patch(source, candidate)
        output = run(java + ["CheckDailyUpgrade", mode, base, known, source, candidate])
        members, accessors, bodies = map(int, output.splitlines()[-1].split())
        payload = read_swf(candidate)
        result = dict(module=mode, source_sha256=digest(original_data), patched_sha256=digest(payload),
                      size=len(payload), verified_members=members, verified_accessors=accessors,
                      preserved_method_bodies=bodies)
        # Publish only the complete, checked file and never replace someone else's staged output.
        os.link(candidate, destination)
        return result


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("mode")
    cli.add_argument("original", type=Path)
    cli.add_argument("destination", type=Path)
    args = cli.parse_args()
    print(json.dumps(stage_daily_patch(args.mode, args.original, args.destination), indent=2))
