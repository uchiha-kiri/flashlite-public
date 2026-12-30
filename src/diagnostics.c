#define UNICODE
#define _UNICODE
#define WIN32_LEAN_AND_MEAN
#define __USE_MINGW_ANSI_STDIO 1
#include "diagnostics.h"
#include "compat.h"
#include <psapi.h>
#include <objbase.h>
#include <shellapi.h>
#include <commdlg.h>
#include "shell.h"

#include "memory_policy.h"
#include "flash_gc.h"
#include "performance.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <wchar.h>

/* Metadata only. Never record URLs, page text, credentials or process memory.
   The account UI thread owns this monitor; retain the handle until exit so
   Windows cannot recycle the observed PID before we read its exit status. */





























#define DIAGNOSTIC_BUILD "x64-shared-timed-activities-20261101"
#define MIB (1024ULL*1024)



#include "account_state.h"
typedef struct {
    wchar_t directory[MAX_PATH],logfile[MAX_PATH];
    char flash_version[64],cef_version[64];
    HANDLE process;
    DWORD observed_pid;
    LONG hook_count;
    double factor;
    int memory_valid,ended;
    ULONGLONG sampled_at,written_at,private_bytes,working_set,peak_working_set;
    ULONGLONG free_virtual,largest_free;
    ULONGLONG address_space,previous_private,pressure_at,pressure_written_at;
    int memory_pressure;
    ULONGLONG released_at;
    FLMemoryPolicyStatus recorded_policy;
    ULONGLONG process_observed_at,peak_private;
    ULONGLONG committed_private,committed_mapped,committed_image,reserved_virtual;
    int virtual_scan_complete;
    int account_background;
    ULONGLONG virtual_sampled_at,virtual_attempt_at,virtual_scan_ms;
    DWORD virtual_regions;
    ULONGLONG system_sampled_at,physical_total,physical_available,commit_total,commit_limit;
    int physical_valid,commit_valid;
    ULONGLONG content_epoch,content_changed_at,content_baseline_at,content_baseline_private;
    int content_browser_id,content_detail;
    const char *content_event;
    struct {int browser_id,requested_percent,width,height;UINT dpi;double factor;} display_state;
    LONG gc_recorded_completed;
    ULONGLONG gc_requested_at,gc_observe_at,gc_private_before;
    ULONGLONG gc_used_before,gc_used_before_tick;
    DWORD gc_private_pid;
} AccountLocal;
static AccountLocal *account_state(void){
    static const AccountLocal defaults={.flash_version="unknown",.cef_version="unknown",.factor=1,.content_event="none"};
    static __thread FLAccountState *cached_owner;static __thread AccountLocal *cached;
    FLAccountState *owner=fl_state_current();
    if(owner!=cached_owner||!cached){cached=fl_state_part(FL_STATE_DIAGNOSTICS,sizeof(*cached),&defaults);cached_owner=owner;}
    return cached;
}

static FILE *append_log(const wchar_t *path){
    WIN32_FILE_ATTRIBUTE_DATA attr;wchar_t old[MAX_PATH];
    const wchar_t *name=wcsrchr(path,L'\\');
    DWORD limit=(name&&!wcscmp(name+1,L"events.jsonl")?4:1)*1024*1024;
    if(GetFileAttributesExW(path,GetFileExInfoStandard,&attr)&&(attr.nFileSizeHigh||attr.nFileSizeLow>=limit)){
        _snwprintf(old,MAX_PATH-1,L"%ls.previous",path);old[MAX_PATH-1]=0;
        MoveFileExW(path,old,MOVEFILE_REPLACE_EXISTING);
    }
    return _wfopen(path,L"ab");
}
static void prefix(FILE *f,const char *event){
    SYSTEMTIME t;GetSystemTime(&t);
    fprintf(f,"{\"schema\":1,\"utc\":\"%04u-%02u-%02uT%02u:%02u:%02u.%03uZ\",\"event\":\"%s\",\"host_pid\":%lu",
        t.wYear,t.wMonth,t.wDay,t.wHour,t.wMinute,t.wSecond,t.wMilliseconds,event,GetCurrentProcessId());
    fprintf(f,",\"tick_ms\":%llu",GetTickCount64());
}
void fl_diagnostics_window_event(const wchar_t *profile,DWORD pid,HWND window,DWORD event,DWORD event_time){
    /* Only the shell's own account jobs reach here. Do not log window titles,
       page contents, URLs or unrelated applications. Show/hide captures brief
       native dialogs that cannot be identified by browser popup callbacks. */
    wchar_t dir[MAX_PATH],path[MAX_PATH],wide[128]=L"";char name[128];
    _snwprintf(dir,MAX_PATH-1,L"%ls\\diagnostics",profile);dir[MAX_PATH-1]=0;
    if(!CreateDirectoryW(dir,NULL)&&GetLastError()!=ERROR_ALREADY_EXISTS)return;
    _snwprintf(path,MAX_PATH-1,L"%ls\\window-events.jsonl",dir);path[MAX_PATH-1]=0;
    GetClassNameW(window,wide,128);int i;
    for(i=0;wide[i]&&i<127;i++)name[i]=(wide[i]>=32&&wide[i]<=126&&wide[i]!='"'&&wide[i]!='\\')?(char)wide[i]:'?';name[i]=0;
    RECT rect={0};GetWindowRect(window,&rect);
    FILE *f=append_log(path);if(!f)return;
    prefix(f,event==EVENT_OBJECT_SHOW?"native_window_show":"native_window_hide");
    fprintf(f,",\"pid\":%lu,\"hwnd\":%llu,\"event_tick_ms\":%lu,\"class\":\"%s\",\"style\":%lu,\"ex_style\":%lu,\"width\":%ld,\"height\":%ld}\n",
        pid,(unsigned long long)(UINT_PTR)window,event_time,name,(DWORD)GetWindowLongW(window,GWL_STYLE),
        (DWORD)GetWindowLongW(window,GWL_EXSTYLE),rect.right-rect.left,rect.bottom-rect.top);
    fclose(f);
}
static void record(const char *event,DWORD code,DWORD error,int expected){
    if(!*(account_state()->logfile))return;FILE *f=append_log((account_state()->logfile));if(!f)return;
    prefix(f,event);
    FLMemoryPolicyStatus policy;fl_memory_policy_snapshot(&policy);
    fprintf(f,",\"soft_heap_requested_mib\":%lu,\"soft_heap_environment_mib\":%lu,\"soft_heap_config_result\":%lu,\"soft_heap_config_error\":%lu,\"soft_heap_plugin_pid\":%lu",policy.requested_mib,policy.environment_mib,policy.result,policy.error,policy.plugin_pid);
    fprintf(f,",\"flash_version\":\"%s\",\"cef_version\":\"%s\",\"build\":\"%s\"",(account_state()->flash_version),(account_state()->cef_version),DIAGNOSTIC_BUILD);
    ULONGLONG now=GetTickCount64();
    fprintf(f,",\"account_background\":%s,\"virtual_sample_age_ms\":%llu,\"virtual_scan_ms\":%llu,\"virtual_regions\":%lu",
        (account_state()->account_background)?"true":"false",(account_state()->virtual_sampled_at)?now-(account_state()->virtual_sampled_at):0,(account_state()->virtual_scan_ms),(account_state()->virtual_regions));
    FLGCStatus gc;fl_gc_snapshot(&gc);
    fprintf(f,",\"manual_gc_state\":%ld,\"manual_gc_connections\":%ld,\"manual_gc_batches\":%ld,\"manual_gc_commands_sent\":%ld,\"manual_gc_send_error\":%ld,\"manual_gc_request_age_ms\":%llu,\"manual_gc_before_private_bytes\":%llu",
        gc.state,gc.clients,gc.completed,gc.sent,gc.error,(account_state()->gc_requested_at)?now-(account_state()->gc_requested_at):0,(account_state()->gc_private_before));
    fprintf(f,",\"telemetry_gc_collect_events\":%ld,\"manual_gc_collect_baseline\":%ld,\"telemetry_parser_errors\":%ld,\"manual_gc_request_id\":%ld,\"manual_gc_replies\":%ld,\"manual_gc_rejections\":%ld,\"telemetry_used_bytes\":%llu,\"telemetry_total_bytes\":%llu,\"telemetry_used_valid\":%s,\"telemetry_total_valid\":%s,\"manual_gc_before_telemetry_used_bytes\":%llu",
        gc.collections,gc.collections_before,gc.parser_errors,gc.request_id,gc.replies,gc.rejections,gc.used_bytes,gc.total_bytes,
        gc.used_tick&&now-gc.used_tick<=5000?"true":"false",gc.total_tick&&now-gc.total_tick<=5000?"true":"false",(account_state()->gc_used_before));
    fprintf(f,",\"process_observed_age_ms\":%llu,\"peak_observed_private_bytes\":%llu,\"virtual_scan_complete\":%s,\"committed_private_regions_bytes\":%llu,\"committed_mapped_regions_bytes\":%llu,\"committed_image_regions_bytes\":%llu,\"reserved_virtual_bytes\":%llu",
        (account_state()->process_observed_at)?now-(account_state()->process_observed_at):0,(account_state()->peak_private),(account_state()->virtual_scan_complete)?"true":"false",(account_state()->committed_private),(account_state()->committed_mapped),(account_state()->committed_image),(account_state()->reserved_virtual));
    fprintf(f,",\"physical_sample_valid\":%s,\"system_commit_sample_valid\":%s,\"system_sample_age_ms\":%llu,\"physical_total_bytes\":%llu,\"physical_available_bytes\":%llu,\"system_commit_bytes\":%llu,\"system_commit_limit_bytes\":%llu",
        (account_state()->physical_valid)?"true":"false",(account_state()->commit_valid)?"true":"false",(account_state()->system_sampled_at)?now-(account_state()->system_sampled_at):0,(account_state()->physical_total),(account_state()->physical_available),(account_state()->commit_total),(account_state()->commit_limit));
    fprintf(f,",\"content_epoch\":%llu,\"last_content_event\":\"%s\",\"content_browser_id\":%d,\"content_detail\":%d,\"content_event_age_ms\":%llu,\"content_baseline_private_bytes\":%llu,\"content_baseline_age_ms\":%llu,\"recent_content_change\":%s",
        (account_state()->content_epoch),(account_state()->content_event),(account_state()->content_browser_id),(account_state()->content_detail),(account_state()->content_changed_at)?now-(account_state()->content_changed_at):0,(account_state()->content_baseline_private),(account_state()->content_baseline_at)?now-(account_state()->content_baseline_at):0,
        (account_state()->content_changed_at)&&now-(account_state()->content_changed_at)<=30000?"true":"false");
    fprintf(f,",\"display_browser_id\":%d,\"zoom_requested_percent\":%d,\"zoom_factor\":%.6f,\"window_dpi\":%u,\"viewport_width_px\":%d,\"viewport_height_px\":%d",
        (account_state()->display_state).browser_id,(account_state()->display_state).requested_percent,(account_state()->display_state).factor,(account_state()->display_state).dpi,(account_state()->display_state).width,(account_state()->display_state).height);
    fprintf(f,",\"flash_pid\":%lu,\"speed\":%.2f,\"clock_hooks\":%ld,\"exit_code\":\"0x%08lX\",\"win32_error\":%lu,\"closing\":%s,\"memory_valid\":%s,\"last_sample_age_ms\":%llu,\"private_bytes\":%llu,\"working_set_bytes\":%llu,\"peak_working_set_bytes\":%llu,\"free_virtual_bytes\":%llu,\"largest_free_region_bytes\":%llu,\"address_space_bytes\":%llu,\"previous_private_bytes\":%llu}\n",
        (account_state()->observed_pid),(account_state()->factor),(account_state()->hook_count),code,error,expected?"true":"false",(account_state()->memory_valid)?"true":"false",
        (account_state()->sampled_at)?GetTickCount64()-(account_state()->sampled_at):0,(account_state()->private_bytes),(account_state()->working_set),(account_state()->peak_working_set),(account_state()->free_virtual),(account_state()->largest_free),(account_state()->address_space),(account_state()->previous_private));
    fclose(f);
}
void fl_diagnostics_gc_request(int result){
    if(result==FL_GC_QUEUED){
        FLGCStatus gc;fl_gc_snapshot(&gc);(account_state()->gc_requested_at)=GetTickCount64();(account_state()->gc_observe_at)=(account_state()->gc_requested_at);(account_state()->gc_private_before)=(account_state()->private_bytes);
        (account_state()->gc_private_pid)=(account_state()->memory_valid)&&!(account_state()->ended)&&(account_state()->gc_requested_at)-(account_state()->sampled_at)<=5000?(account_state()->observed_pid):0;
        (account_state()->gc_used_before)=gc.used_bytes;(account_state()->gc_used_before_tick)=gc.clients==1&&gc.used_tick&&(account_state()->gc_requested_at)-gc.used_tick<=5000?gc.used_tick:0;
    }
    record(result==FL_GC_QUEUED?"manual_gc_queued":result==FL_GC_COOLDOWN?"manual_gc_cooldown":"manual_gc_unavailable",0,0,0);
}
static unsigned short gc_delta(ULONGLONG before,ULONGLONG after){
    LONGLONG delta=((LONGLONG)after-(LONGLONG)before)/(LONGLONG)MIB;
    if(delta>32767)delta=32767;if(delta<-32767)delta=-32767;return (unsigned short)(short)delta;
}
ULONGLONG fl_diagnostics_gc_observation(void){
    FLGCStatus gc;fl_gc_snapshot(&gc);ULONGLONG now=GetTickCount64(),flags=0;
    if((account_state()->gc_requested_at)){
        if(gc.collections!=gc.collections_before)flags|=1;
        if(gc.parser_errors)flags|=2;
        if(gc.rejections)flags|=4;
        if(gc.replies)flags|=8;
        if((account_state()->gc_private_pid)&&(account_state()->gc_private_pid)==(account_state()->observed_pid)&&(account_state()->memory_valid)&&!(account_state()->ended)&&(account_state()->sampled_at)>(account_state()->gc_requested_at)&&now-(account_state()->sampled_at)<=5000)flags|=16;
        if((account_state()->gc_used_before_tick)&&gc.clients==1&&gc.used_tick>(account_state()->gc_requested_at)&&now-gc.used_tick<=5000)flags|=32;
    }
    return (0x4743ULL<<48)|(flags<<32)|((ULONGLONG)gc_delta((account_state()->gc_used_before),gc.used_bytes)<<16)|gc_delta((account_state()->gc_private_before),(account_state()->private_bytes));
}
void fl_diagnostics_content(FLDiagnosticContentEvent event,int browser_id,int detail){
    static const char *names[]={"page_created","page_closed","main_frame_load","reload_requested","back_requested","forward_requested"};
    if(!*(account_state()->logfile)||(unsigned)event>=sizeof(names)/sizeof(*names))return;
    /* An account may have several pages sharing one plugin process. Any main
       document replacement or close invalidates a continuous-content baseline.
       This is association metadata, not proof of what caused a memory drop. */
    (account_state()->content_event)=names[event];(account_state()->content_browser_id)=browser_id;(account_state()->content_detail)=detail;
    (account_state()->content_epoch)++;(account_state()->content_changed_at)=GetTickCount64();(account_state()->content_baseline_at)=(account_state()->content_baseline_private)=0;
    record((account_state()->content_event),0,0,0);
}
void fl_diagnostics_display(int browser_id,int requested_percent,double actual_factor,UINT dpi,int width,int height){
    if(!*(account_state()->logfile))return;
    if((account_state()->display_state).browser_id==browser_id&&(account_state()->display_state).requested_percent==requested_percent&&
       (account_state()->display_state).factor==actual_factor&&(account_state()->display_state).dpi==dpi&&(account_state()->display_state).width==width&&(account_state()->display_state).height==height)return;
    (account_state()->display_state).browser_id=browser_id;(account_state()->display_state).requested_percent=requested_percent;
    (account_state()->display_state).factor=actual_factor;(account_state()->display_state).dpi=dpi;(account_state()->display_state).width=width;(account_state()->display_state).height=height;
    record("display_changed",0,0,0);
}
static void version(const wchar_t *path,char *out){
    DWORD ignored=0,size=GetFileVersionInfoSizeW(path,&ignored);strcpy(out,"unknown");
    if(!size||size>1024*1024)return;void *data=malloc(size);if(!data)return;
    VS_FIXEDFILEINFO *info=NULL;UINT length=0;
    if(GetFileVersionInfoW(path,0,size,data)&&VerQueryValueW(data,L"\\",(void**)&info,&length)&&length>=sizeof(*info))
        sprintf(out,"%u.%u.%u.%u",HIWORD(info->dwFileVersionMS),LOWORD(info->dwFileVersionMS),HIWORD(info->dwFileVersionLS),LOWORD(info->dwFileVersionLS));
    free(data);
}
void fl_diagnostics_start(const wchar_t *profile,const wchar_t *flash,const wchar_t *engine){
    wchar_t cef[MAX_PATH];
    _snwprintf((account_state()->directory),MAX_PATH-1,L"%ls\\diagnostics",profile);(account_state()->directory)[MAX_PATH-1]=0;
    if(!CreateDirectoryW((account_state()->directory),NULL)&&GetLastError()!=ERROR_ALREADY_EXISTS)return;
    _snwprintf((account_state()->logfile),MAX_PATH-1,L"%ls\\events.jsonl",(account_state()->directory));(account_state()->logfile)[MAX_PATH-1]=0;
    _snwprintf(cef,MAX_PATH-1,L"%ls\\libcef.dll",engine);cef[MAX_PATH-1]=0;
    version(flash,(account_state()->flash_version));version(cef,(account_state()->cef_version));
    wchar_t settings[MAX_PATH];_snwprintf(settings,MAX_PATH-1,L"%ls\\preferences.ini",profile);settings[MAX_PATH-1]=0;
    int native_zoom=1;
    FILE *f=append_log((account_state()->logfile));if(f){prefix(f,"session_start");
        fprintf(f,",\"build\":\"%s\",\"process_bits\":64,\"plugin_api\":\"ppapi\",\"native_zoom_enabled\":%s,\"soft_heap_requested_mib\":%d,\"flash_version\":\"%s\",\"cef_version\":\"%s\"}\n",DIAGNOSTIC_BUILD,native_zoom?"true":"false",fl_memory_policy_read(profile),(account_state()->flash_version),(account_state()->cef_version));fclose(f);}
}
void fl_diagnostics_background(int background){(account_state()->account_background)=!!background;}
static void sample_virtual_memory(void){
    ULONGLONG now=GetTickCount64();
    if(!fl_poll_due(now,&(account_state()->virtual_attempt_at),fl_virtual_scan_interval((account_state()->account_background),(account_state()->memory_pressure))))return;
    ULONGLONG new_private=0,new_mapped=0,new_image=0,new_reserved=0;
    ULONGLONG address=0,new_free=0,new_largest=0;
    DWORD regions=0;MEMORY_BASIC_INFORMATION region;SYSTEM_INFO system;GetSystemInfo(&system);
    ULONGLONG maximum=(ULONGLONG)(ULONG_PTR)system.lpMaximumApplicationAddress;
    while(address<=maximum&&VirtualQueryEx((account_state()->process),(void*)(ULONG_PTR)address,&region,sizeof(region))==sizeof(region)){
        regions++;
        if(region.State==MEM_FREE){new_free+=region.RegionSize;if(region.RegionSize>new_largest)new_largest=region.RegionSize;}
        else if(region.State==MEM_RESERVE)new_reserved+=region.RegionSize;
        else if(region.State==MEM_COMMIT){
            if(region.Type==MEM_PRIVATE)new_private+=region.RegionSize;
            else if(region.Type==MEM_MAPPED)new_mapped+=region.RegionSize;
            else if(region.Type==MEM_IMAGE)new_image+=region.RegionSize;
        }
        ULONGLONG next=(ULONGLONG)(ULONG_PTR)region.BaseAddress+region.RegionSize;
        if(next<=address)break;address=next;
    }
    (account_state()->virtual_scan_ms)=GetTickCount64()-now;(account_state()->virtual_regions)=regions;
    if(address>maximum){
        (account_state()->committed_private)=new_private;(account_state()->committed_mapped)=new_mapped;(account_state()->committed_image)=new_image;(account_state()->reserved_virtual)=new_reserved;
        (account_state()->free_virtual)=new_free;(account_state()->largest_free)=new_largest;(account_state()->address_space)=address;
        (account_state()->virtual_sampled_at)=GetTickCount64();(account_state()->virtual_scan_complete)=1;
    }else (account_state()->virtual_scan_complete)=0; /* Never publish a partial walk as a complete address space. */
}
static int sample_memory(void){
    PROCESS_MEMORY_COUNTERS_EX memory={0};memory.cb=sizeof(memory);
    if(!GetProcessMemoryInfo((account_state()->process),(PROCESS_MEMORY_COUNTERS*)&memory,sizeof(memory)))return 0;
    (account_state()->previous_private)=(account_state()->private_bytes);
    (account_state()->private_bytes)=memory.PrivateUsage;(account_state()->working_set)=memory.WorkingSetSize;(account_state()->peak_working_set)=memory.PeakWorkingSetSize;
    if((account_state()->private_bytes)>(account_state()->peak_private))(account_state()->peak_private)=(account_state()->private_bytes);
    /* The live memory meter is cheap and still sampled each second. The full
       x64 metadata walk is separate: 15 s visible / 30 s hidden, 1 s pressure. */
    sample_virtual_memory();
    (account_state()->sampled_at)=GetTickCount64();(account_state()->memory_valid)=1;
    if(!(account_state()->content_baseline_at)){(account_state()->content_baseline_at)=(account_state()->sampled_at);(account_state()->content_baseline_private)=(account_state()->private_bytes);}
    /* Do not inspect memory contents or enumerate unrelated processes. */
    if(!(account_state()->system_sampled_at)||(account_state()->sampled_at)-(account_state()->system_sampled_at)>=5000){
        MEMORYSTATUSEX status={sizeof(status)};PERFORMANCE_INFORMATION performance={0};performance.cb=sizeof(performance);
        (account_state()->physical_valid)=GlobalMemoryStatusEx(&status)!=0;
        (account_state()->commit_valid)=GetPerformanceInfo(&performance,sizeof(performance))!=0;
        (account_state()->physical_total)=(account_state()->physical_valid)?status.ullTotalPhys:0;(account_state()->physical_available)=(account_state()->physical_valid)?status.ullAvailPhys:0;
        (account_state()->commit_total)=(account_state()->commit_valid)?(ULONGLONG)performance.CommitTotal*performance.PageSize:0;
        (account_state()->commit_limit)=(account_state()->commit_valid)?(ULONGLONG)performance.CommitLimit*performance.PageSize:0;
        (account_state()->system_sampled_at)=(account_state()->sampled_at);
    }
    return 1;
}
static void observe_pressure(int closing){
    if(closing||!(account_state()->address_space)||!(account_state()->virtual_scan_complete))return;
    ULONGLONG now=(account_state()->sampled_at);
    /* A live plugin can abandon its movie and show Flash's grey ! without
       exiting. Preserve the pressure and release sequence, without claiming
       that a large release proves a crash (navigation can also release it). */
    if((account_state()->pressure_at)&&now-(account_state()->pressure_at)<=30000&&(account_state()->previous_private)>=256*MIB&&(account_state()->private_bytes)<(account_state()->previous_private)/4){
        record("flash_memory_release_after_pressure",0,0,0);(account_state()->pressure_at)=0;(account_state()->released_at)=now;
    }
    if((account_state()->free_virtual)<256*MIB||(account_state()->largest_free)<64*MIB){
        (account_state()->pressure_at)=now;(account_state()->memory_pressure)=1;
        if(!(account_state()->pressure_written_at)||now-(account_state()->pressure_written_at)>=10000){
            record("flash_address_pressure",0,0,0);(account_state()->pressure_written_at)=now;
        }
    }else if((account_state()->memory_pressure)&&(account_state()->free_virtual)>=512*MIB&&(account_state()->largest_free)>=128*MIB){
        (account_state()->memory_pressure)=0;(account_state()->pressure_written_at)=0;record("flash_address_pressure_cleared",0,0,0);
    }
}
void fl_diagnostics_poll(DWORD pid,LONG hooks,double speed,int closing){
    if(!*(account_state()->logfile))return;(account_state()->hook_count)=hooks;
    FLGCStatus gc;fl_gc_snapshot(&gc);
    if(gc.completed!=(account_state()->gc_recorded_completed)){(account_state()->gc_recorded_completed)=gc.completed;record("manual_gc_send_finished",0,0,closing);}
    FLMemoryPolicyStatus policy;fl_memory_policy_snapshot(&policy);
    if(memcmp(&policy,&(account_state()->recorded_policy),sizeof(policy))){(account_state()->recorded_policy)=policy;record("flash_soft_heap_configuration",0,0,closing);}
    if(speed!=(account_state()->factor)){(account_state()->factor)=speed;record("speed_changed",0,0,closing);}
    if((account_state()->process)&&WaitForSingleObject((account_state()->process),0)==WAIT_OBJECT_0){
        DWORD code=0,error=0;if(!GetExitCodeProcess((account_state()->process),&code))error=GetLastError();
        /* An abnormal exit is evidence, not proof of a particular Flash bug:
           CEF, Windows, or an external process can also terminate the child. */
        record(error?"flash_exit_status_unavailable":(code&&!closing?"flash_abnormal_exit":"flash_exit"),code,error,closing);
        CloseHandle((account_state()->process));(account_state()->process)=NULL;(account_state()->ended)=1;
    }
    if(pid&&pid!=(account_state()->observed_pid)){
        if((account_state()->process)){record("flash_monitor_replaced",0,0,closing);CloseHandle((account_state()->process));}
        (account_state()->observed_pid)=pid;(account_state()->memory_valid)=(account_state()->ended)=0;(account_state()->sampled_at)=(account_state()->written_at)=0;
        (account_state()->process_observed_at)=GetTickCount64();(account_state()->peak_private)=0;
        (account_state()->committed_private)=(account_state()->committed_mapped)=(account_state()->committed_image)=(account_state()->reserved_virtual)=0;(account_state()->virtual_scan_complete)=0;
        (account_state()->virtual_sampled_at)=(account_state()->virtual_attempt_at)=(account_state()->virtual_scan_ms)=0;(account_state()->virtual_regions)=0;
        (account_state()->content_baseline_at)=(account_state()->content_baseline_private)=0;
        (account_state()->private_bytes)=(account_state()->working_set)=(account_state()->peak_working_set)=(account_state()->free_virtual)=(account_state()->largest_free)=0;
        (account_state()->address_space)=(account_state()->previous_private)=(account_state()->pressure_at)=(account_state()->pressure_written_at)=(account_state()->released_at)=0;(account_state()->memory_pressure)=0;
        (account_state()->process)=OpenProcess(SYNCHRONIZE|PROCESS_QUERY_INFORMATION|PROCESS_VM_READ,FALSE,pid);
        if(!(account_state()->process)){record("flash_monitor_unavailable",0,GetLastError(),closing);(account_state()->ended)=1;}
        else record("flash_started",0,0,closing);
    }
    if((account_state()->process)&&!(account_state()->ended)&&WaitForSingleObject((account_state()->process),0)==WAIT_TIMEOUT){
        ULONGLONG now=GetTickCount64();
        if((!(account_state()->sampled_at)||now-(account_state()->sampled_at)>=1000)&&sample_memory()){
            observe_pressure(closing);
            /* Record the observation, never label it a GC success. Navigation,
               movie abort, cache eviction and normal GC can all lower usage. */
            if(!closing&&(account_state()->previous_private)>(account_state()->private_bytes)&&(account_state()->previous_private)-(account_state()->private_bytes)>=64*MIB&&
               (account_state()->previous_private)-(account_state()->private_bytes)>=(account_state()->previous_private)/10)record("flash_memory_decreased",0,0,0);
        }
        if(!(account_state()->written_at)||now-(account_state()->written_at)>=((account_state()->memory_pressure)?1000:5000)){record("flash_sample",0,0,closing);(account_state()->written_at)=now;}
        if((account_state()->gc_observe_at)&&now-(account_state()->gc_observe_at)>=5000){record("manual_gc_observation_5s",0,0,closing);(account_state()->gc_observe_at)=0;}
    }
}
void fl_diagnostics_snapshot(FLMemoryStatus *out){
    ZeroMemory(out,sizeof(*out));
    if(!(account_state()->process)||(account_state()->ended)||!(account_state()->memory_valid)||!(account_state()->address_space)||GetTickCount64()-(account_state()->sampled_at)>5000)return;
    out->valid=1;out->pid=(account_state()->observed_pid);out->sampled_at=(account_state()->sampled_at);
    out->total=(account_state()->address_space);out->free=(account_state()->free_virtual);out->largest=(account_state()->largest_free);out->private_bytes=(account_state()->private_bytes);
    out->virtual_sampled_at=(account_state()->virtual_sampled_at);
    out->pressure=(account_state()->memory_pressure);out->release_after_pressure=(account_state()->released_at)&&GetTickCount64()-(account_state()->released_at)<60000;
}
void fl_diagnostics_stop(void){
    record("session_end",0,0,1);if((account_state()->process)){CloseHandle((account_state()->process));(account_state()->process)=NULL;}*(account_state()->logfile)=0;
}
enum {D_TEXT=901,D_EXPORT,D_CLOSE,D_POLICY,D_POLICY_NOTE,D_GC};
static wchar_t diagnostic_profile[MAX_PATH];
static HWND diagnostic_account;
static ULONGLONG gc_dialog_wait;
static DWORD gc_dialog_batch;
static int gc_dialog_previous_state;
static const wchar_t *policy_note=L"仅请求当前账号的 Flash 回收可回收对象，可能短暂停顿。\n不会刷新游戏；是否释放内存取决于 Flash 和游戏当前持有的资源。";
static int gc_query(DWORD *value){
    DWORD_PTR answer=0;
    if(!diagnostic_account||!IsWindow(diagnostic_account)||!SendMessageTimeoutW(diagnostic_account,WM_FL_CONTROL,FL_CONTROL_GC_QUERY,0,SMTO_ABORTIFHUNG|SMTO_BLOCK,150,&answer)||(answer&0xff000000)!=0x47000000)return 0;
    *value=(DWORD)answer;return 1;
}
static void gc_observation_text(HWND dialog){
    DWORD_PTR result=0;
    if(!SendMessageTimeoutW(diagnostic_account,WM_FL_CONTROL,FL_CONTROL_GC_OBSERVATION,0,SMTO_ABORTIFHUNG|SMTO_BLOCK,150,&result)||((ULONGLONG)result>>48)!=0x4743){
        SetDlgItemTextW(dialog,D_POLICY_NOTE,L"请求已发送，但当前无法读取回收观察结果。\n未确认执行或释放量，请稍后查看诊断记录。");return;
    }
    unsigned flags=(unsigned)(((ULONGLONG)result>>32)&0xffff);int change=(short)(result&0xffff),used_change=(short)((result>>16)&0xffff);
    const wchar_t *event=flags&4?L"Flash 返回了命令错误":flags&1?L"观察到 Flash GC 事件":flags&2?L"遥测解析不可用，无法判断 GC":flags&8?L"Flash 已回复，未观察到 GC 事件":L"未观察到 Flash GC 事件";
    wchar_t memory[80],heap[80],text[300];
    if(!(flags&16))wcscpy(memory,L"进程内存读数暂不可用");
    else if(!change)wcscpy(memory,L"进程内存变化不足 1 MiB");
    else _snwprintf(memory,79,L"进程内存%ls %d MiB",change<0?L"下降":L"增加",abs(change));
    if(!(flags&32))wcscpy(heap,L"Flash 内部已用内存读数暂不可用。");
    else if(!used_change)wcscpy(heap,L"Flash 内部已用内存变化不足 1 MiB。");
    else _snwprintf(heap,79,L"Flash 内部已用内存%ls %d MiB。",used_change<0?L"下降":L"增加",abs(used_change));
    _snwprintf(text,299,L"%ls；%ls。\n%ls观察窗口约 5 秒，不能据此认定因果。",event,memory,heap);
    text[299]=0;SetDlgItemTextW(dialog,D_POLICY_NOTE,text);
}
static void gc_dialog_status(HWND dialog,int initial){
    DWORD status=0;int available=gc_query(&status),kind=status&255;
    int enabled=IsDlgButtonChecked(dialog,D_POLICY)==BST_CHECKED;
    if(gc_dialog_wait){
        if(available&&((status>>16)&255)!=gc_dialog_batch){
            unsigned sent_count=(status>>8)&255;
            if(!sent_count){SetDlgItemTextW(dialog,D_POLICY_NOTE,L"没有成功发送回收请求，连接可能已关闭。\n可重开当前账号后再试；本次没有刷新游戏。");gc_dialog_wait=0;}
            else if(GetTickCount64()-gc_dialog_wait>=5500){gc_observation_text(dialog);gc_dialog_wait=0;}
            else SetDlgItemTextW(dialog,D_POLICY_NOTE,L"请求已发送，正在观察 Flash 回收事件和内存变化…\n约 5 秒后显示结果；发送成功不代表执行成功。");
        }else if(GetTickCount64()-gc_dialog_wait>10000){SetDlgItemTextW(dialog,D_POLICY_NOTE,L"请求等待超时，尚未确认发送。请稍后再试或查看诊断记录。");gc_dialog_wait=0;}
    }else if(initial||(enabled&&available&&kind!=gc_dialog_previous_state)){
        if(!enabled)SetDlgItemTextW(dialog,D_POLICY_NOTE,L"首次启用后需关闭并重新打开当前账号，再点「尝试回收」。\n实验功能仅连接本机；若影响流畅度，可取消勾选并重开账号。");
        else if(!available||kind==FL_GC_OFF)SetDlgItemTextW(dialog,D_POLICY_NOTE,L"设置已启用。请关闭并重新打开当前账号，让回收连接生效。\n此处不会自动刷新或重开游戏。");
        else if(kind==FL_GC_CONNECTING)SetDlgItemTextW(dialog,D_POLICY_NOTE,L"正在等待 Flash 的回收连接；请先进入游戏。\n若始终无法连接，当前运行环境尚不能使用此实验功能。");
        else if(kind==FL_GC_UNSUPPORTED)SetDlgItemTextW(dialog,D_POLICY_NOTE,L"此实验功能目前仅适配 64 位 Flash 34.0.0.376。");
        else if(kind==FL_GC_FAILED)SetDlgItemTextW(dialog,D_POLICY_NOTE,L"回收连接初始化失败，可能已有自定义遥测配置或本机端口不可用。\n原有配置未被覆盖；详细错误会写入诊断记录。");
        else SetDlgItemTextW(dialog,D_POLICY_NOTE,policy_note);
    }
    EnableWindow(GetDlgItem(dialog,D_GC),enabled&&available&&kind==FL_GC_READY&&!gc_dialog_wait);
    gc_dialog_previous_state=available?kind:-1;
}
static const wchar_t *diagnostic_names[]={L"events.jsonl.previous",L"events.jsonl",L"account-exits.jsonl.previous",L"account-exits.jsonl",L"window-events.jsonl.previous",L"window-events.jsonl",L"frame-timing.jsonl.previous",L"frame-timing.jsonl"};
static char *report_text(void){
    /* Export only our fixed metadata filenames; never recursively copy a profile. */
    size_t capacity=22*1024*1024,used=0;char *text=malloc(capacity);if(!text)return NULL;
    used+=sprintf(text,"FlashLite local diagnostics (UTC timestamps; tick_ms is monotonic)\r\n"
        "Memory decreases are observations, not proof of GC. Check content events and PID changes.\r\n"
        "Private/mapped/image regions are Windows mapping types, not AS3/bitmap/GPU classifications.\r\n"
        "Physical available and system commit are machine-wide counters; no other process details are collected.\r\n\r\n");
    for(unsigned i=0;i<sizeof(diagnostic_names)/sizeof(*diagnostic_names);i++){
        if(used+300>=capacity)break;
        wchar_t path[MAX_PATH];_snwprintf(path,MAX_PATH-1,L"%ls\\%ls",(account_state()->directory),diagnostic_names[i]);path[MAX_PATH-1]=0;
        FILE *f=_wfopen(path,L"rb");if(!f)continue;
        used+=sprintf(text+used,"\r\n--- %ls ---\r\n",diagnostic_names[i]);
        used+=fread(text+used,1,capacity-used-200,f);fclose(f);
    }
    text[used]=0;return text;
}
static INT_PTR CALLBACK diagnostic_dialog(HWND dialog,UINT message,WPARAM wp,LPARAM lp){
    (void)lp;
    if(message==WM_INITDIALOG){
        HFONT font=CreateFontW(-14,0,0,0,FW_NORMAL,FALSE,FALSE,FALSE,DEFAULT_CHARSET,OUT_DEFAULT_PRECIS,CLIP_DEFAULT_PRECIS,CLEARTYPE_QUALITY,DEFAULT_PITCH,L"Segoe UI");
        SetWindowLongPtrW(dialog,DWLP_USER,(LONG_PTR)font);
        fl_modern_window(dialog);RECT r={0,0,730,550};AdjustWindowRectEx(&r,GetWindowLongW(dialog,GWL_STYLE),FALSE,GetWindowLongW(dialog,GWL_EXSTYLE));
        SetWindowPos(dialog,NULL,0,0,r.right-r.left,r.bottom-r.top,SWP_NOMOVE|SWP_NOZORDER);
        const wchar_t *classes[]={L"STATIC",L"EDIT",L"BUTTON",L"BUTTON",L"BUTTON",L"STATIC",L"BUTTON"};
        const wchar_t *labels[]={L"仅包含故障元数据，不含密码、Cookie 或网页地址。可导出用于故障分析。",L"",L"导出诊断记录…",L"关闭",L"启用手动回收（实验，重开账号生效）",policy_note,L"尝试回收"};
        int ids[]={0,D_TEXT,D_EXPORT,D_CLOSE,D_POLICY,D_POLICY_NOTE,D_GC},x[]={18,18,18,600,18,18,584},y[]={14,48,493,493,396,436,391},w[]={694,694,160,112,552,694,128},h[]={28,338,34,34,28,50,34};
        for(int i=0;i<7;i++){
            DWORD style=WS_CHILD|WS_VISIBLE|(i==1?ES_MULTILINE|ES_READONLY|ES_AUTOVSCROLL|WS_VSCROLL|WS_HSCROLL|WS_TABSTOP:i==4?BS_AUTOCHECKBOX|WS_TABSTOP:(i==2||i==3||i==6)?BS_PUSHBUTTON|WS_TABSTOP:0);
            HWND item=CreateWindowExW(i==1?WS_EX_CLIENTEDGE:0,classes[i],labels[i],style,x[i],y[i],w[i],h[i],dialog,(HMENU)(INT_PTR)ids[i],GetModuleHandleW(NULL),NULL);
            SendMessageW(item,WM_SETFONT,(WPARAM)(font?font:GetStockObject(DEFAULT_GUI_FONT)),TRUE);
        }
        CheckDlgButton(dialog,D_POLICY,fl_gc_enabled(diagnostic_profile)?BST_CHECKED:BST_UNCHECKED);
        EnableWindow(GetDlgItem(dialog,D_POLICY),*diagnostic_profile!=0);
        gc_dialog_wait=0;gc_dialog_status(dialog,1);SetTimer(dialog,701,1000,NULL);
        char *text=report_text();if(text){size_t length=strlen(text),start=length>48000?length-48000:0;
            if(start){while(text[start]&&text[start]!='\n')start++;}
            int count=MultiByteToWideChar(CP_UTF8,0,text+start,-1,NULL,0);wchar_t *wide=malloc(count*sizeof(wchar_t));
            if(wide){MultiByteToWideChar(CP_UTF8,0,text+start,-1,wide,count);SetDlgItemTextW(dialog,D_TEXT,wide);free(wide);}free(text);}
        return TRUE;
    }
    if(message==WM_COMMAND){
        if(LOWORD(wp)==D_POLICY&&HIWORD(wp)==BN_CLICKED){
            int enabled=IsDlgButtonChecked(dialog,D_POLICY)==BST_CHECKED;
            if(!fl_gc_save(diagnostic_profile,enabled)){
                CheckDlgButton(dialog,D_POLICY,enabled?BST_UNCHECKED:BST_CHECKED);MessageBoxW(dialog,L"设置保存失败。",L"FlashLite",MB_OK|MB_ICONERROR);
            }else SetDlgItemTextW(dialog,D_POLICY_NOTE,enabled?L"已保存。关闭并重新打开当前账号后，可使用「尝试回收」。\n实验功能可能有额外开销；真实游戏效果仍需验证。":L"已保存关闭设置。关闭并重新打开当前账号后，停止实验回收连接。");
            gc_dialog_status(dialog,0);
            return TRUE;
        }
        if(LOWORD(wp)==D_GC){
            DWORD status=0;DWORD_PTR result=0;
            if(!gc_query(&status)){SetDlgItemTextW(dialog,D_POLICY_NOTE,L"当前账号没有响应，尚未发送回收请求。");return TRUE;}
            gc_dialog_batch=(status>>16)&255;
            if(!SendMessageTimeoutW(diagnostic_account,WM_FL_CONTROL,FL_CONTROL_GC_REQUEST,0,SMTO_ABORTIFHUNG|SMTO_BLOCK,150,&result)){
                SetDlgItemTextW(dialog,D_POLICY_NOTE,L"当前账号响应超时，无法确认请求是否排队；请稍后查看记录。");
            }else if(result==FL_GC_QUEUED){gc_dialog_wait=GetTickCount64();SetDlgItemTextW(dialog,D_POLICY_NOTE,L"回收请求已排队，正在等待发送结果…\n这是实验功能；请求执行时可能短暂停顿。");}
            else SetDlgItemTextW(dialog,D_POLICY_NOTE,result==FL_GC_COOLDOWN?L"两次请求至少间隔 30 秒，请稍后再试。":L"Flash 回收连接尚未就绪，未发送请求。请先进入游戏，或重开当前账号。");
            gc_dialog_status(dialog,0);return TRUE;
        }
        if(LOWORD(wp)==D_CLOSE||LOWORD(wp)==IDCANCEL){EndDialog(dialog,0);return TRUE;}
        if(LOWORD(wp)==D_EXPORT){
            wchar_t path[MAX_PATH]=L"FlashLite-diagnostics.txt";OPENFILENAMEW pick={sizeof(pick)};
            pick.hwndOwner=dialog;pick.lpstrFilter=L"诊断记录 (*.txt)\0*.txt\0\0";pick.lpstrFile=path;pick.nMaxFile=MAX_PATH;
            pick.lpstrDefExt=L"txt";pick.Flags=OFN_OVERWRITEPROMPT|OFN_NOCHANGEDIR|OFN_PATHMUSTEXIST;
            if(GetSaveFileNameW(&pick)){char *text=report_text();FILE *f=text?_wfopen(path,L"wb"):NULL;int ok=0;
                if(f){size_t length=strlen(text);ok=fwrite(text,1,length,f)==length;if(fclose(f))ok=0;}free(text);
                MessageBoxW(dialog,ok?L"已导出诊断记录。":L"无法保存，请选择可写的文件夹。",L"FlashLite",ok?MB_OK:MB_ICONERROR);}
            return TRUE;
        }
    }
    if(message==WM_TIMER&&wp==701){gc_dialog_status(dialog,0);return TRUE;}
    if(message==WM_CLOSE){EndDialog(dialog,0);return TRUE;}
    if(message==WM_DESTROY){KillTimer(dialog,701);HFONT font=(HFONT)GetWindowLongPtrW(dialog,DWLP_USER);if(font)DeleteObject(font);return TRUE;}return FALSE;
}
void fl_diagnostics_open(HWND owner,const wchar_t *profile,HWND account_window){
    diagnostic_account=account_window;
    *diagnostic_profile=0;if(profile)lstrcpynW(diagnostic_profile,profile,MAX_PATH);
    if(profile){_snwprintf((account_state()->directory),MAX_PATH-1,L"%ls\\diagnostics",profile);(account_state()->directory)[MAX_PATH-1]=0;}
    if(!*(account_state()->directory))return;
    struct {DLGTEMPLATE header;WORD menu,window_class;wchar_t title[32];} template={0};
    template.header.style=WS_POPUP|WS_CAPTION|WS_SYSMENU|DS_MODALFRAME|DS_CENTER;template.header.dwExtendedStyle=WS_EX_CONTROLPARENT;
    template.header.cx=450;template.header.cy=320;wcscpy(template.title,L"FlashLite · 当前账号故障记录");
    HWND root=GetAncestor(owner,GA_ROOT);DialogBoxIndirectParamW(GetModuleHandleW(NULL),&template.header,root?root:owner,diagnostic_dialog,0);
}
void fl_diagnostics_account_exit(const wchar_t *profile,DWORD pid,DWORD code,int expected){
    wchar_t dir[MAX_PATH],path[MAX_PATH];_snwprintf(dir,MAX_PATH-1,L"%ls\\diagnostics",profile);dir[MAX_PATH-1]=0;
    if(!CreateDirectoryW(dir,NULL)&&GetLastError()!=ERROR_ALREADY_EXISTS)return;
    _snwprintf(path,MAX_PATH-1,L"%ls\\account-exits.jsonl",dir);path[MAX_PATH-1]=0;
    FILE *f=append_log(path);if(!f)return;prefix(f,"account_exit");
    fprintf(f,",\"account_pid\":%lu,\"exit_code\":\"0x%08lX\",\"expected\":%s}\n",pid,code,expected?"true":"false");fclose(f);
}
