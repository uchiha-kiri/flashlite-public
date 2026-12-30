#ifndef FLASHLITE_COMPAT_H
#define FLASHLITE_COMPAT_H
#include <windows.h>
/* The installed MinGW SDK predates this Vista API; import it from the OS. */
__declspec(dllimport) ULONGLONG WINAPI GetTickCount64(void);
#endif
