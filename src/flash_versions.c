#define UNICODE
#define _UNICODE
#define WIN32_LEAN_AND_MEAN
#include "flash_versions.h"
#include <stdio.h>
#include <stdlib.h>
#include <wchar.h>

static int plugin_version(const wchar_t *path,DWORD *ms,DWORD *ls){
    /* Do not load DLLs merely to list them. Only accept 64-bit Pepper PE DLLs. */
    FILE *f=_wfopen(path,L"rb");IMAGE_DOS_HEADER dos;IMAGE_NT_HEADERS64 pe;int valid=0;
    if(!f)return 0;
    if(fread(&dos,1,sizeof(dos),f)==sizeof(dos)&&dos.e_magic==IMAGE_DOS_SIGNATURE&&dos.e_lfanew>0&&dos.e_lfanew<1024*1024&&
       !fseek(f,dos.e_lfanew,SEEK_SET)&&fread(&pe,1,sizeof(pe),f)==sizeof(pe))
        valid=pe.Signature==IMAGE_NT_SIGNATURE&&pe.FileHeader.Machine==IMAGE_FILE_MACHINE_AMD64&&
              (pe.FileHeader.Characteristics&IMAGE_FILE_DLL)&&pe.OptionalHeader.Magic==IMAGE_NT_OPTIONAL_HDR64_MAGIC;
    fclose(f);if(!valid)return 0;
    DWORD ignored=0,size=GetFileVersionInfoSizeW(path,&ignored);if(!size||size>1024*1024)return 0;
    void *data=malloc(size);if(!data)return 0;VS_FIXEDFILEINFO *info=NULL;UINT length=0;valid=0;
    if(GetFileVersionInfoW(path,0,size,data)&&VerQueryValueW(data,L"\\",(void**)&info,&length)&&length>=sizeof(*info)){
        *ms=info->dwFileVersionMS;*ls=info->dwFileVersionLS;valid=1;
    }free(data);return valid;
}
int fl_flash_versions(FLFlashVersion *items,int capacity){
    wchar_t root[MAX_PATH],pattern[MAX_PATH];DWORD len=GetModuleFileNameW(NULL,root,MAX_PATH);if(!len||len>=MAX_PATH)return 0;
    wchar_t *tail=wcsrchr(root,L'\\');if(!tail)return 0;*tail=0;
    if(wcslen(root)>MAX_PATH-150)return 0;
    wcscat(root,L"\\runtime\\flash\\");_snwprintf(pattern,MAX_PATH-1,L"%lspepflashplayer*.dll",root);
    WIN32_FIND_DATAW entry;HANDLE find=FindFirstFileW(pattern,&entry);int count=0;
    if(find==INVALID_HANDLE_VALUE)return 0;
    do{
        if((entry.dwFileAttributes&FILE_ATTRIBUTE_DIRECTORY)||wcslen(entry.cFileName)>=128)continue;
        FLFlashVersion item={0};DWORD ms,ls;
        _snwprintf(item.path,MAX_PATH-1,L"%ls%ls",root,entry.cFileName);
        if(!plugin_version(item.path,&ms,&ls))continue;
        wcscpy(item.filename,entry.cFileName);
        _snwprintf(item.label,159,L"Flash %u.%u.%u.%u%ls",HIWORD(ms),LOWORD(ms),HIWORD(ls),LOWORD(ls),
            !wcscmp(entry.cFileName,L"pepflashplayer64_34_0_0_376.dll")?L"（64 位 PPAPI 试验版）":
            !wcscmp(entry.cFileName,L"NPSWF32_34_0_0_376.dll")?L"（Clean Flash 社区版）":L"（外部插件）");
        items[count++]=item;
    }while(count<capacity&&FindNextFileW(find,&entry));FindClose(find);return count;
}
int fl_flash_selected(const wchar_t *profile,FLFlashVersion *items,int count){
    wchar_t ini[MAX_PATH],name[128];_snwprintf(ini,MAX_PATH-1,L"%ls\\preferences.ini",profile);ini[MAX_PATH-1]=0;
    GetPrivateProfileStringW(L"Player",L"FlashPlugin",L"pepflashplayer64_34_0_0_376.dll",name,128,ini);
    for(int i=0;i<count;i++)if(!wcscmp(items[i].filename,name))return i;return -1;
}
int fl_flash_save(const wchar_t *profile,const wchar_t *filename){
    wchar_t ini[MAX_PATH];_snwprintf(ini,MAX_PATH-1,L"%ls\\preferences.ini",profile);ini[MAX_PATH-1]=0;
    return WritePrivateProfileStringW(L"Player",L"FlashPlugin",filename,ini)!=0;
}
int fl_flash_resolve(const wchar_t *profile,wchar_t *path){
    /* Explicit per-account choice overrides the existing portable INI default.
       An unavailable choice is reported instead of silently changing versions. */
    wchar_t ini[MAX_PATH],name[128];_snwprintf(ini,MAX_PATH-1,L"%ls\\preferences.ini",profile);ini[MAX_PATH-1]=0;
    GetPrivateProfileStringW(L"Player",L"FlashPlugin",L"",name,128,ini);if(!*name)return 1;
    FLFlashVersion items[FL_VERSION_MAX];int count=fl_flash_versions(items,FL_VERSION_MAX);
    for(int i=0;i<count;i++)if(!wcscmp(items[i].filename,name)){wcscpy(path,items[i].path);return 1;}return 0;
}
