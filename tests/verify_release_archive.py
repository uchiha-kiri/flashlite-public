"""Offline distribution checks. No game launch, config or account access."""
import sys,hashlib,zipfile,json,re,tempfile,shutil,subprocess,os
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src/automation'))
from module_update import PINS,BASELINE,local_ok
def digest(b):return hashlib.sha256(b).hexdigest()
def verify(archive,recorder):
    with zipfile.ZipFile(archive) as z:
        assert not z.testzip()
        assert len(z.namelist())==len({n.casefold() for n in z.namelist()})
        assert all(n.startswith('FlashLite/') and '..' not in Path(n).parts and '\\' not in n and ':' not in n for n in z.namelist())
        files={n[10:] for n in z.namelist() if not n.endswith('/')}
        manifest=json.loads(z.read('FlashLite/files.sha256.json').decode('utf-8-sig'))
        assert len(manifest)==len(files)-1 and {x['path'] for x in manifest}==files-{'files.sha256.json'}
        for row in manifest:
            name=row['path'];data=z.read('FlashLite/'+name)
            assert len(data)==row['bytes'] and digest(data)==row['sha256'],name
            assert name.split('/')[0] in ('tests','licenses','assets','runtime') or '/' not in name
            assert not re.search(r'(?i)(^|/)(profile|user data|logs?|backup|cache|cookies?|history|source|local storage|indexeddb)(/|$)|\.(log|py|pyc|pem|jks|sqlite|pfx|key|db|c|as|h|java|ps1)$',name),name
            if name.endswith(('.txt','.html','.ini','.json','.md','.js','.css')):
                text=data.decode('utf-16' if data.startswith((b'\xff\xfe',b'\xfe\xff')) else 'utf-8-sig')
                assert not re.search(r'(?i)[a-z]:[\\/]+users[\\/]+|d:[\\/]+program[\\/]+flashlite|(?:pt_|p_)skey=',text),name
                assert not re.search(r'(?i)\b(?:uin|qq|account_id)\b\D{0,8}\d{6,12}\b',text),name
        config=z.read('FlashLite/FlashLite.ini').decode('utf-16')
        assert 'Enabled=0' in config and re.search('ArchiveDirectory=\\r?\\n',config)
        home=z.read('FlashLite/assets/start.html').decode('utf8')
        exe=z.read('FlashLite/FlashLite.exe')
        assert all(Path(n).name.lower() != 'ui-theme.txt' for n in files)
        assert 'assets/backdrops/volume-28.png' in files
        assert 'flashLiteApply' in home and 'theme-' in home
        assert ('#daily-helper' in home) == (not recorder)
        for theme in ('leaf','classic'):
            for suffix in ('','@2x'):
                name=f'assets/themes/{theme}-banner{suffix}.png'
                assert (name in files) == (not recorder),name
        assert ('assets/automation/avatar.png' in files) == (not recorder)
        if recorder:
            assert not any(x.startswith(('assets/automation','assets/native-daily','runtime/automation','assets/formation')) for x in files)
            assert not any(x in home for x in ('任务课程表','日常助手','模块管理','打开助手','自动化','日常任务','快速使用说明.txt'))
            assert '键鼠录制' in home or '录制操作' in home
            for name in ('FlashLiteAutomation.exe','--check-modules','daily_guild_beast','assets\\native-daily'):
                assert name.encode('utf-16le') not in exe and name.encode() not in exe,name
        else:
            assert '模块管理' in home and BASELINE.encode() in exe
            assert 'runtime/automation/FlashLiteAutomation.exe' in files
            with tempfile.TemporaryDirectory() as temp:
                tmp=Path(temp)
                for name in files:
                    if name.startswith(('assets/native-daily/','runtime/automation/','assets/automation/')) or name=='FlashLite.ini':
                        z.extract('FlashLite/'+name,tmp)
                d=tmp/'FlashLite'
                folder=d/'assets/native-daily'
                report=json.loads((folder/'compatibility.json').read_text('utf8'))
                assert report['baseline']==BASELINE and set(x['path'] for x in report['modules'])==set(PINS)
                for row in report['modules']:
                    if row['status']=='verified_sidecar':
                        for variant,recipe in PINS[row['path']][2].items():
                            assert local_ok(folder,row['source_sha256']+'.'+row['module']+variant,recipe)
                helper=d/'runtime/automation/FlashLiteAutomation.exe'
                output=tmp/'check.json'
                subprocess.run([str(helper),'--selfcheck',str(output)],check=True,timeout=40,cwd=tmp)
                result=json.loads(output.read_text('utf8'))
                assert result['ok'] and result['module_count']==len(PINS)
                print('frozen selfcheck',result)
        print(archive.name,len(files),archive.stat().st_size,digest(archive.read_bytes()))
if __name__=='__main__':
    verify(Path(sys.argv[1]),False)
    verify(Path(sys.argv[2]),True)
