"""Test the local recipe without a live game or a release server."""
import hashlib
from pathlib import Path
import struct
import sys
import tempfile
import unittest
from unittest.mock import patch
import zlib

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'src/automation'))
import local_exchange as ex
import module_update as mu

ASSETS = ROOT/'assets/native-daily'


class ExchangeTest(unittest.TestCase):
    def test_bundled_template(self):
        parts = ex.template(ASSETS)
        self.assertEqual(set(parts), set(ex.HOOKS) | {ex.BRIDGE})
        with tempfile.TemporaryDirectory() as temp:
            folder = Path(temp)
            (folder/(ex.REFERENCE+'.swf')).write_bytes(b'FWS\r'+bytes(60))
            with self.assertRaises(ValueError):
                ex.template(folder)

    def test_version_rollover(self):
        def tag(kind, data):
            return struct.pack('<HI', kind*64+63,len(data))+data
        def abc(name, tail):
            return tag(82,b'\1\0\0\0'+name+b'\0'+tail)
        def wrap(body):
            return b'CWS\r'+struct.pack('<I', len(body)+8)+zlib.compress(body)
        header = b'\x08\0\0\x1e\1\0'
        added = tag(77, b'<new-version/>')
        original = abc(b'icon', b'old-method')
        supported = hashlib.sha256(original[6:]).hexdigest()
        parts = {ex.BRIDGE:abc(ex.BRIDGE,b'bridge'), b'icon':abc(b'icon',b'display')}
        end = b'\0\0'
        with patch.dict(ex.HOOKS,{b'icon':supported},clear=True), patch.object(ex,'template',return_value=parts):
            output = ex.adapt(wrap(header+added+original+end), ASSETS)
            self.assertEqual(ex.unpack(output),header+added+parts[ex.BRIDGE]+parts[b'icon']+end)
            for bad in [original*2, original[:-1]+b'!', added, parts[ex.BRIDGE]+original, original[:-4]]:
                with self.assertRaises(ValueError):
                    ex.adapt(wrap(header+bad+end), ASSETS)

    def test_auto_no_channel(self):
        version = 'NarutoBeta99.2Build301'
        key = ex.PATH
        def only_official(url,limit):
            self.assertTrue(url.startswith('https://res.huoying.qq.com/'))
            return b'FWS\r\x09\0\0\0X'
        index = {key:{'tag':version,'url':key}}
        with tempfile.TemporaryDirectory() as tmp, patch.dict(mu.PINS,{key:mu.PINS[key]},clear=True), \
             patch.object(mu,'version',return_value=version), patch.object(mu,'index_for',return_value=index), \
             patch.object(ex,'adapt',return_value=b'valid'), patch.object(mu,'channel_refresh',side_effect=AssertionError):
            self.assertTrue(mu.scan(Path(tmp),False,only_official)['ok'])
            self.assertEqual(mu.read(Path(tmp)/'compatibility.json')['modules'][0]['status'],'local_display')

    def test_tampered_pinned_path(self):
        key = ex.PATH
        with tempfile.TemporaryDirectory() as tmp, patch.object(ex,'adapt',side_effect=AssertionError):
            row = mu.inspect(key,{key:{'url':key,'tag':mu.PINS[key][0]}},Path(tmp),
                             lambda *_: b'FWS\r\x09\0\0\0X')
            self.assertEqual(row['status'], 'manual_review')
            self.assertTrue(list(Path(tmp).glob('*.blocked')))
