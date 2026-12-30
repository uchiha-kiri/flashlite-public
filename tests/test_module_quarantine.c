/* Exercise the real resource selection order without a CEF instance.
   test_module_quarantine.py supplies a private scratch path and the helper's
   entire release inventory on stdin. No network or account files are used. */
#include "../src/battle_background.c"
#include <assert.h>

int fl_broadcasts_blocked(void){return 1;}
int fl_replay_capture_resource(const wchar_t *url,FLWorldBackgroundResource *out){
    (void)url;(void)out;return 0;
}
int fl_replay_asset(int id,const wchar_t *mime,FLWorldBackgroundResource *out){
    assert(id==209);
    if(out)*out=(FLWorldBackgroundResource){(const unsigned char*)"exchange",8,mime};
    return 1;
}

int wmain(int argc,wchar_t **argv){
    assert(argc==2&&wcslen(argv[1])<MAX_PATH);
    wcscpy(account_state()->app_dir,argv[1]);
    char path[256],stem[96],sha[65];int independent,count=0,extras=0;
    while(scanf("%255s %95s %64s %d",path,stem,sha,&independent)==4){
        wchar_t url[512],marker[MAX_PATH];
        assert(swprintf(url,ARRAYSIZE(url),L"https://res.huoying.qq.com/%hs",path)>0);
        assert(swprintf(marker,ARRAYSIZE(marker),L"%ls\\assets\\native-daily\\%hs.%hs.blocked",argv[1],sha,stem)>0);
        assert(!fl_native_compat_quarantined(url,argv[1]));
        FLWorldBackgroundResource value={0};
        int kind=module_kind(url,&value);
        if(!value.data)fprintf(stderr,"Missing embedded choice: %s (%d)\n",path,kind);
        assert(value.data&&value.size&&kind!=9);
        HANDLE file=CreateFileW(marker,GENERIC_WRITE,0,NULL,CREATE_NEW,FILE_ATTRIBUTE_NORMAL,NULL);
        assert(file!=INVALID_HANDLE_VALUE&&CloseHandle(file));
        /* Even an empty marker must prevent every embedded replacement. */
        size_t len=wcslen(url);
        const wchar_t *suffixes[]={L"",L"?v=123",L"#fragment",L"?token=irrelevant#fragment"};
        for(unsigned i=0;i<ARRAYSIZE(suffixes);i++){
            wcscpy(url+len,suffixes[i]);
            FLWorldBackgroundResource blocked={0};
            assert(module_kind(url,NULL)==9&&module_kind(url,&blocked)==9);
            assert(!blocked.data&&!blocked.size);
        }
        wcscpy(url+len,L".other.swf");
        assert(!fl_native_compat_quarantined(url,argv[1]));
        url[len]=0;
        wchar_t other[512];char *relative=strchr(path,'/');assert(relative);
        assert(swprintf(other,ARRAYSIZE(other),L"https://res.huoying.qq.com/NarutoBeta999.99Build999%hs",relative)>0);
        assert(!fl_native_compat_quarantined(other,argv[1]));
        assert(fl_native_compat_candidate(other)==!independent);
        assert(DeleteFileW(marker));
        FLWorldBackgroundResource restored={0};
        assert(module_kind(url,&restored)==kind&&restored.data==value.data);
        count++;extras+=independent;
    }
    assert(count==29&&extras==4);
    fl_state_shutdown();
    printf("PASS: %d pinned replacements including %d independent modules, quarantine and restoration\n",count,extras);
    return 0;
}
