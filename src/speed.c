#define UNICODE
#define _UNICODE
#include "speed.h"
#include <psapi.h>
#include <stdint.h>
#include <stdio.h>
#include <math.h>
#include <wchar.h>
const double fl_speed_presets[FL_SPEED_COUNT]={0.5,1,5,10,20};

/* One mapping per browser instance. Only this app's Flash subprocess imports
   are patched; browser, renderer, Windows and other apps retain real clocks. */
typedef struct {
    DWORD magic;
    volatile LONG sequence;
    LONGLONG frequency;
    LONGLONG qpc_origin;
    ULONGLONG tick_origin;
    LONGLONG real_anchor;
    LONGLONG virtual_anchor;
    double factor;
    volatile LONG plugin_pid;
    volatile LONG hook_count;
} SharedClock;











#include "account_state.h"
typedef struct {
    HANDLE mapping;
    SharedClock *clock_state;
    BOOL (WINAPI *real_qpc)(LARGE_INTEGER *);
    ULONGLONG (WINAPI *real_tick64)(void);
    DWORD (WINAPI *real_tick32)(void);
    HANDLE worker;
    HANDLE worker_wake;
    volatile LONG stop_worker;
} AccountLocal;
static AccountLocal *account_state(void){
    static const AccountLocal defaults={};
    static __thread FLAccountState *cached_owner;static __thread AccountLocal *cached;
    FLAccountState *owner=fl_state_current();
    if(owner!=cached_owner||!cached){cached=fl_state_part(FL_STATE_SPEED,sizeof(*cached),&defaults);cached_owner=owner;}
    return cached;
}

static void resolve_clocks(void) {
    HMODULE kernel=GetModuleHandleW(L"kernel32.dll");
    (account_state()->real_qpc)=(void*)GetProcAddress(kernel,"QueryPerformanceCounter");
    (account_state()->real_tick64)=(void*)GetProcAddress(kernel,"GetTickCount64");
    (account_state()->real_tick32)=(void*)GetProcAddress(kernel,"GetTickCount");
}
static LONGLONG real_now(void) { LARGE_INTEGER n;(account_state()->real_qpc)(&n);return n.QuadPart; }
static LONGLONG elapsed_virtual(void) {
    LONG a,b;LONGLONG real_base,virtual_base,now;double factor;
    if(!(account_state()->clock_state))return real_now();
    do {
        a=InterlockedCompareExchange(&(account_state()->clock_state)->sequence,0,0);
        if(a&1){Sleep(0);continue;}
        real_base=(account_state()->clock_state)->real_anchor;
        virtual_base=(account_state()->clock_state)->virtual_anchor;
        factor=(account_state()->clock_state)->factor;
        now=real_now();
        b=InterlockedCompareExchange(&(account_state()->clock_state)->sequence,0,0);
    } while((a&1)||a!=b);
    return virtual_base+(LONGLONG)((now-real_base)*factor);
}
LONGLONG speed_virtual_qpc(void) {
    return (account_state()->clock_state) ? (account_state()->clock_state)->qpc_origin+elapsed_virtual() : real_now();
}
static BOOL WINAPI virtual_qpc(LARGE_INTEGER *out) {
    if(!out)return FALSE;out->QuadPart=speed_virtual_qpc();return TRUE;
}
static ULONGLONG WINAPI virtual_tick64(void) {
    if(!(account_state()->clock_state))return (account_state()->real_tick64)();
    return (account_state()->clock_state)->tick_origin+(ULONGLONG)(elapsed_virtual()*1000/(account_state()->clock_state)->frequency);
}
static DWORD WINAPI virtual_tick32(void) {return (DWORD)virtual_tick64();}
static DWORD WINAPI virtual_timegettime(void) {return (DWORD)virtual_tick64();}
static void clock_write_begin(SharedClock *clock){
    for(;;){LONG sequence=InterlockedCompareExchange(&clock->sequence,0,0);
        if(!(sequence&1)&&InterlockedCompareExchange(&clock->sequence,sequence+1,sequence)==sequence)return;
        Sleep(0);}
}

int speed_create(const wchar_t *session) {
    wchar_t name[180];LARGE_INTEGER freq;resolve_clocks();
    _snwprintf(name,179,L"Local\\FlashLiteClock-%ls",session);
    (account_state()->mapping)=CreateFileMappingW(INVALID_HANDLE_VALUE,NULL,PAGE_READWRITE,0,sizeof(SharedClock),name);
    if(!(account_state()->mapping))return 0;
    if(GetLastError()==ERROR_ALREADY_EXISTS){CloseHandle((account_state()->mapping));(account_state()->mapping)=NULL;return 0;}
    (account_state()->clock_state)=MapViewOfFile((account_state()->mapping),FILE_MAP_ALL_ACCESS,0,0,sizeof(SharedClock));
    if(!(account_state()->clock_state)){CloseHandle((account_state()->mapping));(account_state()->mapping)=NULL;return 0;}
    ZeroMemory((account_state()->clock_state),sizeof(*(account_state()->clock_state)));QueryPerformanceFrequency(&freq);
    (account_state()->clock_state)->frequency=freq.QuadPart;
    (account_state()->clock_state)->qpc_origin=real_now();(account_state()->clock_state)->real_anchor=(account_state()->clock_state)->qpc_origin;
    (account_state()->clock_state)->tick_origin=(account_state()->real_tick64)();(account_state()->clock_state)->factor=1.0;
    InterlockedExchange((LONG*)&(account_state()->clock_state)->magic,0x464C4331);return 1;
}
int speed_connect(const wchar_t *session) {
    wchar_t name[180];resolve_clocks();
    _snwprintf(name,179,L"Local\\FlashLiteClock-%ls",session);
    (account_state()->mapping)=OpenFileMappingW(FILE_MAP_ALL_ACCESS,FALSE,name);
    if(!(account_state()->mapping))return 0;
    (account_state()->clock_state)=MapViewOfFile((account_state()->mapping),FILE_MAP_ALL_ACCESS,0,0,sizeof(SharedClock));
    if(!(account_state()->clock_state)||(account_state()->clock_state)->magic!=0x464C4331){speed_close();return 0;}
    return 1;
}
void speed_set(double factor) {
    LONGLONG now,value;
    if(!(account_state()->clock_state)||!isfinite(factor)||factor<fl_speed_presets[0]||factor>fl_speed_presets[FL_SPEED_COUNT-1])return;
    clock_write_begin(account_state()->clock_state);
    now=real_now();
    value=(account_state()->clock_state)->virtual_anchor+(LONGLONG)((now-(account_state()->clock_state)->real_anchor)*(account_state()->clock_state)->factor);
    (account_state()->clock_state)->real_anchor=now;(account_state()->clock_state)->virtual_anchor=value;(account_state()->clock_state)->factor=factor;
    InterlockedIncrement(&(account_state()->clock_state)->sequence);
}
double speed_get(void) {return (account_state()->clock_state)?(account_state()->clock_state)->factor:1.0;}

int speed_patch_module(HMODULE module) {
    BYTE *image=(BYTE*)module;IMAGE_DOS_HEADER *dos=(void*)image;
    IMAGE_NT_HEADERS *nt;IMAGE_IMPORT_DESCRIPTOR *imports;DWORD rva;int count=0;
    if(!module||dos->e_magic!=IMAGE_DOS_SIGNATURE)return 0;
    nt=(void*)(image+dos->e_lfanew);
    if(nt->Signature!=IMAGE_NT_SIGNATURE)return 0;
    rva=nt->OptionalHeader.DataDirectory[IMAGE_DIRECTORY_ENTRY_IMPORT].VirtualAddress;
    if(!rva)return 0;
    imports=(void*)(image+rva);
    for(;imports->Name;imports++) {
        IMAGE_THUNK_DATA *names,*slots;
        if(!imports->OriginalFirstThunk)continue;
        names=(void*)(image+imports->OriginalFirstThunk);slots=(void*)(image+imports->FirstThunk);
        for(;names->u1.AddressOfData;names++,slots++) {
            IMAGE_IMPORT_BY_NAME *named;void *replacement=NULL;DWORD protect,ignored;
            if(IMAGE_SNAP_BY_ORDINAL(names->u1.Ordinal))continue;
            named=(void*)(image+names->u1.AddressOfData);
            if(!strcmp((char*)named->Name,"QueryPerformanceCounter"))replacement=virtual_qpc;
            else if(!strcmp((char*)named->Name,"GetTickCount64"))replacement=virtual_tick64;
            else if(!strcmp((char*)named->Name,"GetTickCount"))replacement=virtual_tick32;
            else if(!strcmp((char*)named->Name,"timeGetTime"))replacement=virtual_timegettime;
            if(!replacement)continue;
            count++;
            if((void*)slots->u1.Function==replacement)continue;
            if(!VirtualProtect(&slots->u1.Function,sizeof(void*),PAGE_READWRITE,&protect))continue;
            InterlockedExchangePointer((PVOID volatile*)&slots->u1.Function,replacement);
            VirtualProtect(&slots->u1.Function,sizeof(void*),protect,&ignored);
        }
    }
    return count;
}
static DWORD WINAPI hook_worker(void *unused) {
    FL_ACCOUNT_SCOPE((FLAccountState*)unused);
    (void)unused;
    wchar_t known_path[MAX_PATH]=L"";
    while(!InterlockedCompareExchange(&(account_state()->stop_worker),0,0)) {
        HMODULE held=NULL;int total=0;
        /* Once located, inspect only Flash, with a temporary loader reference
           so an unload cannot invalidate the import table while we read it. */
        if(*known_path&&GetModuleHandleExW(0,known_path,&held)){
            total=speed_patch_module(held);FreeLibrary(held);
        }else{
            known_path[0]=0;
            HMODULE modules[512];DWORD bytes=0;
            if(EnumProcessModules(GetCurrentProcess(),modules,sizeof(modules),&bytes)) {
            DWORD n=bytes/sizeof(HMODULE);if(n>512)n=512;
            for(DWORD i=0;i<n;i++) {
                wchar_t path[MAX_PATH],*name;
                if(!GetModuleFileNameW(modules[i],path,MAX_PATH))continue;
                name=wcsrchr(path,L'\\');name=name?name+1:path;
                if(!_wcsnicmp(name,L"pepflashplayer",13)&&GetModuleHandleExW(0,path,&held)){
                    total=speed_patch_module(held);FreeLibrary(held);
                    if(total){lstrcpynW(known_path,path,MAX_PATH);break;}
                }
            }
            }
        }
        if((account_state()->clock_state)) {
            InterlockedExchange(&(account_state()->clock_state)->hook_count,total);
            InterlockedExchange(&(account_state()->clock_state)->plugin_pid,GetCurrentProcessId());
        }
        /* Clock reads always consult shared factor/anchors directly. Speed
           changes take effect immediately, independent of this repair scan. */
        WaitForSingleObject((account_state()->worker_wake),total?1000:100);
    }
    return 0;
}
void speed_start_plugin_worker(void) {
    /* Publish before loading Flash so an early plugin failure is visible too. */
    if((account_state()->clock_state))InterlockedExchange(&(account_state()->clock_state)->plugin_pid,GetCurrentProcessId());
    if((account_state()->clock_state)&&!(account_state()->worker)){
        /* Ownership arrives after PPAPI instance creation. Anchor the first
           hooked clock to the real clock Flash has already observed, so 0.5x
           cannot jump backwards by the browser's startup duration. */
        SharedClock *clock=account_state()->clock_state;clock_write_begin(clock);
        LONGLONG now=real_now();clock->real_anchor=now;clock->virtual_anchor=now-clock->qpc_origin;
        InterlockedIncrement(&clock->sequence);
        (account_state()->stop_worker)=0;(account_state()->worker_wake)=CreateEventW(NULL,TRUE,FALSE,NULL);
        if((account_state()->worker_wake))(account_state()->worker)=CreateThread(NULL,0,hook_worker,fl_state_current(),0,NULL);
        if(!(account_state()->worker)&&(account_state()->worker_wake)){CloseHandle((account_state()->worker_wake));(account_state()->worker_wake)=NULL;}
    }
}
int speed_plugin_status(DWORD *pid,LONG *hooks) {
    HANDLE process;DWORD code=0;
    if(!(account_state()->clock_state))return 0;
    *pid=(DWORD)InterlockedCompareExchange(&(account_state()->clock_state)->plugin_pid,0,0);
    *hooks=InterlockedCompareExchange(&(account_state()->clock_state)->hook_count,0,0);
    if(!*pid||!*hooks)return 0;
    process=OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION,FALSE,*pid);
    if(!process)return 0;
    GetExitCodeProcess(process,&code);CloseHandle(process);return code==STILL_ACTIVE;
}
void speed_close(void) {
    InterlockedExchange(&(account_state()->stop_worker),1);
    if((account_state()->worker_wake))SetEvent((account_state()->worker_wake));
    /* If the loader is stalled during process shutdown, leave the mapping
       alive for the worker instead of freeing memory it might still access. */
    if((account_state()->worker)){if(WaitForSingleObject((account_state()->worker),1500)!=WAIT_OBJECT_0)return;CloseHandle((account_state()->worker));(account_state()->worker)=NULL;}
    if((account_state()->worker_wake)){CloseHandle((account_state()->worker_wake));(account_state()->worker_wake)=NULL;}
    if((account_state()->clock_state)){UnmapViewOfFile((account_state()->clock_state));(account_state()->clock_state)=NULL;}
    if((account_state()->mapping)){CloseHandle((account_state()->mapping));(account_state()->mapping)=NULL;}
}

int speed_self_test(const wchar_t *fixture,const wchar_t *report) {
    wchar_t session[60];HMODULE dll;LARGE_INTEGER freq;LONGLONG before,after,rb,ra;double ratio1=0,ratio2=0,ratioHalf=0,ratio5=0,ratio10=0;
    LONGLONG (__cdecl *read_clock)(void);int hooks=0,ok=0;FILE *fp;
    _snwprintf(session,59,L"test-%lu",GetCurrentProcessId());
    if(!speed_create(session))return 1;
    dll=LoadLibraryW(fixture);if(!dll)goto done;
    read_clock=(void*)GetProcAddress(dll,"fixture_qpc");if(!read_clock)goto done;
    hooks=speed_patch_module(dll);if(hooks<4)goto done;
    QueryPerformanceFrequency(&freq);
    before=read_clock();rb=real_now();Sleep(180);after=read_clock();ra=real_now();ratio1=(double)(after-before)/(ra-rb);
    before=read_clock();speed_set(2.0);after=read_clock();
    if(after<before||after-before>freq.QuadPart/50)goto done;
    before=read_clock();rb=real_now();Sleep(180);after=read_clock();ra=real_now();ratio2=(double)(after-before)/(ra-rb);
    speed_set(0.5);before=read_clock();rb=real_now();Sleep(180);after=read_clock();ra=real_now();ratioHalf=(double)(after-before)/(ra-rb);
    before=read_clock();speed_set(5);after=read_clock();if(after<before||after-before>freq.QuadPart/20)goto done;
    before=read_clock();rb=real_now();Sleep(180);after=read_clock();ra=real_now();ratio5=(double)(after-before)/(ra-rb);
    before=read_clock();speed_set(10);after=read_clock();if(after<before||after-before>freq.QuadPart/20)goto done;
    before=read_clock();rb=real_now();Sleep(180);after=read_clock();ra=real_now();ratio10=(double)(after-before)/(ra-rb);
    before=read_clock();speed_set(1);after=read_clock();if(after<before||after-before>freq.QuadPart/20)goto done;
    ok=fabs(ratio1-1)<0.06&&fabs(ratio2-2)<0.08&&fabs(ratioHalf-0.5)<0.06&&fabs(ratio5-5)<0.2&&fabs(ratio10-10)<0.4;
done:
    fp=_wfopen(report,L"wb");if(fp){fprintf(fp,"{\"passed\":%s,\"hooks\":%d,\"ratio_1x\":%.5f,\"ratio_2x\":%.5f,\"ratio_half\":%.5f,\"ratio_5x\":%.5f,\"ratio_10x\":%.5f}\n",ok?"true":"false",hooks,ratio1,ratio2,ratioHalf,ratio5,ratio10);fclose(fp);}
    if(dll)FreeLibrary(dll);speed_close();return ok?0:1;
}
