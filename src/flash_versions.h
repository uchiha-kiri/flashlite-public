#ifndef FLASHLITE_VERSIONS_H
#define FLASHLITE_VERSIONS_H
#include <windows.h>
#define FL_VERSION_MAX 12
typedef struct {wchar_t filename[128],label[160],path[MAX_PATH];} FLFlashVersion;
int fl_flash_versions(FLFlashVersion *items,int capacity);
int fl_flash_selected(const wchar_t *profile,FLFlashVersion *items,int count);
int fl_flash_save(const wchar_t *profile,const wchar_t *filename);
int fl_flash_resolve(const wchar_t *profile,wchar_t *path);
#endif
