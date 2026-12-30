#define UNICODE
#define _UNICODE
#define WIN32_LEAN_AND_MEAN
#include "air_host.h"
#include <wincrypt.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <wchar.h>
#define AIR_ROOT L"runtime\\air"
static int files(const wchar_t *dir,wchar_t *assets,wchar_t *adl){
    wchar_t config[MAX_PATH],sdk[MAX_PATH];char bytes[1024]={0};
    if(wcslen(dir)>MAX_PATH-48)return 0;
    swprintf(assets,MAX_PATH,L"%ls\\%ls",dir,AIR_ROOT);
    swprintf(config,MAX_PATH,L"%ls\\DesktopGame.swf",assets);
    if(GetFileAttributesW(config)==INVALID_FILE_ATTRIBUTES)return 0;
    DWORD n=GetEnvironmentVariableW(L"AIR_HOME",sdk,MAX_PATH);
    if(!n||n>=MAX_PATH){
        swprintf(config,MAX_PATH,L"%ls\\sdk.path",assets);
        FILE *f=_wfopen(config,L"rb");if(!f)return 0;
        size_t count=fread(bytes,1,sizeof(bytes)-1,f);fclose(f);
        bytes[count]=0;bytes[strcspn(bytes,"\r\n")]=0;
        if(!MultiByteToWideChar(CP_UTF8,MB_ERR_INVALID_CHARS,bytes,-1,sdk,MAX_PATH))return 0;
    }
    if(wcslen(sdk)>MAX_PATH-24)return 0;
    swprintf(adl,MAX_PATH,L"%ls\\bin\\adl64.exe",sdk);
    return GetFileAttributesW(adl)!=INVALID_FILE_ATTRIBUTES;
}
int fl_air_supported(const wchar_t *dir){wchar_t a[MAX_PATH],b[MAX_PATH];return files(dir,a,b);}
static void secret_free(char **p){if(*p){SecureZeroMemory(*p,strlen(*p));free(*p);*p=NULL;}}
void fl_air_close(FLAir *a){
    if(a->job)CloseHandle(a->job);
    if(a->process)CloseHandle(a->process);
    if(a->pipe && a->pipe!=INVALID_HANDLE_VALUE)CloseHandle(a->pipe);
    if(a->descriptor[0])DeleteFileW(a->descriptor);
    secret_free(&a->session);ZeroMemory(a,sizeof(*a));
}
static int fail(FLAir *a,const wchar_t *text){
    fl_air_close(a);a->failed=1;lstrcpynW(a->message,text,180);return 0;
}
void fl_air_status(FLAir *a,const wchar_t *status){
    swprintf(a->message,180,L"AIR %ls · %ls",a->mode==FL_AIR_GPU?L"GPU":L"CPU",status);
}
int fl_air_launch(FLAir *a,HWND parent,const wchar_t *dir,const wchar_t *profile,const wchar_t *account,FLAirMode mode,const wchar_t *json){
    wchar_t assets[MAX_PATH],adl[MAX_PATH],name[100],command[1800],nonce[33]={0};
    if(!files(dir,assets,adl))return fail(a,L"AIR 64 位运行时不可用");
    if(mode!=FL_AIR_CPU && mode!=FL_AIR_GPU)return fail(a,L"AIR 渲染模式无效");
    a->mode=mode;
    if(wcslen(profile)>MAX_PATH-64 || !account[0] || (wcscmp(account,L"default") && wcsspn(account,L"0123456789abcdef")!=wcslen(account)) || wcslen(account)>32)
        return fail(a,L"AIR 账号路径无效");
    BYTE random[16];HCRYPTPROV provider;
    if(!CryptAcquireContextW(&provider,NULL,NULL,PROV_RSA_FULL,CRYPT_VERIFYCONTEXT))return fail(a,L"AIR 通道初始化失败");
    int ok=CryptGenRandom(provider,sizeof(random),random);CryptReleaseContext(provider,0);
    if(!ok)return fail(a,L"AIR 通道初始化失败");
    for(int i=0;i<16;i++)swprintf(nonce+i*2,3,L"%02x",random[i]);
    swprintf(name,100,L"\\\\.\\pipe\\FlashLiteAir-%ls",nonce);
    a->pipe=CreateNamedPipeW(name,PIPE_ACCESS_DUPLEX|FILE_FLAG_FIRST_PIPE_INSTANCE,
               PIPE_TYPE_BYTE|PIPE_READMODE_BYTE|PIPE_NOWAIT|PIPE_REJECT_REMOTE_CLIENTS,1,262144,262144,0,NULL);
    if(a->pipe==INVALID_HANDLE_VALUE)return fail(a,L"AIR 通道创建失败");
    swprintf(a->title,64,L"FlashLiteAIR-%ls",nonce);
    swprintf(a->descriptor,MAX_PATH,L"%ls\\air-%ls.xml",profile,nonce);
    FILE *f=_wfopen(a->descriptor,L"wb");if(!f)return fail(a,L"AIR 启动描述写入失败");
    fprintf(f,"<application xmlns=\"http://ns.adobe.com/air/application/51.1\"><id>local.flashlite.desktop.p%ls</id><versionNumber>1.0.0</versionNumber><filename>FlashLiteAIR</filename><initialWindow><title>%ls</title><content>DesktopGame.swf</content><visible>false</visible><width>1280</width><height>720</height><renderMode>%s</renderMode></initialWindow><supportedProfiles>extendedDesktop</supportedProfiles></application>",account,a->title,mode==FL_AIR_GPU?"gpu":"cpu");
    if(fclose(f))return fail(a,L"AIR 启动描述写入失败");
    int size=WideCharToMultiByte(CP_UTF8,WC_ERR_INVALID_CHARS,json,-1,NULL,0,NULL,NULL);
    if(size<3||size>60000||!(a->session=malloc((size_t)size+10)))return fail(a,L"AIR 登录参数无效");
    memcpy(a->session,"SESSION ",8);WideCharToMultiByte(CP_UTF8,0,json,-1,a->session+8,size,NULL,NULL);
    a->job=CreateJobObjectW(NULL,NULL);
    JOBOBJECT_EXTENDED_LIMIT_INFORMATION limits={0};limits.BasicLimitInformation.LimitFlags=JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE;
    if(!a->job||!SetInformationJobObject(a->job,JobObjectExtendedLimitInformation,&limits,sizeof(limits)))return fail(a,L"AIR 进程隔离失败");
    STARTUPINFOW si={sizeof(si)};PROCESS_INFORMATION pi={0};
    swprintf(command,1800,L"\"%ls\" -nodebug -profile extendedDesktop \"%ls\" \"%ls\" -- %ls",adl,a->descriptor,assets,nonce);
    if(!CreateProcessW(adl,command,NULL,NULL,FALSE,CREATE_SUSPENDED|CREATE_NO_WINDOW,NULL,assets,&si,&pi))return fail(a,L"AIR 进程启动失败");
    a->process=pi.hProcess;a->pid=pi.dwProcessId;a->parent=parent;a->started=GetTickCount64();
    ok=AssignProcessToJobObject(a->job,pi.hProcess)&&ResumeThread(pi.hThread)!=(DWORD)-1;
    if(!ok)TerminateProcess(pi.hProcess,1);
    CloseHandle(pi.hThread);
    if(!ok)return fail(a,L"AIR 进程启动失败");
    fl_air_status(a,L"正在启动");return 1;
}
int fl_air_send(FLAir *a,const char *line){
    if(!a->hello || !line || strchr(line,'\n') || strlen(line)>65532)return 0;
    size_t n=strlen(line);char *packet=malloc(n+1);if(!packet)return 0;
    memcpy(packet,line,n);packet[n]='\n';DWORD sent=0;
    int ok=WriteFile(a->pipe,packet,(DWORD)n+1,&sent,NULL)&&sent==n+1;
    SecureZeroMemory(packet,n+1);free(packet);
    if(!ok)fail(a,L"AIR 通道写入失败，请刷新当前账号");
    return ok;
}
static BOOL CALLBACK locate(HWND window,LPARAM arg){
    FLAir *a=(FLAir*)arg;DWORD pid;GetWindowThreadProcessId(window,&pid);if(pid!=a->pid)return TRUE;
    wchar_t title[70]={0};GetWindowTextW(window,title,70);
    if(!wcscmp(title,a->title)){a->child=window;return FALSE;}return TRUE;
}
void fl_air_layout(FLAir *a){
    if(!a->child || !IsWindow(a->child))return;
    if(a->hidden){ShowWindow(a->child,SW_HIDE);return;}
    RECT r;GetClientRect(a->parent,&r);
    SetWindowPos(a->child,HWND_TOP,0,0,r.right,r.bottom,SWP_NOACTIVATE|SWP_SHOWWINDOW);
}
void fl_air_poll(FLAir *a,void (*receive)(const char *)){
    if(!a->process)return;
    if(WaitForSingleObject(a->process,0)!=WAIT_TIMEOUT){fail(a,L"AIR 已退出，请刷新当前账号或切回 Flash");return;}
    if(!a->hello&&GetTickCount64()-a->started>25000){fail(a,L"AIR 启动超时，请检查运行时或切回 Flash");return;}
    if(a->hello&&!a->loaded&&GetTickCount64()-a->started>90000){fail(a,L"AIR 游戏入口加载超时，请刷新当前账号");return;}
    if(!a->connected){
        BOOL connected=ConnectNamedPipe(a->pipe,NULL);DWORD e=connected?0:GetLastError();
        if(!connected&&e!=ERROR_PIPE_CONNECTED)return;
        ULONG pid=0;BOOL own=FALSE;
        HANDLE peer=GetNamedPipeClientProcessId(a->pipe,&pid)?OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION,FALSE,pid):NULL;
        if(peer){IsProcessInJob(peer,a->job,&own);CloseHandle(peer);}
        if(!own){DisconnectNamedPipe(a->pipe);return;}
        a->connected=1;
    }
    DWORD avail=0;
    if(!PeekNamedPipe(a->pipe,NULL,0,NULL,&avail,NULL)){fail(a,L"AIR 连接已断开，请刷新当前账号");return;}
    if(avail){
        DWORD n=0;size_t space=sizeof(a->input)-1-a->used;
        if(!space||!ReadFile(a->pipe,a->input+a->used,(DWORD)(avail<space?avail:space),&n,NULL)){fail(a,L"AIR 回执读取失败");return;}
        a->used+=n;a->input[a->used]=0;
        char *line=a->input,*next;
        while((next=strchr(line,'\n'))!=NULL){
            *next++=0;
        if(!a->hello){
                if(strcmp(line,a->mode==FL_AIR_GPU?"HELLO gpu":"HELLO cpu")){
                    fail(a,a->mode==FL_AIR_GPU?L"AIR GPU 模式未确认，可在画质菜单切回 CPU":L"AIR CPU 模式未确认");return;
                }
                a->hello=1;
                if(!fl_air_send(a,a->session))return;
                secret_free(&a->session);fl_air_status(a,L"正在载入游戏");
            }else if(!strcmp(line,"LOADED")){a->loaded=1;fl_air_status(a,L"游戏入口已载入");}
            else if(!strncmp(line,"ERROR ",6)){fail(a,L"AIR 游戏加载或桥接失败，请刷新当前账号");return;}
            else receive(line);
            if(!a->process)return;
            line=next;
        }
        a->used-=line-a->input;memmove(a->input,line,a->used);
    }
    if(a->hello&&!a->child){
        EnumWindows(locate,(LPARAM)a);
        if(a->child){
            SetLastError(0);
            if(!SetParent(a->child,a->parent)&&GetLastError()){fail(a,L"AIR 窗口嵌入失败");return;}
            LONG_PTR style=GetWindowLongPtrW(a->child,GWL_STYLE);
            SetWindowLongPtrW(a->child,GWL_STYLE,(style&~(WS_POPUP|WS_CAPTION|WS_THICKFRAME|WS_SYSMENU))|WS_CHILD);
            fl_air_layout(a);
        }else if(GetTickCount64()-a->started>25000)fail(a,L"AIR 窗口未能嵌入账号标签");
    }
}
