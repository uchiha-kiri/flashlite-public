"""Replay an isolated public resource refresh. Never opens an account."""
import sys,tempfile,shutil,zipfile,json,argparse,os,subprocess,time
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src/automation'))
import module_update as m
from module_status import read_blocked_tasks
assets=ROOT/'assets/native-daily'
def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('channel',type=Path)
    parser.add_argument('--record',action='store_true')
    parser.add_argument('--helper',type=Path)
    parser.add_argument('--native',type=Path)
    args=parser.parse_args()
    record=ROOT/'build/module-test-input'
    record.mkdir(parents=True,exist_ok=True)
    requests=[]
    def get(url,limit):
        requests.append(url)
        if url.startswith(m.CHANNEL):
            path=args.channel/url.split('/')[-1]
        else:
            path=record/m.sha(url.encode())
            if args.record and not path.exists():m.write(path,m.fetch(url,limit))
        data=path.read_bytes()
        assert 0<len(data)<=limit
        return data
    tag=m.version(get)
    index=m.index_for(tag,get)
    version_row=m.read(assets/'compatibility.json')
    assert version_row['version']==tag
    dungeon=next(r for r in version_row['modules'] if r['module']=='DungeonPlugin')
    stem=dungeon['source_sha256']+'.DungeonPlugin'
    with tempfile.TemporaryDirectory(prefix='flashlite-sim-') as tmp:
        root=Path(tmp)
        folder=root/'assets/native-daily'
        old=ROOT/'release/FlashLite-full-20261221-weekend/FlashLite/assets/native-daily'
        shutil.copytree(old,folder)
        samples=['profile/account','settings/timetable.json','store/config.json','assets/cache/untouched']
        for file in samples:m.write(root/file,b'never touch')
        old_report=m.read(folder/'compatibility.json')
        print('old version',old_report['version'],'new version',tag,flush=True)
        def broken(url,limit):
            if url.startswith(m.CHANNEL):raise TimeoutError
            return get(url,limit)
        first=m.check(root,True,broken)
        assert not first['ok'],first
        tasks=read_blocked_tasks(folder/'compatibility.json')
        assert 'infinite_illusion' in tasks and 'ninja_exam' in tasks and 'rank' not in tasks,tasks
        print('outage:',first,'blocked:',sorted(tasks),flush=True)
        requests.clear()
        second=m.check(root,True,get)
        assert second['ok'] and 'DungeonPlugin' in second['installed'],second
        assert not read_blocked_tasks(folder/'compatibility.json')
        print('restored:',second,'downloads:',sum(x.endswith('.bin') for x in requests),flush=True)
        requests.clear()
        third=m.check(root,False,get)
        assert third['ok'] and len(requests)==1,(third,len(requests))
        print('warm: version.js only')
        if args.native:
            subprocess.run([str(args.native.resolve()),str(root),stem],check=True)
        if args.helper:
            stage=root/'staging'
            (stage/'assets/native-daily').mkdir(parents=True)
            shutil.copy(assets/'compatibility.json',stage/'assets/native-daily')
            shutil.copy(ROOT/'FlashLite.ini',stage)
            # The release entry locates its root beside FlashLite.ini.
            shutil.copytree(args.helper,stage/'runtime/automation')
            exe=stage/'runtime/automation/FlashLiteAutomation.exe'
            bundle=root/'update.zip'
            def archive(corrupt=False):
                with zipfile.ZipFile(bundle,'w') as z:
                    for p in args.channel.iterdir():
                        if p.name==m.CATALOG or p.suffix=='.bin':
                            z.writestr(p.name,b'not-signed' if corrupt and p.name==m.CATALOG else p.read_bytes())
            archive(True)
            assert subprocess.run([str(exe),'--import-modules',str(bundle)],timeout=60).returncode!=0
            assert not list(stage.rglob('*.flm'))
            archive()
            subprocess.run([str(exe),'--import-modules',str(bundle)],check=True,timeout=60)
            installed=list(stage.rglob('*.flm'))
            assert len(installed)==len(m.catalog((args.channel/m.CATALOG).read_bytes())['items'])
            print('frozen helper rejected tampered catalog, imported',len(installed),'signed modules')
            if args.native:subprocess.run([str(args.native.resolve()),str(stage),stem],check=True)
            subprocess.run([str(exe),'--import-modules',str(bundle)],check=True,timeout=60)
            assert m.read(stage/'assets/native-daily/last-check.json')['installed']==[]
            print('frozen duplicate import: 0 writes to modules')
        for file in samples:assert (root/file).read_bytes()==b'never touch'
        print('isolated old-release simulation passed')
if __name__=='__main__':main()
