import json
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src/automation'))
from engine import NeedUser, Runner
from module_status import read_blocked_tasks


class ModuleStatusTests(unittest.TestCase):
    def test_only_confirmed_normal_mismatch_blocks_tasks(self):
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/'compatibility.json'
            modules=[dict(module='OperatingActivityPlugin',status='verified_sidecar',filter_status='needs_attention'),
                     dict(module='RankingStorePlugin',status='needs_attention'),
                     dict(module='GvgPlugin',status='needs_attention',source_sha256='new',baked_sha256='old')]
            path.write_text(json.dumps({'modules':modules}),encoding='utf8')
            self.assertEqual(read_blocked_tasks(path),{'guild_war':'待适配 · GvgPlugin'})
            modules[0]['status']='changed'
            path.write_text(json.dumps({'modules':modules}),encoding='utf8')
            self.assertIn('weekend_dharma',read_blocked_tasks(path))

    def test_compatibility_wait_does_not_stop_other_tasks(self):
        for blocked in ({'weekend_dharma':'待适配 · OperatingActivityPlugin'},{}):
            backend=SimpleNamespace(validate=Mock(),prepare_task=Mock())
            backend.prepare_task.return_value=None
            runner=Runner(backend,None,{'_compatibility_blocked':blocked},Mock(),Mock())
            runner.wait=Mock()
            weekend=Mock(side_effect=NeedUser('missing','native_daily_error',
                {'code':'bridge_error','message':'Error: module_not_patched:ActivityView'}))
            shop=Mock(return_value='库存检查完成')
            tasks={'weekend_dharma':('周末福利',weekend),'black_market':('黑市',shop)}
            with patch.dict('workflows.TASKS',tasks,clear=True):
                runner.run({key:{'enabled':True} for key in tasks})
            self.assertEqual(weekend.call_count,0 if blocked else 1)
            self.assertEqual(runner.pending_tasks,['weekend_dharma'])
            self.assertEqual(runner.completed_tasks,{'black_market'})
            shop.assert_called_once()
