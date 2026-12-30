"""Offline integration between the helper's pins and Win32 resource selection."""
from pathlib import Path
import os
import runpy
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
GCC = ROOT / 'tools/mingw/bin/gcc.exe'


@unittest.skipUnless(os.name == 'nt' and GCC.exists(), 'requires bundled MinGW on Windows')
class QuarantineTest(unittest.TestCase):
    def test_all_pinned_replacements(self):
        pins = runpy.run_path(str(ROOT / 'src/automation/module_trust.py'))['PINS']
        rows = ''.join(f"{tag}/{path} {Path(path).stem} {digest} {int(not bases)}\n"
                       for path, (tag, digest, bases) in pins.items())
        with tempfile.TemporaryDirectory(prefix='fl-quarantine-') as temp:
            work = Path(temp)
            (work / 'assets/native-daily').mkdir(parents=True)
            exe = work / 'test-module-quarantine.exe'
            env = dict(os.environ, PATH=str(GCC.parent) + os.pathsep + os.environ['PATH'])
            subprocess.run([
                str(GCC), '-std=gnu11', '-D_WIN32_WINNT=0x0601', '-Ivendor/cef', '-Ivendor',
                '-O2', '-flto', '-fwhole-program', '-municode', '-static',
                'tests/test_module_quarantine.c', 'src/native_compat.c', 'src/native_gates.c',
                'src/player_visibility.c', 'src/world_background.c', 'src/account_state.c',
                '-o', str(exe), '-lbcrypt', '-ladvapi32', '-lwinhttp',
            ], cwd=ROOT, env=env, check=True)
            subprocess.run([str(exe), temp], input=rows.encode('ascii'), cwd=work, check=True)


if __name__ == '__main__':
    unittest.main()
