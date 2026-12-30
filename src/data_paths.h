#ifndef FLASHLITE_DATA_PATHS_H
#define FLASHLITE_DATA_PATHS_H
#include <windows.h>
#include <wchar.h>
/* The shared host uses the existing x64 account store directly. Profile IDs,
   DPAPI entropy and browser cache paths must stay identical to the old host. */
static inline int fl_normal_data_root(wchar_t output[MAX_PATH]){
    DWORD n=GetEnvironmentVariableW(L"LOCALAPPDATA",output,MAX_PATH);
    const wchar_t *suffix=L"\\FlashLite64Trial";
    if(!n||n>=MAX_PATH||n+wcslen(suffix)>=MAX_PATH)return 0;
    wcscat(output,suffix);return 1;
}
#endif
