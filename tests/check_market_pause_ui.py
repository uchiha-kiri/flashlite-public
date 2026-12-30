"""Hidden helper fixture; isolated files and no host/game IPC mapping."""
import sys,tempfile,json
from pathlib import Path
from types import SimpleNamespace as S
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src/automation'))
import tkinter as tk
from app import App
with tempfile.TemporaryDirectory(prefix='flashlite-pause-ui-') as temp:
    profile=Path(temp)/'profiles'/('1'*32);profile.mkdir(parents=True)
    ctx=S(path=str(profile),owner=0,name='fixture',allowed=1,target=0,revision=1)
    shared=S(name='Local\\FlashLiteMissingPauseFixture',read=lambda:ctx,close=lambda:None)
    root=tk.Tk();root.withdraw()
    try:
        a=App(root,shared);root.update_idletasks()
        assert not root.winfo_viewable()
        assert str(a.pause_button['state'])=='disabled'
        a.timetable.arm_merchants(['black_market'])
        a.active_config={'_manual_daily':True};a.running=True;a.set_running(True)
        assert str(a.pause_button['state'])=='normal'
        a.pause_daily()
        assert a.daily_pause.is_set() and not a.stop.is_set()
        assert a.timetable.active_merchants()=={'black_market'}
        assert str(a.pause_button['state'])=='disabled'
        assert '次日08:00' in a.timetable.tree.set('black_market_23','time')
        a.request_stop();assert a.stop.is_set() and not a.timetable.active_merchants()
        print(json.dumps(dict(passed=True,hidden=True,pause_preserves_merchants=True,f8_stops_all=True,overnight_visible=True)))
    finally:
        if 'a' in locals():
            a.quick_activity.close();a.monitor_status.close()
            if a.logger:
                for h in list(a.logger.handlers):h.close();a.logger.removeHandler(h)
        root.destroy()
