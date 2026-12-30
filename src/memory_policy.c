#define UNICODE
#define _UNICODE
#include "memory_policy.h"
#include <stdlib.h>
#include <stdio.h>
#include <wchar.h>

/* Optional Flash 25 soft-heap hint. This requests the runtime's own resource
   reclamation policy; it neither frees arbitrary allocations nor caps process
   address space. No hard limit, working-set trim, timer hook or page reload.
   AVMPlus GCHeapConfig reads MMGC_HEAP_SOFT_LIMIT in units of 4096-byte blocks.
   Confirmed in bundled 25.0.0.127's constructor via static disassembly.
   https://github.com/adobe-flash/avmplus/blob/master/MMgc/GCHeap.cpp
   Effects on the actual game remain experimental; callbacks may suspend or
   end content if resource reclamation fails. Default remains off. */
typedef struct {DWORD magic,supported;volatile LONG sequence;FLMemoryPolicyStatus status;} PolicyMap;



#define POLICY_MAGIC 0x464c4d31
#define SOFT_MIB 2048



#include "account_state.h"
typedef struct {
    HANDLE mapping;
    PolicyMap *state;
    FLMemoryPolicyStatus fallback;
} AccountLocal;
static AccountLocal *account_state(void){
    static const AccountLocal defaults={};
    static __thread FLAccountState *cached_owner;static __thread AccountLocal *cached;
    FLAccountState *owner=fl_state_current();
    if(owner!=cached_owner||!cached){cached=fl_state_part(FL_STATE_POLICY,sizeof(*cached),&defaults);cached_owner=owner;}
    return cached;
}

static void settings_path(const wchar_t *profile,wchar_t *out){
    _snwprintf(out,MAX_PATH-1,L"%ls\\preferences.ini",profile);out[MAX_PATH-1]=0;
}
int fl_memory_policy_read(const wchar_t *profile){
    wchar_t path[MAX_PATH];settings_path(profile,path);
    return GetPrivateProfileIntW(L"Player",L"FlashSoftHeapMiB",0,path)==SOFT_MIB?SOFT_MIB:0;
}
int fl_memory_policy_save(const wchar_t *profile,int enabled){
    wchar_t path[MAX_PATH];settings_path(profile,path);
    return WritePrivateProfileStringW(L"Player",L"FlashSoftHeapMiB",enabled?L"2048":L"0",path)!=0;
}
static int supported_flash(const wchar_t *path){
    DWORD ignored=0,size=GetFileVersionInfoSizeW(path,&ignored);if(!size||size>1024*1024)return 0;
    void *buffer=malloc(size);if(!buffer)return 0;VS_FIXEDFILEINFO *v=NULL;UINT length=0;int supported=0;
    if(GetFileVersionInfoW(path,0,size,buffer)&&VerQueryValueW(buffer,L"\\",(void**)&v,&length)&&length>=sizeof(*v))
        supported=v->dwFileVersionMS==MAKELONG(0,25)&&v->dwFileVersionLS==MAKELONG(127,0);
    free(buffer);return supported;
}
static void map_name(const wchar_t *session,wchar_t *name){
    _snwprintf(name,179,L"Local\\FlashLiteMemoryPolicy-%ls",session);name[179]=0;
}
void fl_memory_policy_create(const wchar_t *session,int mib,const wchar_t *flash){
    ZeroMemory(&(account_state()->fallback),sizeof((account_state()->fallback)));(account_state()->fallback).requested_mib=mib==SOFT_MIB?SOFT_MIB:0;
    wchar_t name[180];map_name(session,name);
    (account_state()->mapping)=CreateFileMappingW(INVALID_HANDLE_VALUE,NULL,PAGE_READWRITE,0,sizeof(PolicyMap),name);
    DWORD error=GetLastError();
    if(!(account_state()->mapping)||error==ERROR_ALREADY_EXISTS){if((account_state()->mapping)){CloseHandle((account_state()->mapping));(account_state()->mapping)=NULL;}(account_state()->fallback).result=FL_HEAP_FAILED;(account_state()->fallback).error=error;return;}
    (account_state()->state)=MapViewOfFile((account_state()->mapping),FILE_MAP_ALL_ACCESS,0,0,sizeof(PolicyMap));
    if(!(account_state()->state)){(account_state()->fallback).result=FL_HEAP_FAILED;(account_state()->fallback).error=GetLastError();CloseHandle((account_state()->mapping));(account_state()->mapping)=NULL;return;}
    ZeroMemory((account_state()->state),sizeof(*(account_state()->state)));(account_state()->state)->status=(account_state()->fallback);(account_state()->state)->supported=supported_flash(flash);(account_state()->state)->magic=POLICY_MAGIC;
}
void fl_memory_policy_child(const wchar_t *session){
    wchar_t name[180];map_name(session,name);
    (account_state()->mapping)=OpenFileMappingW(FILE_MAP_ALL_ACCESS,FALSE,name);if(!(account_state()->mapping))return;
    (account_state()->state)=MapViewOfFile((account_state()->mapping),FILE_MAP_ALL_ACCESS,0,0,sizeof(PolicyMap));
    if(!(account_state()->state)||(account_state()->state)->magic!=POLICY_MAGIC){fl_memory_policy_close();return;}
    FLMemoryPolicyStatus result={0};result.plugin_pid=GetCurrentProcessId();result.requested_mib=(account_state()->state)->status.requested_mib;
    if(result.requested_mib!=0&&result.requested_mib!=SOFT_MIB){result.result=FL_HEAP_FAILED;result.error=ERROR_INVALID_PARAMETER;}
    else if(!result.requested_mib)result.result=FL_HEAP_OFF;
    else if(!(account_state()->state)->supported)result.result=FL_HEAP_UNSUPPORTED;
    else {
        /* Only the plugin child is changed, before loading CEF/Flash's CRT.
           Never change the system environment, mms.cfg, or the Flash DLL.
           Preserve an existing externally supplied policy instead of clobbering it. */
        wchar_t previous[80];SetLastError(ERROR_SUCCESS);
        DWORD length=GetEnvironmentVariableW(L"MMGC_HEAP_SOFT_LIMIT",previous,80),error=GetLastError();
        if(length||error==ERROR_SUCCESS){result.result=FL_HEAP_EXTERNAL;
            if(length&&length<80){wchar_t *end;unsigned long blocks=wcstoul(previous,&end,10);if(!*end&&blocks<=0x7fffffffUL)result.environment_mib=blocks/256;}}
        else if(error!=ERROR_ENVVAR_NOT_FOUND){result.result=FL_HEAP_FAILED;result.error=error;}
        else if(SetEnvironmentVariableW(L"MMGC_HEAP_SOFT_LIMIT",L"524288")){
            result.result=FL_HEAP_CONFIGURED;result.environment_mib=SOFT_MIB;
        }else {result.result=FL_HEAP_FAILED;result.error=GetLastError();}
    }
    InterlockedIncrement(&(account_state()->state)->sequence);(account_state()->state)->status=result;InterlockedIncrement(&(account_state()->state)->sequence);
}
void fl_memory_policy_snapshot(FLMemoryPolicyStatus *out){
    *out=(account_state()->fallback);if(!(account_state()->state))return;
    for(int tries=0;tries<3;tries++){
        LONG before=InterlockedCompareExchange(&(account_state()->state)->sequence,0,0);if(before&1)continue;
        FLMemoryPolicyStatus copy=(account_state()->state)->status;
        if(before==InterlockedCompareExchange(&(account_state()->state)->sequence,0,0)){*out=copy;return;}
    }
}
void fl_memory_policy_close(void){
    if((account_state()->state)){UnmapViewOfFile((account_state()->state));(account_state()->state)=NULL;}if((account_state()->mapping)){CloseHandle((account_state()->mapping));(account_state()->mapping)=NULL;}
}
