#ifndef FLASHLITE_UI_THEME_H
#define FLASHLITE_UI_THEME_H
#include <windows.h>
#include <string.h>
#include <wchar.h>
#include "data_paths.h"

/* One appearance preference for the shell, all local start pages and the
   separate helper. Isolated host tests use the same private profile root
   as their test accounts. No profile, account or automation writes here. */
static wchar_t fl_theme_dir_[MAX_PATH],fl_theme_file_[MAX_PATH];
static const char *const fl_theme_ids_[]={"leaf","simple","classic"};
static int fl_theme_last_;
static inline void fl_theme_start(int isolated,const wchar_t *group){
    fl_theme_dir_[0]=fl_theme_file_[0]=0;fl_theme_last_=0;
    if(isolated){
        wchar_t local[MAX_PATH];
        DWORD n=GetEnvironmentVariableW(L"LOCALAPPDATA",local,MAX_PATH);
        if(!n||n>=MAX_PATH||!group||!*group||wcslen(group)>31||wcsspn(group,L"0123456789")!=wcslen(group))return;
        if(swprintf(fl_theme_dir_,MAX_PATH,L"%ls\\FlashLiteSharedPreviewTests-%ls",local,group)<0)return;
    }else if(!fl_normal_data_root(fl_theme_dir_))return;
    if(wcslen(fl_theme_dir_)+20>=MAX_PATH)return;
    swprintf(fl_theme_file_,MAX_PATH,L"%ls\\ui-theme.txt",fl_theme_dir_);
}
static inline int fl_theme_get(void){
    if(!*fl_theme_file_)return 0;
    HANDLE h=CreateFileW(fl_theme_file_,GENERIC_READ,FILE_SHARE_READ|FILE_SHARE_WRITE|FILE_SHARE_DELETE,NULL,
        OPEN_EXISTING,FILE_ATTRIBUTE_NORMAL|FILE_FLAG_OPEN_REPARSE_POINT,NULL);
    if(h==INVALID_HANDLE_VALUE){
        if(GetLastError()==ERROR_FILE_NOT_FOUND)fl_theme_last_=0;
        return fl_theme_last_;
    }
    char bytes[16];DWORD n=0;
    BOOL ok=ReadFile(h,bytes,sizeof(bytes),&n,NULL);CloseHandle(h);
    if(!ok)return fl_theme_last_;
    if(n&&bytes[n-1]=='\n')--n;
    if(n&&bytes[n-1]=='\r')--n;
    for(int t=0;t<3;t++)
        if(n==strlen(fl_theme_ids_[t])&&!memcmp(bytes,fl_theme_ids_[t],n))return fl_theme_last_=t;
    return fl_theme_last_=0;
}
static inline int fl_theme_set(int t){
    if(!*fl_theme_file_||t<0||t>2)return 0;
    wchar_t tmp[MAX_PATH];
    if(!GetTempFileNameW(fl_theme_dir_,L"flt",0,tmp))return 0;
    HANDLE h=CreateFileW(tmp,GENERIC_WRITE,0,NULL,TRUNCATE_EXISTING,FILE_ATTRIBUTE_NORMAL,NULL);
    int ok=0;
    if(h!=INVALID_HANDLE_VALUE){
        DWORD written=0,n=(DWORD)strlen(fl_theme_ids_[t]);
        ok=WriteFile(h,fl_theme_ids_[t],n,&written,NULL)&&written==n;
        CloseHandle(h);
    }
    if(ok&&MoveFileExW(tmp,fl_theme_file_,MOVEFILE_REPLACE_EXISTING|MOVEFILE_WRITE_THROUGH)){
        fl_theme_last_=t;return 1;
    }
    DeleteFileW(tmp);return 0;
}
#endif
