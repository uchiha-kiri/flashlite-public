"""Read-only local toolchain audit. Optionally create a private offline recovery ZIP."""
from pathlib import Path, PurePosixPath
import argparse
import hashlib
import json
import stat
import zipfile
from concurrent.futures import ThreadPoolExecutor

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "tools/environment.sha256.json"
TREES = {"tools/asc", "tools/ffdec", "tools/jdk", "tools/python", "tools/mingw",
         "tools/inputs", "tools/ucrt", "runtime/cef", "runtime/flash"}


def validate_path(name):
    parts = PurePosixPath(name).parts
    if (len(parts) < 3 or "/".join(parts[:2]) not in TREES or
            ".." in parts or "\\" in name or ":" in name or name != "/".join(parts)):
        raise ValueError(f"Unexpected dependency path: {name}")
    return ROOT.joinpath(*parts)


def check_file(path):
    if path.lstat().st_file_attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT:
        raise ValueError(f"External file link: {path}")
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def verify(backup=None):
    manifest = MANIFEST.read_bytes()
    rows = json.loads(manifest)
    if {"/".join(k.split("/")[:2]) for k in rows} != TREES:
        raise ValueError("Incomplete toolchain manifest")
    paths = [validate_path(name) for name in rows]
    for parent in {p for f in paths for p in f.parents if p != ROOT and ROOT in p.parents}:
        if parent.lstat().st_file_attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT:
            raise ValueError(f"Directory link: {parent}")
    with ThreadPoolExecutor(max_workers=6) as workers:
        for path, digest in zip(paths, workers.map(check_file, paths)):
            if digest != rows[path.relative_to(ROOT).as_posix()]:
                raise ValueError(f"Unexpected dependency hash: {path}")
    print(f"Verified {len(rows)} project-local dependencies.", flush=True)
    if backup:
        with zipfile.ZipFile(backup, 'x', zipfile.ZIP_DEFLATED, compresslevel=2) as z:
            z.writestr(MANIFEST.relative_to(ROOT).as_posix(), manifest)
            for name, path in zip(rows, paths):
                z.write(path, name)
        with zipfile.ZipFile(backup) as z:
            for name, digest in rows.items():
                with z.open(name) as stream:
                    if hashlib.file_digest(stream, "sha256").hexdigest() != digest:
                        raise ValueError(f"Backup mismatch: {name}")
        with backup.open("rb") as stream:
            digest = hashlib.file_digest(stream, "sha256").hexdigest()
        backup.with_suffix(".zip.sha256").write_text(digest + "  " + backup.name + "\n", encoding="utf-8")
        print("Verified private backup:", backup, digest)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--backup", type=Path, help="New local ZIP, never distribute with application releases")
    verify(parser.parse_args().backup)
