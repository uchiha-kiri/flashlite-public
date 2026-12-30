/* Exercise production validation and cache transition with a signed offline pack. */
#include <assert.h>
#include "../src/native_compat.c"
int fl_replay_asset(int id,const wchar_t *mime,FLWorldBackgroundResource *r){return 0;}
int fl_broadcast_resource(const wchar_t *url,FLWorldBackgroundResource *r){return 0;}
int fl_native_gates_resource(const wchar_t *url,FLWorldBackgroundResource *r){return 0;}
void fl_start_module_maintenance(void){}
void fl_close_module_maintenance(void){}
void fl_wait_module_maintenance(void){}
int wmain(int argc,wchar_t **argv){
    assert(argc==3&&wcslen(argv[2])==78);
    wchar_t file[MAX_PATH];char source[65];
    for(int i=0;i<64;i++)source[i]=(char)argv[2][i];source[64]=0;
    Route route={0};wcscpy(route.app_dir,argv[1]);
    assert(parse_target(L"https://res.huoying.qq.com/NarutoBeta11.44Build302/flash/dungeon/DungeonPlugin.swf",&route.target));
    FLWorldBackgroundResource value;
    assert(load_sidecar(&route,source,0,&value));
    assert(value.size>8);
    swprintf(file,MAX_PATH,L"%ls\\assets\\native-daily\\%ls.flm",argv[1],argv[2]);
    FILE *f=_wfopen(file,L"r+b");assert(f);
    int saved=fgetc(f);rewind(f);fputc(saved^1,f);fclose(f);
    assert(!load_sidecar(&route,source,0,&value));
    f=_wfopen(file,L"r+b");assert(f);fputc(saved,f);fclose(f);
    assert(load_sidecar(&route,source,0,&value));
    assert(generation(argv[1]));
    fl_native_compat_clear();
    puts("Production DLL-free C loader accepted signed DungeonPlugin, rejected one-bit signature change and reloaded.");
    return 0;
}
