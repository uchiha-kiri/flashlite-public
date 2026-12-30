#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <wchar.h>
#include "module_maintenance.h"

/* Startup and timers run on the shell thread. Only a CEF worker may wait. */
static SRWLOCK gate=SRWLOCK_INIT;
static HANDLE updater;
static ULONGLONG next_attempt, next_force;

static void launch(int force){
    wchar_t root[MAX_PATH],helper[MAX_PATH],command[2*MAX_PATH+64];
    DWORD n=GetModuleFileNameW(NULL,root,MAX_PATH);
    if(!n||n>=MAX_PATH)return;
    wchar_t *leaf=wcsrchr(root,L'\\');if(!leaf)return;*leaf=0;
    if(swprintf(helper,MAX_PATH,L"%ls\\runtime\\automation\\FlashLiteAutomation.exe",root)<0)return;
    if(GetFileAttributesW(helper)==INVALID_FILE_ATTRIBUTES)return;
    if(swprintf(command,ARRAYSIZE(command),L"\"%ls\" --check-modules %ls",helper,force?L"force":L"auto")<0)return;
    AcquireSRWLockExclusive(&gate);
    ULONGLONG now=GetTickCount64();
    if(updater&&WaitForSingleObject(updater,0)!=WAIT_TIMEOUT){
        CloseHandle(updater);updater=NULL;
    }
    if(!updater&&now>=(force?next_force:next_attempt)){
        STARTUPINFOW startup={sizeof(startup)};PROCESS_INFORMATION process={0};
        if(CreateProcessW(helper,command,NULL,NULL,FALSE,CREATE_NO_WINDOW|BELOW_NORMAL_PRIORITY_CLASS,NULL,root,&startup,&process)){
            CloseHandle(process.hThread);updater=process.hProcess;
            next_attempt=now+600000;
            if(force)next_force=now+60000;
        }
    }
    ReleaseSRWLockExclusive(&gate);
}

void fl_start_module_maintenance(void){launch(0);}

void fl_wait_module_maintenance(void){
    launch(1);
    HANDLE copy=NULL;
    AcquireSRWLockShared(&gate);
    if(updater)DuplicateHandle(GetCurrentProcess(),updater,GetCurrentProcess(),&copy,SYNCHRONIZE,FALSE,0);
    ReleaseSRWLockShared(&gate);
    if(copy){WaitForSingleObject(copy,12000);CloseHandle(copy);}
}

void fl_close_module_maintenance(void){
    AcquireSRWLockExclusive(&gate);
    if(updater){CloseHandle(updater);updater=NULL;}
    ReleaseSRWLockExclusive(&gate);
}
