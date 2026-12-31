"""Portable, anonymous updater. No account, configuration or game-session access."""
import zlib
import hashlib, json, re, time, os, tempfile, lzma, msvcrt, base64
import urllib.request, urllib.parse, urllib.error
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from collections import Counter
from module_index import Reader
from module_signature import verify, pair_message
from module_trust import BASELINE, PINS, SHIPPED

TAG=r'NarutoBeta[0-9]+\.[0-9]+Build[0-9]+'
DIGEST=r'[a-f0-9]{64}'
LIMIT=8<<20
CHANNEL='https://github.com/uchiha-kiri/flashlite-releases/releases/download/modules-v1/'
CATALOG='channel-'+BASELINE+'.json'
# Unknown price/charge rules must never be inferred from an available UI.
SENSITIVE={'RankingStorePlugin','VarietyShopPlugin','UniverseFuzionPlugin','HuntLifePlugin'}
GOOD=('unchanged','verified_sidecar','compatible_alias','local_display')

def sha(data):return hashlib.sha256(data).hexdigest()
def now():return datetime.now().astimezone().isoformat(timespec='seconds')
def write(path,data):
    path.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent,delete=False) as f:
        tmp=Path(f.name)
    try:
        tmp.write_bytes(data)
        os.replace(tmp,path)
    finally:tmp.unlink(missing_ok=True)

def save(path,value):
    write(path,(json.dumps(value,ensure_ascii=False,indent=2)+'\n').encode())
def read(path):
    try:
        data=json.loads(path.read_text('utf-8-sig'))
        return data if isinstance(data,dict) else {}
    except (ValueError,OSError):return {}

class TrustedRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,req,fp,code,msg,headers,newurl):
        if not req.full_url.startswith(CHANNEL) or urllib.parse.urlsplit(newurl)[:2] not in (
                ('https','release-assets.githubusercontent.com'),('https','objects.githubusercontent.com')):
            raise ValueError('拒绝异常来源重定向')
        return super().redirect_request(req,fp,code,msg,headers,newurl)

def fetch(url,limit):
    with urllib.request.build_opener(TrustedRedirect).open(url,timeout=6) as response:
        data=response.read(limit+1)
    if not data or len(data)>limit:raise ValueError('文件大小异常')
    return data

def version(get):
    match=re.search(rb'\bvar\s+version\s*=\s*"('+TAG.encode()+rb')"',get('https://game.huoying.qq.com/version.js',128<<10))
    if not match:raise ValueError('版本信息缺失')
    return match[1].decode()

def index_for(tag,get):
    packed=get(f'https://res.huoying.qq.com/{tag}/resource.cfg',LIMIT)
    decoder=lzma.LZMADecompressor(memlimit=128<<20)
    data=decoder.decompress(packed,max_length=32<<20)
    size=int.from_bytes(data[:4],'big')
    if not decoder.eof or not 0<size<=len(data)-4:raise ValueError('清单不完整')
    index=Reader(data[4:4+size]).value()
    if not isinstance(index,dict):raise ValueError('清单格式异常')
    return index

def catalog(raw,minimum=0):
    envelope=json.loads(raw)
    payload=base64.b64decode(envelope['payload'],validate=True)
    if not verify(payload,bytes.fromhex(envelope['signature'])):raise ValueError('清单签名错误')
    data=json.loads(payload)
    if data['schema']!=1 or data['baseline']!=BASELINE:raise ValueError('更新基线不符')
    if not minimum<=data['serial']<=int(time.time())+600 or data['expires']<time.time():
        raise ValueError('清单过期或版本回退')
    if not isinstance(data['items'],dict):raise ValueError('文件列表错误')
    return data

def signed_ok(blob,stem,recipe):
    if not 72<=len(blob)<=LIMIT+64 or blob[64:67] not in (b'FWS',b'CWS',b'ZWS'):return False
    return verify(pair_message(stem,recipe,sha(blob[64:])),blob[:64])

def local_hash(folder,stem,recipe):
    try:
        slot=folder/(stem+'.flm')
        if slot.is_file() and slot.stat().st_size<=LIMIT+64:
            blob=slot.read_bytes()
            if signed_ok(blob,stem,recipe):return sha(blob[64:])
        swf=folder/(stem+'.swf')
        stamp=folder/(stem+'.sha256')
        if not 8<=swf.stat().st_size<=LIMIT or stamp.stat().st_size>140:return None
        out=sha(swf.read_bytes())
        if stamp.read_bytes()!=f'{recipe} {out}\n'.encode():return None
        if SHIPPED.get(stem)==(recipe,out):return out
    except OSError:pass
    return None

def local_ok(folder,stem,recipe):return bool(local_hash(folder,stem,recipe))

def activate(folder,stem,recipe,blob):
    # A slot is one indivisible file: a 64-byte CNG signature followed by the SWF.
    if not signed_ok(blob,stem,recipe):raise ValueError('模块签名错误')
    slot=folder/(stem+'.flm')
    backup=folder/(stem+'.previous')
    previous=None
    if slot.is_file() and slot.stat().st_size<=LIMIT+64:
        old=slot.read_bytes()
        if signed_ok(old,stem,recipe):
            previous=old
            write(backup,old)
    if previous is None and backup.is_file() and backup.stat().st_size<=LIMIT+64:
        old=backup.read_bytes()
        if signed_ok(old,stem,recipe):previous=old
    write(slot,blob)
    try:
        if slot.read_bytes()!=blob:raise ValueError('落盘校验失败')
    except Exception:
        if previous:write(slot,previous)
        else:slot.unlink(missing_ok=True)
        raise

def install(folder,stem,recipe,item,get):
    out=item['sha256']
    if not re.fullmatch(DIGEST,out) or item['recipe']!=recipe or item['reviewed'] is not True:
        raise ValueError('模块未审核或基线不符')
    sig=bytes.fromhex(item['signature'])
    if not verify(pair_message(stem,recipe,out),sig):raise ValueError('模块签名错误')
    if local_hash(folder,stem,recipe)==out:return False
    data=get(CHANNEL+out+'.bin',LIMIT)
    if sha(data)!=out:raise ValueError('模块内容损坏')
    activate(folder,stem,recipe,sig+data)
    return True

def inspect(path,index,folder,get):
    old,baked,bases=PINS[path]
    name=Path(path).stem
    row=dict(module=name,path=path,baked_tag=old,baked_sha256=baked)
    try:
        entry=index[path]
        tag=entry['tag']
        if entry['url']!=path or not re.fullmatch(TAG,tag):raise ValueError('资源路径异常')
        row['official_tag']=tag
        data=normalize_swf(get(f'https://res.huoying.qq.com/{tag}/{path}',LIMIT))
        source=row['source_sha256']=sha(data)
        marker=folder/f'{baked}.{name}.blocked'
        if source==baked:
            row['status']='unchanged' if tag==old else ('compatible_alias' if bases else 'manual_review')
            if tag==old:marker.unlink(missing_ok=True)
        elif tag==old or not bases:
            row.update(status='manual_review',detail='同址内容变化或独立功能需人工复核')
            if tag==old:write(marker,(source+'\n').encode())
        else:
            for variant,base in bases.items():
                stem=f'{source}.{name}{variant}'
                row['filter_status' if variant else 'status']='verified_sidecar' if local_ok(folder,stem,base) else 'changed'
            if path == 'flash/core/naruto.exui.swf' and row['status'] == 'changed':
                from local_exchange import adapt
                try:
                    output = adapt(data, folder)
                except (ValueError, OSError, KeyError, lzma.LZMAError, zlib.error):
                    row['detail'] = '兑换显示结构或模板不匹配，将使用原版界面'
                else:
                    row.update(status='local_display', display_sha256=sha(output),
                               detail='本机已验证物品图标和四类提示框，加载时自动显示已有数量')
    except Exception as exc:
        row.update(status='manual_review' if name in SENSITIVE else 'needs_attention',detail='未核实官方资源 '+type(exc).__name__)
    return row

def cached_ok(report,tag,folder):
    if report.get('baseline')!=BASELINE or report.get('version')!=tag:return False
    try:
        if not 0<=time.time()-datetime.fromisoformat(report['checked_at']).timestamp()<86400:return False
        rows=report['modules']
        if {r['path'] for r in rows}!=set(PINS):return False
        for row in rows:
            old,baked,bases=PINS[row['path']]
            name=Path(row['path']).stem
            if row['status'] not in GOOD:return False
            if (folder/f'{baked}.{name}.blocked').exists():return False
            if row['source_sha256']==baked:continue
            if not bases or not re.fullmatch(DIGEST,row['source_sha256']):return False
            if row['status']=='local_display':
                from local_exchange import PATH, REFERENCE, template
                if row['path'] != PATH or REFERENCE not in SHIPPED:return False
                try:template(folder)
                except Exception:return False
                continue
            for variant,base in bases.items():
                if not local_ok(folder,row['source_sha256']+'.'+name+variant,base):return False
        return True
    except (ValueError,KeyError,TypeError):return False

def names():
    for path,(_,_,variants) in PINS.items():
        for variant,base in variants.items():
            yield Path(path).stem+variant,base

def receive(folder,raw,get,only=None):
    channel=folder/('verified-'+BASELINE+'.json')
    prior=read(channel)
    manifest=catalog(raw,prior.get('serial',0))
    if manifest['serial']==prior.get('serial') and prior.get('sha')!=sha(raw):
        raise ValueError('同一版本清单内容不同')
    recipes=dict(names())
    updates=[];errors={}
    save(channel,{'serial':manifest['serial'],'sha':sha(raw)})
    for stem,item in manifest['items'].items():
        if only is not None and stem not in only:continue
        digest,_,name=stem.partition('.')
        if not re.fullmatch(DIGEST,digest) or name not in recipes:raise ValueError('模块不在白名单')
        try:
            if install(folder,stem,recipes[name],item,get):
                updates.append(name)
                write(folder/'generation',str(time.time_ns()).encode())
        except (ValueError,KeyError,TypeError,OSError) as exc:errors[stem]=type(exc).__name__
    return updates,errors

def refresh_rows(folder,rows,errors):
    for row in rows:
        if row['status'] not in ('changed','verified_sidecar'):continue
        key=row['path']
        if key not in PINS or row['module']!=Path(key).stem or not re.fullmatch(DIGEST,row.get('source_sha256','')):
            raise ValueError('模块状态异常')
        for variant,recipe in PINS[key][2].items():
            field='filter_status' if variant else 'status'
            stem=row['source_sha256']+'.'+row['module']+variant
            row[field]='verified_sidecar' if local_ok(folder,stem,recipe) else 'changed'
            row.pop(field+'_detail',None)
            if stem in errors:row[field+'_detail']='安装失败，保留原文件 '+errors[stem]
            elif row[field]=='changed':row[field+'_detail']='尚无已审核的匹配文件'

def offline(folder,bundle):
    import zipfile
    target=folder/'compatibility.json'
    report=read(target)
    if report.get('baseline')!=BASELINE:raise ValueError('当前版本与报告基线不符')
    with zipfile.ZipFile(bundle) as z:
        def get(url,limit):
            name=url.rsplit('/',1)[1]
            info=z.getinfo(name)
            if info.file_size>limit:raise ValueError('超过文件限制')
            with z.open(info) as f:return f.read(limit+1)
        updates,errors=receive(folder,get(CHANNEL+CATALOG,512<<10),get)
    refresh_rows(folder,report['modules'],errors)
    report.update(installed=updates,counts=dict(Counter(r['status'] for r in report['modules'])))
    save(target,report)
    return dict(ok=not errors,checked_at=now(),installed=updates,message=f'签名包更新 {len(updates)} 项，失败 {len(errors)} 项。游戏版本以上次联网核实为准。')

def channel_refresh(folder,rows,get):
    updates=[];problem='';errors={};notice=''
    only={r['source_sha256']+'.'+r['module']+v for r in rows if r['status'] in ('changed','verified_sidecar')
          for v in PINS[r['path']][2]}
    if only:
        try:
            try:
                raw=get(CHANNEL+CATALOG,512<<10)
            except urllib.error.HTTPError as exc:
                if exc.code!=404:raise
                # A missing public catalog says nothing about installed files.
                notice='此版本的增量清单暂未提供（HTTP 404），按本地核验结果使用'
            else:
                updates,errors=receive(folder,raw,get,only)
            if errors:problem='部分文件校验或写入失败'
        except Exception as exc:
            problem='模块渠道暂不可用或未通过验证 '+type(exc).__name__
        refresh_rows(folder,rows,errors)
    return updates,problem,notice

def scan(folder,force,get):
    target=folder/'compatibility.json'
    previous=read(target)
    tag=version(get)
    if not force and not (folder/'source-unverified').exists() and cached_ok(previous,tag,folder):
        return dict(ok=True,checked_at=now(),version=tag,message='版本未变化，已复核本地文件')
    index=index_for(tag,get)
    with ThreadPoolExecutor(max_workers=4) as pool:
        rows=list(pool.map(lambda key:inspect(key,index,folder,get),PINS))
    # An automatic check needs no release server when everything is usable.
    if force or any(r.get('status')=='changed' or r.get('filter_status')=='changed' for r in rows):
        updates,problem,notice=channel_refresh(folder,rows,get)
    else:
        updates,problem,notice=[], '', ''
    # A transient resource error must never clear a previous, confirmed block.
    old_by={r.get('path'):r for r in previous.get('modules',[]) if isinstance(r,dict)}
    for row in rows:
        old=old_by.get(row['path'],{})
        if row['status']=='needs_attention' and old.get('status') not in GOOD:
            row['status']='manual_review'
        if row['status']=='needs_attention' and row.get('official_tag')!=old.get('official_tag'):
            row['status']='manual_review'
    changes=[dict(module=r['module'],before=old_by.get(r['path'],{}).get('source_sha256'),after=r['source_sha256'])
             for r in rows if r.get('source_sha256') and old_by.get(r['path'],{}).get('source_sha256')!=r['source_sha256']]
    report=dict(version=tag,checked_at=now(),baseline=BASELINE,counts=dict(Counter(r['status'] for r in rows)),
                modules=rows,changes=changes,installed=updates)
    if previous and previous.get('baseline')==BASELINE:save(folder/'previous.json',previous)
    # Drop stale URL routes when the same resource tag gets new bytes, even
    # when there is no compatible file to install for the replacement.
    if any(change['before'] for change in changes):
        write(folder/'generation',str(time.time_ns()).encode())
    save(target,report)
    left=sum(r['status'] not in GOOD for r in rows)
    text=f'检查 {len(rows)} 项，更新 {len(updates)} 项，待核对 {left} 项'
    local=sum(r['status']=='local_display' for r in rows)
    if local:text+=f'，本地适配 {local} 项'
    if updates:text+='。已打开游戏的账号请空闲时刷新以加载新模块'
    if notice:text+='。'+notice
    if problem:text+='。'+problem
    return dict(ok=not left and not problem,version=tag,checked_at=report['checked_at'],message=text,installed=updates)

def check(root,force=False,get=fetch,bundle=None):
    folder=Path(root)/'assets/native-daily'
    folder.mkdir(parents=True,exist_ok=True)
    with (folder/'portable.lock').open('a+b') as f:
        f.seek(0)
        try:msvcrt.locking(f.fileno(),msvcrt.LK_NBLCK,1)
        except OSError:return dict(ok=False,message='已有检查在执行，请稍后刷新列表')
        try:
            try:
                if bundle:result=offline(folder,bundle)
                else:
                    result=scan(folder,force,get)
                    (folder/'source-unverified').unlink(missing_ok=True)
            except Exception as exc:
                if not bundle:write(folder/'source-unverified',now().encode())
                result=dict(ok=False,checked_at=now(),message='检查未完成，保留已有适配和上次报告 '+type(exc).__name__)
            save(folder/'last-check.json',result)
            return result
        finally:
            f.seek(0)
            msvcrt.locking(f.fileno(),msvcrt.LK_UNLCK,1)



def normalize_swf(data):
    if data.startswith(b"ZWS\0\xff\xff\xff\xff"):
        if len(data) < 147:
            raise ValueError("Truncated wrapped SWF")
        header = data[8:19]
        nibbles = header[::2]
        magic = bytes((nibbles[i] & 15) | ((nibbles[i+1] & 15) << 4) for i in (0, 2, 4))
        data = magic + header[1::2] + bytes(b ^ 255 if i % 2 else b for i, b in enumerate(data[19:147])) + data[147:]
    if len(data) < 8 or data[:3] not in (b"FWS", b"CWS", b"ZWS") or not 8 <= int.from_bytes(data[4:8], "little") <= 64 << 20:
        raise ValueError("Invalid public SWF")
    return data
