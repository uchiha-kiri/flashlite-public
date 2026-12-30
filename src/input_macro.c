#define UNICODE
#define _UNICODE
#define WIN32_LEAN_AND_MEAN
#include "player_tools.h"
#include "shell.h"
#include "compat.h"
#include "macro_timeline.h"
#include <stdlib.h>
#include <stdio.h>
#include <wchar.h>

#ifndef MOUSEEVENTF_HWHEEL
#define MOUSEEVENTF_HWHEEL 0x1000
#endif
#ifndef MOUSEEVENTF_VIRTUALDESK
#define MOUSEEVENTF_VIRTUALDESK 0x4000
#endif
#ifndef WM_MOUSEHWHEEL
#define WM_MOUSEHWHEEL 0x020e
#endif
#ifndef RI_MOUSE_HWHEEL
#define RI_MOUSE_HWHEEL 0x0800
#endif
#ifndef MOD_NOREPEAT
#define MOD_NOREPEAT 0x4000
#endif
#define MACRO_LIMIT 60000
#define MACRO_MARKER 0x464c4d52
#define MACRO_STOP_HOTKEY 0x252
#define MACRO_TICK_TIMER 0x253
enum {M_IDLE,M_ARM_RECORD,M_RECORD,M_ARM_PLAY,M_PLAY};
enum {E_MOVE,E_BUTTON,E_WHEEL,E_KEY};
enum {M_STATUS=801,M_COUNT,M_PRESS_GAP,M_LOOP_GAP,M_RECORD_BUTTON,M_PLAY_BUTTON,M_STOP_BUTTON,M_CLEAR_BUTTON};
typedef struct {DWORD delay;int kind,x,y,down;DWORD data;WORD vk,scan;int extended;} MacroEvent;
static MacroEvent *events,record_keys[256];
static unsigned count,capacity,position;
static int mode,record_width,record_height,record_buttons[5],sent_buttons[5],sent_keys[256];
static MacroEvent sent_key_events[256];
static HWND owner,popup,status_text,count_edit,press_edit,loop_edit,record_button,play_button,stop_button,clear_button,target;
static HFONT text_font;static FLGameTarget selected_target;
static int raw_registered,stop_hotkey;
static UINT_PTR tick_timer;
static ULONGLONG capture_clock;
static wchar_t settings_path[MAX_PATH],notice[180]=L"尚未录制。按 F8 可随时停止。";
static int repeats=1,press_gap,loop_gap=1000,round_number,have_press;
static ULONGLONG armed_at,started_at,record_last,due,last_press,last_move;
static POINT last_point;
static void refresh(void);
static void finish(const wchar_t *reason);
static void CALLBACK macro_timer_tick(HWND window,UINT message,UINT_PTR id,DWORD time){
    (void)window;(void)message;(void)id;(void)time;fl_macro_tick();
}

static int belongs(HWND child){return target&&child&&(child==target||IsChild(target,child));}
static int focused(void){
    HWND foreground=GetForegroundWindow();GUITHREADINFO info={sizeof(info)};
    if(!foreground||GetAncestor(foreground,GA_ROOT)!=owner)return 0;
    /* Embedded account windows share the foreground input queue through SetParent. */
    return GetGUIThreadInfo(0,&info)&&belongs(info.hwndFocus);
}
static int valid_target(void){
    RECT r;return selected_target&&target==selected_target()&&IsWindow(target)&&IsWindowVisible(target)&&
        GetClientRect(target,&r)&&r.right==record_width&&r.bottom==record_height&&focused();
}
static int point_in_target(POINT screen,POINT *client){
    if(!belongs(WindowFromPoint(screen)))return 0;
    *client=screen;ScreenToClient(target,client);
    return client->x>=0&&client->y>=0&&client->x<record_width&&client->y<record_height;
}
static DWORD mouse_flag(int button,int down){
    static const DWORD flags[5][2]={{MOUSEEVENTF_LEFTUP,MOUSEEVENTF_LEFTDOWN},{MOUSEEVENTF_RIGHTUP,MOUSEEVENTF_RIGHTDOWN},
        {MOUSEEVENTF_MIDDLEUP,MOUSEEVENTF_MIDDLEDOWN},{MOUSEEVENTF_XUP,MOUSEEVENTF_XDOWN},{MOUSEEVENTF_XUP,MOUSEEVENTF_XDOWN}};
    return flags[button][!!down];
}
static INPUT key_input(MacroEvent e,int down){
    INPUT input={0};input.type=INPUT_KEYBOARD;input.ki.wScan=e.scan;
    input.ki.wVk=e.scan?0:e.vk;input.ki.dwFlags=(e.scan?KEYEVENTF_SCANCODE:0)|(e.extended?KEYEVENTF_EXTENDEDKEY:0)|(down?0:KEYEVENTF_KEYUP);
    input.ki.dwExtraInfo=MACRO_MARKER;return input;
}
static void release_sent(void){
    for(int i=0;i<256;i++)if(sent_keys[i]){INPUT input=key_input(sent_key_events[i],0);SendInput(1,&input,sizeof(input));sent_keys[i]=0;}
    for(int i=0;i<5;i++)if(sent_buttons[i]){INPUT input={0};input.type=INPUT_MOUSE;input.mi.dwFlags=mouse_flag(i,0);
        input.mi.mouseData=i>=3?(i==3?XBUTTON1:XBUTTON2):0;input.mi.dwExtraInfo=MACRO_MARKER;SendInput(1,&input,sizeof(input));sent_buttons[i]=0;}
}
static int append_event(MacroEvent event,ULONGLONG now){
    if(count>=MACRO_LIMIT+300)return 0;
    if(count==capacity){unsigned size=capacity?capacity*2:2048;if(size>MACRO_LIMIT+300)size=MACRO_LIMIT+300;
        MacroEvent *more=realloc(events,size*sizeof(*events));if(!more)return 0;events=more;capacity=size;}
    event.delay=count?(DWORD)(now-record_last):0;events[count++]=event;record_last=now;return 1;
}
static void balance_recording(void){
    ULONGLONG now=GetTickCount64();
    for(int i=0;i<256;i++)if(record_keys[i].down){MacroEvent e=record_keys[i];e.down=0;append_event(e,now);record_keys[i].down=0;}
    for(int i=0;i<5;i++)if(record_buttons[i]){MacroEvent e={0};e.kind=E_BUTTON;e.data=i;e.x=last_point.x;e.y=last_point.y;append_event(e,now);record_buttons[i]=0;}
}
static void finish(const wchar_t *reason){
    int was=mode;mode=M_IDLE;
    if(tick_timer){KillTimer(owner,MACRO_TICK_TIMER);tick_timer=0;}
    if(raw_registered){RAWINPUTDEVICE devices[2]={{1,2,RIDEV_REMOVE,NULL},{1,6,RIDEV_REMOVE,NULL}};RegisterRawInputDevices(devices,2,sizeof(*devices));raw_registered=0;}
    if(stop_hotkey){UnregisterHotKey(owner,MACRO_STOP_HOTKEY);stop_hotkey=0;}
    if(was==M_RECORD)balance_recording();release_sent();
    if(reason)lstrcpynW(notice,reason,180);refresh();
}
void fl_macro_cancel(void){if(mode!=M_IDLE)finish(L"已停止：账号、页面或窗口状态发生变化。");}
int fl_macro_active(void){return mode!=M_IDLE;}
static void capture(MacroEvent e){
    if(count>=MACRO_LIMIT||GetTickCount64()-started_at>=30*60*1000){finish(L"录制已达上限（6 万事件 / 30 分钟），已停止。");return;}
    if(!append_event(e,capture_clock?capture_clock:GetTickCount64()))finish(L"内存不足，录制已停止。");
}
static int reserved_key(DWORD vk){
    if(vk==VK_LWIN||vk==VK_RWIN||vk==VK_F11)return 1;
    int alt=record_keys[VK_LMENU].down||record_keys[VK_RMENU].down||record_keys[VK_MENU].down;
    int ctrl=record_keys[VK_LCONTROL].down||record_keys[VK_RCONTROL].down||record_keys[VK_CONTROL].down;
    return (alt&&(vk==VK_TAB||vk==VK_ESCAPE||vk==VK_F4))||(ctrl&&vk==VK_ESCAPE)||(alt&&ctrl&&vk==VK_DELETE);
}
static void consume_key(const RAWKEYBOARD *key){
    int down=!(key->Flags&RI_KEY_BREAK);WORD vk=key->VKey;
    if(key->ExtraInformation==MACRO_MARKER||vk==255||key->MakeCode==255||mode==M_IDLE)return;
    if(down&&vk==VK_F8){finish(L"已按 F8 停止。");return;}
    if(mode==M_PLAY&&down){finish(L"已停止：检测到手动按键。");return;}
    if(mode!=M_RECORD||vk==VK_F8)return;
    if(!valid_target()){finish(L"已停止：焦点已离开当前游戏。");return;}
    if(down&&reserved_key(vk)){finish(L"已停止：系统或窗口快捷键不录制。");return;}
    if(vk==VK_SHIFT)vk=key->MakeCode==0x36?VK_RSHIFT:VK_LSHIFT;
    else if(vk==VK_CONTROL)vk=key->Flags&RI_KEY_E0?VK_RCONTROL:VK_LCONTROL;
    else if(vk==VK_MENU)vk=key->Flags&RI_KEY_E0?VK_RMENU:VK_LMENU;
    if(vk<256){
        MacroEvent e={0};e.kind=E_KEY;e.down=down;e.vk=vk;e.scan=key->Flags&RI_KEY_E1?0:key->MakeCode;e.extended=!!(key->Flags&RI_KEY_E0);
        if(down){record_keys[vk]=e;capture(e);}
        else if(record_keys[vk].down){record_keys[vk].down=0;capture(e);}
    }
}
static void consume_mouse_event(MacroEvent e,POINT screen){
    if(mode==M_PLAY&&(e.down||e.kind==E_WHEEL)){finish(L"已停止：检测到手动鼠标操作。");return;}
    if(mode!=M_RECORD)return;
    /* Bound hit-testing cost for high polling-rate mice before querying any
       cross-process game window. Button and wheel transitions are not dropped. */
    if(e.kind==E_MOVE){ULONGLONG now=capture_clock?capture_clock:GetTickCount64();if(!count||now-last_move<16)return;last_move=now;}
    POINT point;
    if(!valid_target()){finish(L"已停止：焦点已离开当前游戏。");return;}
    if(!point_in_target(screen,&point)){if(e.kind!=E_MOVE)finish(L"已停止：鼠标操作已离开当前游戏。");return;}
    e.x=point.x;e.y=point.y;last_point=point;
    if(e.kind==E_BUTTON){if(!e.down&&!record_buttons[e.data])return;record_buttons[e.data]=e.down;}
    capture(e);
}
static void consume_mouse(const RAWMOUSE *mouse,POINT screen){
    if(mouse->ulExtraInformation==MACRO_MARKER)return;
    if(mouse->lLastX||mouse->lLastY){MacroEvent e={0};e.kind=E_MOVE;consume_mouse_event(e,screen);}
    for(int button=0;button<5;button++){
        if(mouse->usButtonFlags&(1u<<(button*2))){MacroEvent e={0};e.kind=E_BUTTON;e.data=button;e.down=1;consume_mouse_event(e,screen);}
        if(mouse->usButtonFlags&(2u<<(button*2))){MacroEvent e={0};e.kind=E_BUTTON;e.data=button;consume_mouse_event(e,screen);}
    }
    if(mouse->usButtonFlags&(RI_MOUSE_WHEEL|RI_MOUSE_HWHEEL)){MacroEvent e={0};e.kind=E_WHEEL;e.data=(DWORD)(LONG)(SHORT)mouse->usButtonData;e.extended=!!(mouse->usButtonFlags&RI_MOUSE_HWHEEL);consume_mouse_event(e,screen);}
}
void fl_macro_raw_input(LPARAM handle){
    if(mode==M_IDLE||!raw_registered)return;
    /* WM_INPUT is asynchronously delivered after input dispatch. Never install
       a low-level hook or call a game window from a system input callback. */
    RAWINPUT input;UINT bytes=sizeof(input);
    UINT read=GetRawInputData((HRAWINPUT)handle,RID_INPUT,&input,&bytes,sizeof(RAWINPUTHEADER));
    if(read==(UINT)-1||read<sizeof(RAWINPUTHEADER))return;
    ULONGLONG now=GetTickCount64();DWORD age=(DWORD)now-(DWORD)GetMessageTime();
    capture_clock=age<60000?now-age:now;
    if(count&&capture_clock<record_last)capture_clock=record_last;
    if(input.header.dwType==RIM_TYPEKEYBOARD&&read>=sizeof(RAWINPUTHEADER)+sizeof(RAWKEYBOARD))consume_key(&input.data.keyboard);
    else if(input.header.dwType==RIM_TYPEMOUSE&&read>=sizeof(RAWINPUTHEADER)+sizeof(RAWMOUSE)){POINT point;if(GetCursorPos(&point))consume_mouse(&input.data.mouse,point);}
    capture_clock=0;
}
int fl_macro_hotkey(WPARAM id){
    if(id!=MACRO_STOP_HOTKEY)return 0;if(mode!=M_IDLE)finish(L"已按 F8 停止。");return 1;
}
static int is_press(MacroEvent e){return e.kind==E_WHEEL||((e.kind==E_BUTTON||e.kind==E_KEY)&&e.down);}
static int emit_event(MacroEvent e){
    if(!valid_target())return 0;
    INPUT input[2]={{0}};UINT number=1;
    if(e.kind==E_KEY)input[0]=key_input(e,e.down);
    else{
        POINT screen={e.x,e.y},client;ClientToScreen(target,&screen);
        if(!point_in_target(screen,&client))return 0;
        int width=GetSystemMetrics(SM_CXVIRTUALSCREEN),height=GetSystemMetrics(SM_CYVIRTUALSCREEN);if(width<2||height<2)return 0;
        input[0].type=INPUT_MOUSE;input[0].mi.dx=MulDiv(screen.x-GetSystemMetrics(SM_XVIRTUALSCREEN),65535,width-1);
        input[0].mi.dy=MulDiv(screen.y-GetSystemMetrics(SM_YVIRTUALSCREEN),65535,height-1);
        input[0].mi.dwFlags=MOUSEEVENTF_MOVE|MOUSEEVENTF_ABSOLUTE|MOUSEEVENTF_VIRTUALDESK;input[0].mi.dwExtraInfo=MACRO_MARKER;
        if(e.kind!=E_MOVE){number=2;input[1].type=INPUT_MOUSE;input[1].mi.dwExtraInfo=MACRO_MARKER;
            if(e.kind==E_BUTTON){input[1].mi.dwFlags=mouse_flag(e.data,e.down);input[1].mi.mouseData=e.data>=3?(e.data==3?XBUTTON1:XBUTTON2):0;}
            else{input[1].mi.dwFlags=e.extended?MOUSEEVENTF_HWHEEL:MOUSEEVENTF_WHEEL;input[1].mi.mouseData=e.data;}
        }
    }
    if(SendInput(number,input,sizeof(INPUT))!=number)return 0;
    if(e.kind==E_KEY){sent_keys[e.vk]=e.down;sent_key_events[e.vk]=e;}
    if(e.kind==E_BUTTON)sent_buttons[e.data]=e.down;
    return 1;
}
static int number_from(HWND edit,int low,int high,int *value){
    wchar_t text[32],*end;GetWindowTextW(edit,text,32);long result=wcstol(text,&end,10);
    if(!*text||*end||result<low||result>high)return 0;*value=(int)result;return 1;
}
static int options(void){
    if(!number_from(count_edit,1,9999,&repeats)||!number_from(press_edit,0,60000,&press_gap)||!number_from(loop_edit,0,3600000,&loop_gap)){
        MessageBoxW(popup,L"次数：1–9999\n最短按下间隔：0–60000 毫秒\n每轮间隔：0–3600000 毫秒",L"请检查重放设置",MB_OK);return 0;}
    wchar_t text[32];_snwprintf(text,32,L"%d",repeats);WritePrivateProfileStringW(L"Macro",L"Repeats",text,settings_path);
    _snwprintf(text,32,L"%d",press_gap);WritePrivateProfileStringW(L"Macro",L"PressGapMs",text,settings_path);
    _snwprintf(text,32,L"%d",loop_gap);WritePrivateProfileStringW(L"Macro",L"LoopGapMs",text,settings_path);return 1;
}
static void start(int replay){
    if(mode!=M_IDLE)return;if(replay&&(!count||!options()))return;
    target=selected_target?selected_target():NULL;RECT r;
    if(!target||!GetClientRect(target,&r)){lstrcpyW(notice,L"请先打开一个游戏账号。");refresh();return;}
    if(replay&&(record_width!=r.right||record_height!=r.bottom)){lstrcpyW(notice,L"游戏区域尺寸与录制时不同，请恢复窗口大小或重新录制。");refresh();return;}
    if(!replay){record_width=r.right;record_height=r.bottom;count=0;ZeroMemory(record_keys,sizeof(record_keys));ZeroMemory(record_buttons,sizeof(record_buttons));last_point=(POINT){0,0};last_move=0;}
    RAWINPUTDEVICE devices[2]={{1,2,RIDEV_INPUTSINK,owner},{1,6,RIDEV_INPUTSINK,owner}};
    if(!RegisterRawInputDevices(devices,2,sizeof(*devices))){finish(L"无法启动键鼠监听，未开始操作。");return;}
    raw_registered=1;
    tick_timer=SetTimer(owner,MACRO_TICK_TIMER,10,macro_timer_tick);
    if(!tick_timer){finish(L"无法启动键鼠计时器。");return;}
    stop_hotkey=RegisterHotKey(owner,MACRO_STOP_HOTKEY,MOD_NOREPEAT,VK_F8);
    mode=replay?M_ARM_PLAY:M_ARM_RECORD;armed_at=GetTickCount64()+1500;
    ShowWindow(popup,SW_HIDE);SetForegroundWindow(owner);PostMessageW(target,WM_FL_CONTROL,FL_CONTROL_FOCUS,0);refresh();
}
void fl_macro_tick(void){
    if(mode==M_IDLE)return;ULONGLONG now=GetTickCount64();
    if(mode==M_ARM_PLAY||mode==M_ARM_RECORD){
        if(now<armed_at)return;
        if(!valid_target()){finish(L"无法开始：请保持当前游戏处于前台并获得焦点。");return;}
        /* Only modifiers and mouse buttons can contaminate the first action.
           IME/toggle/reserved virtual-key states are not physical held keys. */
        const int held[]={VK_LBUTTON,VK_RBUTTON,VK_MBUTTON,VK_XBUTTON1,VK_XBUTTON2,VK_SHIFT,VK_CONTROL,VK_MENU,VK_LWIN,VK_RWIN};
        for(unsigned i=0;i<sizeof(held)/sizeof(*held);i++)if(GetAsyncKeyState(held[i])&0x8000){finish(L"无法开始：请先松开鼠标和 Shift / Ctrl / Alt，再重试。");return;}
        if(mode==M_ARM_RECORD){mode=M_RECORD;started_at=now;record_last=now;}
        else{mode=M_PLAY;position=0;round_number=1;have_press=0;due=now;}
        refresh();return;
    }
    if(!valid_target()){finish(L"已停止：账号、焦点或游戏区域尺寸发生变化。");return;}
    if(mode==M_RECORD){if(now-started_at>=30*60*1000)finish(L"已录制 30 分钟，自动停止。");return;}
    for(int batch=0;batch<64&&mode==M_PLAY&&now>=due;batch++){
        MacroEvent e=events[position];
        if(!emit_event(e)){finish(L"已停止：目标被遮挡，或 Windows 未接受输入。");return;}
        now=GetTickCount64();if(is_press(e)){last_press=now;have_press=1;}
        position++;
        if(position==count){
            release_sent();if(round_number>=repeats){finish(L"已完成全部重放。");return;}
            round_number++;position=0;due=fl_macro_next_due(now,(DWORD)loop_gap,is_press(events[0]),have_press,last_press,(DWORD)press_gap);refresh();
        }else due=fl_macro_next_due(now,events[position].delay,is_press(events[position]),have_press,last_press,(DWORD)press_gap);
    }
}
void fl_macro_label(wchar_t text[32]){
    if(mode==M_RECORD)lstrcpyW(text,L"录制中");else if(mode==M_PLAY)_snwprintf(text,31,L"重放 %d",round_number);
    else if(mode==M_ARM_RECORD)lstrcpyW(text,L"准备录制");else if(mode==M_ARM_PLAY)lstrcpyW(text,L"准备重放");else lstrcpyW(text,L"键鼠");
}
static void refresh(void){
    if(!popup)return;wchar_t text[300];
    _snwprintf(text,299,L"%ls\n已记录 %u 个事件 · 仅本次运行保留",notice,count);SetWindowTextW(status_text,text);
    EnableWindow(record_button,mode==M_IDLE);EnableWindow(play_button,mode==M_IDLE&&count>0);EnableWindow(clear_button,mode==M_IDLE&&count>0);EnableWindow(stop_button,mode!=M_IDLE);
}
static LRESULT CALLBACK macro_proc(HWND hwnd,UINT msg,WPARAM wp,LPARAM lp){
    switch(msg){
    case WM_COMMAND:switch(LOWORD(wp)){
        case M_RECORD_BUTTON:start(0);break;case M_PLAY_BUTTON:start(1);break;
        case M_STOP_BUTTON:finish(L"已停止。");break;
        case M_CLEAR_BUTTON:if(mode==M_IDLE){if(events)SecureZeroMemory(events,capacity*sizeof(*events));count=0;lstrcpyW(notice,L"记录已清空。");refresh();}break;
        case IDCANCEL:ShowWindow(hwnd,SW_HIDE);break;
        }return 0;
    case WM_CLOSE:ShowWindow(hwnd,SW_HIDE);return 0;
    case WM_CTLCOLORSTATIC:SetBkColor((HDC)wp,RGB(247,249,252));SetTextColor((HDC)wp,RGB(70,84,105));return (LRESULT)fl_panel_brush();
    case WM_DRAWITEM:fl_paint_button((void*)lp,text_font,((DRAWITEMSTRUCT*)lp)->CtlID==M_PLAY_BUTTON);return TRUE;
    }return DefWindowProcW(hwnd,msg,wp,lp);
}
static HWND control(const wchar_t *type,const wchar_t *text,DWORD style,int id,int x,int y,int w,int h){
    HWND child=CreateWindowExW(!wcscmp(type,L"EDIT")?WS_EX_CLIENTEDGE:0,type,text,WS_CHILD|WS_VISIBLE|style,x,y,w,h,popup,(HMENU)(INT_PTR)id,GetModuleHandleW(NULL),NULL);
    SendMessageW(child,WM_SETFONT,(WPARAM)text_font,TRUE);return child;
}
void fl_macro_init(HWND window,HFONT font,const wchar_t *settings,FLGameTarget callback){
    owner=window;text_font=font;selected_target=callback;lstrcpynW(settings_path,settings,MAX_PATH);
    repeats=GetPrivateProfileIntW(L"Macro",L"Repeats",1,settings);if(repeats<1||repeats>9999)repeats=1;
    press_gap=GetPrivateProfileIntW(L"Macro",L"PressGapMs",0,settings);if(press_gap<0||press_gap>60000)press_gap=0;
    loop_gap=GetPrivateProfileIntW(L"Macro",L"LoopGapMs",1000,settings);if(loop_gap<0||loop_gap>3600000)loop_gap=1000;
}
void fl_macro_popup(void){
    if(mode!=M_IDLE)finish(L"已停止，可调整设置后继续重放。");
    if(!popup){
        WNDCLASSW wc={0};wc.hInstance=GetModuleHandleW(NULL);wc.lpfnWndProc=macro_proc;wc.lpszClassName=L"FlashLiteInputRecorder";wc.hbrBackground=fl_panel_brush();wc.hCursor=LoadCursor(NULL,IDC_ARROW);RegisterClassW(&wc);
        RECT r={0,0,480,302};DWORD style=WS_CAPTION|WS_SYSMENU|WS_POPUP|WS_CLIPCHILDREN;AdjustWindowRectEx(&r,style,FALSE,WS_EX_TOOLWINDOW|WS_EX_CONTROLPARENT);
        popup=CreateWindowExW(WS_EX_TOOLWINDOW|WS_EX_CONTROLPARENT,wc.lpszClassName,L"键鼠记忆 · 当前账号",style,0,0,r.right-r.left,r.bottom-r.top,owner,NULL,wc.hInstance,NULL);
        status_text=control(L"STATIC",L"",0,M_STATUS,20,16,440,50);
        control(L"STATIC",L"重放次数",0,0,20,78,235,25);count_edit=control(L"EDIT",L"",WS_TABSTOP|ES_NUMBER|ES_AUTOHSCROLL,M_COUNT,330,74,125,27);
        control(L"STATIC",L"最短按下间隔（毫秒）",0,0,20,117,290,25);press_edit=control(L"EDIT",L"",WS_TABSTOP|ES_NUMBER|ES_AUTOHSCROLL,M_PRESS_GAP,330,113,125,27);
        control(L"STATIC",L"每轮重放间隔（毫秒）",0,0,20,156,290,25);loop_edit=control(L"EDIT",L"",WS_TABSTOP|ES_NUMBER|ES_AUTOHSCROLL,M_LOOP_GAP,330,152,125,27);
        control(L"STATIC",L"按下间隔填 0：保持原始节奏。开始后准备 1.5 秒。\nF8 停止；切换账号、离开游戏或手动操作时停止重放。",0,0,20,195,440,46);
        record_button=control(L"BUTTON",L"重新录制",WS_TABSTOP|BS_OWNERDRAW,M_RECORD_BUTTON,20,252,103,32);
        play_button=control(L"BUTTON",L"开始重放",WS_TABSTOP|BS_OWNERDRAW,M_PLAY_BUTTON,132,252,103,32);
        stop_button=control(L"BUTTON",L"停止",WS_TABSTOP|BS_OWNERDRAW,M_STOP_BUTTON,244,252,103,32);
        clear_button=control(L"BUTTON",L"清空",WS_TABSTOP|BS_OWNERDRAW,M_CLEAR_BUTTON,356,252,103,32);
        wchar_t text[24];_snwprintf(text,24,L"%d",repeats);SetWindowTextW(count_edit,text);_snwprintf(text,24,L"%d",press_gap);SetWindowTextW(press_edit,text);_snwprintf(text,24,L"%d",loop_gap);SetWindowTextW(loop_edit,text);fl_modern_window(popup);
    }
    RECT parent,rect;GetWindowRect(owner,&parent);GetWindowRect(popup,&rect);refresh();
    SetWindowPos(popup,HWND_TOP,parent.left+(parent.right-parent.left-(rect.right-rect.left))/2,parent.top+100,0,0,SWP_NOSIZE|SWP_SHOWWINDOW);SetForegroundWindow(popup);SetFocus(count?play_button:record_button);
}
int fl_macro_dialog_message(MSG *message){return popup&&IsWindowVisible(popup)&&
    (message->hwnd==popup||IsChild(popup,message->hwnd))&&IsDialogMessageW(popup,message);}
void fl_macro_shutdown(void){
    finish(NULL);if(popup)DestroyWindow(popup);if(events){SecureZeroMemory(events,capacity*sizeof(*events));free(events);events=NULL;}
    SecureZeroMemory(record_keys,sizeof(record_keys));SecureZeroMemory(sent_key_events,sizeof(sent_key_events));
}
