/* Exercise Win32 timers on a hidden fixture. Never register raw input, global
   hotkeys, inject input or alter the user's foreground window. */
#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <assert.h>
static HWND fixture;
static int fail_timer,fail_input,input_open,hotkey_open,sent_count;
static UINT_PTR test_set_timer(HWND window,UINT_PTR id,UINT delay,TIMERPROC cb){
    return fail_timer?0:SetTimer(window,id,delay,cb);
}
static BOOL test_raw(PCRAWINPUTDEVICE dev,UINT n,UINT size){
    assert(n==2&&size==sizeof(*dev));
    if(dev[0].dwFlags&RIDEV_REMOVE){assert(input_open);input_open=0;return TRUE;}
    if(fail_input)return FALSE;
    input_open=1;return TRUE;
}
static BOOL test_hotkey(HWND w,int id,UINT flags,UINT key){hotkey_open=1;return TRUE;}
static BOOL test_unhotkey(HWND w,int id){assert(hotkey_open);hotkey_open=0;return TRUE;}
static BOOL test_gui(DWORD t,PGUITHREADINFO i){i->hwndFocus=fixture;return TRUE;}
static UINT test_send(UINT count,INPUT *inputs,int size){sent_count+=count;return count;}
#define SetTimer test_set_timer
#define RegisterRawInputDevices test_raw
#define RegisterHotKey test_hotkey
#define UnregisterHotKey test_unhotkey
#define GetForegroundWindow() fixture
#define SetForegroundWindow(w) TRUE
#define GetGUIThreadInfo test_gui
#define IsWindowVisible(w) ((w)==fixture)
#define GetAsyncKeyState(vk) 0
#define SendInput test_send
#include "../src/input_macro.c"

static HWND game(void){return fixture;}
HBRUSH fl_panel_brush(void){return NULL;}
void fl_paint_button(const DRAWITEMSTRUCT *i,HFONT font,int accent){}
void fl_modern_window(HWND w){}
static int count_ticks(DWORD ms){
    ULONGLONG end=GetTickCount64()+ms;int ticks=0;
    while(GetTickCount64()<end){MSG m;
        while(PeekMessageW(&m,fixture,WM_TIMER,WM_TIMER,PM_REMOVE)){
            if(m.wParam==MACRO_TICK_TIMER)ticks++;
            DispatchMessageW(&m);
        }
        Sleep(1);
    }return ticks;
}
static void idle(void){assert(mode==M_IDLE&&!input_open&&!hotkey_open&&!tick_timer&&count_ticks(40)==0);}
int main(void){
    fixture=CreateWindowExW(0,L"STATIC",L"",WS_POPUP,0,0,320,200,NULL,NULL,GetModuleHandleW(NULL),NULL);assert(fixture);
    owner=fixture;selected_target=game;idle();
    fail_timer=1;start(0);idle();fail_timer=0;
    fail_input=1;start(0);idle();fail_input=0;
    start(0);assert(mode==M_ARM_RECORD&&tick_timer&&input_open&&hotkey_open);
    int ticks=count_ticks(120);assert(ticks>0);
    fl_macro_hotkey(MACRO_STOP_HOTKEY);idle();
    start(0);armed_at=0;fl_macro_tick();assert(mode==M_RECORD);fl_macro_cancel();idle();
    start(0);mode=M_PLAY;round_number=repeats=1;events=calloc(1,sizeof(*events));assert(events);
    capacity=count=1;position=0;events[0].kind=E_KEY;events[0].vk='A';due=0;
    fl_macro_tick();assert(sent_count==1);idle();
    start(0);fl_macro_shutdown();idle();assert(!events);
    DestroyWindow(fixture);
    printf("macro timer: %d active callbacks in 120ms; idle, setup failures, F8, cancel, completion and shutdown passed\n",ticks);
    return 0;
}
