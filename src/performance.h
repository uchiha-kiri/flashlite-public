#ifndef FLASHLITE_PERFORMANCE_H
#define FLASHLITE_PERFORMANCE_H
#include <windows.h>
#include <wchar.h>

/* These intervals govern host housekeeping, never Flash's clock or frames. */
static inline int fl_poll_due(ULONGLONG now,ULONGLONG *last,DWORD interval){
    if(*last&&now-*last<interval)return 0;
    *last=now;return 1;
}
static inline DWORD fl_virtual_scan_interval(int background,int pressure){
    return pressure?1000:background?30000:15000;
}
static inline int fl_set_text_changed(HWND window,const wchar_t *text){
    if(!window)return 0;
    wchar_t previous[4096];int length=GetWindowTextLengthW(window);
    if(length<4096&&length==(int)wcslen(text)){
        GetWindowTextW(window,previous,4096);if(!wcscmp(previous,text))return 0;
    }
    return SetWindowTextW(window,text)!=0;
}
static inline int fl_account_priority(HANDLE job,int active){
    if(!job)return 0;
    JOBOBJECT_EXTENDED_LIMIT_INFORMATION limits={0};
    if(!QueryInformationJobObject(job,JobObjectExtendedLimitInformation,&limits,sizeof(limits),NULL))return 0;
    /* Keep kill-on-close and any existing limits. No CPU cap, affinity, memory
       trimming, process suspension, or changes to virtual time. */
    limits.BasicLimitInformation.LimitFlags|=JOB_OBJECT_LIMIT_PRIORITY_CLASS;
    limits.BasicLimitInformation.PriorityClass=active?NORMAL_PRIORITY_CLASS:BELOW_NORMAL_PRIORITY_CLASS;
    return SetInformationJobObject(job,JobObjectExtendedLimitInformation,&limits,sizeof(limits))!=0;
}
static inline void fl_place_account_view(HWND window,int width,int height,int visible){
    int shown=(GetWindowLongPtrW(window,GWL_STYLE)&WS_VISIBLE)!=0;
    if(!visible){if(shown)ShowWindow(window,SW_HIDE);return;}
    RECT r;GetClientRect(window,&r);
    if(r.right!=width||r.bottom!=height)MoveWindow(window,0,0,width,height,TRUE);
    if(!shown)ShowWindow(window,SW_SHOW);
}
#endif
