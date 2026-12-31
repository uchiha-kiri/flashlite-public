/* Verify an unfamiliar, versioned official plugin off the CEF IO/UI threads.
   Only bytes matching the embedded source or a locally built compatible pair
   select a replacement. All other requests continue through the normal loader. */
#define WIN32_LEAN_AND_MEAN
#include "native_compat.h"
#include "native_gates.h"
#include "battle_replay.h"
#include "module_maintenance.h"
#include "module_signature.h"
#include <winhttp.h>
#include <wincrypt.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <wchar.h>

#define SWF_LIMIT (8u * 1024u * 1024u)
#define PATH_CAP 384
#define ROUTE_LIMIT 128
typedef struct {
    const wchar_t *embedded_path, *stem;
    const char *source_sha, *daily_sha, *filtered_sha;
} Module;
static const Module modules[]={
#include "native_daily_fingerprints.h"
};
typedef struct {
    const Module *module;
    const wchar_t *host;
    wchar_t path[PATH_CAP];
} Target;
#ifdef FL_COMPAT_TEST
static int fixture_digest(const Target *target,char out[65]);
#endif
typedef struct Waiter {cef_request_callback_t *callback; struct Waiter *next;} Waiter;
typedef struct {
    Target target;
    wchar_t app_dir[MAX_PATH];
    char source[65];
    FLWorldBackgroundResource daily, filtered;
    int embedded, pending;
    ULONGLONG retry_at,last_use,generation;
    Waiter *waiters;
} Route;
static Route routes[ROUTE_LIMIT];
static size_t used;
static SRWLOCK lock=SRWLOCK_INIT;
static CONDITION_VARIABLE finished=CONDITION_VARIABLE_INIT;
static int workers,stopping;
/* CEF readers can outlive a timestamped URL. Store each locally verified
   sidecar once for the lifetime of the process, separately from URL entries. */
typedef struct Blob {FLWorldBackgroundResource resource;char sha[65];struct Blob *next;} Blob;
static Blob *blobs;
static SRWLOCK blob_lock=SRWLOCK_INIT;

static const wchar_t *digits(const wchar_t *p){
    const wchar_t *start=p;
    while(*p>=L'0' && *p<=L'9')p++;
    return p==start?NULL:p;
}
static int parse_target(const wchar_t *url,Target *out){
    if(!url)return 0;
    const wchar_t *authority;
    if(!_wcsnicmp(url,L"https://",8))authority=url+8;
    else if(!_wcsnicmp(url,L"http://",7))authority=url+7;
    else return 0;
    const wchar_t *path=wcschr(authority,L'/');
    if(!path)return 0;
    const wchar_t *host=NULL;
    const wchar_t *hosts[]={L"res.huoying.qq.com",L"game.huoying.qq.com"};
    for(size_t i=0;i<2;i++)
        if(path-authority==(ptrdiff_t)wcslen(hosts[i]) && !_wcsnicmp(authority,hosts[i],path-authority))host=hosts[i];
    if(!host||wcsncmp(path,L"/NarutoBeta",11))return 0;
    const wchar_t *p=digits(path+11);
    if(!p||*p!=L'.'||!(p=digits(p+1))||wcsncmp(p,L"Build",5)||!(p=digits(p+5))||*p!=L'/')return 0;
    const wchar_t *file_end=p+wcscspn(p,L"?#");
    const wchar_t *end=file_end+wcscspn(file_end,L"#");
    if(end-path>=PATH_CAP)return 0;
    /* The probe is anonymous. Never forward unknown URL parameters. */
    if(*file_end==L'?'){
        const wchar_t *q=file_end+1;
        if(!wcsncmp(q,L"v=",2)||!wcsncmp(q,L"t=",2)||!wcsncmp(q,L"_=",2))q+=2;
        if(q==end)return 0;
        for(;q<end;q++)if((*q<L'0'||*q>L'9')&&*q!=L'.')return 0;
    }
    for(size_t i=0;i<sizeof(modules)/sizeof(modules[0]);i++){
        const wchar_t *suffix=wcschr(modules[i].embedded_path+1,L'/');
        if(!suffix||file_end-p!=(ptrdiff_t)wcslen(suffix)||wcsncmp(p,suffix,file_end-p))continue;
        if(file_end-path==(ptrdiff_t)wcslen(modules[i].embedded_path)&&!wcsncmp(path,modules[i].embedded_path,file_end-path))return 0;
        if(out){out->module=&modules[i];out->host=host;wmemcpy(out->path,path,end-path);out->path[end-path]=0;}
        return 1;
    }
    return 0;
}
int fl_exchange_inventory_resource(const wchar_t *url,FLWorldBackgroundResource *result){
    const wchar_t *prefix=L"https://res.huoying.qq.com";
    if(!url||wcsncmp(url,prefix,wcslen(prefix)))return 0;
    const wchar_t *path=url+wcslen(prefix);
    if(!wcsstr(path,L"/flash/core/naruto.exui.swf"))return 0;
    for(size_t i=0;i<ARRAYSIZE(modules);i++){
        if(wcscmp(modules[i].stem,L"naruto.exui"))continue;
        size_t n=wcslen(modules[i].embedded_path);
        if(!wcsncmp(path,modules[i].embedded_path,n)&&(!path[n]||path[n]==L'?'||path[n]==L'#'))
            return fl_replay_asset(209,L"application/x-shockwave-flash",result);
        break;
    }
    return 0;
}
int fl_native_compat_candidate(const wchar_t *url){return parse_target(url,NULL);}
static int quarantine_marker(const wchar_t *app_dir,const char *sha,const wchar_t *stem){
    wchar_t marker[MAX_PATH];
    int length=swprintf(marker,MAX_PATH,L"%ls\\assets\\native-daily\\%hs.%ls.blocked",app_dir,sha,stem);
    /* If the marker cannot be inspected, let CEF load the original SWF. */
    if(length<0||length>=MAX_PATH)return 1;
    if(GetFileAttributesW(marker)!=INVALID_FILE_ATTRIBUTES)return 1;
    DWORD error=GetLastError();
    return error!=ERROR_FILE_NOT_FOUND&&error!=ERROR_PATH_NOT_FOUND;
}
int fl_native_compat_quarantined(const wchar_t *url,const wchar_t *app_dir){
    /* The caller has validated the asset origin. Match the entire pinned
       path without query/fragment and touch disk only for a matching SWF. */
    if(!app_dir||!*app_dir||!url)return 0;
    const wchar_t *scheme=wcsstr(url,L"://");
    const wchar_t *path=scheme?wcschr(scheme+3,L'/'):NULL;
    if(!path)return 0;
    size_t n=wcscspn(path,L"?#");
    if(n<4||wcsncmp(path+n-4,L".swf",4))return 0;
    for(size_t i=0;i<ARRAYSIZE(modules);i++){
        const Module *m=&modules[i];
        if(wcslen(m->embedded_path)==n&&!wcsncmp(m->embedded_path,path,n))
            return quarantine_marker(app_dir,m->source_sha,m->stem);
    }
    /* These assets have no daily recipe and must never enter parse_target. */
    for(size_t i=0;i<ARRAYSIZE(fl_independent_pins);i++){
        const wchar_t *p=fl_independent_pins[i].path;
        if(wcslen(p)==n&&!wcsncmp(p,path,n))
            return quarantine_marker(app_dir,fl_independent_pins[i].sha,fl_independent_pins[i].stem);
    }
    return 0;
}

static int sha256(const unsigned char *data,size_t size,char out[65]){
    HCRYPTPROV provider=0;HCRYPTHASH hash=0;BYTE digest[32];DWORD count=sizeof(digest);
    int ok=CryptAcquireContextW(&provider,NULL,NULL,PROV_RSA_AES,CRYPT_VERIFYCONTEXT)
        && CryptCreateHash(provider,CALG_SHA_256,0,0,&hash)
        && CryptHashData(hash,data,(DWORD)size,0) && CryptGetHashParam(hash,HP_HASHVAL,digest,&count,0) && count==32;
    if(ok){
        const char hex[]="0123456789abcdef";
        for(size_t i=0;i<32;i++){out[2*i]=hex[digest[i]>>4];out[2*i+1]=hex[digest[i]&15];}out[64]=0;
    }
    if(hash)CryptDestroyHash(hash);
    if(provider)CryptReleaseContext(provider,0);
    return ok;
}
static int swf_header(const unsigned char *p,size_t n){
    return n>=8 && (p[0]=='C'||p[0]=='F'||p[0]=='Z') && p[1]=='W' && p[2]=='S' && p[3]!=0;
}
static size_t normalize_swf(unsigned char *bytes,size_t size){
    static const unsigned char wrapper[]={'Z','W','S',0,255,255,255,255};
    if(size>=sizeof(wrapper)&&!memcmp(bytes,wrapper,sizeof(wrapper))){
        if(size<19)return 0;
        unsigned char header[8];
        for(int i=0;i<3;i++)header[i]=(bytes[8+i*4]&15)|((bytes[10+i*4]&15)<<4);
        for(int i=0;i<5;i++)header[3+i]=bytes[9+i*2];
        for(size_t i=20;i<size&&i<147;i+=2)bytes[i]^=255;
        memcpy(bytes,header,8);memmove(bytes+8,bytes+19,size-19);size-=11;
    }
    return swf_header(bytes,size)?size:0;
}

static int source_digest(unsigned char *bytes,size_t size,char out[65]){
    size=normalize_swf(bytes,size);
    return size&&sha256(bytes,size,out);
}

static unsigned char *download_public_swf(const wchar_t *host,const wchar_t *path,size_t *length){
    int ok=0;unsigned char *data=NULL;size_t size=0,capacity=0;
    HINTERNET session=WinHttpOpen(L"FlashLite/compat",WINHTTP_ACCESS_TYPE_DEFAULT_PROXY,NULL,NULL,0);
    HINTERNET connection=NULL,request=NULL;
    if(!session)goto end;
    if(!WinHttpSetTimeouts(session,2500,3500,3500,3500))goto end;
    connection=WinHttpConnect(session,host,INTERNET_DEFAULT_HTTPS_PORT,0);
    if(!connection)goto end;
    request=WinHttpOpenRequest(connection,L"GET",path,NULL,WINHTTP_NO_REFERER,
                               WINHTTP_DEFAULT_ACCEPT_TYPES,WINHTTP_FLAG_SECURE);
    DWORD disable=WINHTTP_DISABLE_COOKIES|WINHTTP_DISABLE_AUTHENTICATION|WINHTTP_DISABLE_REDIRECTS;
    if(!request||!WinHttpSetOption(request,WINHTTP_OPTION_DISABLE_FEATURE,&disable,sizeof(disable)))goto end;
    ULONGLONG deadline=GetTickCount64()+12000;
    if(!WinHttpSendRequest(request,NULL,0,NULL,0,0,0)||!WinHttpReceiveResponse(request,NULL))goto end;
    DWORD status=0,count=sizeof(status);
    if(!WinHttpQueryHeaders(request,WINHTTP_QUERY_STATUS_CODE|WINHTTP_QUERY_FLAG_NUMBER,
                            WINHTTP_HEADER_NAME_BY_INDEX,&status,&count,WINHTTP_NO_HEADER_INDEX)||status!=200)goto end;
    unsigned char chunk[16384];
    for(;;){
        DWORD received=0;
        if(GetTickCount64()>deadline||!WinHttpReadData(request,chunk,sizeof(chunk),&received))goto end;
        if(!received)break;
        if(received>SWF_LIMIT-size)goto end;
        if(size+received>capacity){
            size_t need=capacity?capacity*2:sizeof(chunk);
            unsigned char *next=realloc(data,need);
            if(!next)goto end;
            capacity=need;data=next;
        }
        memcpy(data+size,chunk,received);size+=received;
    }
    ok=1;
end:
    if(!ok){free(data);data=NULL;size=0;}
    if(request)WinHttpCloseHandle(request);
    if(connection)WinHttpCloseHandle(connection);
    if(session)WinHttpCloseHandle(session);
    *length=size;
    return data;
}

static int download_digest(const Target *target,char out[65]){
    size_t length;
    unsigned char *data=download_public_swf(target->host,target->path,&length);
    int ok=data&&source_digest(data,length,out);
    free(data);
    return ok;
}

int fl_native_verified_public_swf(const wchar_t *path,const char *expected,FLWorldBackgroundResource *output){
    size_t length;
    unsigned char *data=download_public_swf(L"res.huoying.qq.com",path,&length);
    if(!data)return 0;
    length=normalize_swf(data,length);
    char digest[65];
    if(!length||!sha256(data,length,digest)||strcmp(digest,expected)){
        free(data);
        return 0;
    }
    *output=(FLWorldBackgroundResource){data,length,L"application/x-shockwave-flash"};
    return 1;
}

static int keep_blob(unsigned char *data,size_t size,const char sha[65],FLWorldBackgroundResource *out){
    AcquireSRWLockExclusive(&blob_lock);
    for(Blob *b=blobs;b;b=b->next){
        if(!strcmp(b->sha,sha)){*out=b->resource;ReleaseSRWLockExclusive(&blob_lock);free(data);return 1;}
    }
    Blob *b=malloc(sizeof(*b));
    if(!b){ReleaseSRWLockExclusive(&blob_lock);free(data);return 0;}
    b->resource=(FLWorldBackgroundResource){data,size,L"application/x-shockwave-flash"};
    strcpy(b->sha,sha);*out=b->resource;b->next=blobs;blobs=b;
    ReleaseSRWLockExclusive(&blob_lock);return 1;
}
static int load_signed(const wchar_t *base,const Module *module,int filtered,const char *source,
                       const char *recipe,FLWorldBackgroundResource *out){
    wchar_t path[MAX_PATH];
    if(swprintf(path,MAX_PATH,L"%ls.flm",base)<0)return 0;
    FILE *f=_wfopen(path,L"rb");
    if(!f)return 0;
    long bytes=-1;
    if(!fseek(f,0,SEEK_END))bytes=ftell(f)-64;
    if(bytes<8||bytes>(long)SWF_LIMIT||fseek(f,0,SEEK_SET)){fclose(f);return 0;}
    BYTE sig[64];char digest[65];unsigned char *data=malloc((size_t)bytes);
    int ok=data&&fread(sig,1,sizeof(sig),f)==sizeof(sig)&&fread(data,1,bytes,f)==(size_t)bytes&&fgetc(f)==EOF;
    fclose(f);
    if(!ok||!swf_header(data,bytes)||!sha256(data,bytes,digest)||
       !trusted_pair(sig,module->stem,filtered,source,recipe,digest)){free(data);return 0;}
    return keep_blob(data,(size_t)bytes,digest,out);
}

static ULONGLONG generation(const wchar_t *dir){
    wchar_t path[MAX_PATH];WIN32_FILE_ATTRIBUTE_DATA data;
    if(swprintf(path,MAX_PATH,L"%ls\\assets\\native-daily\\generation",dir)<0||
       !GetFileAttributesExW(path,GetFileExInfoStandard,&data))return 0;
    return ((ULONGLONG)data.ftLastWriteTime.dwHighDateTime<<32)|data.ftLastWriteTime.dwLowDateTime;
}

static int load_sidecar(const Route *route,const char source[65],int filtered,FLWorldBackgroundResource *output){
    const Module *module=route->target.module;
    const char *baseline=filtered?module->filtered_sha:module->daily_sha;
    if(!*baseline)return 0;
    wchar_t base[MAX_PATH],file[MAX_PATH];
    int length=swprintf(base,MAX_PATH,L"%ls\\assets\\native-daily\\%hs.%ls%ls",route->app_dir,source,
                        module->stem,filtered?L".filtered":L"");
    if(length<0||length+8>=MAX_PATH)return 0;
    if(load_signed(base,module,filtered,source,baseline,output))return 1;
    swprintf(file,MAX_PATH,L"%ls.sha256",base);
    FILE *f=_wfopen(file,L"rb");
    if(!f)return 0;
    char pair[134];size_t n=fread(pair,1,sizeof(pair),f);fclose(f);
    if(n&&pair[n-1]=='\n')n--;
    if(n&&pair[n-1]=='\r')n--;
    if(n!=129||pair[64]!=' '||memcmp(pair,baseline,64))return 0;
    swprintf(file,MAX_PATH,L"%ls.swf",base);
    f=_wfopen(file,L"rb");
    if(!f)return 0;
    long bytes=-1;
    if(!fseek(f,0,SEEK_END))bytes=ftell(f);
    if(bytes<8||bytes>(long)SWF_LIMIT||fseek(f,0,SEEK_SET)){fclose(f);return 0;}
    unsigned char *data=malloc((size_t)bytes);char actual[65];
    int ok=data && fread(data,1,(size_t)bytes,f)==(size_t)bytes && fgetc(f)==EOF
        && swf_header(data,bytes) && sha256(data,bytes,actual) && !memcmp(actual,pair+65,64);
    fclose(f);
    if(!ok){free(data);return 0;}
    if(!trusted_pair(NULL,module->stem,filtered,source,baseline,actual)){
#ifdef FL_COMPAT_TEST
        if(!fixture_authorized(data,(size_t)bytes,filtered))
#endif
        {free(data);return 0;}
    }
    return keep_blob(data,(size_t)bytes,actual,output);
}

#ifndef FL_COMPAT_TEST
#include "local_exchange.inc"
#endif

static int lookup(const Target *target){
    for(size_t i=0;i<used;i++)
        if(!wcscmp(routes[i].target.host,target->host)&&!wcscmp(routes[i].target.path,target->path))return (int)i;
    return -1;
}
static int cache_slot(ULONGLONG now){
    if(used<ROUTE_LIMIT)return (int)used++;
    int oldest=-1;
    for(size_t i=0;i<used;i++){
        /* Let asynchronously resumed CEF requests finish selecting their bytes. */
        if(routes[i].pending||now-routes[i].last_use<5000)continue;
        if(oldest<0||routes[i].last_use<routes[oldest].last_use)oldest=(int)i;
    }
    if(oldest>=0)memset(&routes[oldest],0,sizeof(routes[oldest]));
    return oldest;
}
static DWORD WINAPI verify(LPVOID arg){
    Route *route=arg;
    char digest[65];FLWorldBackgroundResource daily=route->daily,filtered=route->filtered;
    memcpy(digest,route->source,sizeof(digest));
#ifdef FL_COMPAT_TEST
    int hashed=*digest || fixture_digest(&route->target,digest);
#else
    unsigned char *official=NULL;
    size_t length=0;
    const Target *target=&route->target;
    int local=!wcscmp(target->module->stem,L"naruto.exui")&&!daily.data;
    int hashed;
    if(local){
        official=download_public_swf(target->host,target->path,&length);
        length=official?normalize_swf(official,length):0;
        hashed=length&&sha256(official,length,digest);
    }else hashed=*digest || download_digest(target,digest);
#endif
    int embedded=hashed&&!strcmp(digest,route->target.module->source_sha);
    int missing=0;
    if(hashed&&!embedded){
        if(!daily.data)load_sidecar(route,digest,0,&daily);
        if(!filtered.data && *route->target.module->filtered_sha)load_sidecar(route,digest,1,&filtered);
#ifndef FL_COMPAT_TEST
        if(local&&!daily.data)exchange_local(route->app_dir,official,length,digest,&daily);
#endif
        missing=!daily.data || (*route->target.module->filtered_sha&&!filtered.data);
        if(missing){
#ifdef FL_COMPAT_TEST
            fl_start_module_maintenance();
#else
            /* Never block the game for an optional broadcast filter alone. */
            if(!daily.data){
                fl_wait_module_maintenance();
                load_sidecar(route,digest,0,&daily);
                if(!filtered.data&&*route->target.module->filtered_sha)load_sidecar(route,digest,1,&filtered);
                missing=!daily.data||(*route->target.module->filtered_sha&&!filtered.data);
            }else fl_start_module_maintenance();
#endif
        }
    }
#ifndef FL_COMPAT_TEST
    free(official);
#endif
    AcquireSRWLockExclusive(&lock);
    route->embedded=embedded;route->daily=daily;route->filtered=filtered;
    if(hashed)memcpy(route->source,digest,sizeof(digest));
    route->retry_at=!hashed?GetTickCount64()+60000:missing?GetTickCount64()+15000:0;
    route->pending=0;route->last_use=GetTickCount64();
    Waiter *waiting=route->waiters;route->waiters=NULL;
    ReleaseSRWLockExclusive(&lock);
    while(waiting){
        Waiter *next=waiting->next;
        waiting->callback->cont(waiting->callback,1);
        waiting->callback->base.release(&waiting->callback->base);
        free(waiting);waiting=next;
    }
    AcquireSRWLockExclusive(&lock);
    workers--;WakeAllConditionVariable(&finished);ReleaseSRWLockExclusive(&lock);
    return 0;
}
int fl_native_compat_begin(const wchar_t *url,const wchar_t *app_dir,cef_request_callback_t *callback){
    Target target;
    if(!callback||!app_dir||!*app_dir||wcslen(app_dir)>=MAX_PATH||!parse_target(url,&target))return 0;
    ULONGLONG epoch=generation(app_dir);
    AcquireSRWLockExclusive(&lock);
    int async=0,index=lookup(&target);
    ULONGLONG now=GetTickCount64();
    if(stopping)goto end;
    if(index<0){
        index=cache_slot(now);
        if(index<0)goto end;
        routes[index].target=target;
        wcscpy(routes[index].app_dir,app_dir);
    }else{
        routes[index].last_use=now;
        if(!routes[index].pending&&routes[index].generation!=epoch){
            /* Old blobs are retained until all outstanding CEF readers exit. */
            routes[index].source[0]=0;routes[index].embedded=0;
            routes[index].daily=routes[index].filtered=(FLWorldBackgroundResource){0};
        }else if(!routes[index].pending&&(!routes[index].retry_at||routes[index].retry_at>now))goto end;
    }
    Route *route=&routes[index];
    route->last_use=now;
    Waiter *waiter=malloc(sizeof(*waiter));
    if(!waiter){if(!route->pending)route->retry_at=GetTickCount64()+60000;goto end;}
    waiter->callback=callback;waiter->next=route->waiters;route->waiters=waiter;
    if(!route->pending){
        route->generation=epoch;route->pending=1;workers++;
        if(!QueueUserWorkItem(verify,route,WT_EXECUTELONGFUNCTION)){
            route->retry_at=GetTickCount64()+60000;
            route->pending=0;workers--;route->waiters=waiter->next;free(waiter);goto end;
        }
    }
    async=1;
end:
    ReleaseSRWLockExclusive(&lock);return async;
}
int fl_native_compat_resource(const wchar_t *url,int filtered,FLWorldBackgroundResource *result){
    Target target;if(!parse_target(url,&target))return 0;
    FLWorldBackgroundResource value={0};int embedded=0;
    AcquireSRWLockShared(&lock);
    int index=lookup(&target);
    filtered=filtered&&*target.module->filtered_sha;
    if(index>=0){
        embedded=routes[index].embedded;
        value=filtered&&routes[index].filtered.data?routes[index].filtered:routes[index].daily;
    }
    ReleaseSRWLockShared(&lock);
    if(embedded){
        wchar_t baked[PATH_CAP];
        swprintf(baked,PATH_CAP,L"https://res.huoying.qq.com%ls",target.module->embedded_path);
        if(!wcscmp(target.module->stem,L"naruto.exui"))return fl_exchange_inventory_resource(baked,result);
        return filtered?fl_broadcast_resource(baked,result):fl_native_gates_resource(baked,result);
    }
    if(value.data&&result)*result=value;
    return value.data!=NULL;
}
void fl_native_compat_stop(void){
    AcquireSRWLockExclusive(&lock);stopping=1;
    while(workers)SleepConditionVariableSRW(&finished,&lock,INFINITE,0);
    ReleaseSRWLockExclusive(&lock);
}
void fl_native_compat_clear(void){
#ifndef FL_COMPAT_TEST
    fl_close_module_maintenance();
    exchange_cached=(FLWorldBackgroundResource){0};
    exchange_key[0]=0;
#endif
    while(blobs){Blob *b=blobs;blobs=b->next;free((void*)b->resource.data);free(b);}
}
