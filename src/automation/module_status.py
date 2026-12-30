"""Course-table dependencies on versioned game modules."""
from datetime import datetime
import json
import re
from module_trust import BASELINE


MODULE_TASKS = {
    'OperatingActivityPlugin': ('weekend_dharma',),
    'ExamPlugin': ('ninja_exam',),
    'DungeonPlugin': ('ninja_exam', 'team', 'hub_plenty', 'skill_books', 'infinite_illusion'),
    'RankingStorePlugin': ('black_market', 'traveling_market'),
    'UniverseFuzionPlugin': ('spacetime', 'spacetime_potion'),
    'InfiniteIdolPlugin': ('infinite_illusion',),
    'NpcPlugin': ('sealed_ninja', 'jinchuuriki', 'rebel', 'guild_beast', 'weekend_dharma'),
    'RankbattlePlugin': ('rank',),
    'ExpeditionaryPlugin': ('survival',),
    'PrewarPlugin': ('survival', 'rank', 'team', 'strong', 'spacetime', 'arena', 'arena_rank',
                     'sealed_ninja', 'jinchuuriki', 'rebel', 'guild_beast', 'sage_field', 'sage_arena',
                     'world_boss', 'escort', 'weekend_dharma', 'worship', 'worship_field'),
    'AIPlugin': ('wanted', 'hub_spring'),
    'BefallDungeonPlugin': ('strong',),
    'QuizPlugin': ('quiz',),
    'WorshipPlugin': ('worship',),
    'Worship2Plugin': ('worship_field',),
    'KnowledgeTestPlugin': ('cat_quiz',),
    'WorldBossPlugin': ('world_boss',),
    'PvpBattlefieldPlugin': ('sage_field',),
    'PvpBattlefieldArenaPlugin': ('sage_arena',),
    'ArenaPlugin': ('arena', 'arena_rank'),
    'GvgPlugin': ('guild_war',),
    'VarietyShopPlugin': ('spacetime_potion',),
    'HuntLifePlugin': ('gates',),
}
WAITING = '待适配'


VERIFIED = ('unchanged', 'verified_sidecar', 'compatible_alias')
TRANSACTION_TASKS = frozenset(('black_market', 'traveling_market', 'spacetime_potion',
                               'gates', 'guild', 'cat_quiz', 'escort', 'resource_forge', 'worship', 'worship_field'))
SWEEP_CLASSES = {
    'DungeonPlugin': ('DungeonWipeoutWindow', 'UniversalWipeoutWindow',
                      'TeamExamWipeoutWindow', 'SimpleDungeonRewardsWindow'),
    'ExamPlugin': ('ExamPanel', 'TeamExamPanel'),
    'InfiniteIdolPlugin': ('IdolMainView', 'RadiusCheckDialog'),
}


def waiting(message):
    return isinstance(message, str) and message.startswith(WAITING+' · ')


class Compatibility:
    """One report snapshot. Repeated checks of identical modules are not upgrades."""
    def __init__(self, report=None):
        self.modules, self.blocked = {}, {}
        self.baseline, self.checked_at = '', 0
        if not isinstance(report, dict) or not isinstance(report.get('modules'), list):
            return
        self.baseline = report.get('baseline')
        try:
            checked = datetime.fromisoformat(report.get('checked_at'))
            if checked.tzinfo:self.checked_at = checked.timestamp()
        except (ValueError, TypeError, OSError, OverflowError):
            pass
        blocked = {}
        for row in report['modules']:
            if not isinstance(row, dict) or not isinstance(row.get('module'), str):continue
            module, status = row['module'], row.get('status')
            self.modules[module] = row
            if status not in ('changed', 'manual_review') and not (
                    status == 'needs_attention' and row.get('source_sha256') and
                    row.get('source_sha256') != row.get('baked_sha256')):
                continue
            if module == 'HudPlugin':
                from daily_native import NATIVE_TASKS
                tasks = (*NATIVE_TASKS, 'gates')
            else:
                tasks = MODULE_TASKS.get(module, ())
            for task in tasks:
                blocked.setdefault(task, set()).add(module)
        self.blocked = {task: WAITING+' · '+'、'.join(sorted(names)) for task, names in blocked.items()}

    def revision(self, message, verified=False):
        """Match the named plugin or the exact class that failed at the bridge."""
        if not waiting(message):return None
        names = set(re.findall(r'[A-Za-z0-9_]+Plugin\b', message))
        if not names:
            cls = message.split(' · ',1)[1].replace('::','.').split('.')[-1]
            names.update(k for k,v in SWEEP_CLASSES.items() if cls in v)
            for key,row in self.modules.items():
                parts = str(row.get('path','')).split('/')
                if len(parts)>=3 and '.plugin.'+parts[-2].lower()+'.' in message.lower():
                    names.add(key)
        if not names:return None
        stamp = {}
        for name in names:
            row = self.modules.get(name, {})
            digest, status = row.get('source_sha256'), row.get('status')
            if verified and (self.baseline!=BASELINE or not isinstance(digest,str) or not digest or status not in VERIFIED):
                return None
            stamp[name] = [digest,status]
        return [self.baseline, stamp]

    def recovered(self, message, since, previous=None):
        if not isinstance(since,(float,int)) or not 0<since<self.checked_at:return False
        revision = self.revision(message, verified=True)
        return bool(revision and revision!=previous)

    def record_waits(self, task, accounts, now):
        for account in accounts:
            message = (account.get('tasks') or {}).get(task)
            if waiting(message) and task in (account.get('waiting_tasks') or []):
                account.setdefault('compatibility_wait', dict(tick=now.timestamp(), revision=self.revision(message)))


def read_compatibility(path):
    try:
        return Compatibility(json.loads(path.read_text(encoding='utf-8-sig')))
    except (OSError, ValueError, TypeError, AttributeError):
        return Compatibility()


def read_blocked_tasks(path):
    return read_compatibility(path).blocked


def runtime_wait_message(error):
    state=getattr(error,'details',None)
    if not isinstance(state,dict) or state.get('code')!='bridge_error':return None
    message=str(state.get('message') or state.get('detail') or '')
    marker='module_not_patched:'
    if marker in message:
        return WAITING+' · '+message.split(marker,1)[1][:140]

def transaction_guard(path, key):
    """Check the actual current helper baseline immediately before a sensitive task."""
    if key not in TRANSACTION_TASKS:return None
    from pathlib import Path
    from module_update import local_ok,read,PINS,GOOD
    path=Path(path)
    folder=path.parent
    report=read(path)
    if report.get('baseline')!=BASELINE or (folder/'source-unverified').exists():
        return WAITING+' · 未核实当前游戏与交易模块版本'
    if not isinstance(report.get('modules'),list):return WAITING+' · 交易模块报告不可用'
    rows={r.get('path'):r for r in report['modules'] if isinstance(r,dict) and isinstance(r.get('path'),str)}
    for resource,(tag,baked,bases) in PINS.items():
        name=Path(resource).stem
        if name!='HudPlugin' and key not in MODULE_TASKS.get(name,()):continue
        row=rows.get(resource,{})
        digest=row.get('source_sha256')
        if (row.get('status') not in GOOD or row.get('module')!=name or
            not isinstance(digest,str) or not re.fullmatch('[a-f0-9]{64}',digest) or
            row.get('official_tag')==tag and (folder/(baked+'.'+name+'.blocked')).exists() or
            digest!=baked and (not bases or not local_ok(folder,digest+'.'+name,bases['']))):
            return WAITING+' · '+name+' 交易依赖未确认'
    return None
