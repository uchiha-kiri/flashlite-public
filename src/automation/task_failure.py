"""Conservative classification: never retry an uncertain game mutation."""
from engine import NeedUser


def can_continue(runner, error):
    if runner.stop.is_set() or not isinstance(error,NeedUser):return False
    state=error.details if isinstance(error.details,dict) else {}
    if error.code in ('prepare_failed','prepare_timeout'):
        return state.get('code') in ('prepare_pending','prepare_busy','cleanup_pending','activity_occupied')
    if error.code=='preflight_timeout':
        return state.get('code')=='cleanup_pending'
    if error.code=='native_daily_stopped':
        phase=getattr(runner,'native_last_active_phase',None)
        return (state.get('running') is False and state.get('blockedBy')=='panel_hidden'
                and phase in ('opening','potion_ready'))
    return False
