/* Test fixture only: keep the registered helper process alive while the Python
   probe exercises the normal account list and native task request protocol. */
#define UNICODE
#define _UNICODE
#include <windows.h>
#include <stdio.h>
int wmain(int argc,wchar_t **argv){
    if(argc!=3||wcscmp(argv[1],L"--context"))return 2;
    wchar_t python[MAX_PATH],probe[MAX_PATH],args[1536];
    if(!GetEnvironmentVariableW(L"FL_AIR_TEST_PYTHON",python,MAX_PATH)||
       !GetEnvironmentVariableW(L"FL_AIR_TEST_PROBE",probe,MAX_PATH))return 3;
    swprintf(args,1536,L"\"%ls\" \"%ls\" --context \"%ls\"",python,probe,argv[2]);
    PROCESS_INFORMATION pi;STARTUPINFOW si={sizeof(si)};
    if(!CreateProcessW(python,args,NULL,NULL,FALSE,CREATE_NO_WINDOW,NULL,NULL,&si,&pi))return 4;
    WaitForSingleObject(pi.hProcess,INFINITE);DWORD code=1;GetExitCodeProcess(pi.hProcess,&code);
    CloseHandle(pi.hThread);CloseHandle(pi.hProcess);return (int)code;
}
