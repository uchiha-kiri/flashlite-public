"""Deterministic updater checks. Only a signed public test envelope and shipped blobs are used."""
from pathlib import Path
import sys,unittest,json,base64,shutil,tempfile,os,msvcrt
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src/automation'))
import module_update as m
from module_status import read_blocked_tasks

# Historical signed publication fixture. Its signature and pinned recipe identity
# remain fixed even when FlashLite bundles a new set of HUD/tooltip modules.
FIXTURE_BASELINE='9e9387343d48f366c1591ddd280c6b18b3873d87285c709e54ae4598f82b75a8'

class UpdateTests(unittest.TestCase):
    def setUp(self):
        d=tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.root=Path(d.name)
        self.folder=self.root/'assets/native-daily'
        self.folder.mkdir(parents=True)
        raw=self.raw=(ROOT/'tests/fixtures/channel-v1.json').read_bytes()
        self.catalog=json.loads(base64.b64decode(json.loads(raw)['payload']))
        with patch.object(m,'BASELINE',FIXTURE_BASELINE), patch('module_update.time.time',return_value=self.catalog['serial']):
            self.assertEqual(m.catalog(raw),self.catalog)
        self.stem=next(k for k in self.catalog['items'] if k.endswith('.DungeonPlugin'))
        self.item=self.catalog['items'][self.stem]
        self.base=self.item['recipe']
        self.data=(ROOT/'assets/native-daily'/(self.stem+'.swf')).read_bytes()
        self.slot=self.folder/(self.stem+'.flm')
    def install(self):
        return m.install(self.folder,self.stem,self.base,self.item,lambda *_:self.data)
    def test_tag_only_update_and_pinned_url_quarantine(self):
        key='flash/test/Stub.swf'
        old='NarutoBeta11.2Build301';new='NarutoBeta11.3Build301'
        swf=b'FWS\x09\x09\0\0\0X'
        for bases in ({'':'a'*64},{}):
            with patch.dict(m.PINS,{key:(old,m.sha(swf),bases)}):
                def probe(tag,body):
                    return m.inspect(key,{key:{'tag':tag,'url':key}},self.folder,lambda *_:body)
                self.assertEqual(probe(new,swf)['status'],'compatible_alias' if bases else 'manual_review')
                self.assertEqual(probe(old,swf[:-1]+b'Y')['status'],'manual_review')
                self.assertTrue(list(self.folder.glob('*.blocked')))
                self.assertEqual(probe(old,swf)['status'],'unchanged')
                self.assertFalse(list(self.folder.glob('*.blocked')))
    def test_same_version_content_change_does_not_install_unapproved(self):
        key='flash/rankingStore/RankingStorePlugin.swf'
        row=m.inspect(key,{key:{'tag':'NarutoBeta12.5Build301','url':key}},self.folder,lambda *_:self.data)
        self.assertEqual(row['status'],'changed')
        m.save(self.folder/'compatibility.json',{'modules':[row]})
        blocked=read_blocked_tasks(self.folder/'compatibility.json')
        self.assertIn('black_market',blocked);self.assertIn('traveling_market',blocked)
        self.assertNotIn('ninja_exam',blocked)
        self.assertFalse(self.slot.exists())
    @patch('module_signature.BASELINE',FIXTURE_BASELINE)
    def test_missing_channel_distinct_from_bad_module(self):
        key=next(k for k in m.PINS if k.endswith('/DungeonPlugin.swf'))
        def probe(url,limit):
            raise m.urllib.error.HTTPError(url,404,'Not Found',{},None)
        def row(*args):
            return dict(module='DungeonPlugin',path=key,status='verified_sidecar',
                        source_sha256=self.stem[:64],official_tag='NarutoBeta11.44Build302')
        with patch.dict(m.PINS,{key:m.PINS[key]},clear=True),patch.object(m,'version',return_value='NarutoBeta11.44Build302'),patch.object(m,'index_for',return_value={}),patch.object(m,'inspect',side_effect=row):
            result=m.scan(self.folder,True,probe)
            self.assertIn('HTTP 404',result['message'])
            self.assertFalse(result['ok'])
            self.assertIn('ninja_exam',read_blocked_tasks(self.folder/'compatibility.json'))
            self.install()
            result=m.scan(self.folder,True,probe)
            self.assertTrue(result['ok'],result)
            self.assertIn('HTTP 404',result['message'])
            self.assertFalse(read_blocked_tasks(self.folder/'compatibility.json'))
            corrupt=m.scan(self.folder,True,lambda *_:b'invalid')
            self.assertFalse(corrupt['ok'])
            self.assertNotIn('HTTP 404',corrupt['message'])
    def test_republished_resource_invalidates_current_url(self):
        key=next(k for k in m.PINS if k.endswith('/DungeonPlugin.swf'))
        old=dict(module='DungeonPlugin',path=key,source_sha256='1'*64,status='changed')
        new=dict(old,source_sha256='2'*64)
        m.save(self.folder/'compatibility.json',dict(baseline=m.BASELINE,modules=[old]))
        with patch.dict(m.PINS,{key:m.PINS[key]},clear=True),patch.object(m,'version',return_value='NarutoBeta11.44Build302'),patch.object(m,'index_for',return_value={}),patch.object(m,'inspect',return_value=new):
            m.scan(self.folder,True,lambda *_:b'invalid')
            epoch=(self.folder/'generation').read_bytes()
            m.scan(self.folder,True,lambda *_:b'invalid')
            self.assertEqual(epoch,(self.folder/'generation').read_bytes())
    def test_historical_manifest_cannot_target_rebuilt_host(self):
        with patch('module_update.time.time',return_value=self.catalog['serial']):
            with self.assertRaisesRegex(ValueError,'基线'):
                m.catalog(self.raw)
        with self.assertRaisesRegex(ValueError,'模块签名错误'):
            self.install()
        self.assertFalse(self.slot.exists())

    def test_broken_manifest_and_downgrade(self):
        with patch.object(m,'BASELINE',FIXTURE_BASELINE):
            self.check_envelope_limits()

    def check_envelope_limits(self):
        corrupt=json.loads(self.raw);corrupt['signature']='00'*64
        with self.assertRaisesRegex(ValueError,'签名'):m.catalog(json.dumps(corrupt))
        with patch('module_update.time.time',return_value=self.catalog['serial']), self.assertRaisesRegex(ValueError,'回退'):
            m.catalog(self.raw,minimum=self.catalog['serial']+1)
        with patch.object(m,'BASELINE','1'*64),self.assertRaisesRegex(ValueError,'基线'):m.catalog(self.raw)
        with patch('module_update.time.time',return_value=self.catalog['expires']+1),self.assertRaisesRegex(ValueError,'过期'):m.catalog(self.raw)
    @patch('module_signature.BASELINE',FIXTURE_BASELINE)
    def test_corruption_and_repair(self):
        self.assertTrue(self.install())
        self.assertFalse(self.install())
        clean=self.slot.read_bytes()
        for pos in (1,70):
            damaged=bytearray(clean);damaged[pos]^=1
            self.slot.write_bytes(damaged)
            self.assertFalse(m.local_ok(self.folder,self.stem,self.base))
            self.assertTrue(self.install())
    @patch('module_signature.BASELINE',FIXTURE_BASELINE)
    def test_broken_download(self):
        for data in (b'',self.data[:-10]):
            with self.assertRaises(ValueError):
                m.install(self.folder,self.stem,self.base,self.item,lambda *_:data)
            self.assertFalse(self.slot.exists())
    @patch('module_signature.BASELINE',FIXTURE_BASELINE)
    def test_write_failure_keeps_last_signed_slot(self):
        self.install();clean=self.slot.read_bytes();old=os.replace
        def reject(temp,dest):
            if dest==self.slot:raise PermissionError
            old(temp,dest)
        with patch('module_update.os.replace',side_effect=reject),self.assertRaises(PermissionError):
            m.activate(self.folder,self.stem,self.base,clean)
        self.assertEqual(self.slot.read_bytes(),clean)
        self.assertTrue(m.local_ok(self.folder,self.stem,self.base))
    @patch('module_signature.BASELINE',FIXTURE_BASELINE)
    def test_bad_disk_read_rolls_back(self):
        self.install();clean=self.slot.read_bytes();original=m.write
        def corrupt(path,data):
            original(path,data)
            if path==self.slot:
                self.slot.write_bytes(b'torn')
                m.write=original
        with patch.object(m,'write',corrupt),self.assertRaises(ValueError):
            m.activate(self.folder,self.stem,self.base,clean)
        self.assertEqual(self.slot.read_bytes(),clean)
    @patch('module_signature.BASELINE',FIXTURE_BASELINE)
    def test_signature_binds_source_recipe_variant(self):
        for name in (self.stem+'.filtered','1'*64+self.stem[64:]):
            with self.assertRaises(ValueError):m.install(self.folder,name,self.base,self.item,lambda *_:self.data)
        with self.assertRaises(ValueError):m.install(self.folder,self.stem,'b'*64,self.item,lambda *_:self.data)
        with self.assertRaises(ValueError):m.install(self.folder,self.stem,self.base,dict(self.item,reviewed=False),lambda *_:self.data)
    def test_unreachable_does_not_replace_previous(self):
        f=self.folder/'compatibility.json';f.write_text('{"version":"previous"}')
        def fail(*_):raise TimeoutError
        self.assertFalse(m.check(self.root,True,fail)['ok'])
        self.assertEqual(m.read(f)['version'],'previous')
        self.assertTrue((self.folder/'last-check.json').exists())
    def test_exclusive_writer(self):
        with (self.folder/'portable.lock').open('a+b') as stream:
            msvcrt.locking(stream.fileno(),msvcrt.LK_NBLCK,1)
            self.assertIn('已有检查',m.check(self.root,True,lambda *_:self.fail())['message'])
    def test_filter_ordinary_independence(self):
        stem=next(k for k in self.catalog['items'] if k.endswith('.OperatingActivityPlugin'))
        name='OperatingActivityPlugin';path=next(k for k in m.PINS if k.endswith('/'+name+'.swf'))
        for suffix in ('.swf','.sha256'):shutil.copy(ROOT/'assets/native-daily'/(stem+suffix),self.folder)
        rows=[{'path':path,'module':name,'source_sha256':stem[:64],'status':'changed'}]
        m.refresh_rows(self.folder,rows,{})
        self.assertEqual(rows[0]['status'],'verified_sidecar')
        self.assertEqual(rows[0]['filter_status'],'changed')

    def test_transaction_guard_checks_report_and_files(self):
        from module_status import transaction_guard
        report=self.folder/'compatibility.json'
        self.assertTrue(transaction_guard(report,'black_market'))
        self.assertFalse(transaction_guard(report,'rank'))
        # Build a temporary report from this build's trusted files. A running
        # older helper may replace the live compatibility report at any time.
        rows=[]
        for path,(tag,baked,bases) in m.PINS.items():
            name=Path(path).stem
            stem=next((s for s,(recipe,_) in m.SHIPPED.items()
                       if s[65:]==name and recipe==bases.get('') and s[:64]!=baked),None)
            if stem:
                for suffix in ('.swf','.sha256'):
                    shutil.copy(ROOT/'assets/native-daily'/(stem+suffix),self.folder)
            rows.append(dict(path=path,module=name,official_tag=tag,
                             source_sha256=stem[:64] if stem else baked,
                             status='verified_sidecar' if stem else 'unchanged'))
        m.save(report,dict(baseline=FIXTURE_BASELINE,modules=rows))
        self.assertTrue(transaction_guard(report,'spacetime_potion'))
        m.save(report,dict(baseline=m.BASELINE,modules=rows))
        self.assertIsNone(transaction_guard(report,'spacetime_potion'))
        (self.folder/'source-unverified').touch()
        self.assertTrue(transaction_guard(report,'black_market'))
        (self.folder/'source-unverified').unlink()
        row=next(r for r in m.read(report)['modules'] if r['module']=='VarietyShopPlugin')
        (self.folder/(row['source_sha256']+'.VarietyShopPlugin.swf')).write_bytes(b'corrupt')
        self.assertTrue(transaction_guard(report,'spacetime_potion'))
        self.assertFalse(transaction_guard(report,'black_market'))

if __name__=='__main__':unittest.main()
