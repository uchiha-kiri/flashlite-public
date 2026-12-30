#include <wchar.h>
#include "native_gates.h"
#include "native_gates_data.h"
#include "native_daily_data.h"
#include "broadcast_filter_data.h"

static int matches_module(const wchar_t *path,const wchar_t *expected){
    size_t length=wcslen(expected);
    return !wcsncmp(path,expected,length)
        && (!path[length]||path[length]==L'?'||path[length]==L'#');
}

int fl_broadcast_resource(const wchar_t *url,FLWorldBackgroundResource *result){
    const wchar_t *scheme=url?wcsstr(url,L"://"):NULL;
    const wchar_t *path=scheme?wcschr(scheme+3,L'/'):NULL;
    if(!path)return 0;
    for(size_t i=0;i<sizeof(broadcast_filter_resources)/sizeof(broadcast_filter_resources[0]);i++){
        if(matches_module(path,broadcast_filter_resources[i].path)){
            if(result)*result=(FLWorldBackgroundResource){broadcast_filter_resources[i].data,
                broadcast_filter_resources[i].size,L"application/x-shockwave-flash"};
            return 1;
        }
    }
    return 0;
}

int fl_native_gates_resource(const wchar_t *url,FLWorldBackgroundResource *result){
    if(!url)return 0;const wchar_t *scheme=wcsstr(url,L"://");if(!scheme)return 0;
    const wchar_t *path=wcschr(scheme+3,L'/');if(!path)return 0;
    for(size_t i=0;i<sizeof(native_daily_resources)/sizeof(native_daily_resources[0]);i++){
        if(matches_module(path,native_daily_resources[i].path)){
            if(result)*result=(FLWorldBackgroundResource){native_daily_resources[i].data,native_daily_resources[i].size,L"application/x-shockwave-flash"};return 1;
        }
    }
    const wchar_t *expected=L"/NarutoBeta6.38Build302/flash/huntLife/HuntLifePlugin.swf";size_t n=wcslen(expected);
    if(wcsncmp(path,expected,n)||(path[n]&&path[n]!=L'?'&&path[n]!=L'#'))return 0;
    if(result)*result=(FLWorldBackgroundResource){native_gates_swf,sizeof(native_gates_swf),L"application/x-shockwave-flash"};return 1;
}
