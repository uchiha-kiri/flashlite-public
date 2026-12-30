#define UNICODE
#define _UNICODE
#include <windows.h>
#include <stdio.h>
#include <wchar.h>
int main(void) {
    HMODULE module;
    const char* (__cdecl *hash)(int);
    int (__cdecl *version)(int);
    wchar_t path[MAX_PATH];
    DWORD n=GetModuleFileNameW(NULL,path,MAX_PATH);
    if(!n||n>=MAX_PATH)return 1;
    wchar_t *base=wcsrchr(path,L'\\');
    if(!base||base-path+sizeof(L"\\runtime\\cef\\libcef.dll")/sizeof(wchar_t)>MAX_PATH)return 1;
    wcscpy(base,L"\\runtime\\cef\\libcef.dll");
    module=LoadLibraryExW(path,NULL,LOAD_WITH_ALTERED_SEARCH_PATH);
    if(!module) {printf("Load error %lu\n",GetLastError());return 1;}
    hash=(void*)GetProcAddress(module,"cef_api_hash");
    version=(void*)GetProcAddress(module,"cef_version_info");
    if(hash) for(int i=0;i<3;i++) printf("hash%d=%s\n",i,hash(i));
    if(version) for(int i=0;i<8;i++) printf("version%d=%d\n",i,version(i));
    return 0;
}
