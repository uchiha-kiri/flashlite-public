"""Build a native-player index of unchanged CDN files in a resource archive."""
from __future__ import annotations

from collections import Counter, defaultdict
from contextlib import closing
import hashlib
import json
import os
from pathlib import Path
import re
import sqlite3
import stat
import tempfile
import time
import unicodedata

FORMAT = "FLASSET1"
TAG = re.compile(r"NarutoBeta[0-9]+\.[0-9]+Build[0-9]+\Z")
SHA256 = re.compile(r"[0-9a-fA-F]{64}\Z")
RESERVED = re.compile(r"(?:CON|PRN|AUX|NUL|COM[1-9¹²³]|LPT[1-9¹²³])(?:\..*)?\Z", re.I)
ERRORS = (
    "missing", "size_mismatch", "unsafe", "bad_sha256", "invalid_size",
    "duplicate", "case_conflict", "hash_mismatch", "unreadable",
)
MIMES = {
    ".swf": "application/x-shockwave-flash",
    ".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg",
    ".gif": "image/gif", ".bmp": "image/bmp", ".webp": "image/webp",
    ".svg": "image/svg+xml", ".mp3": "audio/mpeg", ".wav": "audio/wav",
    ".ogg": "audio/ogg", ".m4a": "audio/mp4",
    ".flv": "video/x-flv", ".f4v": "video/mp4", ".mp4": "video/mp4",
    ".js": "application/javascript", ".mjs": "application/javascript",
    ".css": "text/css", ".json": "application/json", ".txt": "text/plain",
    ".html": "text/html", ".htm": "text/html", ".wasm": "application/wasm",
}
# Game XML, CFG and PKG files can be compressed payloads. Do not decode them or
# label their bytes as HTTP Content-Encoding; the game handles their encoding.


def _reparse(info):
    return stat.S_ISLNK(info.st_mode) or bool(
        getattr(info, "st_file_attributes", 0)
        & getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0x400)
    )


def _parts(path, tag, logical_path):
    if not isinstance(path, str) or not isinstance(tag, str) or not isinstance(logical_path, str):
        return None
    if not TAG.fullmatch(tag) or path != tag + "/" + logical_path:
        return None
    if any(ch in path for ch in '\\:<>"|?*#') or any(
        unicodedata.category(ch) == "Cc" for ch in path
    ):
        return None
    try:
        path.encode("utf-8", "strict")
    except UnicodeEncodeError:
        return None
    parts = path.split("/")
    if len(parts) < 2 or any(
        not part or part in (".", "..") or part.endswith((" ", "."))
        or RESERVED.fullmatch(part) for part in parts
    ):
        return None
    return parts


def _parent_state(files_root, parts, cache):
    key = tuple(parts)
    if key in cache:
        return cache[key]
    ancestor = _parent_state(files_root, parts[:-1], cache)
    if ancestor:
        cache[key] = ancestor
        return ancestor
    try:
        info = files_root.joinpath(*parts).lstat()
    except FileNotFoundError:
        result = "missing"
    except OSError:
        result = "unreadable"
    else:
        result = "unsafe" if _reparse(info) else (
            None if stat.S_ISDIR(info.st_mode) else "missing"
        )
    cache[key] = result
    return result


def _destination(archive, output, report=False):
    target = Path(output).expanduser()
    if not target.is_absolute():
        target = Path.cwd() / target
    protected = [archive / name for name in ("files", "unpacked", "manifests", "scripts")]
    if target == archive / "inventory.sqlite" or any(
        target.is_relative_to(folder) for folder in protected
    ):
        raise ValueError("Index/report output must not overwrite archive source data.")
    # Resolve parent aliases, but never follow a destination-file symlink.
    target = target.parent.resolve() / target.name
    if target == archive / "inventory.sqlite" or any(
        target.is_relative_to(folder) for folder in protected
    ):
        raise ValueError("Index/report output must not overwrite archive source data.")
    try:
        info = target.lstat()
    except FileNotFoundError:
        return target
    if _reparse(info) or not stat.S_ISREG(info.st_mode):
        raise ValueError("Index/report destination must be a regular file.")
    if report:
        try:
            owned = json.loads(target.read_text(encoding="utf-8")).get("format") == FORMAT
        except (OSError, ValueError, AttributeError):
            owned = False
    else:
        with target.open("rb") as stream:
            owned = stream.read(len(FORMAT) + 1) == (FORMAT + "\t").encode("ascii")
    if not owned:
        raise ValueError("Refusing to replace a file that is not a local asset index/report.")
    return target


def _atomic_write(target, payload):
    target.parent.mkdir(parents=True, exist_ok=True)
    descriptor, temporary = tempfile.mkstemp(
        prefix="." + target.name + ".", suffix=".tmp", dir=target.parent
    )
    try:
        with os.fdopen(descriptor, "wb") as stream:
            stream.write(payload)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, target)
    finally:
        try:
            os.unlink(temporary)
        except FileNotFoundError:
            pass


def write_report(result, output):
    """Optionally persist the summary without listing individual resource paths."""
    target = _destination(Path(result["archive"]), output, report=True)
    _atomic_write(
        target, (json.dumps(result, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
    )


def build_index(archive_dir, output=None, verify_hashes=False):
    """Atomically index safe downloaded/mismatch files; never change the archive DB.

    Resource paths come from each row's tag, not the snapshot's current version.
    SHA-256 fields are validated by default. Content hashing is optional because
    the original archive can be many gigabytes; the native reader verifies hits.
    """
    started = time.monotonic()
    archive = Path(archive_dir).expanduser().resolve(strict=True)
    database = archive / "inventory.sqlite"
    files_root = archive / "files"
    db_info = database.lstat()
    root_info = files_root.lstat()
    if _reparse(db_info) or not stat.S_ISREG(db_info.st_mode):
        raise ValueError("Archive inventory must be a regular, non-symlink file.")
    if _reparse(root_info) or not stat.S_ISDIR(root_info.st_mode):
        raise ValueError("Archive files directory must not be a symlink or junction.")
    target = _destination(archive, output if output is not None else archive / "local-assets-v1.tsv")
    # This is a completed archive snapshot. immutable prevents SQLite from
    # trying to create journal/shared-memory files in an otherwise read-only archive.
    wal = Path(str(database) + "-wal")
    if wal.exists() and wal.stat().st_size:
        raise ValueError("Archive inventory has pending WAL data; finish collection/checkpoint before indexing.")
    with closing(sqlite3.connect(database.as_uri() + "?mode=ro&immutable=1", uri=True)) as db:
        total = db.execute("SELECT count(*) FROM resources").fetchone()[0]
        rows = db.execute(
            "SELECT path,tag,logical_path,actual_size,sha256 FROM resources "
            "WHERE status IN ('downloaded','mismatch')"
        ).fetchall()
    result = {
        "format": FORMAT, "archive": str(archive), "output": str(target),
        "total": total, "candidate": len(rows), "excluded_status": total - len(rows),
        "indexed": 0, **dict.fromkeys(ERRORS, 0),
        "verify_hashes": bool(verify_hashes), "hashed": 0,
    }
    valid = []
    for path, tag, logical_path, size, digest in rows:
        parts = _parts(path, tag, logical_path)
        if parts is None:
            result["unsafe"] += 1
        else:
            valid.append((path, parts, size, digest))
    counts = Counter(row[0] for row in valid)
    folded = defaultdict(set)
    for path, *_ in valid:
        folded[path.casefold()].add(path)
    parents = {(): None}
    indexed = []
    for path, parts, size, digest in valid:
        if len(folded[path.casefold()]) > 1:
            result["case_conflict"] += 1
            continue
        if counts[path] > 1:
            result["duplicate"] += 1
            continue
        if not isinstance(size, int) or size < 0:
            result["invalid_size"] += 1
            continue
        if not isinstance(digest, str) or not SHA256.fullmatch(digest):
            result["bad_sha256"] += 1
            continue
        problem = _parent_state(files_root, parts[:-1], parents)
        if problem:
            result[problem] += 1
            continue
        source = files_root.joinpath(*parts)
        try:
            info = source.lstat()
            if _reparse(info) or not stat.S_ISREG(info.st_mode):
                result["unsafe"] += 1
                continue
            if info.st_size != size:
                result["size_mismatch"] += 1
                continue
            if verify_hashes:
                hasher = hashlib.sha256()
                with source.open("rb") as stream:
                    for chunk in iter(lambda: stream.read(1024 * 1024), b""):
                        hasher.update(chunk)
                result["hashed"] += 1
                if hasher.hexdigest() != digest.lower():
                    result["hash_mismatch"] += 1
                    continue
        except FileNotFoundError:
            result["missing"] += 1
            continue
        except OSError:
            result["unreadable"] += 1
            continue
        url_path = "/" + path
        mime = MIMES.get(Path(path).suffix.lower(), "application/octet-stream")
        indexed.append((url_path.encode("utf-8"), size, digest.lower(), mime))
    indexed.sort(key=lambda row: row[0])
    payload = (FORMAT + "\t" + str(len(indexed)) + "\n").encode("ascii")
    payload += b"".join(
        path + ("\t%d\t%s\t%s\n" % (size, digest, mime)).encode("ascii")
        for path, size, digest, mime in indexed
    )
    _atomic_write(target, payload)
    result["indexed"] = len(indexed)
    result["skipped"] = result["candidate"] - result["indexed"]
    result["index_bytes"] = len(payload)
    result["elapsed_seconds"] = round(time.monotonic() - started, 3)
    return result
