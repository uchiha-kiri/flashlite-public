"""No account, external servers or game input. Run the actual AS UI in a synthetic Flash stage."""
import argparse
from pathlib import Path
import shutil
import subprocess
import tempfile
from verify_visual_motion import ROOT, run_fixture

def build(work, probe):
    native = ROOT / 'build/native-daily'
    asc = ROOT / 'tools/asc'
    source = work / 'PlusProbe.as'
    for f in native.glob('Plus*.asinc'):
        shutil.copyfile(f, work / f.name)
    modules = ['GamePlus', 'VisualMotion', 'ReducedEffects', 'ReelDetails', 'ReplayCapture', 'ExchangeInventory']
    if probe == 'ReelDetailsProbe':
        modules = ['ReelDetails']
    source.write_bytes(b'\n'.join((native/(x+'.as')).read_bytes() for x in modules)
                       + b'\n' + (ROOT/'tests'/(probe+'.as')).read_bytes())
    cmd = [str(ROOT/'tools/jdk/bin/java.exe'), '-jar','asc.jar','-AS3']
    for abc in sorted(asc.glob('playerglobal*.abc'), key=lambda p:int(p.stem[12:])):
        cmd.extend(['-import', abc.name])
    subprocess.run(cmd+['-swf',probe+',640,300,30',str(source)],cwd=asc,check=True,timeout=60)
    swf=source.with_suffix('.swf').read_bytes()
    return swf[:3]+b'\x0d'+swf[4:]

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--exe',type=Path,default=ROOT/'FlashLite.exe')
    exe = parser.parse_args().exe
    for probe, minimum in [('PlusProbe',17), ('ReelDetailsProbe',10)]:
        with tempfile.TemporaryDirectory(prefix='FlashLite-plus-') as temp:
            work=Path(temp)
            if run_fixture(exe,work,build(work,probe))['checks'] < minimum:
                raise RuntimeError('Missing checks for '+probe)
