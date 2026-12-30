#define UNICODE
#define _UNICODE
#define __USE_MINGW_ANSI_STDIO 1
#include "frame_log.h"
#include <stdio.h>
#include <wchar.h>

/* One host-side writer, bounded queue. No file I/O in PPAPI callbacks or the
   game UI thread. A slow disk drops diagnostics instead of blocking the game. */
typedef struct {
    wchar_t profile[MAX_PATH];DWORD pid;SYSTEMTIME utc;FLFrameRate rate;FLBrowserKeys keys;
    double speed;int quality,zoom,foreground;ULONGLONG dropped;
} FrameLog;
enum {QUEUE=64};
static FrameLog jobs[QUEUE];static unsigned head,tail,count;
static SRWLOCK lock=SRWLOCK_INIT;static HANDLE wake,worker;static int stopping;
static ULONGLONG dropped,last_sample,last_queued;static DWORD last_pid;
static void write_job(const FrameLog *job){
    wchar_t dir[MAX_PATH],path[MAX_PATH],old[MAX_PATH];
    if(wcslen(job->profile)>MAX_PATH-50)return;
    _snwprintf(dir,MAX_PATH,L"%ls\\diagnostics",job->profile);CreateDirectoryW(dir,NULL);
    _snwprintf(path,MAX_PATH,L"%ls\\frame-timing.jsonl",dir);
    WIN32_FILE_ATTRIBUTE_DATA attr;
    if(GetFileAttributesExW(path,GetFileExInfoStandard,&attr)&&(attr.nFileSizeHigh||attr.nFileSizeLow>=4*1024*1024)){
        _snwprintf(old,MAX_PATH,L"%ls.previous",path);if(!MoveFileExW(path,old,MOVEFILE_REPLACE_EXISTING))return;
    }
    FILE *f=_wfopen(path,L"ab");if(!f)return;
    const SYSTEMTIME *t=&job->utc;const FLFrameRate *r=&job->rate;
    fprintf(f,"{\"schema\":1,\"event\":\"frame_timing\",\"utc\":\"%04u-%02u-%02uT%02u:%02u:%02u.%03uZ\",\"host_pid\":%lu,\"pid\":%lu,\"tick_ms\":%llu,\"generation\":%ld,\"valid\":%s,\"mode\":%d,\"window_ms\":%.3f,\"fps\":%.3f",
        t->wYear,t->wMonth,t->wDay,t->wHour,t->wMinute,t->wSecond,t->wMilliseconds,
        GetCurrentProcessId(),job->pid,r->sampled_at,r->generation,r->valid?"true":"false",r->mode,r->window_ms,r->fps);
    fprintf(f,",\"speed\":%.2f,\"quality\":%d,\"zoom_percent\":%d,\"foreground\":%s,\"submissions\":%llu,\"errors\":%llu,\"pending\":%ld,\"pending_ms\":%.3f,\"log_dropped\":%llu",
        job->speed,job->quality,job->zoom,job->foreground?"true":"false",r->submissions,r->errors,r->pending,r->pending_ms,job->dropped);
    static const char *names[]={"before_submit","submit_to_complete","api_call","frame_interval"};
    for(int i=0;i<FL_FRAME_PHASES;i++){
        const FLFramePhase *p=&r->phase[i];
        fprintf(f,",\"%s\":{\"n\":%llu,\"mean_ms\":%.3f,\"p95_upper_ms\":%.3f,\"over_50ms\":%llu,\"over_100ms\":%llu}",
            names[i],p->samples,p->mean_ms,p->p95_upper_ms,p->over_50ms,p->over_100ms);
    }
    fprintf(f,",\"browser_escape_down\":%llu,\"browser_skill_down\":%llu,\"flash_input_hook\":%s,\"flash_escape_down\":%llu,\"flash_skill_down\":%llu,\"flash_escape_handled\":%llu,\"flash_skill_handled\":%llu,\"flash_focused\":%s,\"flash_focus_changes\":%llu}\n",
        job->keys.escape_down,job->keys.skill_down,r->keys.input_hook?"true":"false",r->keys.escape_down,r->keys.skill_down,
        r->keys.escape_handled,r->keys.skill_handled,r->keys.focused?"true":"false",r->keys.focus_changes);
    fclose(f);
}
static DWORD WINAPI writer(void *unused){
    (void)unused;
    for(;;){
        FrameLog job;int have=0,stop;
        AcquireSRWLockExclusive(&lock);stop=stopping;
        if(count){job=jobs[head];head=(head+1)%QUEUE;count--;have=1;}
        ReleaseSRWLockExclusive(&lock);
        if(have){write_job(&job);continue;}if(stop)return 0;WaitForSingleObject(wake,INFINITE);
    }
}
void fl_frame_log(const wchar_t *profile,DWORD pid,const FLFrameRate *rate,const FLBrowserKeys *keys,double speed,int quality,int zoom,int foreground){
    if(!pid||!rate->sampled_at||!profile||wcslen(profile)>=MAX_PATH||stopping)return;
    ULONGLONG now=GetTickCount64();if(pid==last_pid&&(rate->sampled_at==last_sample||now-last_queued<900))return;
    if(!worker){
        if(!wake)wake=CreateEventW(NULL,FALSE,FALSE,NULL);if(!wake)return;
        worker=CreateThread(NULL,0,writer,NULL,0,NULL);if(!worker)return;
        SetThreadPriority(worker,THREAD_PRIORITY_BELOW_NORMAL);
    }
    FrameLog job={0};wcscpy(job.profile,profile);job.pid=pid;job.rate=*rate;job.keys=*keys;
    job.speed=speed;job.quality=quality;job.zoom=zoom;job.foreground=foreground;GetSystemTime(&job.utc);
    AcquireSRWLockExclusive(&lock);
    if(count<QUEUE){job.dropped=dropped;jobs[tail]=job;tail=(tail+1)%QUEUE;count++;}else dropped++;
    ReleaseSRWLockExclusive(&lock);last_sample=rate->sampled_at;last_pid=pid;last_queued=now;SetEvent(wake);
}
void fl_frame_log_stop(void){
    AcquireSRWLockExclusive(&lock);stopping=1;ReleaseSRWLockExclusive(&lock);
    if(worker){SetEvent(wake);if(WaitForSingleObject(worker,2000)==WAIT_OBJECT_0){CloseHandle(worker);CloseHandle(wake);worker=wake=NULL;}}
    else if(wake){CloseHandle(wake);wake=NULL;}
}
