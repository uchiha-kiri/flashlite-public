from contextlib import closing
import hashlib
import json
from pathlib import Path
import sqlite3
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src" / "automation"))
from local_asset_index import build_index, write_report


class LocalAssetIndexTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="flashlite-index-test-")
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name).resolve()
        self.assertTrue(self.root.is_relative_to(Path(tempfile.gettempdir()).resolve()))
        (self.root / "files").mkdir()
        self.db = self.root / "inventory.sqlite"
        with closing(sqlite3.connect(self.db)) as db, db:
            # No PK here so the importer must defend against duplicate records.
            db.execute("""CREATE TABLE resources(
                path TEXT,logical_path TEXT,tag TEXT,expected_size INTEGER,
                status TEXT,actual_size INTEGER,sha256 TEXT)""")

    def add(self, logical, data=b"data", tag="NarutoBeta6.38Build302",
            status="downloaded", expected=None, actual=None, digest=None,
            path=None, disk=True):
        relative = path if path is not None else tag + "/" + logical
        if disk:
            target = self.root / "files" / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(data)
        with closing(sqlite3.connect(self.db)) as db, db:
            db.execute("INSERT INTO resources VALUES(?,?,?,?,?,?,?)", (
                relative, logical, tag, len(data) if expected is None else expected,
                status, len(data) if actual is None else actual,
                hashlib.sha256(data).hexdigest() if digest is None else digest,
            ))
        return relative

    def entries(self, output=None):
        raw = (output or self.root / "local-assets-v1.tsv").read_bytes()
        self.assertNotIn(b"\r", raw)
        lines = raw.decode("utf-8").splitlines()
        self.assertEqual(lines[0], "FLASSET1\t" + str(len(lines) - 1))
        return [line.split("\t") for line in lines[1:]]

    def test_uses_each_asset_tag_and_actual_size_without_changing_database(self):
        manifests = self.root / "manifests"
        manifests.mkdir()
        (manifests / "current-version.txt").write_text("NarutoBeta99.99Build999")
        relative = self.add("flash/map/MapPlugin.swf", b"CWSoriginal",
                            tag="NarutoBeta7.24Build301", expected=999, status="mismatch")
        before = self.db.read_bytes()
        result = build_index(self.root)
        self.assertEqual((result["candidate"], result["indexed"]), (1, 1))
        self.assertEqual(self.entries()[0][:2], ["/" + relative, "11"])
        self.assertEqual(self.entries()[0][3], "application/x-shockwave-flash")
        self.assertEqual(before, self.db.read_bytes())
        self.assertFalse(Path(str(self.db) + "-wal").exists())
        self.assertFalse(Path(str(self.db) + "-shm").exists())

    def test_counts_missing_size_mismatch_bad_hash_and_excluded_status(self):
        self.add("assets/missing.png", disk=False)
        self.add("assets/wrong.png", actual=100)
        self.add("assets/hash.png", digest="g" * 64)
        self.add("assets/invalid-size.png", actual=-1)
        self.add("assets/failed.png", status="failed", disk=False)
        result = build_index(self.root)
        self.assertEqual(result["candidate"], 4)
        self.assertEqual(result["excluded_status"], 1)
        self.assertEqual(result["indexed"], 0)
        for key in ("missing", "size_mismatch", "bad_sha256", "invalid_size"):
            self.assertEqual(result[key], 1)

    def test_rejects_unsafe_components_and_wrong_tag_mapping(self):
        unsafe = [
            "../outside.swf", "assets/../outside.swf", "./x.swf",
            "assets\\x.swf", "assets/x:stream", "assets/\tx.png",
            "assets/x\n.png", "assets/x\r.png", "assets/CON.png",
            "assets/trailing./x.swf", "/absolute.png", "assets/x#fragment.png",
        ]
        for logical in unsafe:
            self.add(logical, disk=False)
        self.add("assets/x.png", path="NarutoBeta1.0Build1/assets/x.png", disk=False)
        result = build_index(self.root)
        self.assertEqual(result["unsafe"], len(unsafe) + 1)
        self.assertEqual(result["indexed"], 0)

    def test_version_shape_matches_native_uri_parser(self):
        for tag in ("NarutoBeta1Build2", "NarutoBeta1.2.3Build4", "NarutoBeta1.2Build3extra"):
            self.add("assets/x.png", tag=tag, disk=False)
        self.add("assets/valid.png", tag="NarutoBeta11.39Build302")
        result = build_index(self.root)
        self.assertEqual((result["indexed"], result["unsafe"]), (1, 3))

    def test_accepts_double_dot_filename_spaces_and_utf8_byte_order(self):
        logicals = ["assets/角色.png", "assets/z.png", "assets/é.png",
                    "assets/Hongdouxinchun_lingshexianrui..swf", "assets/26011 .swf"]
        for logical in logicals:
            self.add(logical)
        result = build_index(self.root)
        self.assertEqual(result["indexed"], len(logicals))
        paths = [row[0].encode("utf-8") for row in self.entries()]
        self.assertEqual(paths, sorted(paths))

    def test_skips_entire_duplicate_and_case_conflict_groups(self):
        self.add("assets/dupe.png")
        self.add("assets/dupe.png")
        self.add("assets/Case.png")
        self.add("assets/case.png")
        self.add("assets/unique.png")
        result = build_index(self.root)
        self.assertEqual(result["duplicate"], 2)
        self.assertEqual(result["case_conflict"], 2)
        self.assertEqual(result["indexed"], 1)

    def test_never_falls_back_to_unpacked_and_does_not_overwrite_sources(self):
        relative = self.add("config/thing.cfg", disk=False)
        unpacked = self.root / "unpacked" / relative
        unpacked.parent.mkdir(parents=True)
        unpacked.write_bytes(b"data")
        result = build_index(self.root)
        self.assertEqual((result["indexed"], result["missing"]), (0, 1))
        with self.assertRaises(ValueError):
            build_index(self.root, unpacked)
        with self.assertRaises(ValueError):
            build_index(self.root, self.db)
        self.assertEqual(unpacked.read_bytes(), b"data")

    def test_hash_verification_is_optional_and_detects_same_size_changes(self):
        self.add("assets/change.png", b"same", digest=hashlib.sha256(b"else").hexdigest())
        result = build_index(self.root)
        self.assertEqual((result["indexed"], result["hashed"]), (1, 0))
        result = build_index(self.root, verify_hashes=True)
        self.assertEqual((result["indexed"], result["hash_mismatch"], result["hashed"]), (0, 1, 1))

    def test_compressed_xml_cfg_pkg_remain_binary_and_sha_is_lowercase(self):
        for suffix in ("xml", "cfg", "pkg"):
            content = b"\x78\xdaopaque-original-payload"
            self.add("config/data." + suffix, content,
                     digest=hashlib.sha256(content).hexdigest().upper())
        result = build_index(self.root, verify_hashes=True)
        self.assertEqual(result["indexed"], 3)
        for row in self.entries():
            self.assertEqual(row[3], "application/octet-stream")
            self.assertEqual(row[2], row[2].lower())

    def test_rejects_symlink_escape(self):
        outside = self.root / "outside"
        outside.mkdir()
        (outside / "x.png").write_bytes(b"data")
        base = self.root / "files" / "NarutoBeta6.38Build302"
        base.mkdir()
        try:
            (base / "alias").symlink_to(outside, target_is_directory=True)
        except OSError as error:
            self.skipTest("This Windows account cannot create symlinks: " + str(error))
        self.add("alias/x.png", disk=False)
        result = build_index(self.root)
        self.assertEqual((result["indexed"], result["unsafe"]), (0, 1))

    def test_atomic_failure_keeps_previous_index_and_cleans_temporary_file(self):
        self.add("assets/a.png")
        target = self.root / "local-assets-v1.tsv"
        old = b"FLASSET1\t0\n"
        target.write_bytes(old)
        with patch("local_asset_index.os.replace", side_effect=OSError("destination busy")):
            with self.assertRaises(OSError):
                build_index(self.root)
        self.assertEqual(target.read_bytes(), old)
        self.assertEqual(list(self.root.glob(".local-assets-v1.tsv.*.tmp")), [])

    def test_refuses_an_inventory_with_uncheckpointed_wal(self):
        Path(str(self.db) + "-wal").write_bytes(b"pending")
        with self.assertRaisesRegex(ValueError, "pending WAL"):
            build_index(self.root)
        self.assertFalse((self.root / "local-assets-v1.tsv").exists())

    def test_optional_report_and_existing_non_index_files_are_protected(self):
        self.add("assets/a.png")
        result = build_index(self.root)
        report = self.root / "local-assets-v1.report.json"
        write_report(result, report)
        self.assertEqual(json.loads(report.read_text(encoding="utf-8"))["indexed"], 1)
        unrelated = self.root / "notes.txt"
        unrelated.write_text("keep me")
        with self.assertRaises(ValueError):
            build_index(self.root, unrelated)
        with self.assertRaises(ValueError):
            write_report(result, unrelated)
        self.assertEqual(unrelated.read_text(), "keep me")


if __name__ == "__main__":
    unittest.main()
