"""Prepare *local* release assets. Never uploads. Uses an explicit per-file approval list."""
import argparse,json,sys,time,shutil
from pathlib import Path
import refresh_modules as ref
sys.path.insert(0,str(ref.ROOT/'src/automation'))
import module_update as updater
from module_signature import pair_message, PUBLIC
from module_trust import BASELINE,SHIPPED

def prepare(folder,report,authorized):
    pins=ref.inventory()
    if ref.baseline_id(pins)!=BASELINE or report['baseline']!=BASELINE:
        raise ValueError('Build baseline changed. Review release pins and rebuild both clients.')
    records={}
    for row in report['modules']:
        if row['status']!='verified_sidecar':continue
        key=row['path']
        digest=row['source_sha256']
        name=Path(key).stem
        if not updater.re.fullmatch(updater.DIGEST,digest):raise ValueError('Invalid source digest')
        for variant,recipe in pins[key][2].items():
            if variant and row.get('filter_status')!='verified_sidecar':continue
            if not ref.checked_pair(digest,name,variant,recipe):raise ValueError('Check failed for '+key)
            p=ref.pair_paths(digest,name,variant)[0]
            stem=p.stem
            data=p.read_bytes()
            out=updater.sha(data)
            if SHIPPED.get(stem)!=(recipe,out) and authorized.get(stem)!=out:
                raise ValueError('Requires review before signing: '+stem+' '+out)
            records[stem]=dict(recipe=recipe,sha256=out,reviewed=True)
            updater.write(folder/(out+'.bin'),data)
    serial=int(time.time())
    return dict(schema=1,baseline=BASELINE,serial=serial,expires=serial+90*86400,
                version=report['version'],items=records)

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--source',type=Path,required=True)
    parser.add_argument('--out',type=Path,required=True)
    parser.add_argument('--approved',type=Path)
    parser.add_argument('--validate',action='store_true')
    args=parser.parse_args()
    if args.validate:
        data=updater.catalog((args.out/updater.CATALOG).read_bytes())
        for stem,item in data['items'].items():
            digest=item['sha256']
            if updater.sha((args.out/(digest+'.bin')).read_bytes())!=digest or not updater.verify(
                    pair_message(stem,item['recipe'],digest),bytes.fromhex(item['signature'])):
                raise ValueError('Signature or payload failed: '+stem)
        print(len(data['items']),'signed pairs checked locally')
        return
    ref.ASSETS=args.source
    report=ref.read_json(ref.ASSETS/'compatibility.json')
    args.out.mkdir(parents=True,exist_ok=False)
    data=prepare(args.out,report,ref.read_json(args.approved) if args.approved else {})
    print(json.dumps(dict(public_key=PUBLIC.hex(),catalog=data)))
if __name__=='__main__':main()
