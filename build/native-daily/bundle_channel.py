"""Build or verify an offline ZIP using only the files named by the signed catalog."""
from pathlib import Path
import argparse
import sys
import tempfile
import zipfile

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src/automation"))
import module_update as updater


def contents(folder):
    raw = (folder / updater.CATALOG).read_bytes()
    catalog = updater.catalog(raw)
    recipes = dict(updater.names())
    if not catalog["items"]:
        raise ValueError("No modules to export")
    result = {updater.CATALOG: raw}
    for stem, item in catalog["items"].items():
        prefix, _, key = stem.partition(".")
        if not updater.re.fullmatch(updater.DIGEST, prefix) or key not in recipes:
            raise ValueError("Unsupported module")
        digest = item["sha256"]
        if (not updater.re.fullmatch(updater.DIGEST, digest)
                or item["recipe"] != recipes[key] or item["reviewed"] is not True):
            raise ValueError("Invalid review or recipe")
        name = digest + ".bin"
        payload = (folder / name).read_bytes()
        if (updater.sha(payload) != digest or not updater.signed_ok(
                bytes.fromhex(item["signature"]) + payload, stem, recipes[key])):
            raise ValueError("Bad signature or digest for " + key)
        result[name] = payload
    return result


def verify(path, files):
    with zipfile.ZipFile(path) as archive:
        if (len(archive.namelist()) != len(files) or set(archive.namelist()) != set(files)
                or any(archive.getinfo(k).file_size != len(v) or archive.read(k) != v
                       for k, v in files.items())):
            raise ValueError("Unexpected entries or data in ZIP")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("channel", type=Path)
    parser.add_argument("archive", type=Path)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    files = contents(args.channel)
    if not args.check:
        if args.archive.exists():
            raise FileExistsError(args.archive)
        with tempfile.TemporaryDirectory(dir=args.archive.parent) as scratch:
            tmp = Path(scratch) / "offline.zip"
            with zipfile.ZipFile(tmp, "x", compression=zipfile.ZIP_DEFLATED) as bundle:
                for name in sorted(files):
                    bundle.writestr(name, files[name])
            verify(tmp, files)
            tmp.rename(args.archive)
    verify(args.archive, files)
    print(len(files) - 1, "verified files plus catalog", updater.sha(args.archive.read_bytes()))


if __name__ == "__main__":
    main()
