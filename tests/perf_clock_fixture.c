#include <windows.h>
#include <mmsystem.h>
__declspec(dllexport) void fixture_clocks(LONGLONG *qpc,ULONGLONG *tick64,DWORD *tick32,DWORD *multimedia){
    LARGE_INTEGER value;QueryPerformanceCounter(&value);*qpc=value.QuadPart;
    *tick64=GetTickCount64();*tick32=GetTickCount();*multimedia=timeGetTime();
}
