/* Offline update regression tests; an explicitly supplied --probe URL only reads a public SWF. */
#define FL_COMPAT_TEST
#include <string.h>
static int fixture_authorized(const unsigned char *data,size_t size,int filtered){
    const unsigned char expected[]={'F','W','S',9,9,0,0,0,(unsigned char)filtered};
    return size==sizeof(expected)&&!memcmp(data,expected,sizeof(expected));
}
#include "../src/native_compat.c"
#include <assert.h>

int fl_replay_asset(int id,const wchar_t *mime,FLWorldBackgroundResource *out){
    assert(id==209 && !wcscmp(mime,L"application/x-shockwave-flash"));
    if(out)*out=(FLWorldBackgroundResource){(const unsigned char*)"exchange",8,mime};
    return 1;
}
static HANDLE release_probe,completed;
static LONG network_count,resumed,released,maintenance;
static int use_cdn;
static char reply_digest[65];
static int fixture_digest(const Target *t,char out[65]){
    InterlockedIncrement(&network_count);
    if(use_cdn)return download_digest(t,out);
    assert(WaitForSingleObject(release_probe,5000)==WAIT_OBJECT_0);
    memcpy(out,reply_digest,65);return *out!=0;
}
void fl_start_module_maintenance(void){InterlockedIncrement(&maintenance);}
static void CEF_CALLBACK did_continue(cef_request_callback_t *self,int allow){
    (void)self;assert(allow);InterlockedIncrement(&resumed);
}
static int CEF_CALLBACK did_release(cef_base_ref_counted_t *base){
    (void)base;InterlockedIncrement(&released);SetEvent(completed);return 0;
}
static void wait_releases(LONG expected){
    DWORD start=GetTickCount();
    while(InterlockedCompareExchange(&released,0,0)<expected){
        assert(GetTickCount()-start<5000);WaitForSingleObject(completed,100);
    }
    assert(resumed==expected);
}
static char *read_digest(const wchar_t *path,int original,char out[65]){
    FILE *f=_wfopen(path,L"rb");assert(f);
    fseek(f,0,SEEK_END);long size=ftell(f);rewind(f);
    unsigned char *data=malloc(size);assert(fread(data,1,size,f)==(size_t)size);fclose(f);
    assert(original?source_digest(data,size,out):sha256(data,size,out));free(data);return out;
}
static void write_data(const wchar_t *path,const void *data,size_t size){
    FILE *f=_wfopen(path,L"wb");assert(f&&fwrite(data,1,size,f)==size);fclose(f);
}
static void make_sidecar(const Route *r,const char *digest,int filtered,const char *anchor,int corrupt){
    wchar_t base[MAX_PATH],path[MAX_PATH];
    swprintf(base,MAX_PATH,L"%ls\\assets\\native-daily\\%hs.%ls%ls",r->app_dir,digest,r->target.module->stem,
        filtered?L".filtered":L"");
    unsigned char body[]={'F','W','S',9,9,0,0,0,0};body[8]=(unsigned char)filtered;
    swprintf(path,MAX_PATH,L"%ls.swf",base);write_data(path,body,sizeof(body));
    char actual[65],pair[133];assert(sha256(body,sizeof(body),actual));
    snprintf(pair,sizeof(pair),"%s %s\n",anchor,actual);
    if(corrupt)pair[70]^=1;
    swprintf(path,MAX_PATH,L"%ls.sha256",base);write_data(path,pair,strlen(pair));
}
int wmain(int argc,wchar_t **argv){
    if(argc==3&&!wcscmp(argv[1],L"--probe")){
        Target target;char digest[65];assert(parse_target(argv[2],&target));
        if(!download_digest(&target,digest))return 2;
        printf("%s\n",digest);return 0;
    }
    if(argc==4&&!wcscmp(argv[1],L"--installed")){
        Target target;assert(parse_target(argv[3],&target));
        cef_request_callback_t cb={0};cb.base.release=did_release;cb.cont=did_continue;
        use_cdn=1;completed=CreateEventW(NULL,FALSE,FALSE,NULL);assert(completed);
        assert(fl_native_compat_begin(argv[3],argv[2],&cb));wait_releases(1);
        FLWorldBackgroundResource standard,alternate;char digest[65];
        assert(fl_native_compat_resource(argv[3],0,&standard)&&sha256(standard.data,standard.size,digest));
        printf("daily %s\n",digest);
        assert(fl_native_compat_resource(argv[3],1,&alternate)&&sha256(alternate.data,alternate.size,digest));
        if(*target.module->filtered_sha){assert(standard.data!=alternate.data);printf("filtered %s\n",digest);}
        fl_native_compat_stop();fl_native_compat_clear();CloseHandle(completed);return 0;
    }
    assert(argc==2); /* fresh, private scratch directory */
    const wchar_t *changed=L"https://res.huoying.qq.com/NarutoBeta11.99Build302/flash/operatingActivity/OperatingActivityPlugin.swf";
    const wchar_t *same=L"https://res.huoying.qq.com/NarutoBeta11.98Build302/flash/operatingActivity/OperatingActivityPlugin.swf";
    Target target;assert(parse_target(changed,&target));
    assert(!parse_target(L"https://res.huoying.qq.com.evil/NarutoBeta11.99Build302/flash/ai/AIPlugin.swf",NULL));
    assert(!parse_target(L"https://res.huoying.qq.com/NarutoBeta11.99Build302/flash/ai/../ai/AIPlugin.swf",NULL));
    assert(!parse_target(L"https://res.huoying.qq.com/NarutoBeta11.37Build301/flash/ai/AIPlugin.swf",NULL));
    assert(!parse_target(L"https://res.huoying.qq.com/NarutoBeta11.99Build302/flash/ai/AIPlugin.swf?auth=test",NULL));
    assert(parse_target(L"https://res.huoying.qq.com/NarutoBeta11.99Build302/flash/ai/AIPlugin.swf?v=1#x",&target)
        &&!wcschr(target.path,L'#'));
    char raw[65],plain[65];
    assert(!strcmp(read_digest(L"build/native-daily/AIPlugin.swf.original",1,raw),
                   read_digest(L"build/native-daily/AIPlugin.swf",0,plain)));
    assert(!strcmp(raw,target.module->source_sha));
    wchar_t dir[MAX_PATH];swprintf(dir,MAX_PATH,L"%ls\\assets",argv[1]);assert(CreateDirectoryW(dir,NULL));
    wcscat(dir,L"\\native-daily");assert(CreateDirectoryW(dir,NULL));
    const wchar_t *pinned=L"https://res.huoying.qq.com/NarutoBeta11.37Build301/flash/ai/AIPlugin.swf?signed=ignored";
    assert(!fl_native_compat_quarantined(pinned,argv[1]));
    wchar_t marker[MAX_PATH];swprintf(marker,MAX_PATH,L"%ls\\%hs.AIPlugin.blocked",dir,target.module->source_sha);
    write_data(marker,"changed",7); /* Even interrupted/corrupt metadata cannot re-enable the stale patch. */
    assert(fl_native_compat_quarantined(pinned,argv[1])&&!fl_native_compat_quarantined(changed,argv[1]));
    assert(DeleteFileW(marker)&&!fl_native_compat_quarantined(pinned,argv[1]));
    release_probe=CreateEventW(NULL,TRUE,FALSE,NULL);completed=CreateEventW(NULL,FALSE,FALSE,NULL);assert(release_probe&&completed);
    cef_request_callback_t cb={0};cb.base.release=did_release;cb.cont=did_continue;
    assert(parse_target(same,&target));strcpy(reply_digest,target.module->source_sha);
    assert(fl_native_compat_begin(same,argv[1],&cb));assert(fl_native_compat_begin(same,argv[1],&cb));
    SetEvent(release_probe);wait_releases(2);assert(network_count==1);
    assert(!fl_native_compat_begin(same,argv[1],&cb));
    FLWorldBackgroundResource normal,filtered;
    assert(fl_native_compat_resource(same,0,&normal)&&fl_native_compat_resource(same,1,&filtered)&&normal.data!=filtered.data);
    assert(!maintenance);
    memset(reply_digest,'a',64);reply_digest[64]=0;
    assert(fl_native_compat_begin(changed,argv[1],&cb));wait_releases(3);
    assert(!fl_native_compat_resource(changed,0,&normal)&&!fl_native_compat_resource(changed,1,&filtered));
    assert(maintenance==1&&network_count==2);
    int idx=parse_target(changed,&target)?lookup(&target):-1;assert(idx>=0);
    Route *route=&routes[idx];const Module *module=route->target.module;
    make_sidecar(route,reply_digest,0,module->filtered_sha,0);
    assert(!load_sidecar(route,reply_digest,0,&normal)); /* newer/different embedded bridge */
    make_sidecar(route,reply_digest,0,module->daily_sha,1);
    assert(!load_sidecar(route,reply_digest,0,&normal)); /* corrupted payload */
    make_sidecar(route,reply_digest,0,module->daily_sha,0);
    AcquireSRWLockExclusive(&lock);route->retry_at=1;ReleaseSRWLockExclusive(&lock);
    assert(fl_native_compat_begin(changed,argv[1],&cb));wait_releases(4);
    assert(fl_native_compat_resource(changed,0,&normal)&&fl_native_compat_resource(changed,1,&filtered)&&filtered.data==normal.data);
    const unsigned char *held=normal.data;
    make_sidecar(route,reply_digest,1,module->filtered_sha,0);
    AcquireSRWLockExclusive(&lock);route->retry_at=1;ReleaseSRWLockExclusive(&lock);
    assert(fl_native_compat_begin(changed,argv[1],&cb));wait_releases(5);
    assert(fl_native_compat_resource(changed,0,&normal)&&normal.data==held);
    assert(fl_native_compat_resource(changed,1,&filtered)&&filtered.data[8]==1&&network_count==2);
    const wchar_t *exchange=L"https://res.huoying.qq.com/NarutoBeta99.99Build301/flash/core/naruto.exui.swf?v=3";
    assert(parse_target(exchange,&target)&&!wcscmp(target.module->stem,L"naruto.exui"));
    wchar_t known[PATH_CAP];
    swprintf(known,PATH_CAP,L"https://res.huoying.qq.com%ls?123",target.module->embedded_path);
    assert(fl_exchange_inventory_resource(known,NULL)&&!fl_exchange_inventory_resource(exchange,NULL));
    strcpy(reply_digest,target.module->source_sha);
    assert(fl_native_compat_begin(exchange,argv[1],&cb));wait_releases(6);
    FLWorldBackgroundResource shop;
    assert(fl_native_compat_resource(exchange,1,&shop)&&shop.size==8);
    /* Force cache saturation with timestamp-style URLs. Active reads retain
       their immutable data even after their URL is the least recently used. */
    AcquireSRWLockExclusive(&lock);
    ULONGLONG now=GetTickCount64();
    while(used<ROUTE_LIMIT){int fresh=cache_slot(now);routes[fresh].last_use=now;}
    for(size_t i=0;i<used;i++)routes[i].last_use=now;
    assert(cache_slot(now)==-1);routes[idx].last_use=now-10000;
    assert(cache_slot(now)==idx&&held[8]==0&&filtered.data[8]==1);
    ReleaseSRWLockExclusive(&lock);
    fl_native_compat_stop();fl_native_compat_clear();CloseHandle(completed);CloseHandle(release_probe);
    puts("Native daily version verification, parallel requests, sidecar integrity, filter variants and delayed install passed.");return 0;
}
