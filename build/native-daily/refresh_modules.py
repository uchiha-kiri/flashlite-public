"""Audit public game modules. --apply publishes only validated daily-module sidecars.

No game login is used. In a source checkout the host runs --background on startup.
The JSON reports live under build/native-daily/module-updates, outside the share package.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from datetime import datetime
import hashlib
import json
import lzma
from pathlib import Path
import re
import sys
import tempfile
import time
import urllib.request

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))  # The host invokes Python with -I.
sys.path.insert(0, str(ROOT / "build/headless-signin"))
from card_rules import Reader
from prepare_broadcast_filter import CHAT_PATH, CHAT_DIGEST, c_array

STATE = HERE / "module-updates"
ASSETS = ROOT / "assets/native-daily"
TAG = r"NarutoBeta[0-9]+\.[0-9]+Build[0-9]+"
DIGEST = r"[a-f0-9]{64}"
SWF_LIMIT = 8 << 20


def digest_of(data):
    return hashlib.sha256(data).hexdigest()


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def atomic_write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as stream:
        tmp = Path(stream.name)
    try:
        tmp.write_bytes(data)
        tmp.replace(path)
    finally:
        tmp.unlink(missing_ok=True)


def save_report(path, value):
    atomic_write(path, (json.dumps(value, ensure_ascii=False, indent=2) + "\n").encode())


def download(url, limit):
    with urllib.request.urlopen(url, timeout=15) as response:
        if response.geturl() != url:
            raise ValueError("Unexpected resource redirect")
        data = response.read(limit + 1)
    if len(data) > limit:
        raise ValueError("Oversized resource")
    return data


def get_version():
    script = download("https://game.huoying.qq.com/version.js", 128 << 10)
    match = re.search(rb'\bvar\s+version\s*=\s*"(' + TAG.encode() + rb')"', script)
    if not match:
        raise ValueError("Official game version missing")
    return match[1].decode()


def get_index(version):
    packed = download(f"https://res.huoying.qq.com/{version}/resource.cfg", 8 << 20)
    decoder = lzma.LZMADecompressor(memlimit=128 << 20)
    data = decoder.decompress(packed, max_length=32 << 20)
    size = int.from_bytes(data[:4], "big")
    if not decoder.eof or not 0 < size <= len(data) - 4:
        raise ValueError("Official resource index incomplete")
    index = Reader(data[4:4 + size]).value()
    if not isinstance(index, dict):
        raise ValueError("Invalid official resource index")
    return index


def normalize_swf(data):
    if data.startswith(b"ZWS\0\xff\xff\xff\xff"):
        if len(data) < 147:
            raise ValueError("Truncated wrapped SWF")
        header = data[8:19]
        nibbles = header[::2]
        magic = bytes((nibbles[i] & 15) | ((nibbles[i+1] & 15) << 4) for i in (0, 2, 4))
        data = magic + header[1::2] + bytes(b ^ 255 if i % 2 else b for i, b in enumerate(data[19:147])) + data[147:]
    if len(data) < 8 or data[:3] not in (b"FWS", b"CWS", b"ZWS") or not 8 <= int.from_bytes(data[4:8], "little") <= 64 << 20:
        raise ValueError("Invalid public SWF")
    return data


def inventory():
    pins = {}
    variants = (ROOT / "src/broadcast_filter_data.h").read_text("ascii")
    for row in read_json(HERE / "payload.json"):
        _, tag, key = row["path"].split("/", 2)
        name = Path(key).stem
        bases = {"": row["patched_sha256"]}
        if name in ("HudPlugin", "OperatingActivityPlugin"):
            bases[".filtered"] = digest_of(c_array(variants, "filtered_" + name))
        pins[key] = (tag, row["source_sha256"], bases)
    from prepare_exchange_inventory import ASSET, NORMALIZED_SHA, OUTPUT
    tag, key = ASSET.split("/", 1)
    pins[key] = (tag, NORMALIZED_SHA, {"": OUTPUT.with_suffix(".sha256").read_text("ascii").strip()})
    # Separate features have independent patch recipes and are audit-only.
    for folder, key in [(HERE.parent / "native-gates", "flash/huntLife/HuntLifePlugin.swf"),
                        (HERE.parent / "all-map-background", "flash/map/MapPlugin.swf")]:
        row = read_json(folder / "payload.json")
        pins[key] = (row["version"], row["source_sha256"], {})
    _, tag, key = CHAT_PATH.split("/", 2)
    pins[key] = (tag, CHAT_DIGEST, {})
    # Packed by the earlier x64 player-visibility build. The current path is in our host.
    player_host = (ROOT / "src/player_visibility.c").read_text("utf8")
    match = re.search(r'expected=L"/(' + TAG + r')/(flash/player/PlayerPlugin\.swf)"', player_host)
    if not match or match[1] != "NarutoBeta11.33Build304":
        raise ValueError("Review the player-visibility baseline")
    pins[match[2]] = (match[1], "629ccbb3ea6e592afbe19b44c573667189f45beef6479daf1fcdea26f9f66121", {})
    return pins


def pair_paths(digest, name, variant):
    stem = f"{digest}.{name}{variant}"
    return ASSETS / (stem + ".swf"), ASSETS / (stem + ".sha256")


def checked_pair(digest, name, variant, base):
    swf, stamp = pair_paths(digest, name, variant)
    if not (swf.is_file() and stamp.is_file()) or not 8 <= swf.stat().st_size <= SWF_LIMIT or stamp.stat().st_size > 140:
        return False
    expected = (base + " " + digest_of(swf.read_bytes()) + "\n").encode()
    return stamp.read_bytes() == expected


def stage(key, official, bases):
    name = Path(key).stem
    source_hash = digest_of(official)
    def valid(variant):
        return checked_pair(source_hash, name, variant, bases[variant])

    def publish(variant, data):
        if not 8 <= len(data) <= SWF_LIMIT:
            raise ValueError("Candidate exceeds the host SWF limit")
        swf, stamp = pair_paths(source_hash, name, variant)
        atomic_write(swf, data)
        atomic_write(stamp, f"{bases[variant]} {digest_of(data)}\n".encode())

    result = dict(status="verified_sidecar", checks={})
    if ".filtered" in bases:
        result["filter_status"] = "verified_sidecar" if valid(".filtered") else "changed"
    if valid("") and result.get("filter_status") != "changed":
        return result
    STATE.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="verify-", dir=STATE) as tmp:
        if not valid(""):
            source = Path(tmp) / "official.swf"
            patched = Path(tmp) / "candidate.swf"
            source.write_bytes(official)
            if key == "flash/core/naruto.exui.swf":
                from prepare_exchange_inventory import build_exchange, OUTPUT
                if digest_of(OUTPUT.read_bytes()) != bases[""]:
                    raise ValueError("Exchange reference digest mismatch")
                candidate = build_exchange(official)
                result["checks"] = {"ItemIcon": "4 icon hooks, 4 tooltip setters and bridge verified"}
            else:
                from stage_daily_patch import stage_daily_patch
                result["checks"] = stage_daily_patch(name, source, patched)
                candidate = patched.read_bytes()
            publish("", candidate)
        if result.get("filter_status") == "changed":
            from prepare_broadcast_filter import make_filtered
            try:
                ordinary = pair_paths(source_hash, name, "")[0].read_bytes()
                publish(".filtered", make_filtered(name, ordinary))
            except Exception as exc:
                result.update(filter_status="needs_attention", filter_detail=str(exc))
            else:
                result["filter_status"] = "verified_sidecar"
    return result


def inspect(key, pin, index, apply):
    old_tag, baked_hash, bases = pin
    row = dict(module=Path(key).stem, path=key, baked_tag=old_tag, baked_sha256=baked_hash)
    try:
        entry = index.get(key)
        if not entry or entry.get("url") != key or not re.fullmatch(TAG, entry.get("tag", "")):
            row.update(status="manual_review", detail="Missing or unexpected official resource path")
            return row
        new_tag = row["official_tag"] = entry["tag"]
        data = normalize_swf(download(f"https://res.huoying.qq.com/{new_tag}/{key}", SWF_LIMIT))
        digest = row["source_sha256"] = digest_of(data)
        if digest == baked_hash:
            if new_tag == old_tag:
                row["status"] = "unchanged"
                if apply:
                    (ASSETS / f"{baked_hash}.{row['module']}.blocked").unlink(missing_ok=True)
            else:
                row["status"] = "compatible_alias" if bases else "manual_review"
        elif new_tag == old_tag:
            row.update(status="manual_review", detail="Content changed under the pinned URL")
            if apply:
                atomic_write(ASSETS / f"{baked_hash}.{row['module']}.blocked", (digest + "\n").encode())
        elif not bases:
            row.update(status="manual_review", detail="Separate feature, requires its own patch recipe")
        elif apply:
            row.update(stage(key, data, bases))
        else:
            row["status"] = "verified_sidecar" if checked_pair(digest, row["module"], "", bases[""]) else "changed"
            if ".filtered" in bases:
                row["filter_status"] = ("verified_sidecar" if checked_pair(digest, row["module"], ".filtered", bases[".filtered"])
                                        else "changed")
    except Exception as exc:
        row.update(status="needs_attention", detail=str(exc))
    return row


def use_checked_candidates(pins):
    """Select a complete offline review without touching a running installation."""
    global ASSETS
    ASSETS = STATE / "candidates"
    status = read_json(ASSETS / "compatibility.json")
    if (status.get("baseline") != baseline_id(pins) or
        {r["path"] for r in status["modules"]} != set(pins) or
        any(r["status"] not in ("unchanged","verified_sidecar","compatible_alias") for r in status["modules"]) or
        not published_pairs_present(status,pins)):
        raise ValueError("Candidate check incomplete or from another build")
    for row in status["modules"]:
        if row["status"]=="verified_sidecar":
            for variant,recipe in pins[row["path"]][2].items():
                if not checked_pair(row["source_sha256"],row["module"],variant,recipe):
                    raise ValueError("Missing reviewed variant for "+row["module"])


def package_files(pins):
    """Only distribution assets bound to the current build may enter a ZIP."""
    report = STATE / "latest.json"
    if report.is_file():
        previous = read_json(report)
        if previous.get("baseline") == baseline_id(pins) and not published_pairs_present(previous, pins):
            raise ValueError("Previously verified SWF/stamp pair is missing; run refresh_modules.py --apply")
    if not ASSETS.is_dir():
        return []
    files = []
    for key, (_, source_hash, bases) in pins.items():
        name = Path(key).stem
        quarantine = ASSETS / f"{source_hash}.{name}.blocked"
        if bases and quarantine.exists():
            if quarantine.stat().st_size != 65 or not re.fullmatch(rb"[0-9a-f]{64}\n", quarantine.read_bytes()):
                raise ValueError(f"Invalid quarantine marker for {name}")
            files.append(str(quarantine.relative_to(ROOT)))
        for marker in sorted(ASSETS.glob(f"*.{name}.sha256")):
            digest = marker.name.split(".")[0]
            if not re.fullmatch(DIGEST, digest) or marker != pair_paths(digest, name, "")[1]:
                continue
            # Sidecars for an older FlashLite recipe cannot serve this build.
            if marker.stat().st_size > 140 or not marker.read_bytes().startswith((bases.get("", "!") + " ").encode()):
                continue
            if not checked_pair(digest, name, "", bases[""]):
                raise ValueError(f"Incomplete or corrupt compatibility files for {name}")
            files.extend(str(p.relative_to(ROOT)) for p in pair_paths(digest, name, ""))
            if ".filtered" in bases and checked_pair(digest, name, ".filtered", bases[".filtered"]):
                files.extend(str(p.relative_to(ROOT)) for p in pair_paths(digest, name, ".filtered"))
    status_path = ASSETS / "compatibility.json"
    if status_path.is_file() and read_json(status_path).get("baseline") == baseline_id(pins):
        files.append(str(status_path.relative_to(ROOT)))
    return files


def baseline_id(pins):
    return digest_of(json.dumps(pins, sort_keys=True).encode())


def package_modules(destination, pins):
    from zipfile import ZIP_DEFLATED, ZipFile
    status_path = ASSETS / 'compatibility.json'
    report = read_json(status_path)
    if report.get('baseline') != baseline_id(pins) or not published_pairs_present(report,pins):
        raise ValueError('Run --apply for this FlashLite build before packaging modules')
    files = []
    for row in report['modules']:
        if row['status'] == 'manual_review' and row.get('official_tag') == row['baked_tag'] and row.get('source_sha256'):
            marker = ASSETS / f"{row['baked_sha256']}.{row['module']}.blocked"
            if marker.is_file() and marker.read_bytes() == (row['source_sha256'] + '\n').encode():files.append(marker)
        if row['status'] != 'verified_sidecar':continue
        digest, name = row['source_sha256'], row['module']
        bases = pins[row['path']][2]
        for variant, base in bases.items():
            if checked_pair(digest,name,variant,base):files.extend(pair_paths(digest,name,variant))
    files.append(status_path)
    with ZipFile(destination, 'x', compression=ZIP_DEFLATED) as archive:
        for path in files:
            archive.write(path,path.relative_to(ROOT).as_posix())
    print(f'{destination}: {len(files)} files for {report["version"]}')


def published_pairs_present(previous, pins):
    for row in previous["modules"]:
        if row["status"] == "verified_sidecar":
            if not checked_pair(row["source_sha256"], row["module"], "", pins[row["path"]][2][""]):
                return False
    return True


def recent_success(target, version, stamp, pins):
    try:
        previous = read_json(target)
        age = time.time() - target.stat().st_mtime
        return (previous["version"] == version and previous["baseline"] == stamp
                and 0 <= age < 86400 and len(previous["modules"]) == len(pins)
                and all(row["status"] in ("unchanged", "verified_sidecar", "compatible_alias")
                        for row in previous["modules"])
                and published_pairs_present(previous, pins)
                and all(row["status"] != "verified_sidecar" or ".filtered" not in pins[row["path"]][2] or
                        checked_pair(row["source_sha256"], row["module"], ".filtered", pins[row["path"]][2][".filtered"])
                        for row in previous["modules"]))
    except (OSError, ValueError, KeyError, TypeError):
        return False


@contextmanager
def single_writer():
    import msvcrt
    STATE.mkdir(exist_ok=True)
    with (STATE / "update.lock").open("a+b") as stream:
        stream.seek(0)
        try:
            msvcrt.locking(stream.fileno(), msvcrt.LK_NBLCK, 1)
        except OSError:
            yield False
            return
        try:
            yield True
        finally:
            stream.seek(0)
            msvcrt.locking(stream.fileno(), msvcrt.LK_UNLCK, 1)


def difference(old,rows):
    prev={r['path']:r for r in old.get('modules',[])}
    diff=[]
    for row in rows:
        earlier=prev.get(row['path'],{})
        if not row.get('source_sha256'):kind="unverified"
        elif not earlier:kind="first_check"
        elif row['source_sha256']!=earlier.get('source_sha256'):kind="content"
        elif row.get('official_tag')!=earlier.get('official_tag'):kind="alias"
        elif row.get('status')!=earlier.get('status'):kind="status"
        else:continue
        diff.append(dict(module=row['module'],kind=kind,before=earlier.get('source_sha256'),after=row.get('source_sha256')))
    return diff


def main():
    global ASSETS
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--apply", action="store_true")
    mode.add_argument("--background", action="store_true")
    mode.add_argument("--package-files", action="store_true")
    mode.add_argument("--module-zip", type=Path, help="package current verified compatibility files without rebuilding FlashLite")
    mode.add_argument("--prepare-channel",action="store_true",help="Stage candidates outside the live game, no signing or publishing")
    parser.add_argument("--from-candidates",action="store_true",help="Package an isolated, checked build")
    args = parser.parse_args()
    pins = inventory()
    if args.from_candidates:
        if not args.package_files:parser.error("--from-candidates requires --package-files")
        use_checked_candidates(pins)
    if args.package_files:
        for path in package_files(pins):
            print(path)
        return 0
    if args.module_zip:
        package_modules(args.module_zip, pins)
        return 0
    if args.prepare_channel:
        ASSETS=STATE/"candidates"
        ASSETS.mkdir(parents=True,exist_ok=True)
    apply = args.apply or args.background or args.prepare_channel
    target = STATE / ("latest.json" if apply else "audit.json")
    if args.prepare_channel:target=STATE/"candidate-check.json"
    with single_writer() as acquired:
        if not acquired:
            if not args.background:
                print("Another compatibility check is running", file=sys.stderr)
            return 0 if args.background else 2
        version = get_version()
        stamp = baseline_id(pins)
        status_path = ASSETS / "compatibility.json"
        if args.background and status_path.is_file() and recent_success(target, version, stamp, pins):
            return 0
        idx = get_index(version)
        with ThreadPoolExecutor(max_workers=3) as pool:
            rows = list(pool.map(lambda key: inspect(key, pins[key], idx, apply), pins))
        counts = {s: sum(r["status"] == s for r in rows) for s in sorted({r["status"] for r in rows})}
        report = dict(version=version, checked_at=datetime.now().astimezone().isoformat(),
                      baseline=stamp, counts=counts, modules=rows)
        prior=target if target.exists() else STATE/"latest.json"
        report["changes"]=difference(read_json(prior) if prior.exists() else {},rows)
        save_report(target, report)
        if apply:
            save_report(status_path, report)
        print(version, counts, "filter pending:", [row["module"] for row in rows
              if row.get("filter_status") in ("changed", "needs_attention")])
        return int(any(s in counts for s in ("changed", "manual_review", "needs_attention")))


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as error:
        if "--package-files" not in sys.argv:
            save_report(STATE / "last-error.json", dict(time=datetime.now().astimezone().isoformat(), error=str(error)))
        raise
