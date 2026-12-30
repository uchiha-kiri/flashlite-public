"""Regression checks for changes under the same URL and interrupted updates."""
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "build/native-daily"))
import refresh_modules as refresh


class RefreshTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        for name, value in (("ROOT", self.root), ("ASSETS", self.root / "assets"), ("STATE", self.root / "reports")):
            binding = patch.object(refresh, name, value)
            binding.start()
            self.addCleanup(binding.stop)
        self.key = "flash/test/TestPlugin.swf"
        self.tag = "NarutoBeta11.37Build301"
        self.source = b"FWS\x0a\x09\x00\x00\x00\x01"
        self.source_hash = refresh.digest_of(self.source)
        self.pin = (self.tag, self.source_hash, {"": "a" * 64})

    def test_pinned_url_mutation_is_quarantined_and_restored(self):
        index = {self.key: {"url": self.key, "tag": self.tag}}
        with patch.object(refresh, "download", return_value=self.source[:-1] + b"\x02"):
            self.assertEqual(refresh.inspect(self.key, self.pin, index, True)["status"], "manual_review")
        marker = refresh.ASSETS / f"{self.source_hash}.TestPlugin.blocked"
        self.assertEqual(len(marker.read_bytes()), 65)
        with patch.object(refresh, "download", side_effect=TimeoutError):
            self.assertEqual(refresh.inspect(self.key, self.pin, index, True)["status"], "needs_attention")
        self.assertTrue(marker.exists())
        with patch.object(refresh, "download", return_value=self.source):
            self.assertEqual(refresh.inspect(self.key, self.pin, index, True)["status"], "unchanged")
        self.assertFalse(marker.exists())

    def test_cached_success_requires_intact_sidecars(self):
        report = refresh.STATE / "latest.json"
        pins = {self.key: self.pin}
        baseline = refresh.baseline_id(pins)
        data = dict(version=self.tag, baseline=baseline,
                    modules=[dict(status="verified_sidecar", path=self.key, source_sha256=self.source_hash, module="TestPlugin")])
        refresh.save_report(report, data)
        def cached():
            return refresh.recent_success(report, self.tag, baseline, pins)
        self.assertFalse(cached())
        swf, stamp = refresh.pair_paths(self.source_hash, "TestPlugin", "")
        refresh.atomic_write(swf, self.source)
        refresh.atomic_write(stamp, ("a" * 64 + " " + self.source_hash + "\n").encode())
        self.assertTrue(cached())
        swf.write_bytes(self.source[:-1] + b"\x07")
        self.assertFalse(cached())
        with self.assertRaises(ValueError):
            refresh.package_files(pins)
        report.write_text("{")
        self.assertFalse(cached())

    def test_filter_failure_keeps_normal_pair_and_retries_filter_only(self):
        bases={"": "a"*64, ".filtered": "b"*64}
        candidate=self.source[:-1]+b"\x04"
        def stage(name,source,destination):
            self.assertEqual(source.read_bytes(),self.source)
            destination.write_bytes(candidate)
            return {'verified_members':3}
        with patch('stage_daily_patch.stage_daily_patch',side_effect=stage) as ordinary:
            with patch('prepare_broadcast_filter.make_filtered',side_effect=ValueError('filter changed')):
                report=refresh.stage(self.key,self.source,bases)
            self.assertEqual(report['status'],'verified_sidecar')
            self.assertEqual(report['filter_status'],'needs_attention')
            self.assertTrue(refresh.checked_pair(self.source_hash,'TestPlugin','',bases['']))
            self.assertEqual(len(refresh.package_files({self.key:(self.tag,self.source_hash,bases)})),2)
            with patch('prepare_broadcast_filter.make_filtered',return_value=self.source):
                report=refresh.stage(self.key,self.source,bases)
            self.assertEqual(report['filter_status'],'verified_sidecar')
            ordinary.assert_called_once()
        self.assertEqual(len(refresh.package_files({self.key:(self.tag,self.source_hash,bases)})),4)


if __name__ == "__main__":
    unittest.main()
