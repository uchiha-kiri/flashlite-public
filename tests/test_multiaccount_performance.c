#define UNICODE
#define _UNICODE
#include "../src/performance.h"
#include "../src/speed.h"
#include <stdio.h>
#include <math.h>
#include <stdlib.h>

#define CHECK(condition) do{if(!(condition)){fprintf(stderr,"FAIL line %d: %s (win32=%lu)\n",__LINE__,#condition,GetLastError());goto fail;}}while(0)
static int sizes,texts;
static LRESULT CALLBACK probe_window(HWND w,UINT m,WPARAM a,LPARAM b){
    if(m==WM_SIZE)sizes++;if(m==WM_SETTEXT)texts++;
    return DefWindowProcW(w,m,a,b);
}
static int wait_hooks(int wanted,DWORD timeout){
    ULONGLONG start=GetTickCount64();
    do{DWORD pid=0;LONG hooks=0;speed_plugin_status(&pid,&hooks);if((hooks>0)==wanted)return 1;Sleep(20);}while(GetTickCount64()-start<timeout);
    return 0;
}
int main(int argc,char **argv){
    if(argc>1&&!strcmp(argv[1],"--child")){Sleep(15000);return 0;}
    HANDLE jobs[5]={0};PROCESS_INFORMATION processes[5]={0};HMODULE fixture=NULL;
    HWND parent=NULL,child=NULL;int passed=0;wchar_t exe[MAX_PATH],command[600],session[80];
    GetModuleFileNameW(NULL,exe,MAX_PATH);
    for(int i=0;i<5;i++){
        jobs[i]=CreateJobObjectW(NULL,NULL);CHECK(jobs[i]);
        JOBOBJECT_EXTENDED_LIMIT_INFORMATION limits={0};limits.BasicLimitInformation.LimitFlags=JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE;
        CHECK(SetInformationJobObject(jobs[i],JobObjectExtendedLimitInformation,&limits,sizeof(limits)));
        CHECK(fl_account_priority(jobs[i],i==0));
        _snwprintf(command,599,L"\"%ls\" --child",exe);STARTUPINFOW startup={sizeof(startup)};
        CHECK(CreateProcessW(exe,command,NULL,NULL,FALSE,CREATE_SUSPENDED|CREATE_NO_WINDOW,NULL,NULL,&startup,&processes[i]));
        CHECK(AssignProcessToJobObject(jobs[i],processes[i].hProcess));ResumeThread(processes[i].hThread);
    }
    for(int selected=0;selected<5;selected++){
        for(int i=0;i<5;i++)CHECK(fl_account_priority(jobs[i],i==selected));
        for(int i=0;i<5;i++){
            CHECK(GetPriorityClass(processes[i].hProcess)==(i==selected?NORMAL_PRIORITY_CLASS:BELOW_NORMAL_PRIORITY_CLASS));
            JOBOBJECT_EXTENDED_LIMIT_INFORMATION limits={0};
            CHECK(QueryInformationJobObject(jobs[i],JobObjectExtendedLimitInformation,&limits,sizeof(limits),NULL));
            CHECK(limits.BasicLimitInformation.LimitFlags==(JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE|JOB_OBJECT_LIMIT_PRIORITY_CLASS));
        }
    }
    WNDCLASSW wc={0};wc.lpfnWndProc=probe_window;wc.hInstance=GetModuleHandleW(NULL);wc.lpszClassName=L"FlashLitePerformanceTest";
    CHECK(RegisterClassW(&wc));parent=CreateWindowW(wc.lpszClassName,L"",WS_POPUP,0,0,800,600,NULL,NULL,wc.hInstance,NULL);CHECK(parent);
    child=CreateWindowW(wc.lpszClassName,L"",WS_CHILD,0,0,100,100,parent,NULL,wc.hInstance,NULL);CHECK(child);
    fl_place_account_view(child,800,600,1);int previous_sizes=sizes;
    for(int i=0;i<100;i++)fl_place_account_view(child,800,600,1);
    CHECK(sizes==previous_sizes);
    fl_place_account_view(child,1200,900,0);RECT r;GetClientRect(child,&r);CHECK(r.right==800&&r.bottom==600);
    fl_place_account_view(child,1200,900,1);GetClientRect(child,&r);CHECK(r.right==1200&&r.bottom==900);
    fl_set_text_changed(child,L"same");int previous_texts=texts;for(int i=0;i<100;i++)fl_set_text_changed(child,L"same");CHECK(texts==previous_texts);
    _snwprintf(session,79,L"perf-test-%lu",GetCurrentProcessId());CHECK(speed_create(session));speed_start_plugin_worker();
    CHECK(argc>1);wchar_t fixture_path[MAX_PATH];MultiByteToWideChar(CP_UTF8,0,argv[1],-1,fixture_path,MAX_PATH);
    fixture=LoadLibraryW(fixture_path);CHECK(fixture);CHECK(wait_hooks(1,2500));
    typedef void (*ReadClocks)(LONGLONG*,ULONGLONG*,DWORD*,DWORD*);
    ReadClocks clocks=(ReadClocks)GetProcAddress(fixture,"fixture_clocks");CHECK(clocks);
    LARGE_INTEGER frequency;QueryPerformanceFrequency(&frequency);
    printf("{\"clock_ratios\":[");
    for(int i=0;i<FL_SPEED_COUNT;i++){
        LONGLONG q1,q2;ULONGLONG t1,t2;DWORD g1,g2,m1,m2;LARGE_INTEGER real1,real2;
        speed_set(fl_speed_presets[i]); /* No wait for the worker's 1 s repair loop. */
        QueryPerformanceCounter(&real1);clocks(&q1,&t1,&g1,&m1);Sleep(180);clocks(&q2,&t2,&g2,&m2);QueryPerformanceCounter(&real2);
        double seconds=(double)(real2.QuadPart-real1.QuadPart)/frequency.QuadPart;
        double ratio=(double)(q2-q1)/(real2.QuadPart-real1.QuadPart),wanted=fl_speed_presets[i];
        CHECK(fabs(ratio-wanted)<wanted*.04+.03);
        CHECK(fabs((t2-t1)/1000.0/seconds-wanted)<wanted*.04+.08);
        CHECK(fabs((DWORD)(g2-g1)/1000.0/seconds-wanted)<wanted*.04+.08);
        CHECK(fabs((DWORD)(m2-m1)/1000.0/seconds-wanted)<wanted*.04+.08);
        printf("%s%.5f",i?",":"",ratio);
    }
    FreeLibrary(fixture);fixture=NULL;CHECK(wait_hooks(0,2500));
    fixture=LoadLibraryW(fixture_path);CHECK(fixture);CHECK(wait_hooks(1,2500));
    printf("],\"five_account_priority_switch\":true,\"hidden_resize_deferred\":true,\"unchanged_ui_skipped\":true,\"clock_reload\":true,\"passed\":true}\n");passed=1;
fail:
    speed_close();if(fixture)FreeLibrary(fixture);if(child)DestroyWindow(child);if(parent)DestroyWindow(parent);
    for(int i=0;i<5;i++){
        if(jobs[i])CloseHandle(jobs[i]);
        if(processes[i].hThread)CloseHandle(processes[i].hThread);
        if(processes[i].hProcess){WaitForSingleObject(processes[i].hProcess,2000);CloseHandle(processes[i].hProcess);}
    }
    return passed?0:1;
}
