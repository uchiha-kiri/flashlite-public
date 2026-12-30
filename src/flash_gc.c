#define UNICODE
#define _UNICODE
#define WIN32_LEAN_AND_MEAN
#include <winsock2.h>
#include <ws2tcpip.h>
#include <shlobj.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <wchar.h>
#include "flash_gc.h"
#include "telemetry_reader.h"

/* Scout's per-instance command channel, not a call into private DLL offsets.
   The current x64 34.0.0.376 DLL registers .player.gc, which sets its own
   pending collection flag. Delivery alone does not prove any bytes were freed.
   Opt-in only: even basic telemetry adds work, so preserve the default path. */
#define CLIENT_LIMIT 32
static const char marker[]="# FlashLite manual GC v1\n";











#include "account_state.h"
typedef struct {
    HANDLE worker;
    SOCKET listener;
    volatile LONG stopping,pending,state,clients,completed,sent,last_error;
    volatile LONG collections,collections_before,parser_errors,replies,rejections,request_id;
    volatile LONG64 used_bytes,total_bytes,used_tick,total_tick;
    ULONGLONG last_request;
    int winsock_started;
    wchar_t config_path[MAX_PATH];
} AccountLocal;
static AccountLocal *account_state(void){
    static const AccountLocal defaults={.listener=INVALID_SOCKET};
    static __thread FLAccountState *cached_owner;static __thread AccountLocal *cached;
    FLAccountState *owner=fl_state_current();
    if(owner!=cached_owner||!cached){cached=fl_state_part(FL_STATE_GC,sizeof(*cached),&defaults);cached_owner=owner;}
    return cached;
}

static void preferences(const wchar_t *profile,wchar_t *path){
    _snwprintf(path,MAX_PATH-1,L"%ls\\preferences.ini",profile);path[MAX_PATH-1]=0;
}
int fl_gc_enabled(const wchar_t *profile){
    wchar_t path[MAX_PATH];if(!profile||!*profile)return 0;preferences(profile,path);
    return GetPrivateProfileIntW(L"Player",L"ManualGC",0,path)==1;
}
int fl_gc_save(const wchar_t *profile,int enabled){
    wchar_t path[MAX_PATH];if(!profile||!*profile)return 0;preferences(profile,path);
    return WritePrivateProfileStringW(L"Player",L"ManualGC",enabled?L"1":L"0",path)!=0;
}
static int owned_config(void){
    char head[sizeof(marker)]={0};FILE *f=_wfopen((account_state()->config_path),L"rb");if(!f)return 0;
    size_t n=fread(head,1,sizeof(marker)-1,f);fclose(f);
    return n==sizeof(marker)-1&&!memcmp(head,marker,n);
}
static int supported(const wchar_t *plugin){
    DWORD ignored=0,size=GetFileVersionInfoSizeW(plugin,&ignored);if(!size||size>1024*1024)return 0;
    void *data=malloc(size);if(!data)return 0;VS_FIXEDFILEINFO *v=NULL;UINT length=0;int ok=0;
    if(GetFileVersionInfoW(plugin,0,size,data)&&VerQueryValueW(data,L"\\",(void**)&v,&length)&&length>=sizeof(*v))
        ok=v->dwFileVersionMS==MAKELONG(0,34)&&v->dwFileVersionLS==MAKELONG(376,0);
    free(data);return ok;
}
unsigned fl_gc_packet(unsigned char *out,unsigned capacity,unsigned id){
    /* AMF3 sealed .request {method:String, params:Array, id:int}. Inline traits
       and strings make every request independent of earlier reference tables.
       Schema and command registration were inspected in the installed DLL. */
    static const unsigned char packet[]={
        0x0a,0x33,0x11,'.','r','e','q','u','e','s','t',
        0x0d,'m','e','t','h','o','d',0x0d,'p','a','r','a','m','s',0x05,'i','d',
        0x06,0x15,'.','p','l','a','y','e','r','.','g','c',0x09,0x01,0x01,0x04
    };
    if(capacity<sizeof(packet)+4||!id||id>0xfffffff)return 0;memcpy(out,packet,sizeof(packet));unsigned n=sizeof(packet);
    if(id>=0x200000){out[n++]=(unsigned char)((id>>22)|0x80);out[n++]=(unsigned char)((id>>15)|0x80);out[n++]=(unsigned char)((id>>8)|0x80);out[n++]=(unsigned char)id;}
    else {
        if(id>=0x4000)out[n++]=(unsigned char)((id>>14)|0x80);
        if(id>=0x80)out[n++]=(unsigned char)(((id>>7)&127)|0x80);
        out[n++]=(unsigned char)(id&127);
    }
    return n;
}
typedef struct {FLTelemetryReader *reader;unsigned awaiting;} Observation;
static void observe(void *context,int event,double amount){
    Observation *o=context;
    if(event==FL_TLM_COLLECT)InterlockedIncrement(&(account_state()->collections));
    /* Flash 34's .mem metrics are KiB (the native reporter shifts byte
       counters by 10). The diagnostics API and UI consistently use bytes. */
    else if(event==FL_TLM_MEM_USED){InterlockedExchange64(&(account_state()->used_bytes),(LONG64)(amount*1024.0));InterlockedExchange64(&(account_state()->used_tick),GetTickCount64());}
    else if(event==FL_TLM_MEM_TOTAL){InterlockedExchange64(&(account_state()->total_bytes),(LONG64)(amount*1024.0));InterlockedExchange64(&(account_state()->total_tick),GetTickCount64());}
    else if(o->awaiting&&(unsigned)amount==o->awaiting&&(unsigned)amount==(unsigned)InterlockedCompareExchange(&(account_state()->request_id),0,0)){
        if(event==FL_TLM_RESPONSE_OK)InterlockedIncrement(&(account_state()->replies));
        if(event==FL_TLM_RESPONSE_ERROR)InterlockedIncrement(&(account_state()->rejections));
        o->awaiting=0;
    }
}
static void close_client(SOCKET *socket,int *seen){
    closesocket(*socket);*socket=INVALID_SOCKET;
    if(*seen){InterlockedDecrement(&(account_state()->clients));*seen=0;}
}
static DWORD WINAPI serve(void *unused){
    FL_ACCOUNT_SCOPE((FLAccountState*)unused);
    (void)unused;SOCKET sockets[CLIENT_LIMIT];int seen[CLIENT_LIMIT]={0};Observation observations[CLIENT_LIMIT]={0};
    for(int i=0;i<CLIENT_LIMIT;i++)sockets[i]=INVALID_SOCKET;
    while(!InterlockedCompareExchange(&(account_state()->stopping),0,0)){
        fd_set readset;FD_ZERO(&readset);FD_SET((account_state()->listener),&readset);
        for(int i=0;i<CLIENT_LIMIT;i++)if(sockets[i]!=INVALID_SOCKET)FD_SET(sockets[i],&readset);
        struct timeval timeout={0,100000};
        int ready=select(0,&readset,NULL,NULL,&timeout);
        if(ready==SOCKET_ERROR){InterlockedExchange(&(account_state()->last_error),WSAGetLastError());InterlockedExchange(&(account_state()->state),FL_GC_FAILED);break;}
        if(FD_ISSET((account_state()->listener),&readset)){
            SOCKET client=accept((account_state()->listener),NULL,NULL);
            if(client!=INVALID_SOCKET){
                u_long nonblocking=1;int slot=0;
                while(slot<CLIENT_LIMIT&&sockets[slot]!=INVALID_SOCKET)slot++;
                if(slot==CLIENT_LIMIT||ioctlsocket(client,FIONBIO,&nonblocking))closesocket(client);
                else {
                    sockets[slot]=client;fl_tlm_destroy(observations[slot].reader);
                    observations[slot]=(Observation){fl_tlm_create(),0};
                    if(!observations[slot].reader)InterlockedIncrement(&(account_state()->parser_errors));
                }
            }
        }
        for(int i=0;i<CLIENT_LIMIT;i++)if(sockets[i]!=INVALID_SOCKET&&FD_ISSET(sockets[i],&readset)){
            char buffer[8192];int n=recv(sockets[i],buffer,sizeof(buffer),0);
            if(n>0){
                /* The bounded decoder retains only numeric metadata and
                   allowlisted name tokens. Raw traces/URLs are never logged. */
                if(!seen[i]){
                    if((unsigned char)buffer[0]!=0x0a){close_client(&sockets[i],&seen[i]);continue;}
                    seen[i]=1;InterlockedIncrement(&(account_state()->clients));
                }
                if(observations[i].reader&&!fl_tlm_feed(observations[i].reader,buffer,n,observe,&observations[i])){
                    fl_tlm_destroy(observations[i].reader);observations[i].reader=NULL;InterlockedIncrement(&(account_state()->parser_errors));
                }
            }else if(!n||WSAGetLastError()!=WSAEWOULDBLOCK)close_client(&sockets[i],&seen[i]);
        }
        for(int i=0;i<CLIENT_LIMIT;i++)if(sockets[i]==INVALID_SOCKET&&observations[i].reader){
            fl_tlm_destroy(observations[i].reader);observations[i].reader=NULL;observations[i].awaiting=0;
        }
        if(InterlockedExchange(&(account_state()->pending),0)){
            unsigned id=(unsigned)InterlockedCompareExchange(&(account_state()->request_id),0,0);
            unsigned char packet[80];unsigned length=fl_gc_packet(packet,sizeof(packet),id);int count=0,error=0;
            for(int i=0;i<CLIENT_LIMIT;i++)if(sockets[i]!=INVALID_SOCKET&&seen[i]){
                int n=send(sockets[i],(const char*)packet,length,0);
                if(n==(int)length){count++;observations[i].awaiting=id;}
                else {error=n==SOCKET_ERROR?WSAGetLastError():WSAEMSGSIZE;close_client(&sockets[i],&seen[i]);}
            }
            InterlockedExchange(&(account_state()->sent),count);InterlockedExchange(&(account_state()->last_error),error);
            InterlockedIncrement(&(account_state()->completed));
        }
    }
    for(int i=0;i<CLIENT_LIMIT;i++){
        if(sockets[i]!=INVALID_SOCKET)close_client(&sockets[i],&seen[i]);
        fl_tlm_destroy(observations[i].reader);
    }
    return 0;
}
void fl_gc_start(const wchar_t *profile,const wchar_t *plugin){
    if((account_state()->worker)||(account_state()->listener)!=INVALID_SOCKET)return;
    (account_state()->stopping)=(account_state()->pending)=(account_state()->clients)=(account_state()->completed)=(account_state()->sent)=(account_state()->last_error)=0;(account_state()->state)=FL_GC_OFF;(account_state()->last_request)=0;*(account_state()->config_path)=0;
    (account_state()->collections)=(account_state()->collections_before)=(account_state()->parser_errors)=(account_state()->replies)=(account_state()->rejections)=(account_state()->request_id)=0;
    (account_state()->used_bytes)=(account_state()->total_bytes)=(account_state()->used_tick)=(account_state()->total_tick)=0;
    const wchar_t *suffix=L"\\cache\\Pepper Data\\Shockwave Flash\\UserHome";
    if(!profile||wcslen(profile)+wcslen(suffix)+24>=MAX_PATH){(account_state()->state)=FL_GC_FAILED;(account_state()->last_error)=ERROR_FILENAME_EXCED_RANGE;return;}
    wchar_t dir[MAX_PATH];_snwprintf(dir,MAX_PATH,L"%ls%ls",profile,suffix);
    _snwprintf((account_state()->config_path),MAX_PATH,L"%ls\\.telemetry.cfg",dir);
    /* Never touch the user's global telemetry settings or a custom config. */
    if(!fl_gc_enabled(profile)){if(owned_config())DeleteFileW((account_state()->config_path));return;}
    if(!supported(plugin)){(account_state()->state)=FL_GC_UNSUPPORTED;return;}
    if(GetFileAttributesW((account_state()->config_path))!=INVALID_FILE_ATTRIBUTES&&!owned_config()){(account_state()->state)=FL_GC_FAILED;(account_state()->last_error)=ERROR_ALREADY_EXISTS;return;}
    int error=SHCreateDirectoryExW(NULL,dir,NULL);
    if(error!=ERROR_SUCCESS&&error!=ERROR_ALREADY_EXISTS&&error!=ERROR_FILE_EXISTS){(account_state()->state)=FL_GC_FAILED;(account_state()->last_error)=error;return;}
    WSADATA data;error=WSAStartup(MAKEWORD(2,2),&data);
    if(error){(account_state()->state)=FL_GC_FAILED;(account_state()->last_error)=error;return;}(account_state()->winsock_started)=1;
    (account_state()->listener)=socket(AF_INET,SOCK_STREAM,IPPROTO_TCP);
    BOOL exclusive=TRUE;struct sockaddr_in address={0};address.sin_family=AF_INET;address.sin_addr.s_addr=htonl(INADDR_LOOPBACK);
    if((account_state()->listener)==INVALID_SOCKET||setsockopt((account_state()->listener),SOL_SOCKET,SO_EXCLUSIVEADDRUSE,(const char*)&exclusive,sizeof(exclusive))||
       bind((account_state()->listener),(struct sockaddr*)&address,sizeof(address))||listen((account_state()->listener),CLIENT_LIMIT)){error=WSAGetLastError();goto fail;}
    u_long nonblocking=1;int length=sizeof(address);
    if(ioctlsocket((account_state()->listener),FIONBIO,&nonblocking)||getsockname((account_state()->listener),(struct sockaddr*)&address,&length)){error=WSAGetLastError();goto fail;}
    /* Only basic telemetry; costly stack, object and rendering capture stays off.
       Port 0 gives each account its own loopback endpoint. */
    FILE *file=_wfopen((account_state()->config_path),L"wb");if(!file){error=ERROR_WRITE_FAULT;goto fail;}
    int wrote=fprintf(file,"%sTelemetryAddress=127.0.0.1:%u\nSamplerEnabled=false\nCPUCapture=false\nDisplayObjectCapture=false\nStage3DCapture=false\n",marker,ntohs(address.sin_port));
    int closed=fclose(file);if(wrote<0||closed){error=ERROR_WRITE_FAULT;goto fail;}
    (account_state()->state)=FL_GC_CONNECTING;(account_state()->worker)=CreateThread(NULL,0,serve,fl_state_current(),0,NULL);
    if(!(account_state()->worker)){error=GetLastError();goto fail;}return;
fail:
    fl_gc_stop();(account_state()->state)=FL_GC_FAILED;(account_state()->last_error)=error;
}
int fl_gc_request(void){
    if((account_state()->state)!=FL_GC_CONNECTING||InterlockedCompareExchange(&(account_state()->clients),0,0)<1)return FL_GC_UNAVAILABLE;
    ULONGLONG now=GetTickCount64();if((account_state()->last_request)&&now-(account_state()->last_request)<30000)return FL_GC_COOLDOWN;
    LONG id=InterlockedCompareExchange(&(account_state()->request_id),0,0);id=id>=0xfffffff?1:id+1;
    InterlockedExchange(&(account_state()->request_id),id);InterlockedExchange(&(account_state()->replies),0);InterlockedExchange(&(account_state()->rejections),0);
    InterlockedExchange(&(account_state()->collections_before),InterlockedCompareExchange(&(account_state()->collections),0,0));
    (account_state()->last_request)=now;InterlockedExchange(&(account_state()->pending),1);return FL_GC_QUEUED;
}
void fl_gc_snapshot(FLGCStatus *out){
    out->state=InterlockedCompareExchange(&(account_state()->state),0,0);out->clients=InterlockedCompareExchange(&(account_state()->clients),0,0);
    if(out->state==FL_GC_CONNECTING&&out->clients)out->state=FL_GC_READY;
    out->completed=InterlockedCompareExchange(&(account_state()->completed),0,0);
    out->sent=InterlockedCompareExchange(&(account_state()->sent),0,0);out->error=InterlockedCompareExchange(&(account_state()->last_error),0,0);
    out->collections=InterlockedCompareExchange(&(account_state()->collections),0,0);out->collections_before=InterlockedCompareExchange(&(account_state()->collections_before),0,0);
    out->parser_errors=InterlockedCompareExchange(&(account_state()->parser_errors),0,0);out->replies=InterlockedCompareExchange(&(account_state()->replies),0,0);
    out->rejections=InterlockedCompareExchange(&(account_state()->rejections),0,0);out->request_id=InterlockedCompareExchange(&(account_state()->request_id),0,0);
    out->used_bytes=InterlockedCompareExchange64(&(account_state()->used_bytes),0,0);out->total_bytes=InterlockedCompareExchange64(&(account_state()->total_bytes),0,0);
    out->used_tick=InterlockedCompareExchange64(&(account_state()->used_tick),0,0);out->total_tick=InterlockedCompareExchange64(&(account_state()->total_tick),0,0);
}
void fl_gc_stop(void){
    InterlockedExchange(&(account_state()->stopping),1);
    if((account_state()->worker)){if(WaitForSingleObject((account_state()->worker),2000)!=WAIT_OBJECT_0)return;CloseHandle((account_state()->worker));(account_state()->worker)=NULL;}
    if((account_state()->listener)!=INVALID_SOCKET){closesocket((account_state()->listener));(account_state()->listener)=INVALID_SOCKET;}
    if((account_state()->winsock_started)){WSACleanup();(account_state()->winsock_started)=0;}
    if(*(account_state()->config_path)&&owned_config())DeleteFileW((account_state()->config_path));
    (account_state()->state)=FL_GC_OFF;
}
