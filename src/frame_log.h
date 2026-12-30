#ifndef FLASHLITE_FRAME_LOG_H
#define FLASHLITE_FRAME_LOG_H
#include "frame_rate.h"
#include "shared_engine.h"
void fl_frame_log(const wchar_t *profile,DWORD pid,const FLFrameRate *rate,const FLBrowserKeys *keys,
    double speed,int quality,int zoom,int foreground);
void fl_frame_log_stop(void);
#endif
