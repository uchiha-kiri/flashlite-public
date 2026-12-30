"""Read every ZIP member, checking CRC and the package's SHA256 manifest."""
from pathlib import Path, PurePosixPath
import hashlib, json, sys, zipfile
root=Path(__file__).resolve().parents[2]
path=Path(sys.argv[1]).resolve()
expected_exe=Path(sys.argv[2]).resolve() if len(sys.argv)>2 else root/'FlashLite.exe'
assert path.parent == root/'release'
with zipfile.ZipFile(path) as archive:
    entries=[e for e in archive.infolist() if not e.is_dir()]
    names=[e.filename for e in entries]
    assert len(names)==len(set(names)), 'duplicate ZIP paths'
    for name in names:
        p=PurePosixPath(name)
        assert p.parts[0]=='FlashLite' and '..' not in p.parts and '\\' not in name
        assert not any(x.lower() in {'profiles','accounts','cache','code cache','gpucache','shared-userdata','diagnostics','backup','build','cookies','login data','credentials.dat','preferences.ini','profile.ini'} for x in p.parts),name
        assert p.suffix.lower() not in {'.log','.jsonl','.dmp','.sqlite','.sqlite3'},name
    manifest=json.loads(archive.read('FlashLite/files.sha256.json').decode('utf-8-sig'))
    expected={'FlashLite/'+r['path']:r for r in manifest}
    assert len(expected)==len(manifest)
    assert set(names)==set(expected)|{'FlashLite/files.sha256.json'}, 'unmanifested/missing members'
    total=0
    for name,record in expected.items():
        digest=hashlib.sha256();size=0
        with archive.open(name) as stream:
            while True:
                block=stream.read(1024*1024)
                if not block:break
                size+=len(block);digest.update(block)
        assert size==record['bytes'] and digest.hexdigest()==record['sha256'],name
        total+=size
    assert [n for n in names if len(PurePosixPath(n).parts)==2 and n.lower().endswith('.exe')]==['FlashLite/FlashLite.exe']
    main=expected['FlashLite/FlashLite.exe']['sha256']
    assert main==hashlib.sha256(expected_exe.read_bytes()).hexdigest()
    if len(sys.argv)==2:assert main==json.loads((root/'build/ready.json').read_text('utf-8-sig'))['sha256'].lower()
    config=archive.read('FlashLite/FlashLite.ini').decode('utf-8-sig')
    assert 'EngineDirectory=runtime\\cef' in config
    assert 'FlashPlugin=runtime\\flash\\pepflashplayer64_34_0_0_376.dll' in config
    for name in ['runtime/cef/libcef.dll','runtime/flash/pepflashplayer64_34_0_0_376.dll','runtime/automation/FlashLiteAutomation.exe','runtime/automation/_internal/base_library.zip','assets/app.ico','assets/helper.ico','assets/start.html']:
        assert 'FlashLite/'+name in expected,name
    assert '不加载任何地图背景' in archive.read('FlashLite/使用说明.txt').decode('utf-8-sig')
digest=hashlib.sha256()
with path.open('rb') as stream:
    while True:
        block=stream.read(1024*1024)
        if not block:break
        digest.update(block)
report={'passed':True,'zip':str(path),'zip_bytes':path.stat().st_size,'zip_sha256':digest.hexdigest(),'member_count':len(entries),'uncompressed_bytes':total,'exe_sha256':main,'all_members_crc_and_sha256_checked':True,'personal_data_paths_absent':True,'root_entry':'FlashLite/FlashLite.exe'}
(path.parent/(path.stem+'-verification.json')).write_text(json.dumps(report,indent=2),encoding='utf8')
if len(sys.argv)==2:
    ready_path=root/'build/all-map-background/ready.json'
    ready=json.loads(ready_path.read_text('utf-8-sig'));ready.update(packaged=True,package=str(path),package_sha256=digest.hexdigest(),package_verified=True)
    ready_path.write_text(json.dumps(ready,indent=2),encoding='utf8')
print(json.dumps(report,ensure_ascii=False))
