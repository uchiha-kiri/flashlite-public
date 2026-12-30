#ifndef FLASHLITE_AIR_HOST_H
#define FLASHLITE_AIR_HOST_H
#include <windows.h>
typedef enum { FL_AIR_OFF=0, FL_AIR_CPU=1, FL_AIR_GPU=2 } FLAirMode;
typedef struct {
    HANDLE process,job,pipe;
    DWORD pid;
    HWND child,parent;
    ULONGLONG started;
    int connected,hello,loaded,failed,browser_id,hidden,daily_ready;
    FLAirMode mode;
    int stage_fps10;
    ULONGLONG fps_at;
    char *session;
    char input[65536];size_t used;
    wchar_t title[64],descriptor[MAX_PATH],message[180];
} FLAir;
int fl_air_supported(const wchar_t *dir);
int fl_air_launch(FLAir *a,HWND parent,const wchar_t *dir,const wchar_t *profile,const wchar_t *account,FLAirMode mode,const wchar_t *json);
void fl_air_status(FLAir *a,const wchar_t *status);
void fl_air_close(FLAir *a);
void fl_air_poll(FLAir *a,void (*receive)(const char *line));
int fl_air_send(FLAir *a,const char *line);
void fl_air_layout(FLAir *a);
#endif
