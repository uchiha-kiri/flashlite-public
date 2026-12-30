"""Offline checks against the installed, known-good game module."""
import hashlib
from pathlib import Path
import sys
import tempfile
import unittest

HERE = Path(__file__).resolve().parents[1] / "build/native-daily"
sys.path.insert(0, str(HERE))
from daily_tools import ffdec_dir
from stage_daily_patch import JAVA, stage_daily_patch, unpack

try:
    ffdec_dir()
except ValueError:
    HAS_FFDEC = False
else:
    HAS_FFDEC = True


class DailyPatchUpgradeTests(unittest.TestCase):
    def setUp(self):
        self.workdir = tempfile.TemporaryDirectory()
        self.addCleanup(self.workdir.cleanup)
        self.work = Path(self.workdir.name)
        self.original = HERE / "AIPlugin.swf"
        self.output = self.work / "candidate.swf"

    def test_existing_output_is_not_replaced(self):
        self.output.write_bytes(b"previous candidate")
        with self.assertRaises(FileExistsError):
            stage_daily_patch("AIPlugin", self.original, self.output)
        self.assertEqual(self.output.read_bytes(), b"previous candidate")

    @unittest.skipUnless((JAVA / "javac.exe").is_file() and HAS_FFDEC, "requires the FlashLite patch toolchain")
    def test_compatible_source_and_renamed_ai_member(self):
        result = stage_daily_patch("AIPlugin", self.original, self.output)
        self.assertGreater(result["verified_members"], 0)
        self.assertEqual(result["verified_accessors"], 1)
        self.assertEqual(hashlib.sha256(self.output.read_bytes()).hexdigest(), result["patched_sha256"])

        source = self.original.read_bytes()
        body = unpack(source)
        self.assertIn(b"\x06currAI", body)
        changed = self.work / "updated.swf"
        changed.write_bytes(b"FWS" + source[3:8] + body.replace(b"\x06currAI", b"\x06prevAI"))
        rejected = self.work / "rejected.swf"
        with self.assertRaisesRegex(ValueError, "currAI"):
            stage_daily_patch("AIPlugin", changed, rejected)
        self.assertFalse(rejected.exists())


if __name__ == "__main__":
    unittest.main()
