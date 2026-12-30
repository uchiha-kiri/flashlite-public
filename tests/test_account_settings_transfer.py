import copy
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'/'automation'))
from account_settings_transfer import bundle, identity, install, read_bundle, clean_settings, clean_schedule, require_identity
from workflows import default_config, TASKS
from timetable import defaults
from engine import save_json

class SettingsTransferTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.who = dict(uin=123,role=0,server=310)
        config = default_config()
        team = [dict(sequence=i,location=i,name='忍者'+str(i)) for i in range(4)]
        for mode,count in (('arena',2),('worship',3),('worship_field',3)):
            config[mode+'_teams'] = dict(selected=1,teams=[copy.deepcopy(team) for _ in range(count)])
        config['group_formations']['guild_war']=7
        config['forge_kind']=2
        self.schedule = dict(rows=defaults(TASKS),enabled=True,merchant_watch=['black_market'],merchant_paused=False)
        self.shops = {'6':{'items':{'123':dict(item=123,enabled=True,name='烤肉')},'copper':False},'1':{'items':{'5':dict(item=500,enabled=True,quantity=9)}}}
        self.data = bundle(self.who,'测试账号',config,self.shops,self.schedule)
        self.file = self.root/'export.json'
        save_json(self.file,self.data)

    def test_round_trip_all_presets_and_shops(self):
        data = read_bundle(self.file,dict(uin='123',role='0',server='310'))
        self.assertEqual(data,self.data)
        for mode in ('arena','worship','worship_field'):
            self.assertEqual(data['settings'][mode+'_teams']['selected'],1)
        self.assertEqual(data['shops']['1']['items']['5']['quantity'],9)

    def test_matching_reported_identity_and_numeric_strings(self):
        who = dict(uin=1000000001,role=0,server=310)
        self.assertEqual(require_identity(who,who),who)
        self.assertEqual(require_identity({k:str(v) for k,v in who.items()},who),who)

    def test_mismatch_identifies_field_and_both_values(self):
        with self.assertRaisesRegex(ValueError,r'不匹配（uin）.*uin：文件=123，当前游戏=456.*role：文件=0，当前游戏=0.*server：文件=310，当前游戏=310'):
            require_identity(self.who,dict(self.who,uin=456))

    def test_settings_release_host_pin_even_when_helper_flag_is_false(self):
        from account_settings_ui import release_task_route
        from unittest.mock import Mock
        from types import SimpleNamespace
        a=Mock();a.busy.return_value=False;a.browsing=False
        old=SimpleNamespace(owner=99,path='old');current=SimpleNamespace(owner=99,path='visible')
        a.shared.read.side_effect=[old,current]
        with patch('helper_account_switch.finish_browsing',return_value=True) as release:
            self.assertIs(release_task_route(a),current)
            release.assert_called_once_with(99)
        self.assertFalse(a.browsing)

    def test_failed_pin_release_cannot_continue(self):
        from account_settings_ui import release_task_route
        from unittest.mock import Mock
        a=Mock();a.busy.return_value=False
        with patch('helper_account_switch.finish_browsing',return_value=False):
            with self.assertRaisesRegex(ValueError,'未确认'):release_task_route(a)

    def test_visible_account_change_rejected_even_if_task_channel_stays_pinned(self):
        from account_settings_ui import require_selected
        from types import SimpleNamespace
        task=SimpleNamespace(path='a',target=1,target_pid=11,revision=2)
        require_selected(task,SimpleNamespace(path='a',target=1,target_pid=11,revision=100))
        with self.assertRaisesRegex(ValueError,'尚未对齐'):
            require_selected(task,SimpleNamespace(path='b',target=2,target_pid=22))

    def test_active_task_route_not_released(self):
        from account_settings_ui import release_task_route
        from unittest.mock import Mock
        a=Mock();a.busy.return_value=True
        with patch('helper_account_switch.finish_browsing') as release:
            with self.assertRaisesRegex(ValueError,'仍在运行'):release_task_route(a)
            release.assert_not_called()

    def test_each_identity_component_blocks_other_role_before_write(self):
        for key in self.who:
            other = dict(self.who);other[key]+=1
            with self.assertRaisesRegex(ValueError,'不匹配'):read_bundle(self.file,other)
            with self.assertRaisesRegex(ValueError,'不匹配'):install(self.root,self.data,other)
        self.assertFalse((self.root/'automation').exists())

    def test_invalid_identity_fails_closed(self):
        for who in ({},dict(self.who,uin=0),dict(self.who,server=0),dict(self.who,uin=True)):
            with self.assertRaises(ValueError):identity(who)

    def test_unknown_sensitive_fields_are_not_transferred(self):
        settings = dict(self.data['settings'],cookie='secret',_continue=True,profile='C:/private')
        schedule = dict(self.schedule,records=[{'finished':True}],main_path='C:/private')
        data = bundle(self.who,'测试',settings,self.shops,schedule)
        encoded = json.dumps(data)
        self.assertNotIn('secret',encoded);self.assertNotIn('C:/private',encoded)
        self.assertNotIn('records',data['schedule'])

    def test_import_preserves_receipts_and_global_plan_by_default(self):
        folder = self.root/'automation';folder.mkdir()
        receipt = folder/'shop-journal.json';receipt.write_text('keep')
        plan = folder/'timetable.json';plan.write_text('unchanged')
        old = folder/'settings.json';old.write_text('{"old":true}')
        backup = install(self.root,self.data,self.who)
        self.assertEqual((backup/'0-settings.json').read_text(),'{"old":true}')
        self.assertEqual(receipt.read_text(),'keep');self.assertEqual(plan.read_text(),'unchanged')
        self.assertEqual(json.loads(old.read_text('utf8'))['forge_kind'],2)

    def test_optional_schedule_keeps_local_receipts_and_routing(self):
        path = self.root/'shared'/'timetable.json'
        current = dict(records=[dict(key='local',status='finished')],main_path='local-profile')
        install(self.root,self.data,self.who,path,current)
        actual = json.loads(path.read_text('utf8'))
        self.assertEqual(actual['records'],current['records'])
        self.assertEqual(actual['main_path'],'local-profile')
        self.assertEqual(actual['merchant_watch'],['black_market'])

    def test_invalid_rules_cannot_partially_overwrite_settings(self):
        data = copy.deepcopy(self.data);data['shops']['1']['items']['5']['quantity']=-1
        with self.assertRaises(ValueError):install(self.root,data,self.who)
        self.assertFalse((self.root/'automation'/'settings.json').exists())

    def test_disk_failure_rolls_back_both_files(self):
        path = self.root/'automation';path.mkdir()
        (path/'settings.json').write_text('original-settings')
        (path/'shop-orders.json').write_text('original-shops')
        def failing(file,value):
            if file.name=='shop-orders.json':raise OSError('disk full')
            save_json(file,value)
        with patch('account_settings_transfer.save_json',side_effect=failing):
            with self.assertRaises(OSError):install(self.root,self.data,self.who)
        self.assertEqual((path/'settings.json').read_text(),'original-settings')
        self.assertEqual((path/'shop-orders.json').read_text(),'original-shops')

    def test_invalid_formation_and_limits_are_rejected(self):
        config = copy.deepcopy(self.data['settings'])
        config['arena_teams']['teams'][0][1]['sequence']=0
        with self.assertRaises(ValueError):clean_settings(config)
        with self.assertRaises(ValueError):clean_settings(dict(forge_kind=9))
        with self.assertRaises(ValueError):clean_settings(dict(gates_interval=float('nan')))

    def test_bad_schedule_not_silently_replaced_with_default(self):
        schedule = copy.deepcopy(self.schedule);schedule['rows'][0]['start']='25:00'
        with self.assertRaises(ValueError):clean_schedule(schedule)

    def test_newer_file_version_is_rejected(self):
        data = dict(self.data,version=99);save_json(self.file,data)
        with self.assertRaises(ValueError):read_bundle(self.file,self.who)

    def test_switch_during_identity_query_rejects_import_and_reenables_ui(self):
        from unittest.mock import Mock
        from account_settings_ui import AccountSettingsTransfer
        transfer = AccountSettingsTransfer.__new__(AccountSettingsTransfer)
        transfer.app=Mock();transfer.app.stop.is_set.return_value=False
        transfer.reading=True
        backend=Mock();backend.validate.side_effect=ValueError('账号已切换')
        with patch('account_settings_ui.install') as writer:
            transfer.finished('import',str(self.file),backend,(self.who,self.data),True)
        writer.assert_not_called()
        self.assertFalse(transfer.reading)
        transfer.app.set_running.assert_called_once_with(False)

    def test_identity_failure_does_not_leave_disabled_buttons(self):
        from unittest.mock import Mock
        from account_settings_ui import AccountSettingsTransfer
        transfer=AccountSettingsTransfer.__new__(AccountSettingsTransfer)
        transfer.app=Mock();transfer.reading=True
        with patch('account_settings_ui.install') as writer:
            transfer.finished('import',str(self.file),Mock(),'游戏直接通道超时',False)
        writer.assert_not_called();self.assertFalse(transfer.reading)
        transfer.app.set_running.assert_called_once_with(False)

if __name__=='__main__':unittest.main()
