#define UNICODE
#define _UNICODE
#define WIN32_LEAN_AND_MEAN
#include "core_audio.h"
#include "player_tools.h"
#include "shell.h"
#include "shared_engine.h"
#include <tlhelp32.h>
#include <commctrl.h>
#include <stdio.h>
#include <stdlib.h>
#include <wchar.h>
#include <math.h>

HRESULT fl_audio_sessions(FLAudioVisitor visit,void *context){
    FLEnumerator *enumerator=NULL;FLDevices *devices=NULL;
    HRESULT result=CoCreateInstance(&FL_CLSID_DEVICE,NULL,CLSCTX_INPROC_SERVER,&FL_IID_ENUMERATOR,(void**)&enumerator);
    if(FAILED(result))return result;
    result=enumerator->v->endpoints(enumerator,0,1,(void**)&devices); /* render, active */
    if(SUCCEEDED(result)){
        UINT count=0;result=devices->v->count(devices,&count);
        for(UINT d=0;d<count;d++){
            FLDevice *device=NULL;FLManager *manager=NULL;FLSessions *sessions=NULL;
            if(FAILED(devices->v->item(devices,d,(void**)&device)))continue;
            HRESULT hr=device->v->activate(device,&FL_IID_MANAGER,CLSCTX_ALL,NULL,(void**)&manager);
            if(SUCCEEDED(hr)){
                hr=manager->v->sessions(manager,(void**)&sessions);
                if(SUCCEEDED(hr)){
                    int total=0;sessions->v->count(sessions,&total);
                    for(int i=0;i<total;i++){
                        FLSession *base=NULL,*session=NULL;FLVolume *volume=NULL;DWORD pid=0;
                        if(FAILED(sessions->v->item(sessions,i,(void**)&base)))continue;
                        if(SUCCEEDED(base->v->query(base,&FL_IID_SESSION,(void**)&session))){
                            if(SUCCEEDED(session->v->pid(session,&pid))&&pid&&SUCCEEDED(session->v->query(session,&FL_IID_VOLUME,(void**)&volume))){
                                visit(pid,volume,context);volume->v->release(volume);
                            }session->v->release(session);
                        }base->v->release(base);
                    }sessions->v->release(sessions);
                }manager->v->release(manager);
            }device->v->release(device);
        }devices->v->release(devices);
    }enumerator->v->release(enumerator);return result;
}
static volatile LONG shared_audio,allow_web_audio;
typedef struct {DWORD pid,parent;} ProcessLink;
typedef struct {DWORD root,active;ProcessLink *links;int count,percent,muted,applied;} AudioApply;
static void apply_session(DWORD pid,FLVolume *volume,void *context){
    AudioApply *a=context;DWORD current=pid;int active=0;
    /* Snapshot ancestry ties sessions to this shell, including newly opened
       account/Flash/CEF audio children, without touching another application. */
    for(int depth=0;current&&depth<64;depth++){
        if(a->active&&current==a->active)active=1;
        if(current==a->root){
            float desired=a->percent/100.0f,current_volume=-1;BOOL mute=FALSE,wanted_mute=a->muted||!active;
            if(InterlockedCompareExchange(&shared_audio,0,0))wanted_mute=a->muted||(fl_shared_is_plugin(pid)?pid!=a->active:!InterlockedCompareExchange(&allow_web_audio,0,0));
            HRESULT first=volume->v->get_volume(volume,&current_volume);
            if(FAILED(first)||fabsf(current_volume-desired)>.0001f)first=volume->v->set_volume(volume,desired,NULL);
            HRESULT second=volume->v->get_mute(volume,&mute);
            if(FAILED(second)||mute!=wanted_mute)second=volume->v->set_mute(volume,wanted_mute,NULL);
            if(SUCCEEDED(first)&&SUCCEEDED(second))a->applied++;return;
        }
        DWORD parent=0;for(int i=0;i<a->count;i++)if(a->links[i].pid==current){parent=a->links[i].parent;break;}
        if(parent==current)break;current=parent;
    }
}
int fl_audio_apply(DWORD root,DWORD active_account,int percent,int muted){
    if(!root||percent<0||percent>100)return -1;
    HANDLE snapshot=CreateToolhelp32Snapshot(TH32CS_SNAPPROCESS,0);if(snapshot==INVALID_HANDLE_VALUE)return -1;
    AudioApply apply={0};apply.root=root;apply.active=active_account;apply.percent=percent;apply.muted=!!muted;
    int capacity=512;apply.links=malloc(capacity*sizeof(ProcessLink));if(!apply.links){CloseHandle(snapshot);return -1;}
    PROCESSENTRY32W entry={sizeof(entry)};
    if(Process32FirstW(snapshot,&entry))do{
        if(apply.count==capacity){capacity*=2;ProcessLink *more=realloc(apply.links,capacity*sizeof(ProcessLink));if(!more){free(apply.links);CloseHandle(snapshot);return -1;}apply.links=more;}
        apply.links[apply.count++]=(ProcessLink){entry.th32ProcessID,entry.th32ParentProcessID};
    }while(Process32NextW(snapshot,&entry));CloseHandle(snapshot);
    HRESULT result=fl_audio_sessions(apply_session,&apply);free(apply.links);return FAILED(result)?-1:apply.applied;
}

static HANDLE audio_thread,audio_wake;
static volatile LONG audio_stop,audio_value=100,audio_result,audio_account;
static HWND audio_owner,audio_window,audio_slider,audio_text,audio_mute;
static HFONT audio_font;static wchar_t audio_settings[MAX_PATH];
static DWORD WINAPI audio_worker(void *unused){
    (void)unused;HRESULT hr=CoInitializeEx(NULL,COINIT_MULTITHREADED);
    if(FAILED(hr)){InterlockedExchange(&audio_result,-1);return 0;}
    while(!InterlockedCompareExchange(&audio_stop,0,0)){
        LONG value=InterlockedCompareExchange(&audio_value,0,0);
        DWORD active=(DWORD)InterlockedCompareExchange(&audio_account,0,0);
        InterlockedExchange(&audio_result,fl_audio_apply(GetCurrentProcessId(),active,value&255,(value>>8)&1));
        /* User volume/account changes wake immediately. This slower fallback
           only discovers new sessions; CEF mutes background pages separately. */
        WaitForSingleObject(audio_wake,2000);
    }CoUninitialize();return 0;
}
void fl_audio_select(DWORD account_pid){
    if((DWORD)InterlockedExchange(&audio_account,(LONG)account_pid)!=account_pid&&audio_wake)SetEvent(audio_wake);
}
void fl_audio_select_shared(DWORD plugin_pid,int audible){
    InterlockedExchange(&shared_audio,1);
    if(InterlockedExchange(&allow_web_audio,!!audible)!=!!audible&&audio_wake)SetEvent(audio_wake);
    fl_audio_select(plugin_pid);
}
static void audio_save(void){
    LONG value=InterlockedCompareExchange(&audio_value,0,0);wchar_t text[20];
    _snwprintf(text,20,L"%ld",value&255);WritePrivateProfileStringW(L"Audio",L"Volume",text,audio_settings);
    WritePrivateProfileStringW(L"Audio",L"Muted",value&256?L"1":L"0",audio_settings);
}
void fl_audio_label(wchar_t text[32]){
    LONG value=InterlockedCompareExchange(&audio_value,0,0);
    if((value&256)||!(value&255))wcscpy(text,L"已静音");else _snwprintf(text,31,L"音量 %ld",value&255);
}
static void audio_refresh(void){
    LONG value=InterlockedCompareExchange(&audio_value,0,0);wchar_t text[80];
    _snwprintf(text,80,L"当前标签页   %ld%%%ls",value&255,value&256?L" · 静音":L"");SetWindowTextW(audio_text,text);
    SendMessageW(audio_slider,TBM_SETPOS,TRUE,value&255);SetWindowTextW(audio_mute,(value&256)||!(value&255)?L"取消静音":L"静音");
}
static LRESULT CALLBACK audio_proc(HWND hwnd,UINT msg,WPARAM wp,LPARAM lp){
    switch(msg){
    case WM_HSCROLL:
        if((HWND)lp==audio_slider){InterlockedExchange(&audio_value,(LONG)SendMessageW(audio_slider,TBM_GETPOS,0,0));SetEvent(audio_wake);audio_refresh();if(LOWORD(wp)==TB_ENDTRACK)audio_save();}return 0;
    case WM_COMMAND:
        if(LOWORD(wp)==3){LONG value=InterlockedCompareExchange(&audio_value,0,0);if((value&256)||!(value&255))value=(value&255)?(value&255):50;else value|=256;InterlockedExchange(&audio_value,value);SetEvent(audio_wake);audio_refresh();audio_save();}return 0;
    case WM_ACTIVATE:if(LOWORD(wp)==WA_INACTIVE){audio_save();ShowWindow(hwnd,SW_HIDE);}return 0;
    case WM_CLOSE:audio_save();ShowWindow(hwnd,SW_HIDE);return 0;
    case WM_CTLCOLORSTATIC:SetBkColor((HDC)wp,RGB(247,249,252));SetTextColor((HDC)wp,RGB(70,84,105));return (LRESULT)fl_panel_brush();
    case WM_DRAWITEM:fl_paint_button((void*)lp,audio_font,0);return TRUE;
    }return DefWindowProcW(hwnd,msg,wp,lp);
}
void fl_audio_init(HWND owner,HFONT font,const wchar_t *settings){
    audio_owner=owner;audio_font=font;lstrcpynW(audio_settings,settings,MAX_PATH);
    int value=GetPrivateProfileIntW(L"Audio",L"Volume",100,settings);if(value<0||value>100)value=100;
    audio_value=value|(GetPrivateProfileIntW(L"Audio",L"Muted",0,settings)?256:0);
    audio_wake=CreateEventW(NULL,FALSE,FALSE,NULL);if(audio_wake)audio_thread=CreateThread(NULL,0,audio_worker,NULL,0,NULL);
}
void fl_audio_popup(HWND anchor){
    if(audio_window&&IsWindowVisible(audio_window)){audio_save();ShowWindow(audio_window,SW_HIDE);return;}
    if(!audio_window){
        WNDCLASSW wc={0};wc.hInstance=GetModuleHandleW(NULL);wc.lpfnWndProc=audio_proc;wc.lpszClassName=L"FlashLiteGlobalAudio";wc.hCursor=LoadCursor(NULL,IDC_ARROW);wc.hbrBackground=fl_panel_brush();RegisterClassW(&wc);
        audio_window=CreateWindowExW(WS_EX_TOOLWINDOW|WS_EX_CONTROLPARENT,wc.lpszClassName,L"全局音量",WS_POPUP|WS_BORDER|WS_CLIPCHILDREN,0,0,300,126,audio_owner,NULL,wc.hInstance,NULL);
        audio_text=CreateWindowW(L"STATIC",L"",WS_CHILD|WS_VISIBLE,16,14,268,24,audio_window,(HMENU)1,wc.hInstance,NULL);
        audio_slider=CreateWindowW(TRACKBAR_CLASSW,L"全部账号音量",WS_CHILD|WS_VISIBLE|WS_TABSTOP|TBS_HORZ|TBS_NOTICKS,12,42,276,30,audio_window,(HMENU)2,wc.hInstance,NULL);
        audio_mute=CreateWindowW(L"BUTTON",L"静音",WS_CHILD|WS_VISIBLE|WS_TABSTOP|BS_OWNERDRAW,16,82,95,30,audio_window,(HMENU)3,wc.hInstance,NULL);
        HWND note=CreateWindowW(L"STATIC",L"切换标签页，声音跟随",WS_CHILD|WS_VISIBLE,126,88,170,24,audio_window,NULL,wc.hInstance,NULL);
        HWND controls[]={audio_text,audio_slider,audio_mute,note};for(int i=0;i<4;i++)SendMessageW(controls[i],WM_SETFONT,(WPARAM)audio_font,TRUE);
        SendMessageW(audio_slider,TBM_SETRANGE,TRUE,MAKELONG(0,100));SendMessageW(audio_slider,TBM_SETPAGESIZE,0,10);fl_modern_window(audio_window);
    }
    RECT rect;GetWindowRect(anchor,&rect);MONITORINFO mi={sizeof(mi)};GetMonitorInfoW(MonitorFromWindow(anchor,MONITOR_DEFAULTTONEAREST),&mi);
    int x=rect.right-300,y=rect.bottom+5;if(x<mi.rcWork.left)x=mi.rcWork.left;if(y+126>mi.rcWork.bottom)y=rect.top-131;
    audio_refresh();SetWindowPos(audio_window,HWND_TOP,x,y,300,126,SWP_SHOWWINDOW);SetForegroundWindow(audio_window);SetFocus(audio_slider);
}
int fl_audio_dialog_message(MSG *message){return audio_window&&IsWindowVisible(audio_window)&&
    (message->hwnd==audio_window||IsChild(audio_window,message->hwnd))&&IsDialogMessageW(audio_window,message);}
void fl_audio_shutdown(void){
    audio_save();if(audio_window)DestroyWindow(audio_window);
    InterlockedExchange(&audio_stop,1);if(audio_wake)SetEvent(audio_wake);
    if(audio_thread){if(WaitForSingleObject(audio_thread,2000)==WAIT_OBJECT_0){CloseHandle(audio_thread);if(audio_wake)CloseHandle(audio_wake);}}
    else if(audio_wake)CloseHandle(audio_wake);
}
