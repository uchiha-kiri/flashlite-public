#define UNICODE
#define _UNICODE
#define WIN32_LEAN_AND_MEAN
#define _WIN32_IE 0x0600
#include "shell.h"
#ifndef FL_RECORDER_ONLY
#include "local_assets.h"
#include "local_assets_ui.h"
#include "battle_replay.h"
#endif
#include "account_ui.h"
#include "account_bar.h"
#include "escape_hold.h"
#include "compat.h"
#include "speed.h"
#include "diagnostics.h"
#include "player_tools.h"
#include "display_scale.h"
#include "shortcuts.h"
#include "automation.h"
#include "automation_accounts.h"
#ifndef FL_RECORDER_ONLY
#include "module_maintenance.h"
#endif
#include "performance.h"
#include "shared_engine.h"
#include "account_state.h"
#include "auto_blur.h"
#include "frame_rate.h"
#include "plugin_binding.h"
#include "keyboard_route.h"
#include "frame_log.h"
#include <commctrl.h>
#include <commdlg.h>
#include <objbase.h>
#include <shellapi.h>
#include <shlwapi.h>
#include <stdio.h>
#include <stdlib.h>
#include <wchar.h>
#ifndef MOD_NOREPEAT
#define MOD_NOREPEAT 0x4000
#endif

enum {S_BACK=201,S_FORWARD,S_RELOAD,S_HOME,S_GO,S_FULL,S_ADDRESS,S_SPEED,S_MANAGE,S_CLOSE,S_PAGES,S_PREV,S_NEXT,S_BAR_PREV,S_BAR_NEXT,S_BAR_SPEED,S_VOLUME,S_MACRO,S_BAR_VOLUME,S_BAR_MACRO,S_ZOOM,S_BAR_ZOOM,S_MEMORY,S_BAR_MEMORY,S_SHORTCUTS,S_BAR_SHORTCUTS,S_DAILY,S_RECORD,S_QUALITY,S_BAR_QUALITY,S_BAR_MANAGE,S_ASSETS,S_MORE,S_BAR_MORE,S_PROFILE=1000};
enum {S_REPLAY_SAVE=370,S_REPLAY_AUTO,S_REPLAY_PLAY,S_REPLAY_DIRECTORY,S_FORMATION};
enum {S_THEME=386,S_BAR_THEME,S_THEME_LEAF,S_THEME_SIMPLE,S_THEME_CLASSIC};
enum {BAR_TRIGGER_HEIGHT=4,BAR_OPEN_HEIGHT=42,BAR_HIDE_DELAY=450};
typedef struct {
    FLProfile profile;HWND chip,full_chip,view;HANDLE process,job;DWORD pid;
    int state,ready,ever_started,exit_code,audio_state,presentation_state,priority_state,chip_state;
    uint32_t disconnect_generation;
    ULONGLONG since,priority_retry;FLShellStatus status;
    ULONG_PTR pending_kind;wchar_t pending[4096];
} AccountSlot;
static AccountSlot slots[FL_PROFILE_MAX];
static wchar_t helper_task_profile[40];
static DWORD helper_view_pid,helper_run_pid;
static int slot_count,selected=-1,first_visible,visible_count,stopping,full,hotkey,is_test,test_completed,test_failed,test_expected;
static int opened_only,normal_reveal=1,full_reveal=1;
static HWND shell,body,address,address_edit,speed,nav[6],manage,close_account,pages,prev,next;
static HWINEVENTHOOK account_window_events;
static HWND more,bar_more,theme_button,bar_theme_button;
static HWND full_bar,bar_prev,bar_next,bar_speed,bar_manage;
static HWND volume,macro_button,bar_volume,bar_macro;
static HWND zoom,bar_zoom;
static HWND quality,bar_quality;
static HWND shortcuts_button,bar_shortcuts;
#ifndef FL_RECORDER_ONLY
static HWND assets_button;
#endif
typedef struct {HWND window;DWORD pid;} BossWindow;
static BossWindow boss_windows[256];
static int boss_hidden,boss_window_count;
static HWND boss_previous_foreground;
static HWND memory_meter,bar_memory,memory_tip;
static HWND fps_label,bar_fps;
static FLFrameReader fps_reader;
static wchar_t fps_tip_text[]=L"当前账号 Flash 主画面的交付帧率（FPS），按真实时间约每秒更新。\n统计可见主画面的绘制完成回调，不随倍速放大，也不把其他账号或离屏绘制叠加。\n这不是显示器刷新率，也不保证每一帧内容不同。\n切换账号或刷新后稍候约 1 秒；未接入绘制接口时显示 —，接入后没有新帧显示 0。";
static wchar_t memory_tip_text[800];
static int memory_stale;
static UINT shell_dpi=96;
static int zoom_menu_open,display_pending;
static HFONT tools_font;
static int bar_open,bar_first,bar_visible;
static ULONGLONG bar_away_since;
static HINSTANCE instance;static HFONT font,font_small,font_bold,font_brand;static HBRUSH panel,white;
static WNDPROC edit_original;static EscapeHold hold;
static FLAutoBlur auto_blur_state;
static HWND parked_game;
static WINDOWPLACEMENT placement={sizeof(placement)};static LONG old_style;
static wchar_t app_path[MAX_PATH],home[4096],initial[4096],group[32],test_url[4096],shell_class[128];
static wchar_t status_message[500]=L"选择上方的账号昵称，开始游戏";
static UINT changed_message;static ULONGLONG test_started;
static void shell_layout(void);
static void shell_select(int index,int launch);
static void shell_refresh(void);
static void shell_update(void);
static void fullscreen_toggle(void);
static void fullscreen_bar_layout(void);
static void fullscreen_bar_poll(void);
static void hotkeys(void);
static FLAccountBar account_bar(void){
    int states[FL_PROFILE_MAX];for(int i=0;i<slot_count;i++)states[i]=slots[i].state;
    return fl_account_bar(states,slot_count,opened_only);
}
static int px(int value){return fl_dpi_px(value,shell_dpi);}
static void place(HWND window,int x,int y,int width,int height){MoveWindow(window,px(x),px(y),px(width),px(height),TRUE);}
static BOOL CALLBACK set_child_font(HWND child,LPARAM value){SendMessageW(child,WM_SETFONT,(WPARAM)value,TRUE);return TRUE;}
static void shell_fonts(UINT dpi){
    HFONT old[]={font,font_small,font_bold,font_brand};shell_dpi=dpi?dpi:96;
    font=CreateFontW(-px(14),0,0,0,FW_NORMAL,0,0,0,DEFAULT_CHARSET,0,0,CLEARTYPE_QUALITY,0,L"Microsoft YaHei UI");
    font_small=CreateFontW(-px(12),0,0,0,FW_NORMAL,0,0,0,DEFAULT_CHARSET,0,0,CLEARTYPE_QUALITY,0,L"Microsoft YaHei UI");
    font_bold=CreateFontW(-px(14),0,0,0,FW_SEMIBOLD,0,0,0,DEFAULT_CHARSET,0,0,CLEARTYPE_QUALITY,0,L"Microsoft YaHei UI");
    font_brand=CreateFontW(-px(18),0,0,0,FW_BOLD,0,0,0,DEFAULT_CHARSET,0,0,CLEARTYPE_QUALITY,0,L"Segoe UI");
    /* Do not send synchronous font messages into a game/Flash process. */
    for(HWND child=GetWindow(shell,GW_CHILD);child;child=GetWindow(child,GW_HWNDNEXT)){
        if(child==body)continue;
        SendMessageW(child,WM_SETFONT,(WPARAM)font,TRUE);EnumChildWindows(child,set_child_font,(LPARAM)font);
    }
    if(fps_label)SendMessageW(fps_label,WM_SETFONT,(WPARAM)font_small,TRUE);
    if(bar_fps)SendMessageW(bar_fps,WM_SETFONT,(WPARAM)font_small,TRUE);
    if(address){SendMessageW(address,CB_SETITEMHEIGHT,(WPARAM)-1,px(20));SendMessageW(address,CB_SETDROPPEDWIDTH,px(680),0);}
    if(speed)SendMessageW(speed,CB_SETITEMHEIGHT,(WPARAM)-1,px(20));
    if(bar_speed)SendMessageW(bar_speed,CB_SETITEMHEIGHT,(WPARAM)-1,px(20));
    for(unsigned i=0;i<ARRAYSIZE(old);i++)if(old[i])DeleteObject(old[i]);
}
static void display_changed(void){
    if(!shell||display_pending)return;display_pending=1;PostMessageW(shell,WM_APP+73,0,0);
}
static void fit_fullscreen(void){
    MONITORINFO monitor={sizeof(monitor)};
    if(!GetMonitorInfoW(MonitorFromWindow(shell,MONITOR_DEFAULTTONEAREST),&monitor))return;
    RECT now;GetWindowRect(shell,&now);RECT r=monitor.rcMonitor;
    if(!EqualRect(&now,&r))SetWindowPos(shell,NULL,r.left,r.top,r.right-r.left,r.bottom-r.top,SWP_NOZORDER|SWP_NOACTIVATE);
}

HBRUSH fl_panel_brush(void){if(!panel)panel=CreateSolidBrush(RGB(242,246,251));return panel;}
static void rounded(HDC dc,RECT r,COLORREF fill,COLORREF border,int radius){
    HBRUSH brush=CreateSolidBrush(fill);HPEN pen=CreatePen(PS_SOLID,1,border);
    HGDIOBJ before_b=SelectObject(dc,brush),before_p=SelectObject(dc,pen);
    RoundRect(dc,r.left,r.top,r.right,r.bottom,radius,radius);
    SelectObject(dc,before_b);SelectObject(dc,before_p);DeleteObject(brush);DeleteObject(pen);
}
#include "shell_theme.h"
void fl_modern_window(HWND window){
    HMODULE library=LoadLibraryW(L"dwmapi.dll");if(library){
        HRESULT (WINAPI *set)(HWND,DWORD,LPCVOID,DWORD)=(void*)GetProcAddress(library,"DwmSetWindowAttribute");
        if(set){
            int corners=2;COLORREF color=window==shell?bar_colors()->bar:RGB(242,246,251);
            set(window,33,&corners,sizeof(corners));set(window,35,&color,sizeof(color));
            if(window==shell){
                int dark=bar_theme!=1;COLORREF text=bar_colors()->text;
                set(window,20,&dark,sizeof(dark));set(window,36,&text,sizeof(text));
            }
        }
        FreeLibrary(library);
    }
}
void fl_paint_button(const DRAWITEMSTRUCT *item,HFONT text_font,int accent){
    RECT r=item->rcItem;HDC dc=item->hDC;FillRect(dc,&r,fl_panel_brush());InflateRect(&r,-1,-1);
    int down=item->itemState&ODS_SELECTED,disabled=item->itemState&ODS_DISABLED;
    COLORREF fill=accent?(down?RGB(31,74,128):RGB(42,98,166)):(down?RGB(225,232,240):RGB(255,255,255));
    rounded(dc,r,fill,accent?fill:RGB(207,219,232),8);
    SetBkMode(dc,TRANSPARENT);SetTextColor(dc,disabled?RGB(165,174,186):accent?RGB(255,255,255):RGB(35,46,62));
    HGDIOBJ old=SelectObject(dc,text_font);wchar_t text[140];GetWindowTextW(item->hwndItem,text,140);
    DrawTextW(dc,text,-1,&r,DT_CENTER|DT_VCENTER|DT_SINGLELINE|DT_NOPREFIX);
    if(item->itemState&ODS_FOCUS){InflateRect(&r,-4,-4);DrawFocusRect(dc,&r);}SelectObject(dc,old);
}
static HWND control_in(HWND parent,const wchar_t *type,const wchar_t *text,DWORD style,int id){
    HWND w=CreateWindowExW(0,type,text,WS_CHILD|WS_VISIBLE|style,0,0,1,1,parent,(HMENU)(INT_PTR)id,instance,NULL);
    if(w&&!wcscmp(type,L"BUTTON"))SetWindowSubclass(w,bar_hover_proc,1,0);
    if(w&&!wcscmp(type,L"COMBOBOX"))SetWindowSubclass(w,bar_combo_proc,1,0);
    SendMessageW(w,WM_SETFONT,(WPARAM)font,TRUE);return w;
}
static HWND control(const wchar_t *type,const wchar_t *text,DWORD style,int id){return control_in(shell,type,text,style,id);}
static void tools_cancel(void){
    fl_macro_cancel();fl_automation_cancel();
    if(selected>=0&&slots[selected].view)PostMessageW(slots[selected].view,WM_FL_CONTROL,FL_CONTROL_NATIVE_GATES_STOP,0);
}
static void send_control(int command,LPARAM value){
    if(command==FL_CONTROL_BACK||command==FL_CONTROL_FORWARD||command==FL_CONTROL_RELOAD||command==FL_CONTROL_PAGE||command==FL_CONTROL_CLOSE_PAGE){fl_automation_accounts_interrupt();tools_cancel();}
    /* Zoom invalidates recorded coordinates, not native game-object tasks. */
    if(command==FL_CONTROL_ZOOM)fl_macro_cancel();
    if(selected>=0&&slots[selected].view)PostMessageW(slots[selected].view,WM_FL_CONTROL,command,value);
}
static HWND current_game(void){return selected>=0&&slots[selected].state==2&&slots[selected].ready?slots[selected].view:NULL;}
static int runnable_slot(const AccountSlot *slot){
    const wchar_t *url=slot->status.url;
    return slot->state==2&&slot->ready&&!slot->status.connection&&
        (!_wcsnicmp(url,L"https://game.huoying.qq.com/",wcslen(L"https://game.huoying.qq.com/"))||
         !_wcsnicmp(url,L"http://game.huoying.qq.com/",wcslen(L"http://game.huoying.qq.com/")));
}
#ifndef FL_RECORDER_ONLY
static int automation_background_target(HWND target){
    if(stopping||!IsWindow(target))return 0;
    for(int i=0;i<slot_count;i++)if(slots[i].view==target)return runnable_slot(&slots[i]);
    return 0;
}
#endif
/* The helper can browse another tab while serial requests keep their profile.
   Resolve by profile ID each time: closing a slot can compact this array. */
static int task_slot(void){
    if(!helper_view_pid)return selected;
    if(!fl_automation_owns_process(helper_view_pid)){helper_view_pid=0;return selected;}
    for(int i=0;i<slot_count;i++)if(!wcscmp(slots[i].profile.id,helper_task_profile))return i;
    return -1;
}
static void publish_slot(int index,int presentation){
    AccountSlot *slot=index>=0?&slots[index]:NULL;
    HWND target=slot&&slot->state==2&&slot->ready?slot->view:NULL;
    int allowed=target&&!stopping&&runnable_slot(slot);
    if(presentation)fl_automation_view_tick(target,slot?&slot->profile:NULL,allowed,target?slot->status.zoom_actual:0);
    else fl_automation_tick(target,slot?&slot->profile:NULL,allowed,target?slot->status.zoom_actual:0);
}
static void automation_context(void){
    publish_slot(selected,1);
    publish_slot(task_slot(),0);
}
#ifndef FL_RECORDER_ONLY
static void automation_menu(HWND button){
    fl_macro_cancel();HMENU menu=CreatePopupMenu();
    AppendMenuW(menu,MF_STRING,S_DAILY,L"日常任务（试用）");
    AppendMenuW(menu,MF_STRING,S_RECORD,L"键鼠录制 / 重放");
    AppendMenuW(menu,MF_SEPARATOR,0,NULL);
    AppendMenuW(menu,MF_STRING|(selected>=0&&slots[selected].ready?0:MF_GRAYED),S_REPLAY_SAVE,L"保存上一场战斗");
    AppendMenuW(menu,MF_STRING|(fl_replay_automatic()?MF_CHECKED:0),S_REPLAY_AUTO,L"自动保存战斗录像");
    AppendMenuW(menu,MF_STRING,S_REPLAY_PLAY,L"播放战斗录像…");
    AppendMenuW(menu,MF_STRING,S_REPLAY_DIRECTORY,L"更改录像位置…");
    AppendMenuW(menu,MF_SEPARATOR,0,NULL);
    AppendMenuW(menu,MF_STRING,S_FORMATION,L"阵容模拟器…");
    RECT rect;GetWindowRect(button,&rect);
    int command=TrackPopupMenu(menu,TPM_RETURNCMD|TPM_RIGHTBUTTON,rect.left,rect.bottom,0,shell,NULL);
    DestroyMenu(menu);if(command)PostMessageW(shell,WM_COMMAND,command,0);
}
#endif
static void audio_selection(void){
    int audible_account=selected>=0&&!stopping&&!boss_hidden&&slots[selected].state==2;
    DWORD active=audible_account?fl_shared_plugin(slots[selected].view):0;
    fl_audio_select_shared(active,audible_account);
    /* Mute outgoing browsers first; only the selected account may unmute its
       selected page. New account hosts start muted until this message arrives. */
    for(int pass=0;pass<2;pass++)for(int i=0;i<slot_count;i++){
        int audible=audible_account&&i==selected,target=audible?2:1;
        if(audible!=pass||!slots[i].view||slots[i].audio_state==target)continue;
        if(PostMessageW(slots[i].view,WM_FL_CONTROL,FL_CONTROL_AUDIO_ACTIVE,audible))slots[i].audio_state=target;
    }
}
static void scheduling_selection(void){
    int visible=!stopping&&!boss_hidden&&IsWindowVisible(shell)&&!IsIconic(shell);
    for(int i=0;i<slot_count;i++)if(slots[i].process){
        int active=visible&&i==selected&&(slots[i].state==1||slots[i].state==2),state=active?2:1;
        if(slots[i].view)fl_shared_priority(slots[i].view,active);
        if(slots[i].view&&slots[i].presentation_state!=state&&
           PostMessageW(slots[i].view,WM_FL_CONTROL,FL_CONTROL_PRESENTATION_ACTIVE,active))slots[i].presentation_state=state;
    }
}
static int account_for_pid(DWORD pid){
    if(!pid)return -1;
    for(int i=0;i<slot_count;i++)if(slots[i].process&&fl_shared_account_pid(slots[i].view,pid))return i;
    HANDLE process=OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION,FALSE,pid);if(!process)return -1;
    int result=-1;
    for(int i=0;i<slot_count;i++)if(slots[i].process){
        BOOL owned=FALSE;
        if(slots[i].job)IsProcessInJob(process,slots[i].job,&owned);
        if(owned){result=i;break;}
    }
    CloseHandle(process);return result;
}
static int owned_window(HWND window,DWORD *pid){
    *pid=0;GetWindowThreadProcessId(window,pid);
    return *pid&&(*pid==GetCurrentProcessId()||fl_automation_owns_process(*pid)||account_for_pid(*pid)>=0);
}
static void boss_hide_window(HWND window,DWORD pid){
    if(!IsWindowVisible(window))return;
    if(window!=shell){
        wchar_t type[64];GetClassNameW(window,type,64);
        /* Transient menus/tooltips should close, not reappear on restore. */
        int transient=!wcscmp(type,L"#32768")||!wcscmp(type,L"tooltips_class32")||!wcscmp(type,L"ComboLBox");
        int found=0;for(int i=0;i<boss_window_count;i++)if(boss_windows[i].window==window&&boss_windows[i].pid==pid){found=1;break;}
        if(!transient&&!found&&boss_window_count<256)boss_windows[boss_window_count++]=(BossWindow){window,pid};
    }
    ShowWindowAsync(window,SW_HIDE);
}
static BOOL CALLBACK boss_hide_owned(HWND window,LPARAM unused){
    (void)unused;DWORD pid;
    if(window!=shell&&IsWindowVisible(window)&&owned_window(window,&pid))boss_hide_window(window,pid);
    return TRUE;
}
static void CALLBACK account_window_event(HWINEVENTHOOK hook,DWORD event,HWND window,LONG object,LONG child,DWORD thread,DWORD when){
    (void)hook;(void)thread;
    if(!window||object!=OBJID_WINDOW||child!=CHILDID_SELF||GetAncestor(window,GA_ROOT)!=window)return;
    DWORD pid=0;GetWindowThreadProcessId(window,&pid);if(!pid)return;
    int account=pid==GetCurrentProcessId()?-1:account_for_pid(pid);
    if(account<0&&pid!=GetCurrentProcessId()&&!fl_automation_owns_process(pid))return;
    if(boss_hidden&&event==EVENT_OBJECT_SHOW)boss_hide_window(window,pid);
    if(account>=0)fl_diagnostics_window_event(slots[account].profile.path,pid,window,event,when);
}
static void tools_labels(void){
    wchar_t text[32],before[32];fl_audio_label(text);GetWindowTextW(volume,before,32);
    if(wcscmp(text,before)){SetWindowTextW(volume,text);SetWindowTextW(bar_volume,text);}
    fl_macro_label(text);
#ifndef FL_RECORDER_ONLY
    if(!wcscmp(text,L"键鼠"))lstrcpyW(text,L"自动化");
#endif
    GetWindowTextW(macro_button,before,32);
    if(wcscmp(text,before)){SetWindowTextW(macro_button,text);SetWindowTextW(bar_macro,text);}
    lstrcpyW(text,fl_shortcuts_problem()?L"快捷键 !":L"快捷键");GetWindowTextW(shortcuts_button,before,32);
    if(wcscmp(text,before)){SetWindowTextW(shortcuts_button,text);SetWindowTextW(bar_shortcuts,text);}
}
static void history_refresh(void){
    wchar_t value[4096];GetWindowTextW(address_edit,value,4096);
    wchar_t (*urls)[4096]=calloc(FL_HISTORY_MAX,4096*sizeof(wchar_t));if(!urls)return;
    int count=fl_history_read(urls);SendMessageW(address,CB_RESETCONTENT,0,0);
    for(int i=0;i<count;i++)SendMessageW(address,CB_ADDSTRING,0,(LPARAM)urls[i]);
    SetWindowTextW(address_edit,value);free(urls);
}
static void navigate_url(const wchar_t *url){
    fl_automation_accounts_interrupt();tools_cancel();
    if(selected<0)return;
    if(!slots[selected].state)shell_select(selected,1);
    if(!slots[selected].view){slots[selected].pending_kind=FL_WIRE_NAVIGATE;lstrcpynW(slots[selected].pending,url,4096);return;}
    if(slots[selected].view){COPYDATASTRUCT packet={FL_WIRE_NAVIGATE,(DWORD)((wcslen(url)+1)*sizeof(wchar_t)),(void*)url};DWORD_PTR ignored;
        SendMessageTimeoutW(slots[selected].view,WM_COPYDATA,(WPARAM)shell,(LPARAM)&packet,SMTO_ABORTIFHUNG,750,&ignored);}
}
static void go(void){
    wchar_t value[4096],url[4096];GetWindowTextW(address_edit,value,4096);StrTrimW(value,L" \t\r\n");if(!*value)return;
    if(!_wcsnicmp(value,L"https://",8)||!_wcsnicmp(value,L"http://",7)||!_wcsnicmp(value,L"file:///",8))lstrcpynW(url,value,4096);
    else if(wcsstr(value,L"://")){MessageBoxW(shell,L"请输入 http、https 网址，或从首页打开本地 SWF。",L"FlashLite",MB_OK);return;}
    else _snwprintf(url,4095,L"https://%ls",value);
    fl_history_add(url);history_refresh();SetWindowTextW(address_edit,url);navigate_url(url);
}
static void choose_swf(HWND sender){
    int index=selected;if(index<0||slots[index].view!=sender||slots[index].state!=2)return;
    wchar_t file[4096]=L"";OPENFILENAMEW dialog={sizeof(dialog)};
    dialog.hwndOwner=shell;dialog.lpstrFile=file;dialog.nMaxFile=4096;
    dialog.lpstrFilter=L"Flash 游戏 (*.swf)\0*.swf\0所有文件\0*.*\0";
    dialog.Flags=OFN_FILEMUSTEXIST|OFN_PATHMUSTEXIST|OFN_NOCHANGEDIR;
    if(GetOpenFileNameW(&dialog)&&slots[index].state==2){
        slots[index].pending_kind=FL_WIRE_SWF;lstrcpynW(slots[index].pending,file,4096);
    }
}
static void chip_text(int i){
    int color_state=1+slots[i].state*2+(i==selected);
    if(slots[i].chip_state==color_state)return;
    slots[i].chip_state=color_state;
    const wchar_t *state=slots[i].state==1?L"正在启动":slots[i].state==3?L"正在关闭":slots[i].state==2?(i==selected?L"当前账号":L"已打开"):L"未打开";
    wchar_t text[110];_snwprintf(text,109,L"%ls · %ls",slots[i].profile.name,state);
    fl_set_text_changed(slots[i].chip,text);fl_set_text_changed(slots[i].full_chip,text);
    InvalidateRect(slots[i].chip,NULL,FALSE);InvalidateRect(slots[i].full_chip,NULL,FALSE);
}
static const FLMemoryStatus *current_memory(void){
    if(selected<0||!slots[selected].ready||slots[selected].state!=2)return NULL;
    const FLMemoryStatus *m=&slots[selected].status.memory;
    return m->valid&&m->total&&GetTickCount64()-m->sampled_at<=5000?m:NULL;
}
static void memory_label(const FLMemoryStatus *m,wchar_t label[64]){
    if(m)_snwprintf(label,63,L"内存 %.2f GiB",m->private_bytes/1073741824.0);
    else wcscpy(label,L"内存 —");
}
static void zoom_label(const FLShellStatus *status,wchar_t *text){
    if(!status)wcscpy(text,L"缩放 自动");
    else if(status->zoom_percent)_snwprintf(text,31,L"缩放 %d%%",status->zoom_percent);
    else _snwprintf(text,31,L"自动 %d%%",status->zoom_actual);
}
static void fps_update(void){
    DWORD pid=0;FLFrameRate rate={0};wchar_t label[64];
    if(selected>=0&&slots[selected].ready&&slots[selected].state==2&&slots[selected].view)pid=fl_shared_plugin(slots[selected].view);
    fl_frames_read(&fps_reader,fl_binding_key(),GetCurrentProcessId(),pid,&rate);
    if(pid&&selected>=0){
        FLBrowserKeys keys;fl_shared_key_counts(slots[selected].view,&keys);FLShellStatus *s=&slots[selected].status;
        int speed_index=s->speed_index;double factor=speed_index>=0&&speed_index<FL_SPEED_COUNT?fl_speed_presets[speed_index]:1;
        fl_frame_log(slots[selected].profile.path,pid,&rate,&keys,factor,s->quality,s->zoom_actual,GetAncestor(GetForegroundWindow(),GA_ROOT)==shell);
    }
    if(rate.valid)_snwprintf(label,63,L"FPS %.1f",rate.fps);else wcscpy(label,L"FPS —");
    fl_set_text_changed(fps_label,label);fl_set_text_changed(bar_fps,label);
}
static void memory_update(void){
    const FLMemoryStatus *m=current_memory();wchar_t label[64];
    memory_label(m,label);
    if(m){
        _snwprintf(memory_tip_text,799,L"数字为私有内存，色条为地址空间占用。\n私有内存每秒更新，地址空间详情每 15 秒更新，后台 30 秒。\n地址空间已占用：%.2f / %.2f GiB\n剩余：%.0f MiB\n最大连续空闲块：%.0f MiB\n私有内存：%.0f MiB\n地址空间采样：%llu 秒前\n%ls%ls\n点击查看故障记录。",
            (m->total-m->free)/1073741824.0,m->total/1073741824.0,m->free/1048576.0,m->largest/1048576.0,m->private_bytes/1048576.0,
            m->virtual_sampled_at?(GetTickCount64()-m->virtual_sampled_at)/1000:0,
            m->pressure?L"空间紧张，可能无法继续分配游戏资源。":L"此数值含已保留的空间，并非电脑的物理内存占用。",
            m->release_after_pressure?L"\n刚发生高压后的大幅释放；如已白屏，请刷新游戏。":L"");
    }else{
        wcscpy(memory_tip_text,L"当前没有有效的 Flash 地址空间样本。\n未启动 Flash、进程已退出或样本超过 5 秒时不显示旧读数。\n点击查看当前账号故障记录。");
    }
    if(selected>=0&&slots[selected].ready){
        const FLMemoryPolicyStatus *policy=&slots[selected].status.memory_policy;
        const wchar_t *note=L"提前回收：等待 Flash 启动。";
        switch(policy->result){
        case FL_HEAP_OFF:note=L"提前回收实验：未启用。";break;
        case FL_HEAP_CONFIGURED:note=L"提前回收实验：已配置 2 GiB 软阈值，实际效果待观察。";break;
        case FL_HEAP_EXTERNAL:note=L"提前回收：检测到外部环境设置，本软件未覆盖。";break;
        case FL_HEAP_FAILED:note=L"提前回收实验：配置失败，详见故障记录。";break;
        case FL_HEAP_UNSUPPORTED:note=L"提前回收实验：仅支持 Flash 25，当前内核未应用。";break;
        }
        size_t used=wcslen(memory_tip_text);_snwprintf(memory_tip_text+used,799-used,L"\n%ls",note);memory_tip_text[799]=0;
    }
    memory_stale=m==NULL;
    HWND targets[]={memory_meter,bar_memory};
    for(unsigned i=0;i<2;i++)if(targets[i]){
        fl_set_text_changed(targets[i],label);InvalidateRect(targets[i],NULL,FALSE);
        TOOLINFOW info={sizeof(info)};info.hwnd=shell;info.uId=(UINT_PTR)targets[i];info.lpszText=memory_tip_text;
        if(memory_tip)SendMessageW(memory_tip,TTM_UPDATETIPTEXTW,0,(LPARAM)&info);
    }
}
static void memory_paint(const DRAWITEMSTRUCT *item){
    HDC dc=item->hDC;RECT r=item->rcItem;const FLBarPalette *p=bar_colors();FillRect(dc,&r,chrome_brush);
    const FLMemoryStatus *m=current_memory();COLORREF color=p->subtle;
    double used=m?(double)(m->total-m->free)/m->total:0;
    if(m)color=m->pressure||used>=.92?p->danger:used>=.8||m->largest<128ULL*1024*1024?p->warn:p->online;
    RECT track={px(8),r.bottom-px(6),r.right-px(8),r.bottom-px(3)};
    bar_rect(dc,track,p->rule);
    if(m){RECT fill=track;fill.right=fill.left+(int)((track.right-track.left)*used+.5);HBRUSH brush=CreateSolidBrush(color);FillRect(dc,&fill,brush);DeleteObject(brush);}
    wchar_t label[64];GetWindowTextW(item->hwndItem,label,64);r.bottom-=px(7);
    HGDIOBJ old=SelectObject(dc,font_small);SetBkMode(dc,TRANSPARENT);SetTextColor(dc,color);
    DrawTextW(dc,label,-1,&r,DT_CENTER|DT_SINGLELINE|DT_VCENTER|DT_NOPREFIX);SelectObject(dc,old);
    if(item->itemState&ODS_FOCUS){InflateRect(&r,-3,-3);DrawFocusRect(dc,&r);}
}
static void shell_update(void){
    fps_update();
    scheduling_selection();
    audio_selection();
    memory_update();
    for(int i=0;i<slot_count;i++)chip_text(i);
    if(selected<0)return;AccountSlot *slot=&slots[selected];wchar_t text[500];
    _snwprintf(text,499,L"%ls  —  FlashLite 共享内核试验版",slot->profile.name);fl_set_text_changed(shell,text);
    if(GetFocus()!=address_edit&&!SendMessageW(address,CB_GETDROPPEDSTATE,0,0))fl_set_text_changed(address_edit,slot->ready?slot->status.url:L"");
    int selected_speed=slot->ready?slot->status.speed_index:1;
    if(!SendMessageW(speed,CB_GETDROPPEDSTATE,0,0)&&SendMessageW(speed,CB_GETCURSEL,0,0)!=selected_speed)SendMessageW(speed,CB_SETCURSEL,selected_speed,0);
    if(!SendMessageW(bar_speed,CB_GETDROPPEDSTATE,0,0)&&SendMessageW(bar_speed,CB_GETCURSEL,0,0)!=selected_speed)SendMessageW(bar_speed,CB_SETCURSEL,selected_speed,0);
    EnableWindow(nav[0],slot->ready&&slot->status.back);EnableWindow(nav[1],slot->ready&&slot->status.forward);
    EnableWindow(close_account,slot->state!=0&&slot->state!=3);
    EnableWindow(pages,slot->ready&&slot->status.pages>0);EnableWindow(speed,slot->ready);EnableWindow(bar_speed,slot->ready);
    EnableWindow(zoom,slot->ready);EnableWindow(bar_zoom,slot->ready);
    zoom_label(slot->ready?&slot->status:NULL,text);
    fl_set_text_changed(zoom,text);fl_set_text_changed(bar_zoom,text);
    {const wchar_t *names[]={L"低",L"低",L"中",L"高"};int value=slot->ready?slot->status.quality:1;if(value<1||value>3)value=1;
        _snwprintf(text,499,L"画质 %ls%ls",names[value],slot->ready&&slot->status.quality_failed?L" !":L"");
        fl_set_text_changed(quality,text);fl_set_text_changed(bar_quality,text);EnableWindow(quality,slot->ready);EnableWindow(bar_quality,slot->ready);}
    if(slot->ready&&wcsstr(slot->status.state,L"失败"))lstrcpynW(text,L"加载失败",500);
    else _snwprintf(text,499,L"页面 %d",slot->ready?slot->status.pages:0);fl_set_text_changed(pages,text);
    if(slot->state==2)_snwprintf(text,499,L"%ls    ·    %ls    ·    %.3g×    ·    F11 全屏 / 长按 Esc 1 秒退出",slot->profile.name,slot->status.flash&&!slot->status.connection?L"Flash 运行中":slot->status.state,fl_speed_presets[slot->status.speed_index]);
    else if(slot->state==1)_snwprintf(text,499,L"正在打开 %ls…",slot->profile.name);
    else if(slot->state==3)_snwprintf(text,499,L"正在关闭 %ls…",slot->profile.name);
    else if(slot->exit_code==9)_snwprintf(text,499,L"该账号仍在旧版中运行。退出旧版后，再点击此账号。其他账号可以正常打开。");
    else if(slot->exit_code)_snwprintf(text,499,L"账号退出（%d）。点击昵称可重新打开。",slot->exit_code);
    else if(opened_only&&!account_bar().count)_snwprintf(text,499,L"暂无已打开账号，请通过「管理账号」打开账号。");
    else if(opened_only)_snwprintf(text,499,L"点击账号昵称切换；其他账号可通过「管理账号」打开。");
    else _snwprintf(text,499,L"点击账号昵称即可打开；绿色为已打开，灰色为未打开。");
    if(wcscmp(status_message,text)){lstrcpynW(status_message,text,500);InvalidateRect(body,NULL,TRUE);}
}
static void shell_refresh(void){
    int filtered=fl_accounts_open_only();if(filtered!=opened_only){opened_only=filtered;normal_reveal=full_reveal=1;}
    FLProfile *profiles=calloc(FL_PROFILE_MAX,sizeof(*profiles));if(!profiles)return;
    int count=fl_profiles(profiles,FL_PROFILE_MAX);
    for(int i=0;i<slot_count;){
        int found=0;for(int p=0;p<count;p++)if(!wcscmp(slots[i].profile.id,profiles[p].id)){found=1;break;}
        if(found||(slots[i].process&&WaitForSingleObject(slots[i].process,0)==WAIT_TIMEOUT)){i++;continue;}
        if(i==selected)tools_cancel();
        DestroyWindow(slots[i].chip);DestroyWindow(slots[i].full_chip);
        if(slots[i].job)CloseHandle(slots[i].job);if(slots[i].process)CloseHandle(slots[i].process);
        memmove(&slots[i],&slots[i+1],(slot_count-i-1)*sizeof(*slots));slot_count--;ZeroMemory(&slots[slot_count],sizeof(*slots));
        if(selected>i)selected--;else if(selected==i)selected=slot_count?0:-1;
        for(int j=i;j<slot_count;j++){
            SetWindowLongPtrW(slots[j].chip,GWLP_ID,S_PROFILE+j);
            SetWindowLongPtrW(slots[j].full_chip,GWLP_ID,S_PROFILE+j);
        }
    }
    for(int p=0;p<count;p++){
        int i;for(i=0;i<slot_count;i++)if(!wcscmp(slots[i].profile.id,profiles[p].id))break;
        if(i==slot_count&&slot_count<FL_PROFILE_MAX){
            slots[i].chip=control(L"BUTTON",L"",BS_OWNERDRAW|WS_TABSTOP,S_PROFILE+i);
            slots[i].full_chip=control_in(full_bar,L"BUTTON",L"",BS_OWNERDRAW|WS_TABSTOP,S_PROFILE+i);slot_count++;
        }
        if(i<slot_count){
            if(wcscmp(slots[i].profile.name,profiles[p].name))slots[i].chip_state=0;
            slots[i].profile=profiles[p];
        }
    }free(profiles);shell_layout();shell_update();
}
static void changed(void){shell_refresh();PostMessageW(HWND_BROADCAST,changed_message,0,0);}
static int launch_slot(int index,const wchar_t *url){
    AccountSlot *slot=&slots[index];HANDLE completion=NULL;
    SetLastError(ERROR_SUCCESS);
    HWND view=fl_shared_start(body,shell,&slot->profile,url,&completion);
    if(!view){slot->exit_code=GetLastError()==ERROR_ALREADY_EXISTS?9:10;return 0;}
    slot->process=completion;slot->pid=GetCurrentProcessId();slot->job=NULL;slot->state=1;slot->ready=0;slot->view=view;slot->audio_state=0;
    slot->presentation_state=slot->priority_state=0;slot->priority_retry=0;
    slot->since=GetTickCount64();slot->ever_started=1;slot->exit_code=0;return 1;
}
static void shell_select_core(int index,int launch,int automatic){
    if(index<0||index>=slot_count||stopping)return;
    parked_game=NULL;
    if(!automatic)helper_view_pid=0;
    if(index!=selected){
        if(!automatic)fl_automation_accounts_interrupt();
        /* Helper Tab only changes presentation. A busy helper also retains its own
           execution profile while the foreground and audio follow the selected tab. */
        if(automatic==2)fl_macro_cancel();else tools_cancel();
    }
    selected=index;
    normal_reveal=full_reveal=1;
    if(launch&&!slots[index].state){
        /* Use the saved account start page, never an expiring last-login URL. */
        wchar_t url[4096];fl_profile_home(&slots[index].profile,url);
        launch_slot(index,url);
    }
    /* A background round changes only the logical account. Preserve the last
       game viewport while minimized and do not show/activate hidden children. */
    if(!automatic||(IsWindowVisible(shell)&&!IsIconic(shell)))shell_layout();
    shell_update();if(!automatic)send_control(FL_CONTROL_FOCUS,0);
}
static void shell_select(int index,int launch){shell_select_core(index,launch,0);}
static void automation_accounts(void){
    automation_context();int operation=0;wchar_t id[40];
    if(!fl_automation_accounts_begin(&operation,id))return;
    if(stopping||!IsWindow(shell)||!IsWindowEnabled(shell)){
        fl_automation_accounts_end(FL_ACCOUNTS_BUSY,NULL,0,-1);return;
    }
    if(operation==FL_ACCOUNTS_SELECT){
        int index;for(index=0;index<slot_count;index++)if(!wcscmp(slots[index].profile.id,id))break;
        if(index==slot_count||!slots[index].state||slots[index].state==3||!IsWindow(slots[index].view)){
            fl_automation_accounts_end(FL_ACCOUNTS_CLOSED,NULL,0,-1);return;
        }
        /* Existing accounts only. Do not focus, launch a process or raise the shell. */
        if(helper_view_pid)lstrcpynW(helper_task_profile,slots[index].profile.id,40);
        else shell_select_core(index,0,1);
        automation_context();
    }
    FLAutomationAccount accounts[FL_PROFILE_MAX]={0};int count=0,current=-1,executing=task_slot();
    for(int i=0;i<slot_count;i++)if(slots[i].state&&slots[i].state!=3&&IsWindow(slots[i].view)){
        FLAutomationAccount *a=&accounts[count];const wchar_t *url=slots[i].status.url;
        a->target=(UINT_PTR)slots[i].view;
        a->connection_stamp=(slots[i].disconnect_generation<<2)|(slots[i].status.connection&3);
        a->runnable=slots[i].state==2&&slots[i].ready&&!slots[i].status.connection&&
            (!_wcsnicmp(url,L"https://game.huoying.qq.com/",wcslen(L"https://game.huoying.qq.com/"))||
             !_wcsnicmp(url,L"http://game.huoying.qq.com/",wcslen(L"http://game.huoying.qq.com/")));
        lstrcpynW(a->id,slots[i].profile.id,40);lstrcpynW(a->name,slots[i].profile.name,64);lstrcpynW(a->path,slots[i].profile.path,MAX_PATH);
        if(i==executing)current=count;count++;
    }
    fl_automation_accounts_end(FL_ACCOUNTS_OK,accounts,count,current);
}
static void open_profile(const FLProfile *profile){
    shell_refresh();for(int i=0;i<slot_count;i++)if(!wcscmp(slots[i].profile.id,profile->id)){shell_select(i,1);return;}
}
static void close_slot(int index){
    if(index<0||index>=slot_count||!slots[index].state)return;
    if(index==selected){fl_automation_accounts_interrupt();tools_cancel();}
    slots[index].state=3;slots[index].since=GetTickCount64();
    if(slots[index].view)PostMessageW(slots[index].view,WM_CLOSE,0,0);
    normal_reveal=full_reveal=1;shell_layout();shell_update();
}
/* All sizes are in 96-DPI units. The account strip has its own width
   budget, independent of how many buttons fit the navigation row. */
enum {SHELL_TOP=76, METERS_WIDTH=180, CHIP_STEP=106};
typedef struct {HWND window; int width;} ShellTool;
static int shown(HWND button){return (GetWindowLongPtrW(button,GWL_STYLE)&WS_VISIBLE)!=0;}
static HWND tool_anchor(HWND button){
    if(shown(button))return button;
    return GetParent(button)==full_bar?bar_more:more;
}
static void show_tool(HWND button,int visible,HWND fallback){
    if(visible==shown(button))return;
    if(!visible&&GetFocus()==button&&IsWindowVisible(fallback))SetFocus(fallback);
    ShowWindow(button,visible?SW_SHOWNA:SW_HIDE);
}
/* Buttons are listed in priority order, starting at the right edge. The
   native overflow menu reuses each original command and its enabled state. */
static int layout_tools(ShellTool *tools,int count,HWND overflow,int right,int left,int y,int force_menu){
    int total=0;
    for(int i=0;i<count;i++)total+=tools[i].width+4;
    int menu=force_menu||right-left<total;
    if(menu){
        place(overflow,right-48,y,48,30);right-=52;
        show_tool(overflow,1,NULL);
    }
    for(int i=0;i<count;i++){
        HWND button=tools[i].window;
        int width=tools[i].width,visible=right-width-4>=left;
        if(visible){place(button,right-width,y,width,30);right-=width+4;}
        show_tool(button,visible,overflow);
    }
    if(!menu)show_tool(overflow,0,tools[0].window);
    return right;
}
static HMENU overflow_items(HWND anchor){
    HWND parent=GetParent(anchor);HMENU menu=CreatePopupMenu();if(!menu)return NULL;
    for(HWND b=GetWindow(parent,GW_CHILD);b;b=GetWindow(b,GW_HWNDNEXT)){
        int id=GetDlgCtrlID(b);
        if(shown(b)||id<S_BACK||id>=S_MORE||id==S_PREV||id==S_NEXT||id==S_BAR_PREV||id==S_BAR_NEXT)continue;
        wchar_t text[80];GetWindowTextW(b,text,80);
        if(id==S_BACK)wcscpy(text,L"后退");
        if(id==S_FORWARD)wcscpy(text,L"前进");
        AppendMenuW(menu,MF_STRING|(IsWindowEnabled(b)?0:MF_GRAYED),id,text);
    }
    HMENU themes=bar_theme_items();
    if(themes){
        if(GetMenuItemCount(menu))AppendMenuW(menu,MF_SEPARATOR,0,NULL);
        if(!AppendMenuW(menu,MF_POPUP,(UINT_PTR)themes,L"界面主题"))DestroyMenu(themes);
    }
    return menu;
}
static void overflow_menu(HWND anchor){
    HMENU menu=anchor==theme_button||anchor==bar_theme_button?bar_theme_items():overflow_items(anchor);if(!menu)return;
    RECT rect;GetWindowRect(anchor,&rect);zoom_menu_open=1;
    int id=TrackPopupMenu(menu,TPM_RETURNCMD|TPM_RIGHTALIGN,rect.right,rect.bottom,0,shell,NULL);
    DestroyMenu(menu);
    if(id)SendMessageW(shell,WM_COMMAND,id,0);
    zoom_menu_open=0;bar_away_since=0;
}
static void layout_meters(int overlay,int left,int y){
    place(overlay?bar_fps:fps_label,left,y,74,30);
    place(overlay?bar_memory:memory_meter,left+76,y,104,30);
}
static void layout_account_strip(int overlay,int width,int y){
    FLAccountBar bar=account_bar();
    HWND back=overlay?bar_prev:prev,forward=overlay?bar_next:next;
    int *first=overlay?&bar_first:&first_visible;
    int *capacity=overlay?&bar_visible:&visible_count;
    int *reveal=overlay?&full_reveal:&normal_reveal;
    int room=width-16;
    int previous=*capacity;
    *capacity=room/CHIP_STEP;if(*capacity<1)*capacity=1;
    int overflow=bar.count>*capacity;
    if(overflow){
        room-=52;
        *capacity=room/CHIP_STEP;if(*capacity<1)*capacity=1;
    }
    *first=fl_account_bar_scroll(bar.count,*first,*capacity,(*reveal||previous!=*capacity)&&selected>=0?bar.position[selected]:-1);
    *reveal=0;
    int step=room/(*capacity);
    if(!overflow&&bar.count)step=room/bar.count;
    if(step>166)step=166;
    for(int i=0;i<slot_count;i++){
        HWND chip=overlay?slots[i].full_chip:slots[i].chip;
        int pos=bar.position[i];
        int visible=pos>=*first&&pos<*first+*capacity;
        if(visible)place(chip,(overflow?34:8)+(pos-*first)*step,y,step-4,34);
        ShowWindow(chip,visible?SW_SHOW:SW_HIDE);
    }
    if(overflow){
        place(back,8,y+2,22,30);place(forward,width-30,y+2,22,30);
        EnableWindow(back,*first>0);EnableWindow(forward,*first+*capacity<bar.count);
    }
    ShowWindow(back,overflow?SW_SHOW:SW_HIDE);ShowWindow(forward,overflow?SW_SHOW:SW_HIDE);
}
static void shell_layout(void){
    if(!shell||!body||IsIconic(shell))return;
    RECT r;GetClientRect(shell,&r);int w=MulDiv(r.right,96,shell_dpi);
    int top=full?0:px(SHELL_TOP),content_height=r.bottom-top>1?r.bottom-top:1;
    MoveWindow(body,0,top,r.right,content_height,TRUE);
    ShellTool tools[]={{nav[5],46},{macro_button,76},{zoom,92},{pages,68},{quality,66},{volume,70},
#ifndef FL_RECORDER_ONLY
        {assets_button,46},
#endif
        {shortcuts_button,66},{theme_button,56}};
    HWND fixed[]={address,speed,memory_meter,fps_label,nav[4]};
    for(unsigned i=0;i<sizeof(fixed)/sizeof(*fixed);i++)show_tool(fixed[i],!full,NULL);
    if(!full){
        /* Keep an editable address even on a very small high-DPI desktop. */
        int arrows=w>=510,home_buttons=w>=424,accounts=w>=480;
        int brand=w>=1180?116:0;
        int left=8+brand+(arrows?60:0)+(home_buttons?96:0);
        int right=layout_tools(tools,ARRAYSIZE(tools),more,w-8,left+148+88,5,!arrows||!accounts);
        for(int i=0;i<4;i++)show_tool(nav[i],i<2?arrows:home_buttons,more);
        if(arrows){place(nav[0],8+brand,5,26,30);place(nav[1],38+brand,5,26,30);}
        if(home_buttons){place(nav[2],left-96,5,44,30);place(nav[3],left-48,5,44,30);}
        place(speed,right-96,7,96,240);right-=100;
        place(nav[4],right-44,5,44,30);right-=48;
        place(address,left,7,right>left?right-left:1,320);
        int strip=w-METERS_WIDTH-168;if(strip<132)strip=132;
        layout_account_strip(0,strip,38);
        layout_meters(0,accounts?w-168-METERS_WIDTH:w-8-METERS_WIDTH,40);
        show_tool(manage,accounts,more);show_tool(close_account,accounts,more);
        if(accounts){place(manage,w-164,40,76,30);place(close_account,w-84,40,76,30);}
    }else{
        for(unsigned i=0;i<ARRAYSIZE(tools);i++)ShowWindow(tools[i].window,SW_HIDE);
        HWND hidden[]={more,manage,close_account,nav[0],nav[1],nav[2],nav[3],prev,next};
        for(unsigned i=0;i<ARRAYSIZE(hidden);i++)ShowWindow(hidden[i],SW_HIDE);
        for(int i=0;i<slot_count;i++)ShowWindow(slots[i].chip,SW_HIDE);
    }
    for(int i=0;i<slot_count;i++)if(slots[i].view)fl_place_account_view(slots[i].view,r.right,content_height,i==selected);
    fullscreen_bar_layout();
    scheduling_selection();
}
static void fullscreen_bar_layout(void){
    if(!full_bar)return;
    if(!full||!bar_open){SendMessageW(bar_speed,CB_SHOWDROPDOWN,FALSE,0);ShowWindow(full_bar,SW_HIDE);return;}
    RECT r;GetClientRect(shell,&r);int w=MulDiv(r.right,96,shell_dpi);
    ShellTool tools[]={{bar_manage,46},{bar_macro,76},{bar_zoom,92},{bar_volume,70},{bar_quality,66},{bar_shortcuts,66},{bar_theme_button,56}};
    /* Grow the account area continuously as the window widens, even when
       another tool becomes visible. Stack the tools only below 460 DIPs. */
    int stacked=w<460,strip=(w-220)/2;
    if(strip<120)strip=120;
    if(strip<w-796)strip=w-796;
    int left=stacked?8:strip+METERS_WIDTH,y=stacked?44:6;
    place(bar_speed,w-104,y+2,96,240);
    int right=layout_tools(tools,ARRAYSIZE(tools),bar_more,w-108,left,y,0);
    layout_meters(1,(stacked?w-8:right)-METERS_WIDTH,6);
    layout_account_strip(1,strip,4);
    /* This sibling overlays the browser and native Flash child. Changing its
       height must never resize the browser or move the game's viewport. */
    SetWindowPos(full_bar,HWND_TOP,0,0,r.right,px(stacked?80:BAR_OPEN_HEIGHT),SWP_NOACTIVATE|SWP_SHOWWINDOW);
    InvalidateRect(full_bar,NULL,TRUE);
}
static void fullscreen_bar_show(int show){
    if(bar_open==show)return;bar_open=show;bar_away_since=0;
    HWND focus=GetFocus();int restore=!show&&(focus==full_bar||IsChild(full_bar,focus));
    fullscreen_bar_layout();
    if(restore&&!boss_hidden&&IsWindowVisible(shell)&&!IsIconic(shell))send_control(FL_CONTROL_FOCUS,0);
}
static void draw_chip(const DRAWITEMSTRUCT *item,int index){
    const AccountSlot *slot=&slots[index];HDC dc=item->hDC;RECT r=item->rcItem;
    const FLBarPalette *p=bar_colors();FillRect(dc,&r,chrome_brush);
    int active=index==selected&&slot->state!=0,opened=slot->state==2;
    int down=item->itemState&ODS_SELECTED,hot=hover_tool==item->hwndItem;
    COLORREF dot=opened?p->online:slot->state?p->warn:p->disabled;
    COLORREF text=active?p->accent:opened?p->text:p->subtle;
    if(down||hot||active)bar_rect(dc,r,down?p->down:hot?p->hot:p->active);
    HGDIOBJ oldb=SelectObject(dc,GetStockObject(DC_BRUSH)),oldp=SelectObject(dc,GetStockObject(NULL_PEN));
    SetDCBrushColor(dc,dot);Ellipse(dc,px(8),px(13),px(15),px(20));
    SelectObject(dc,oldb);SelectObject(dc,oldp);
    SetBkMode(dc,TRANSPARENT);SetTextColor(dc,text);HGDIOBJ old=SelectObject(dc,active?font_bold:font);
    int show_state=r.right>=px(136);
    RECT title={px(22),px(2),r.right-px(show_state?52:8),px(30)};DrawTextW(dc,slot->profile.name,-1,&title,DT_SINGLELINE|DT_VCENTER|DT_END_ELLIPSIS|DT_NOPREFIX);
    SelectObject(dc,font_small);SetTextColor(dc,active?p->accent:opened?p->online:p->subtle);RECT sub={r.right-px(49),px(3),r.right-px(9),px(30)};
    const wchar_t *label=slot->state==1?L"启动中":slot->state==3?L"关闭中":opened?(active?L"当前":L"已打开"):L"未打开";
    if(show_state)DrawTextW(dc,label,-1,&sub,DT_SINGLELINE|DT_VCENTER|DT_RIGHT|DT_NOPREFIX);
    if(active){RECT line={px(5),r.bottom-px(3),r.right-px(5),r.bottom};bar_rect(dc,line,p->accent);}
    if(item->itemState&ODS_FOCUS){InflateRect(&r,-3,-3);DrawFocusRect(dc,&r);}SelectObject(dc,old);
}
static int foreground(void){HWND w=GetForegroundWindow();return w&&GetAncestor(w,GA_ROOT)==shell;}
static int account_open(int index){
    AccountSlot *slot=&slots[index];
    return slot->state==2&&slot->ready&&slot->view&&slot->process&&WaitForSingleObject(slot->process,0)==WAIT_TIMEOUT;
}
static int can_cycle_accounts(void){
    if(stopping||boss_hidden||!foreground()||!IsWindowEnabled(shell)||!IsWindowVisible(shell)||IsIconic(shell))return 0;
    GUITHREADINFO info={sizeof(info)};
    if(!GetGUIThreadInfo(GetWindowThreadProcessId(GetForegroundWindow(),NULL),&info))return 0;
    if(info.flags&(GUI_INMENUMODE|GUI_POPUPMENUMODE|GUI_SYSTEMMENUMODE))return 0;
    if(info.hwndFocus!=shell&&info.hwndFocus!=body&&!IsChild(body,info.hwndFocus))return 0;
    int count=0;for(int i=0;i<slot_count;i++)if(account_open(i)&&++count>=2)return 1;
    return 0;
}
static void release_game_focus(HWND target,int automatic){
    if(!target||target!=current_game()||stopping||boss_hidden||!foreground()||
       !IsWindowEnabled(shell)||IsIconic(shell)||fl_macro_active())return;
    GUITHREADINFO info={sizeof(info)};
    if(!GetGUIThreadInfo(GetWindowThreadProcessId(GetForegroundWindow(),NULL),&info)||
       (info.flags&(GUI_INMENUMODE|GUI_POPUPMENUMODE|GUI_SYSTEMMENUMODE))||
       (info.hwndFocus!=target&&!IsChild(target,info.hwndFocus)))return;
    fullscreen_bar_show(0);
    /* Park keyboard focus on our own shell, keeping the game visible and
       selected. A normal click in the browser restores its native focus. */
    SetFocus(shell);parked_game=target;PostMessageW(target,WM_FL_CONTROL,FL_CONTROL_BLUR,automatic);
}
static void resume_game_keyboard(MSG *message){
    if(!parked_game||parked_game!=current_game()||message->hwnd!=shell||GetFocus()!=shell||
       !foreground()||stopping||boss_hidden||!IsWindowEnabled(shell)||IsIconic(shell)||fl_macro_active())return;
    int modifiers=(GetKeyState(VK_CONTROL)|GetKeyState(VK_MENU)|GetKeyState(VK_LWIN)|GetKeyState(VK_RWIN))&0x8000;
    if(!fl_resume_game_key(message->message,message->wParam,modifiers))return;
    /* This is the user's real message, forwarded exactly once after restoring
       native focus. Held keys prevent auto-blur; idle focus is released later. */
    SendMessageW(parked_game,WM_FL_CONTROL,FL_CONTROL_FOCUS,0);
    HWND focus=GetFocus();
    if(fl_window_contains(parked_game,focus)){message->hwnd=focus;parked_game=NULL;}
}
static void auto_blur_poll(void){
    HWND target=current_game();int eligible=0,busy=0;
    /* The daily helper uses native game objects, including while monitoring
       merchants. Its lifetime must not disable the user's auto-blur setting.
       Physical mouse/keyboard replay still owns focus until it stops. */
    if(target&&fl_shortcuts_auto_blur()&&!stopping&&!boss_hidden&&foreground()&&
       IsWindowEnabled(shell)&&!IsIconic(shell)&&!fl_macro_active()&&slots[selected].status.flash){
        const wchar_t *url=slots[selected].status.url;
        int game=!_wcsnicmp(url,L"https://game.huoying.qq.com/",wcslen(L"https://game.huoying.qq.com/"))||
                 !_wcsnicmp(url,L"http://game.huoying.qq.com/",wcslen(L"http://game.huoying.qq.com/"));
        GUITHREADINFO info={sizeof(info)};
        if(game&&GetGUIThreadInfo(GetWindowThreadProcessId(GetForegroundWindow(),NULL),&info)&&
           !(info.flags&(GUI_INMENUMODE|GUI_POPUPMENUMODE|GUI_SYSTEMMENUMODE))&&
           (info.hwndFocus==target||IsChild(target,info.hwndFocus))){
            eligible=1;busy=info.hwndCapture!=NULL;
            /* This scan only runs while the game has focus. It neither hooks
               nor consumes input, and protects held keys and mouse drags. */
            for(int vk=1;vk<255&&!busy;vk++)if(GetAsyncKeyState(vk)&0x8000)busy=1;
        }
    }
    if(fl_auto_blur_update(&auto_blur_state,(uintptr_t)target,eligible,busy,GetTickCount64()))release_game_focus(target,1);
}
static void next_open_account(void){
    for(int step=1;step<=slot_count;step++){
        int index=(selected+step+slot_count)%slot_count;
        if(index==selected||!account_open(index))continue;
        if(fl_automation_owns_process(helper_run_pid)){
            if(!helper_view_pid){
                lstrcpynW(helper_task_profile,slots[selected].profile.id,40);
                helper_view_pid=helper_run_pid;
            }
            shell_select_core(index,0,2);
            automation_context();
            send_control(FL_CONTROL_FOCUS,0);
        }else shell_select(index,0);
        return;
    }
}
static void boss_restore(void){
    if(!boss_hidden)return;boss_hidden=0;
    ShowWindow(shell,IsIconic(shell)?SW_RESTORE:SW_SHOW);
    shell_layout();
    for(int i=0;i<boss_window_count;i++){
        DWORD pid;HWND window=boss_windows[i].window;
        if(IsWindow(window)&&owned_window(window,&pid)&&pid==boss_windows[i].pid)ShowWindowAsync(window,SW_SHOWNOACTIVATE);
    }
    boss_window_count=0;audio_selection();
    DWORD pid;HWND target=boss_previous_foreground;
    if(!IsWindow(target)||!IsWindowVisible(target)||!owned_window(target,&pid))target=shell;
    SetForegroundWindow(target);if(target==shell&&IsWindowEnabled(shell))send_control(FL_CONTROL_FOCUS,0);
    hotkeys();
}
static void boss_toggle(void){
    if(stopping)return;
    if(boss_hidden){boss_restore();return;}
    boss_previous_foreground=GetForegroundWindow();boss_hidden=1;boss_window_count=0;
    /* Boss key hides UI; F8 remains the explicit stop for native tasks.
       Physical input recording/replay still stops immediately. */
    fl_macro_cancel();EndMenu();fullscreen_bar_show(0);escape_hold_reset(&hold);
    audio_selection();EnumWindows(boss_hide_owned,0);ShowWindow(shell,SW_HIDE);hotkeys();
}
static void fullscreen_bar_poll(void){
    if(!full)return;
    if(stopping||!foreground()){fullscreen_bar_show(0);return;}
    POINT cursor;RECT bounds;GetClientRect(bar_open?full_bar:shell,&bounds);
    if(!GetCursorPos(&cursor))return;
    HWND under=WindowFromPoint(cursor);ScreenToClient(shell,&cursor);
    int inside=cursor.x>=0&&cursor.x<bounds.right&&cursor.y>=-2&&
        cursor.y<(bar_open?bounds.bottom+px(6):px(BAR_TRIGGER_HEIGHT))&&GetAncestor(under,GA_ROOT)==shell;
    HWND capture=GetCapture();if(bar_open&&(capture==full_bar||IsChild(full_bar,capture)))inside=1;
    if(bar_open&&SendMessageW(bar_speed,CB_GETDROPPEDSTATE,0,0))inside=1;
    if(zoom_menu_open)inside=1;
    if(inside){bar_away_since=0;fullscreen_bar_show(1);}
    else if(bar_open){ULONGLONG now=GetTickCount64();if(!bar_away_since)bar_away_since=now;
        else if(now-bar_away_since>=BAR_HIDE_DELAY)fullscreen_bar_show(0);}
}
static void hotkeys(void){
    int want=foreground()&&!stopping&&!boss_hidden;
    if(want&&!hotkey)hotkey=RegisterHotKey(shell,0x251,MOD_NOREPEAT,VK_F11);
    if(!want&&hotkey){UnregisterHotKey(shell,0x251);hotkey=0;}
    fl_shortcuts_poll(can_cycle_accounts());
}
static void fullscreen_toggle(void){
    fl_macro_cancel();
    bar_open=0;bar_away_since=0;
    if(!full){MONITORINFO monitor={sizeof(monitor)};GetWindowPlacement(shell,&placement);old_style=GetWindowLongW(shell,GWL_STYLE);
        GetMonitorInfoW(MonitorFromWindow(shell,MONITOR_DEFAULTTONEAREST),&monitor);full=1;SetWindowLongW(shell,GWL_STYLE,old_style&~WS_OVERLAPPEDWINDOW);
        SetWindowPos(shell,HWND_TOP,monitor.rcMonitor.left,monitor.rcMonitor.top,monitor.rcMonitor.right-monitor.rcMonitor.left,monitor.rcMonitor.bottom-monitor.rcMonitor.top,SWP_FRAMECHANGED);
    }else{full=0;SetWindowLongW(shell,GWL_STYLE,old_style);SetWindowPlacement(shell,&placement);SetWindowPos(shell,NULL,0,0,0,0,SWP_NOMOVE|SWP_NOSIZE|SWP_NOZORDER|SWP_FRAMECHANGED);}
    escape_hold_reset(&hold);shell_layout();InvalidateRect(shell,NULL,TRUE);
}
static void pages_menu(void){
    if(selected<0||!slots[selected].ready)return;FLShellStatus *s=&slots[selected].status;
    HMENU menu=CreatePopupMenu();for(int i=0;i<s->pages;i++)AppendMenuW(menu,MF_STRING|(i==s->page?MF_CHECKED:0),4000+i,*s->page_titles[i]?s->page_titles[i]:L"新页面");
    AppendMenuW(menu,MF_SEPARATOR,0,NULL);AppendMenuW(menu,MF_STRING,4099,L"关闭当前页面");RECT r;GetWindowRect(tool_anchor(pages),&r);
    int id=TrackPopupMenu(menu,TPM_RETURNCMD|TPM_LEFTALIGN,r.left,r.bottom,0,shell,NULL);DestroyMenu(menu);
    if(id==4099)send_control(FL_CONTROL_CLOSE_PAGE,0);else if(id>=4000&&id<4032)send_control(FL_CONTROL_PAGE,id-4000);
}
static void zoom_menu(HWND anchor){
    if(selected<0||!slots[selected].ready)return;
    fl_macro_cancel();HMENU menu=CreatePopupMenu();int current=slots[selected].status.zoom_percent;
    for(int i=0;i<FL_ZOOM_COUNT;i++){
        wchar_t label[80];
        if(!i)_snwprintf(label,79,L"自动适配（当前 %d%%）",slots[selected].status.zoom_actual);
        else _snwprintf(label,79,L"%d%%%ls",fl_zoom_presets[i],fl_zoom_presets[i]==100?L" · 原始比例":L"");
        AppendMenuW(menu,MF_STRING|(current==fl_zoom_presets[i]?MF_CHECKED:0),5000+i,label);
        if(!i)AppendMenuW(menu,MF_SEPARATOR,0,NULL);
    }
    AppendMenuW(menu,MF_SEPARATOR,0,NULL);
    AppendMenuW(menu,MF_STRING|MF_GRAYED,5099,L"64 位 PPAPI 原生缩放");
    RECT r;GetWindowRect(anchor,&r);zoom_menu_open=1;
    int id=TrackPopupMenu(menu,TPM_RETURNCMD|TPM_LEFTALIGN,r.left,r.bottom,0,shell,NULL);
    zoom_menu_open=0;bar_away_since=0;DestroyMenu(menu);
    if(id>=5000&&id<5000+FL_ZOOM_COUNT)send_control(FL_CONTROL_ZOOM,fl_zoom_presets[id-5000]);

}
static void quality_menu(HWND anchor){
    if(selected<0||!slots[selected].ready)return;
    tools_cancel();FLShellStatus *s=&slots[selected].status;HMENU menu=CreatePopupMenu();
    const wchar_t *names[]={L"",L"低",L"中",L"高"};wchar_t label[140];
    for(int value=1;value<=3;value++){
        _snwprintf(label,139,L"%ls画质（当前账号）",names[value]);
        AppendMenuW(menu,MF_STRING|(s->quality==value?MF_CHECKED:0),4400+value,label);
    }
    AppendMenuW(menu,MF_SEPARATOR,0,NULL);
    HMENU all_quality=CreatePopupMenu();int default_quality=fl_quality_default();
    AppendMenuW(all_quality,MF_STRING|MF_GRAYED,0,L"应用全部账号，并设为新账号默认值");
    for(int value=1;value<=3;value++){
        _snwprintf(label,139,L"所有账号设为%ls画质",names[value]);
        AppendMenuW(all_quality,MF_STRING,4450+value,label);
    }
    AppendMenuW(all_quality,MF_SEPARATOR,0,NULL);
    _snwprintf(label,139,L"新账号当前默认：%ls画质",names[default_quality]);
    AppendMenuW(all_quality,MF_STRING|MF_GRAYED,0,label);
    AppendMenuW(menu,MF_POPUP,(UINT_PTR)all_quality,L"全局画质（所有账号）");
    AppendMenuW(menu,MF_SEPARATOR,0,NULL);
    if(s->quality_failed)_snwprintf(label,139,L"未能保持所选画质，请查看故障记录");
    else if(s->quality_actual>=1&&s->quality_actual<=3)_snwprintf(label,139,L"Flash 当前画质：%ls",names[s->quality_actual]);
    else if(s->quality_actual==4)wcscpy(label,L"当前页面的 Flash 画质不一致");
    else wcscpy(label,L"等待 Flash 画质回读");
    AppendMenuW(menu,MF_STRING|MF_GRAYED,0,label);
    AppendMenuW(menu,MF_STRING|MF_GRAYED,0,L"画质按账号记忆；无需刷新游戏");
#ifndef FL_RECORDER_ONLY
    AppendMenuW(menu,MF_SEPARATOR,0,NULL);
    AppendMenuW(menu,MF_STRING|(fl_broadcasts_blocked()?MF_CHECKED:0),4441,L"屏蔽弹幕播报（所有账号，刷新后生效）");
#endif
    AppendMenuW(menu,MF_SEPARATOR,0,NULL);
    AppendMenuW(menu,MF_STRING|(s->all_map_backgrounds?MF_CHECKED:0),4431,L"不加载任何地图背景（试验）");
    AppendMenuW(menu,MF_STRING|MF_GRAYED,0,L"世界、室内及战斗背景；按当前账号记忆");
    if(s->all_map_backgrounds)AppendMenuW(menu,MF_STRING|MF_GRAYED,0,s->map_background_module_hits?L"地图模块已接入 · 保留寻路、NPC 和交互":L"等待刷新游戏加载 · 游戏更新后可能暂不适用");
    AppendMenuW(menu,MF_SEPARATOR,0,NULL);
    AppendMenuW(menu,MF_STRING|(s->battle_background?MF_CHECKED:0)|(s->all_map_backgrounds?MF_GRAYED:0),4420,L"替换战斗背景（试验）");
    AppendMenuW(menu,MF_STRING,4421,L"打开自定义背景文件夹");
    AppendMenuW(menu,MF_STRING|(s->battle_background&&!s->all_map_backgrounds?0:MF_GRAYED),4422,L"重新读取背景图片");
    if(s->battle_background){_snwprintf(label,139,L"本次已替换 %d 次背景请求",s->battle_background_hits);AppendMenuW(menu,MF_STRING|MF_GRAYED,0,label);}
    AppendMenuW(menu,MF_SEPARATOR,0,NULL);
    AppendMenuW(menu,MF_STRING|(s->world_background?MF_CHECKED:0)|(s->all_map_backgrounds?MF_GRAYED:0),4430,L"木叶村纯黑地图（试验）");
    if(s->all_map_backgrounds)AppendMenuW(menu,MF_STRING|MF_GRAYED,0,L"关闭“任何地图背景”选项后恢复上述设置");
    if(s->world_background){_snwprintf(label,139,L"本次已替换 %d 次地图资源请求",s->world_background_hits);AppendMenuW(menu,MF_STRING|MF_GRAYED,0,label);}
    AppendMenuW(menu,MF_SEPARATOR,0,NULL);
    AppendMenuW(menu,MF_STRING|(s->no_other_players?MF_CHECKED:0),4440,L"不加载其他玩家（试验）");
    if(s->no_other_players)AppendMenuW(menu,MF_STRING|MF_GRAYED,0,s->no_other_players_hits?L"玩家模块已替换 · 刷新后按新设置运行":L"等待刷新游戏加载 · 游戏更新后可能暂不适用");
    AppendMenuW(menu,MF_STRING|MF_GRAYED,0,L"世界 / 室内地图生效，保留自己与 NPC");
    AppendMenuW(menu,MF_STRING|MF_GRAYED,0,L"背景与玩家显示设置变更后，请刷新游戏");
    RECT r;GetWindowRect(anchor,&r);zoom_menu_open=1;
    int id=TrackPopupMenu(menu,TPM_RETURNCMD|TPM_LEFTALIGN,r.left,r.bottom,0,shell,NULL);
    zoom_menu_open=0;bar_away_since=0;DestroyMenu(menu);
    if(id>=4401&&id<=4403)send_control(FL_CONTROL_QUALITY,id-4400);
    else if(id>=4451&&id<=4453){
        int value=id-4450,failed=fl_quality_all_save(value);
        if(failed<0){MessageBoxW(shell,L"无法保存全局画质，请检查账号目录是否可写。",L"FlashLite",MB_OK|MB_ICONWARNING);return;}
        for(int i=0;i<slot_count;i++)if(slots[i].view&&(slots[i].state==1||slots[i].state==2))
            PostMessageW(slots[i].view,WM_FL_CONTROL,FL_CONTROL_QUALITY,value);
        if(failed)MessageBoxW(shell,L"已请求切换所有打开账号的画质，但部分账号配置未能保存，请检查账号目录是否可写。",L"FlashLite",MB_OK|MB_ICONWARNING);
    }
    else if(id==4420)send_control(FL_CONTROL_BATTLE_BACKGROUND,!s->battle_background);
    else if(id==4422)send_control(FL_CONTROL_BATTLE_BACKGROUND,1);
    else if(id==4430)send_control(FL_CONTROL_WORLD_BACKGROUND,!s->world_background);
    else if(id==4431)send_control(FL_CONTROL_ALL_MAP_BACKGROUNDS,!s->all_map_backgrounds);
    else if(id==4440)send_control(FL_CONTROL_NO_OTHER_PLAYERS,!s->no_other_players);
#ifndef FL_RECORDER_ONLY
    else if(id==4441){
        if(!fl_broadcasts_blocked_save(!fl_broadcasts_blocked()))
            MessageBoxW(shell,L"无法保存弹幕播报设置，请检查账号目录是否可写。",L"FlashLite",MB_OK|MB_ICONWARNING);
    }
#endif
    else if(id==4421){wchar_t directory[MAX_PATH];_snwprintf(directory,MAX_PATH-1,L"%ls\\assets\\battle-background",app_path);ShellExecuteW(shell,L"open",directory,NULL,NULL,SW_SHOWNORMAL);}
}
static LRESULT CALLBACK edit_proc(HWND hwnd,UINT msg,WPARAM wp,LPARAM lp){
    if(msg==WM_KEYDOWN&&wp==VK_RETURN){SendMessageW(address,CB_SHOWDROPDOWN,FALSE,0);PostMessageW(shell,WM_COMMAND,S_GO,0);return 0;}
    return CallWindowProcW(edit_original,hwnd,msg,wp,lp);
}
static LRESULT CALLBACK body_proc(HWND hwnd,UINT msg,WPARAM wp,LPARAM lp){
    if(msg==WM_PAINT){PAINTSTRUCT ps;HDC dc=BeginPaint(hwnd,&ps);RECT r;GetClientRect(hwnd,&r);bar_rect(dc,r,bar_theme==2?RGB(15,28,43):bar_theme==0?RGB(246,242,233):RGB(255,255,255));
        HGDIOBJ old=SelectObject(dc,font_bold);SetBkMode(dc,TRANSPARENT);SetTextColor(dc,bar_theme==2?bar_colors()->subtle:RGB(85,98,119));
        const wchar_t *text=status_message;
        DrawTextW(dc,text,-1,&r,DT_CENTER|DT_VCENTER|DT_SINGLELINE);SelectObject(dc,old);EndPaint(hwnd,&ps);return 0;}
    return DefWindowProcW(hwnd,msg,wp,lp);
}
static LRESULT CALLBACK fullscreen_bar_proc(HWND hwnd,UINT msg,WPARAM wp,LPARAM lp){
    if(msg==WM_COMMAND||msg==WM_DRAWITEM||msg==WM_CTLCOLORSTATIC||msg==WM_CTLCOLORLISTBOX||msg==WM_CTLCOLOREDIT)return SendMessageW(shell,msg,wp,lp);
    if(msg==WM_ERASEBKGND)return 1;
    if(msg==WM_PAINT){
        PAINTSTRUCT ps;HDC dc=BeginPaint(hwnd,&ps);RECT r;GetClientRect(hwnd,&r);
        bar_background(dc,r,1);EndPaint(hwnd,&ps);return 0;
    }
    return DefWindowProcW(hwnd,msg,wp,lp);
}
/* Initial local home only. Keep the message pump running during startup.
   A lost renderer, missing asset or a changed home page must never hide the shell indefinitely. */
enum { HOME_SHOW_TIMER=5, HOME_SHOW_LIMIT_MS=1200 };
static int first_show_pending;
static void first_show(int painted){
    if(!first_show_pending)return;
    first_show_pending=0;
    KillTimer(shell,HOME_SHOW_TIMER);
    if(stopping||boss_hidden)return;
    if(is_test){
        SetPropW(shell,L"FlashLite.InitialPaint",(HANDLE)(INT_PTR)(painted?1:2));
        return;
    }
    ShowWindow(shell,SW_SHOW);
    RedrawWindow(shell,NULL,NULL,RDW_UPDATENOW|RDW_ALLCHILDREN);
    scheduling_selection();
}
static LRESULT CALLBACK shell_proc(HWND hwnd,UINT msg,WPARAM wp,LPARAM lp){
    FL_ACCOUNT_SCOPE(NULL);
    if(changed_message&&msg==changed_message){shell_refresh();history_refresh();return 0;}
    switch(msg){
    case WM_SIZE:
        /* Native tasks remain valid while minimized; only physical input
           recordings depend on viewport geometry. F8/navigation still stop. */
        fl_macro_cancel();
        if(wp!=SIZE_MINIMIZED)shell_layout();else scheduling_selection();return 0;
    case WM_DPICHANGED:{
        fl_macro_cancel();shell_fonts(HIWORD(wp));
        RECT r=*(RECT*)lp;
        if(full)fit_fullscreen();else SetWindowPos(hwnd,NULL,r.left,r.top,r.right-r.left,r.bottom-r.top,SWP_NOZORDER|SWP_NOACTIVATE);
        shell_layout();display_changed();return 0;
    }
    case WM_DISPLAYCHANGE:display_changed();return 0;
    case WM_WINDOWPOSCHANGED:if(!(((WINDOWPOS*)lp)->flags&SWP_NOMOVE))display_changed();break;
    case WM_APP+73:
        display_pending=0;
        if(full)fit_fullscreen();
        {UINT dpi=fl_window_dpi(hwnd);if(dpi!=shell_dpi){fl_macro_cancel();shell_fonts(dpi);shell_layout();}}
        for(int i=0;i<slot_count;i++)if(slots[i].view)PostMessageW(slots[i].view,WM_FL_CONTROL,FL_CONTROL_DISPLAY,0);
        return 0;
    case WM_APP+75:
        if(first_show_pending)return 0;
        if(boss_hidden)boss_restore();else{ShowWindow(hwnd,IsIconic(hwnd)?SW_RESTORE:SW_SHOW);SetForegroundWindow(hwnd);}return 0;
    case WM_GETMINMAXINFO:{
        MONITORINFO mi={sizeof(mi)};GetMonitorInfoW(MonitorFromWindow(hwnd,MONITOR_DEFAULTTONEAREST),&mi);
        int w=px(960),h=px(680),mw=mi.rcWork.right-mi.rcWork.left,mh=mi.rcWork.bottom-mi.rcWork.top;
        ((MINMAXINFO*)lp)->ptMinTrackSize.x=mw>0&&mw<w?mw:w;
        ((MINMAXINFO*)lp)->ptMinTrackSize.y=mh>0&&mh<h?mh:h;return 0;
    }
    case WM_ACTIVATE:hotkeys();if(LOWORD(wp)==WA_INACTIVE)escape_hold_reset(&hold);return 0;
    case WM_HOTKEY:{
        if(fl_macro_hotkey(wp))return 0;
        int action=fl_shortcuts_action(wp,lp);
        if(action==FL_SHORTCUT_BOSS)boss_toggle();
        else if(action==FL_SHORTCUT_NEXT){if(can_cycle_accounts())next_open_account();}
        else if(wp==0x251&&foreground()&&!boss_hidden)fullscreen_toggle();
        return 0;
    }
    case WM_INPUT:fl_macro_raw_input(lp);return DefWindowProcW(hwnd,msg,wp,lp);
    case WM_FL_SHELL:
        if(wp==FL_SHELL_HOME_PAINTED){
            if(selected>=0&&slots[selected].view==(HWND)lp)first_show(1);
            return 0;
        }
        if(wp==FL_SHELL_ADDRESS){fl_automation_accounts_interrupt();tools_cancel();SetFocus(address_edit);SendMessageW(address_edit,EM_SETSEL,0,-1);}
        else if(wp==FL_SHELL_HELPER_RUN_BEGIN){
            if(!fl_automation_owns_process((DWORD)lp))return 0;
            helper_run_pid=(DWORD)lp;return 1;
        }
        else if(wp==FL_SHELL_HELPER_VIEW_END){
            if(!fl_automation_owns_process((DWORD)lp))return 0;
            helper_run_pid=0;helper_view_pid=0;automation_context();return 1;
        }
        else if(wp==FL_SHELL_HELPER_NEXT||wp==FL_SHELL_HELPER_VIEW_NEXT){
            DWORD pid=0;HWND front=GetForegroundWindow();GetWindowThreadProcessId(front,&pid);
            if(!stopping&&!boss_hidden&&IsWindowEnabled(shell)&&fl_automation_owns_process(pid)){
                if(wp==FL_SHELL_HELPER_NEXT)helper_view_pid=0;
                int direction=lp<0?-1:1;
                for(int step=1;step<slot_count;step++){
                    int index=(selected+direction*step+slot_count)%slot_count;
                    if(!account_open(index))continue;
                    if(wp==FL_SHELL_HELPER_VIEW_NEXT&&!helper_view_pid){
                        if(selected<0)return 0;
                        lstrcpynW(helper_task_profile,slots[selected].profile.id,40);helper_view_pid=pid;
                    }
                    shell_select_core(index,0,2);automation_context();return 1;
                }
                return 2; /* No other open account; acknowledged without switching. */
            }
            return 0; /* Invalid helper focus or unavailable host. */
        }
#ifndef FL_RECORDER_ONLY
        else if(wp==FL_SHELL_HOME_DAILY&&!stopping&&selected>=0&&slots[selected].state==2&&slots[selected].view==(HWND)lp){
            automation_context();fl_automation_open();
        }
#endif
        else if(wp==FL_SHELL_BLUR)release_game_focus((HWND)lp,0);
        else if(wp==FL_SHELL_FULLSCREEN)fullscreen_toggle();
        else if(wp==FL_SHELL_SWF)choose_swf((HWND)lp);
        else if(wp==FL_SHELL_DIAGNOSTICS&&selected>=0&&slots[selected].state==2&&slots[selected].view==(HWND)lp)
            fl_diagnostics_open(shell,slots[selected].profile.path,slots[selected].view);
        return 0;
    case WM_FL_AUTOMATION_NATIVE:automation_context();fl_automation_native_pump();return 0;
    case WM_FL_ARENA_QUICK:automation_context();fl_automation_quick_request((HWND)lp,(int)wp);return 0;
    case WM_FL_AUTOMATION_ACCOUNTS:automation_accounts();return 0;
    case WM_ERASEBKGND:{RECT r;GetClientRect(hwnd,&r);r.bottom=px(SHELL_TOP);bar_background((HDC)wp,r,0);return 1;}
    case WM_CTLCOLORLISTBOX:case WM_CTLCOLOREDIT:
        SetBkColor((HDC)wp,bar_colors()->field);SetTextColor((HDC)wp,bar_colors()->text);return (LRESULT)field_brush;
    case WM_CTLCOLORSTATIC:SetBkColor((HDC)wp,bar_colors()->bar);SetTextColor((HDC)wp,bar_colors()->subtle);return (LRESULT)chrome_brush;
    case WM_DRAWITEM:{const DRAWITEMSTRUCT *item=(void*)lp;if(item->CtlID==S_MEMORY||item->CtlID==S_BAR_MEMORY)memory_paint(item);else if(item->CtlID>=S_PROFILE&&item->CtlID<S_PROFILE+(unsigned)slot_count)draw_chip(item,item->CtlID-S_PROFILE);else bar_button(item);return TRUE;}
    case WM_COPYDATA:{
        COPYDATASTRUCT *packet=(void*)lp;if(packet->dwData!=FL_WIRE_STATUS||packet->cbData!=sizeof(FLShellStatus))return FALSE;
        DWORD pid=0;GetWindowThreadProcessId((HWND)wp,&pid);int i;for(i=0;i<slot_count;i++)if(slots[i].process&&slots[i].view==(HWND)wp&&pid==GetCurrentProcessId())break;if(i==slot_count)return FALSE;
        FLShellStatus *data=packet->lpData;if(data->version!=FL_SHELL_STATUS_VERSION||data->profile[39]||wcscmp(data->profile,slots[i].profile.id)||!IsChild(body,(HWND)wp)||GetAncestor((HWND)wp,GA_ROOT)!=shell)return FALSE;
        if(data->pages<0||data->pages>32||data->speed_index<0||data->speed_index>=FL_SPEED_COUNT||!fl_zoom_valid(data->zoom_percent)||data->zoom_actual<25||data->zoom_actual>400)return FALSE;
        if(data->memory.valid&&(data->memory.total>0x0001000000000000ULL||!data->memory.total||data->memory.free>data->memory.total||data->memory.largest>data->memory.free))return FALSE;
        if(data->memory_policy.result>FL_HEAP_UNSUPPORTED||(data->memory_policy.requested_mib&&data->memory_policy.requested_mib!=2048))return FALSE;
        int fresh=!slots[i].ready;
        if(data->connection && !slots[i].status.connection)++slots[i].disconnect_generation;
        if(!fresh&&((data->connection&&!slots[i].status.connection)||data->page!=slots[i].status.page||wcsncmp(data->url,slots[i].status.url,4095))){
            /* A's automatic page/connection transition must not cancel B's
               outstanding parallel request. Manual navigation still uses
               the global epoch/cancel path above. */
            fl_automation_cancel_target(slots[i].view);
            if(i==selected){fl_macro_cancel();PostMessageW(slots[i].view,WM_FL_CONTROL,FL_CONTROL_NATIVE_GATES_STOP,0);}
        }
        slots[i].view=(HWND)wp;slots[i].ready=1;
        slots[i].status=*data;slots[i].status.url[4095]=0;slots[i].status.title[159]=0;slots[i].status.state[179]=0;
        for(int p=0;p<32;p++)slots[i].status.page_titles[p][99]=0;
        if(stopping||slots[i].state==3)PostMessageW((HWND)wp,WM_CLOSE,0,0);else slots[i].state=2;
        if(fresh)shell_layout();if(i==selected||fresh)shell_update();return TRUE;
    }
    case WM_COMMAND:{int id=LOWORD(wp);
        if(id>=S_PROFILE&&id<S_PROFILE+slot_count){shell_select(id-S_PROFILE,1);return 0;}
        switch(id){
        case S_BACK:send_control(FL_CONTROL_BACK,0);break;case S_FORWARD:send_control(FL_CONTROL_FORWARD,0);break;
        case S_RELOAD:send_control(FL_CONTROL_RELOAD,0);break;case S_HOME:navigate_url(home);break;
        case S_GO:go();break;case S_FULL:fullscreen_toggle();break;
        case S_THEME:case S_BAR_THEME:overflow_menu(id==S_THEME?theme_button:bar_theme_button);break;
        case S_THEME_LEAF:case S_THEME_SIMPLE:case S_THEME_CLASSIC:bar_choose(id-S_THEME_LEAF);break;
        case S_MORE:case S_BAR_MORE:overflow_menu(id==S_MORE?more:bar_more);break;
        case S_VOLUME:case S_BAR_VOLUME:tools_cancel();fl_audio_popup(tool_anchor(id==S_VOLUME?volume:bar_volume));break;
#ifdef FL_RECORDER_ONLY
        case S_MACRO:case S_BAR_MACRO:
#else
        case S_MACRO:case S_BAR_MACRO:automation_menu(tool_anchor(id==S_MACRO?macro_button:bar_macro));break;
        case S_DAILY:fl_macro_cancel();automation_context();fl_automation_open();break;
        case S_ASSETS:fl_local_assets_ui_open(shell,tool_anchor(assets_button));break;
        case S_REPLAY_SAVE:send_control(FL_CONTROL_REPLAY_SAVE,0);break;
        case S_REPLAY_AUTO:if(!fl_replay_toggle())MessageBoxW(shell,L"无法保存自动录像设置。",L"FlashLite",MB_OK|MB_ICONWARNING);break;
        case S_REPLAY_PLAY:fl_replay_player_pick(shell,selected>=0?slots[selected].profile.path:NULL);break;
        case S_REPLAY_DIRECTORY:fl_replay_choose_directory(shell);break;
        case S_FORMATION:{
            wchar_t path[MAX_PATH];
            if(!PathCombineW(path,app_path,L"assets\\formation\\index.html")||
               (INT_PTR)ShellExecuteW(shell,L"open",path,NULL,NULL,SW_SHOWNORMAL)<=32)
                MessageBoxW(shell,L"无法打开阵容模拟器。请检查安装目录中的 assets\\formation。",L"FlashLite",MB_OK|MB_ICONWARNING);
            break;
        }
#endif
        case S_RECORD:tools_cancel();fl_macro_popup();break;
        case S_SHORTCUTS:case S_BAR_SHORTCUTS:tools_cancel();fl_shortcuts_dialog();hotkeys();tools_labels();break;
        case S_ZOOM:case S_BAR_ZOOM:zoom_menu(tool_anchor(id==S_ZOOM?zoom:bar_zoom));break;
        case S_QUALITY:case S_BAR_QUALITY:quality_menu(tool_anchor(id==S_QUALITY?quality:bar_quality));break;
        case S_MEMORY:case S_BAR_MEMORY:if(selected>=0){tools_cancel();fl_diagnostics_open(shell,slots[selected].profile.path,slots[selected].view);}break;
        case S_ADDRESS:if(HIWORD(wp)==CBN_DROPDOWN)history_refresh();if(HIWORD(wp)==CBN_SELENDOK)PostMessageW(shell,WM_COMMAND,S_GO,0);break;
        case S_SPEED:case S_BAR_SPEED:
            if(HIWORD(wp)==CBN_SELCHANGE){
                int index=(int)SendMessageW(id==S_SPEED?speed:bar_speed,CB_GETCURSEL,0,0);
                if(index>=0&&index<FL_SPEED_COUNT){SendMessageW(id==S_SPEED?bar_speed:speed,CB_SETCURSEL,index,0);send_control(FL_CONTROL_SPEED,index);}
            }break;
        case S_MANAGE:case S_BAR_MANAGE:tools_cancel();fl_account_dialog(shell,instance,tools_font,selected>=0?slots[selected].profile.id:L"default",open_profile,changed);shell_refresh();break;
        case S_CLOSE:close_slot(selected);break;case S_PAGES:pages_menu();break;
        case S_PREV:if(first_visible>0)first_visible--;shell_layout();break;case S_NEXT:if(first_visible+visible_count<account_bar().count)first_visible++;shell_layout();break;
        case S_BAR_PREV:if(bar_first>0)bar_first--;fullscreen_bar_layout();break;
        case S_BAR_NEXT:if(bar_first+bar_visible<account_bar().count)bar_first++;fullscreen_bar_layout();break;
        }return 0;
    }
#ifndef FL_RECORDER_ONLY
    case WM_FL_REPLAY_NOTICE:if(!stopping)fl_replay_notice(shell,(int)wp,(DWORD)lp);return 0;
#endif
    case WM_DROPFILES:{
        tools_cancel();
        wchar_t path[4096];DragQueryFileW((HDROP)wp,0,path,4096);DragFinish((HDROP)wp);
        if(selected>=0){if(!slots[selected].state)shell_select(selected,1);slots[selected].pending_kind=FL_WIRE_SWF;lstrcpynW(slots[selected].pending,path,4096);}return 0;
    }
    case WM_TIMER:{
        if(wp==HOME_SHOW_TIMER){first_show(0);return 0;}
        if(wp==4){if(!stopping)bar_apply(fl_theme_get());return 0;}
#ifndef FL_RECORDER_ONLY
        if(wp==3){if(!stopping)fl_start_module_maintenance();return 0;}
#endif
        if(wp==2){
            static int f8_down;int f8=!!(GetAsyncKeyState(VK_F8)&0x8000);if(f8&&!f8_down){tools_cancel();send_control(FL_CONTROL_FIRST_STOP,0);}f8_down=f8;
            hotkeys();int active=full&&foreground()&&!stopping;if(escape_hold_update(&hold,active,active&&(GetAsyncKeyState(VK_ESCAPE)&0x8000),GetTickCount64()))fullscreen_toggle();fullscreen_bar_poll();auto_blur_poll();return 0;
        }
        scheduling_selection();automation_context();tools_labels();fps_update();
#ifndef FL_RECORDER_ONLY
        fl_local_assets_flush_log();fl_local_assets_ui_poll(shell);
#endif
        if(!current_memory()&&!memory_stale)memory_update();
        int alive=0;
        for(int i=0;i<slot_count;i++)if(slots[i].process){
            if(slots[i].ready&&slots[i].state==2&&slots[i].pending_kind){
                COPYDATASTRUCT packet={slots[i].pending_kind,(DWORD)((wcslen(slots[i].pending)+1)*2),slots[i].pending};DWORD_PTR result;
                SendMessageTimeoutW(slots[i].view,WM_COPYDATA,(WPARAM)shell,(LPARAM)&packet,SMTO_ABORTIFHUNG,500,&result);slots[i].pending_kind=0;
            }
            DWORD code=WaitForSingleObject(slots[i].process,0)==WAIT_TIMEOUT?STILL_ACTIVE:0;
            if(code==STILL_ACTIVE){alive++;if(slots[i].state==3&&GetTickCount64()-slots[i].since>12000){fl_shared_force_close(slots[i].view);}continue;}
            fl_diagnostics_account_exit(slots[i].profile.path,slots[i].pid,code,stopping||slots[i].state==3);
            CloseHandle(slots[i].process);slots[i].process=NULL;if(slots[i].job){CloseHandle(slots[i].job);slots[i].job=NULL;}
            int was_closing=slots[i].state==3;
            slots[i].view=NULL;slots[i].state=0;slots[i].ready=0;slots[i].exit_code=(int)code;slots[i].pending_kind=0;
            if((was_closing||opened_only)&&selected==i&&!stopping){for(int j=0;j<slot_count;j++)if(slots[j].state==1||slots[j].state==2){selected=j;break;}}
            normal_reveal=full_reveal=1;
            if(*test_url){test_completed++;if(code)test_failed=1;}
            shell_update();shell_layout();
        }
        if(*test_url&&!stopping&&((test_completed>=test_expected)||GetTickCount64()-test_started>85000)){if(test_completed<test_expected)test_failed=1;PostMessageW(shell,WM_CLOSE,0,0);}
        if(stopping&&!alive
#ifndef FL_RECORDER_ONLY
            &&!fl_replay_player_pending()
#endif
        )DestroyWindow(shell);
        return 0;
    }
    case WM_CLOSE:
        if(stopping)return 0;stopping=1;hotkeys();tools_cancel();
#ifndef FL_RECORDER_ONLY
        fl_replay_player_close();
#endif
        for(int i=0;i<slot_count;i++)close_slot(i);return 0;
    case WM_DESTROY:
#ifndef FL_RECORDER_ONLY
        fl_local_assets_ui_shutdown();
#endif
        if(account_window_events){UnhookWinEvent(account_window_events);account_window_events=NULL;}if(hotkey)UnregisterHotKey(hwnd,0x251);fl_shortcuts_shutdown();KillTimer(hwnd,1);KillTimer(hwnd,2);KillTimer(hwnd,4);fl_macro_shutdown();fl_audio_shutdown();fl_automation_shutdown();PostQuitMessage(test_failed?7:0);return 0;
    }
    return DefWindowProcW(hwnd,msg,wp,lp);
}
int fl_shell_run(HINSTANCE app_instance,const wchar_t *dir,const wchar_t *home_url,const wchar_t *start_url,
                 const wchar_t *profile,int isolated,const wchar_t *test_group,const wchar_t *test_address){
    instance=app_instance;is_test=isolated;lstrcpynW(app_path,dir,MAX_PATH);lstrcpynW(home,home_url,4096);lstrcpynW(initial,start_url,4096);
    lstrcpynW(group,test_group,32);lstrcpynW(test_url,test_address,4096);
    fl_theme_start(is_test,group);
    _snwprintf(shell_class,127,L"FlashLiteSharedShell.%ls",isolated?group:L"normal");
    HWND existing=NULL;
    while((existing=FindWindowExW(NULL,existing,shell_class,NULL))!=NULL){
        DWORD pid=0,code=STILL_ACTIVE;GetWindowThreadProcessId(existing,&pid);HANDLE process=OpenProcess(0x1000,FALSE,pid);
        int terminating=process&&GetExitCodeProcess(process,&code)&&code!=STILL_ACTIVE;if(process)CloseHandle(process);
        if(terminating)continue; /* Ignore windows left behind during failed OS teardown. */
        AllowSetForegroundWindow(pid);PostMessageW(existing,WM_APP+75,0,0);return 0;
    }
    wchar_t mutex_name[160];_snwprintf(mutex_name,159,L"Local\\%ls",shell_class);HANDLE mutex=CreateMutexW(NULL,TRUE,mutex_name);
    if(!mutex)return 0;
    if(GetLastError()==ERROR_ALREADY_EXISTS){DWORD wait=WaitForSingleObject(mutex,0);if(wait!=WAIT_OBJECT_0&&wait!=WAIT_ABANDONED){CloseHandle(mutex);return 0;}}
    bar_setup(fl_theme_get());
    InitCommonControls();changed_message=RegisterWindowMessageW(L"FlashLiteShared.AccountsChanged.1");
    tools_font=CreateFontW(-15,0,0,0,FW_NORMAL,0,0,0,DEFAULT_CHARSET,0,0,CLEARTYPE_QUALITY,0,L"Microsoft YaHei UI");
    white=CreateSolidBrush(RGB(255,255,255));WNDCLASSEXW wc={sizeof(wc)};wc.hInstance=instance;wc.hCursor=LoadCursor(NULL,IDC_ARROW);wc.hIcon=(HICON)LoadImageW(instance,MAKEINTRESOURCEW(101),IMAGE_ICON,32,32,LR_SHARED);wc.hIconSm=(HICON)LoadImageW(instance,MAKEINTRESOURCEW(101),IMAGE_ICON,16,16,LR_SHARED);
    wc.hbrBackground=fl_panel_brush();wc.lpfnWndProc=shell_proc;wc.lpszClassName=shell_class;RegisterClassExW(&wc);
    shell=CreateWindowExW(WS_EX_APPWINDOW|WS_EX_ACCEPTFILES,shell_class,L"FlashLite",WS_OVERLAPPEDWINDOW|WS_CLIPCHILDREN,CW_USEDEFAULT,CW_USEDEFAULT,1320,900,NULL,NULL,instance,NULL);if(!shell)return 5;
    shell_fonts(fl_window_dpi(shell));
    {MONITORINFO mi={sizeof(mi)};GetMonitorInfoW(MonitorFromWindow(shell,MONITOR_DEFAULTTONEAREST),&mi);
        int w=px(1320),h=px(900);if(w>mi.rcWork.right-mi.rcWork.left)w=mi.rcWork.right-mi.rcWork.left;if(h>mi.rcWork.bottom-mi.rcWork.top)h=mi.rcWork.bottom-mi.rcWork.top;
        SetWindowPos(shell,NULL,mi.rcWork.left+(mi.rcWork.right-mi.rcWork.left-w)/2,mi.rcWork.top+(mi.rcWork.bottom-mi.rcWork.top-h)/2,w,h,SWP_NOZORDER|SWP_NOACTIVATE);}
    wc.lpfnWndProc=body_proc;wc.lpszClassName=L"FlashLiteAccountBody";wc.hbrBackground=white;RegisterClassExW(&wc);
    body=CreateWindowExW(0,wc.lpszClassName,L"",WS_CHILD|WS_VISIBLE|WS_CLIPCHILDREN|WS_CLIPSIBLINGS,0,0,1,1,shell,NULL,instance,NULL);
    wc.lpfnWndProc=fullscreen_bar_proc;wc.lpszClassName=L"FlashLiteFullscreenAccounts";wc.hbrBackground=fl_panel_brush();RegisterClassExW(&wc);
    full_bar=CreateWindowExW(WS_EX_CONTROLPARENT,wc.lpszClassName,L"全屏账号栏",WS_CHILD|WS_CLIPCHILDREN|WS_CLIPSIBLINGS,0,0,1,1,shell,NULL,instance,NULL);
    bar_theme_button=control_in(full_bar,L"BUTTON",L"主题",BS_OWNERDRAW|WS_TABSTOP,S_BAR_THEME);
    bar_more=control_in(full_bar,L"BUTTON",L"更多",BS_OWNERDRAW|WS_TABSTOP,S_BAR_MORE);
    bar_prev=control_in(full_bar,L"BUTTON",L"‹",BS_OWNERDRAW|WS_TABSTOP,S_BAR_PREV);
    bar_next=control_in(full_bar,L"BUTTON",L"›",BS_OWNERDRAW|WS_TABSTOP,S_BAR_NEXT);
    bar_speed=control_in(full_bar,L"COMBOBOX",L"",CBS_DROPDOWNLIST|WS_VSCROLL|WS_TABSTOP,S_BAR_SPEED);
    bar_volume=control_in(full_bar,L"BUTTON",L"音量",BS_OWNERDRAW|WS_TABSTOP,S_BAR_VOLUME);
    bar_macro=control_in(full_bar,L"BUTTON",L"键鼠",BS_OWNERDRAW|WS_TABSTOP,S_BAR_MACRO);
    bar_zoom=control_in(full_bar,L"BUTTON",L"缩放 自动",BS_OWNERDRAW|WS_TABSTOP,S_BAR_ZOOM);
    bar_memory=control_in(full_bar,L"BUTTON",L"内存 —",BS_OWNERDRAW|WS_TABSTOP,S_BAR_MEMORY);
    bar_fps=control_in(full_bar,L"STATIC",L"FPS —",SS_CENTER|SS_CENTERIMAGE,0);
    bar_shortcuts=control_in(full_bar,L"BUTTON",L"快捷键",BS_OWNERDRAW|WS_TABSTOP,S_BAR_SHORTCUTS);
    bar_quality=control_in(full_bar,L"BUTTON",L"画质 低",BS_OWNERDRAW|WS_TABSTOP,S_BAR_QUALITY);
    bar_manage=control_in(full_bar,L"BUTTON",L"账号",BS_OWNERDRAW|WS_TABSTOP,S_BAR_MANAGE);
    theme_button=control(L"BUTTON",L"主题",BS_OWNERDRAW|WS_TABSTOP,S_THEME);
    more=control(L"BUTTON",L"更多",BS_OWNERDRAW|WS_TABSTOP,S_MORE);
    const wchar_t *labels[]={L"←",L"→",L"刷新",L"首页",L"前往",L"全屏"};for(int i=0;i<6;i++)nav[i]=control(L"BUTTON",labels[i],BS_OWNERDRAW|WS_TABSTOP,S_BACK+i);
    address=control(L"COMBOBOX",L"",CBS_DROPDOWN|CBS_AUTOHSCROLL|WS_VSCROLL|WS_TABSTOP,S_ADDRESS);COMBOBOXINFO info={sizeof(info)};GetComboBoxInfo(address,&info);address_edit=info.hwndItem;
    SendMessageW(address,CB_LIMITTEXT,4095,0);SendMessageW(address,CB_SETDROPPEDWIDTH,680,0);history_refresh();edit_original=(WNDPROC)SetWindowLongPtrW(address_edit,GWLP_WNDPROC,(LONG_PTR)edit_proc);
    speed=control(L"COMBOBOX",L"",CBS_DROPDOWNLIST|WS_VSCROLL|WS_TABSTOP,S_SPEED);
    for(int i=0;i<FL_SPEED_COUNT;i++){wchar_t text[32];_snwprintf(text,31,L"倍速  %.3g×",fl_speed_presets[i]);SendMessageW(speed,CB_ADDSTRING,0,(LPARAM)text);SendMessageW(bar_speed,CB_ADDSTRING,0,(LPARAM)text);}
    SendMessageW(speed,CB_SETCURSEL,1,0);SendMessageW(bar_speed,CB_SETCURSEL,1,0);
    manage=control(L"BUTTON",L"管理账号",BS_OWNERDRAW|WS_TABSTOP,S_MANAGE);close_account=control(L"BUTTON",L"关闭账号",BS_OWNERDRAW|WS_TABSTOP,S_CLOSE);
    pages=control(L"BUTTON",L"页面",BS_OWNERDRAW|WS_TABSTOP,S_PAGES);prev=control(L"BUTTON",L"‹",BS_OWNERDRAW|WS_TABSTOP,S_PREV);next=control(L"BUTTON",L"›",BS_OWNERDRAW|WS_TABSTOP,S_NEXT);
    volume=control(L"BUTTON",L"音量",BS_OWNERDRAW|WS_TABSTOP,S_VOLUME);macro_button=control(L"BUTTON",L"键鼠",BS_OWNERDRAW|WS_TABSTOP,S_MACRO);
    zoom=control(L"BUTTON",L"缩放 自动",BS_OWNERDRAW|WS_TABSTOP,S_ZOOM);
    memory_meter=control(L"BUTTON",L"内存 —",BS_OWNERDRAW|WS_TABSTOP,S_MEMORY);
    fps_label=control(L"STATIC",L"FPS —",SS_CENTER|SS_CENTERIMAGE,0);
    shortcuts_button=control(L"BUTTON",L"快捷键",BS_OWNERDRAW|WS_TABSTOP,S_SHORTCUTS);
    quality=control(L"BUTTON",L"画质 低",BS_OWNERDRAW|WS_TABSTOP,S_QUALITY);
#ifndef FL_RECORDER_ONLY
    assets_button=control(L"BUTTON",L"素材",BS_OWNERDRAW|WS_TABSTOP,S_ASSETS);
#endif
    shell_fonts(shell_dpi);
    memory_tip=CreateWindowExW(WS_EX_TOPMOST,TOOLTIPS_CLASSW,NULL,WS_POPUP|TTS_ALWAYSTIP|TTS_NOPREFIX,CW_USEDEFAULT,CW_USEDEFAULT,CW_USEDEFAULT,CW_USEDEFAULT,shell,NULL,instance,NULL);
    if(memory_tip){
        SendMessageW(memory_tip,TTM_SETMAXTIPWIDTH,0,px(430));
        HWND targets[]={memory_meter,bar_memory};
        for(unsigned i=0;i<2;i++){TOOLINFOW info={sizeof(info)};info.uFlags=TTF_IDISHWND|TTF_SUBCLASS;info.hwnd=shell;info.uId=(UINT_PTR)targets[i];info.lpszText=memory_tip_text;SendMessageW(memory_tip,TTM_ADDTOOLW,0,(LPARAM)&info);}
        HWND frame_targets[]={fps_label,bar_fps};
        for(unsigned i=0;i<2;i++){TOOLINFOW info={sizeof(info)};info.uFlags=TTF_IDISHWND|TTF_SUBCLASS;info.hwnd=shell;info.uId=(UINT_PTR)frame_targets[i];info.lpszText=fps_tip_text;SendMessageW(memory_tip,TTM_ADDTOOLW,0,(LPARAM)&info);}
    }
    FLProfile default_profile;wchar_t global_settings[MAX_PATH];fl_profile_get(L"default",&default_profile);
    _snwprintf(global_settings,MAX_PATH-1,L"%ls\\global.ini",default_profile.path);
#ifndef FL_RECORDER_ONLY
    fl_automation_init(shell,app_path);fl_automation_target_validator(automation_background_target);
#endif
    fl_audio_init(shell,tools_font,global_settings);fl_macro_init(shell,tools_font,global_settings,current_game);fl_shortcuts_init(shell,global_settings);tools_labels();
    account_window_events=SetWinEventHook(EVENT_OBJECT_SHOW,EVENT_OBJECT_HIDE,NULL,account_window_event,0,0,WINEVENT_OUTOFCONTEXT);
    shell_refresh();fl_modern_window(shell);
    SetTimer(shell,1,250,NULL);SetTimer(shell,2,25,NULL);SetTimer(shell,4,1000,NULL);
#ifndef FL_RECORDER_ONLY
    if(!is_test)SetTimer(shell,3,600000,NULL);
#endif
    if(*test_url){
        test_started=GetTickCount64();int launched=0;
        static const wchar_t *tags[]={L"alpha",L"beta",L"gamma",L"delta",L"epsilon",L"zeta",L"eta",L"theta"};
        for(int i=0;i<slot_count&&launched<8;i++)if(wcscmp(slots[i].profile.id,L"default")){
            wchar_t url[4096];_snwprintf(url,4095,L"%ls&tag=%ls",test_url,tags[launched]);launch_slot(i,url);selected=i;launched++;
        }
        test_expected=launched;
        if(launched<2){test_failed=1;PostMessageW(shell,WM_CLOSE,0,0);}shell_layout();shell_update();
    }else{
        int index=0;for(int i=0;i<slot_count;i++)if(!wcscmp(slots[i].profile.id,profile))index=i;
        selected=index;first_show_pending=1;
        int launched=launch_slot(index,initial);
        shell_layout();shell_update();
        if(!launched||wcscmp(initial,home)||!SetTimer(shell,HOME_SHOW_TIMER,HOME_SHOW_LIMIT_MS,NULL))first_show(0);
    }
    MSG message;while(GetMessageW(&message,NULL,0,0)>0){
        resume_game_keyboard(&message);
        if(fl_audio_dialog_message(&message)||fl_macro_dialog_message(&message))continue;
        if(message.hwnd==address_edit&&message.message==WM_KEYDOWN&&message.wParam==VK_RETURN){SendMessageW(address,CB_SHOWDROPDOWN,FALSE,0);go();continue;}
        if(fl_game_message(body,&message)||!IsDialogMessageW(shell,&message)){TranslateMessage(&message);DispatchMessageW(&message);}
    }
    for(int i=0;i<slot_count;i++){if(slots[i].job)CloseHandle(slots[i].job);if(slots[i].process)CloseHandle(slots[i].process);}
    fl_frames_reader_close(&fps_reader);
    fl_frame_log_stop();
    DeleteObject(font);DeleteObject(font_small);DeleteObject(font_bold);DeleteObject(font_brand);bar_cleanup();DeleteObject(tools_font);DeleteObject(white);ReleaseMutex(mutex);CloseHandle(mutex);return (int)message.wParam;
}
