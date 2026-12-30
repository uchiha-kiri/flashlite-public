"""Portable preferences only; never transfer logins, receipts or task progress."""
import copy
import json
import math
from datetime import datetime
from pathlib import Path
from engine import save_json
from workflows import default_config, TASKS
from worship_teams import selected_team
from timetable import restore_rows, validate

FORMAT = 'FlashLite-account-settings'
MAX_BYTES = 2 * 1024 * 1024

def identity(data):
    if not isinstance(data, dict):raise ValueError('未取得游戏角色身份')
    result = {}
    for key in ('uin', 'role', 'server'):
        value = data.get(key)
        if isinstance(value, bool) or not str(value).isdigit():raise ValueError('游戏角色身份不完整，不能加载或导出')
        result[key] = int(value)
        if not 0 <= result[key] <= 0xffffffff:raise ValueError('游戏角色身份无效')
    if not result['uin'] or not result['server']:raise ValueError('请先登录游戏角色')
    return result

def require_identity(expected, current):
    saved, live = identity(expected), identity(current)
    different = [key for key in saved if saved[key] != live[key]]
    if different:
        values = '；'.join(f'{key}：文件={saved[key]}，当前游戏={live[key]}' for key in saved)
        raise ValueError('账号身份不匹配（'+','.join(different)+'）；'+values+'。未加载设置')
    return live

def clean_settings(data):
    if not isinstance(data, dict):raise ValueError('账号设置格式无效')
    defaults = default_config()
    result = copy.deepcopy(defaults)
    for key, value in data.items():
        if key not in defaults:continue
        if key.endswith('_teams'):
            mode = key[:-6]
            count = 2 if mode == 'arena' else 3
            if not isinstance(value, dict) or not isinstance(value.get('teams'), list) or len(value['teams']) not in (2, count):raise ValueError('队伍预设格式无效')
            teams = value['teams'] + [None] * (count-len(value['teams']))
            index = value.get('selected', 0)
            if type(index) is not int or not 0 <= index < count:raise ValueError('队伍编号无效')
            cleaned = []
            for i, team in enumerate(teams):
                if team is not None:
                    selected_team({key: {'selected': i, 'teams': teams}}, mode)
                    team = [{k:n[k] for k in ('sequence','location','name') if k in n} for n in team]
                    for n in team:
                        if 'name' in n:n['name'] = str(n['name'])[:100]
                cleaned.append(team)
            result[key] = {'selected': index, 'teams': cleaned}
        elif key == 'tasks':
            if not isinstance(value, dict):raise ValueError('任务设置无效')
            for task, option in value.items():
                if task in TASKS:
                    if not isinstance(option, dict) or type(option.get('enabled')) is not bool:raise ValueError('任务勾选无效')
                    result[key][task] = {'enabled': option['enabled']}
        elif key == 'group_formations':
            if not isinstance(value, dict):raise ValueError('组队阵容无效')
            for task, index in value.items():
                if task in defaults[key]:
                    if type(index) is not int or not 0 <= index <= 8:raise ValueError('组队阵容编号无效')
                    result[key][task] = index
        elif key == 'market_potions':
            if not isinstance(value, dict) or type(value.get('enabled')) is not bool:raise ValueError('商人监视设置无效')
            result[key] = {'enabled': value['enabled']}
        elif type(defaults[key]) is bool:
            if type(value) is not bool:raise ValueError('开关设置无效：'+key)
            result[key] = value
        elif key != 'version':
            bounds = {'forge_kind':(1,4),'escort_wait_seconds':(0,300),'gates_interval':(.1,3),'step_timeout':(10,120),'battle_timeout':(60,600),'total_minutes':(1,180)}
            low, high = bounds[key]
            if type(value) not in (int,float) or not math.isfinite(value) or not low <= value <= high or key != 'gates_interval' and type(value) is not int:raise ValueError('运行参数无效：'+key)
            result[key] = value
    return result

def clean_shops(data):
    if not isinstance(data, dict):raise ValueError('商店设置无效')
    result = {}
    for shop, rules in data.items():
        if shop not in tuple(map(str,range(8))) or not isinstance(rules, dict):raise ValueError('商店编号无效')
        items = rules.get('items', {})
        if not isinstance(items, dict) or len(items)>5000:raise ValueError('商品设置无效')
        cleaned = {}
        for key, item in items.items():
            if not key.isdigit() or not 0<int(key)<=0xffffffff or not isinstance(item,dict):raise ValueError('商品编号无效')
            if type(item.get('enabled')) is not bool:raise ValueError('商品勾选无效')
            entry = {'enabled':item['enabled']}
            if 'name' in item:entry['name'] = str(item['name'])[:100]
            for field, low in (('item',1),('quantity',0)):
                value = item.get(field, int(key) if field=='item' else 0)
                if type(value) is not int or not low<=value<=2147483647:raise ValueError('商品数量或道具编号无效')
                entry[field] = value
            cleaned[key] = entry
        copper = rules.get('copper',True)
        if type(copper) is not bool:raise ValueError('铜币购买设置无效')
        result[shop] = {'items':cleaned,'copper':copper}
    return result

def clean_schedule(data):
    if not isinstance(data,dict) or not isinstance(data.get('rows'),list) or len(data['rows'])>300:raise ValueError('课程表格式无效')
    from timetable import defaults
    known = {r['id']:r for r in defaults(TASKS)}
    for row in data['rows']:
        if not isinstance(row,dict) or not isinstance(row.get('id'),str):raise ValueError('课程表行格式无效')
        if row['id'] not in known:continue
        if type(row.get('enabled',False)) is not bool:raise ValueError('课程表勾选无效')
        candidate = dict(known[row['id']])
        candidate.update({k:row[k] for k in ('days','start','end','interval','enabled','mode') if k in row})
        validate(candidate)
    rows = restore_rows(data['rows'], TASKS)
    for row in rows:validate(row)
    for flag in ('enabled','merchant_paused'):
        if type(data.get(flag,False)) is not bool:raise ValueError('课程表开关无效')
    allowed = {r['id'] for r in rows if r['task'] in ('black_market','traveling_market')} | {'black_market','traveling_market'}
    watch = data.get('merchant_watch',[])
    if not isinstance(watch,list) or any(not isinstance(k,str) or k not in allowed for k in watch):raise ValueError('商人监视项目无效')
    return {'rows':rows,'enabled':data.get('enabled',False),'merchant_paused':data.get('merchant_paused',False),'merchant_watch':watch}

def bundle(who, name, settings, shops, schedule):
    return {'format':FORMAT,'version':1,'identity':identity(who),'name':str(name)[:100],
            'exported_at':datetime.now().isoformat(timespec='seconds'),
            'settings':clean_settings(settings),'shops':clean_shops(shops),'schedule':clean_schedule(schedule)}

def read_bundle(path, current):
    if Path(path).stat().st_size>MAX_BYTES:raise ValueError('设置文件过大')
    raw = Path(path).read_bytes()
    if len(raw)>MAX_BYTES:raise ValueError('设置文件过大')
    data = json.loads(raw.decode('utf-8-sig'))
    if not isinstance(data,dict) or data.get('format')!=FORMAT or data.get('version')!=1:raise ValueError('不是支持的 FlashLite 账号设置文件')
    require_identity(data.get('identity'), current)
    return bundle(current,data.get('name',''),data.get('settings'),data.get('shops'),data.get('schedule'))

def install(profile, data, current, schedule_path=None, schedule_current=None):
    # Validate everything before the first write, even when called without the UI.
    require_identity(data.get('identity'), current)
    settings, shops = clean_settings(data['settings']), clean_shops(data['shops'])
    writes = {Path(profile)/'automation'/'settings.json':settings,
              Path(profile)/'automation'/'shop-orders.json':shops}
    if schedule_path:
        # Keep this computer's completion receipts and main account routing.
        schedule = copy.deepcopy(schedule_current or {})
        schedule.update(clean_schedule(data['schedule']))
        schedule.update(version=3,daily_source='timetable')
        writes[Path(schedule_path)] = schedule
    previous = {p:p.read_bytes() if p.exists() else None for p in writes}
    backup = Path(profile)/'automation'/'settings-backups'/datetime.now().strftime('%Y%m%d-%H%M%S-%f')
    backup.mkdir(parents=True)
    for i,(path,raw) in enumerate(previous.items()):
        if raw is not None:(backup/(str(i)+'-'+path.name)).write_bytes(raw)
    changed = []
    try:
        for path, value in writes.items():
            changed.append(path)
            save_json(path,value)
    except Exception:
        for path in reversed(changed):
            raw = previous[path]
            if raw is None:path.unlink(missing_ok=True)
            else:path.write_bytes(raw)
        raise
    return backup
