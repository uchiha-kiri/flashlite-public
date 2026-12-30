#ifndef FLASHLITE_DISPLAY_SCALE_H
#define FLASHLITE_DISPLAY_SCALE_H
#include <windows.h>
#include <math.h>

#ifndef WM_DPICHANGED
#define WM_DPICHANGED 0x02E0
#endif
#ifndef WM_DPICHANGED_AFTERPARENT
#define WM_DPICHANGED_AFTERPARENT 0x02E3
#endif
/* All window coordinates remain physical pixels. Only chrome dimensions are
   converted from 96-DPI units; browser zoom is a separate, per-account choice. */
static inline UINT fl_window_dpi(HWND window){
    typedef UINT (WINAPI *DpiFn)(HWND);
    DpiFn get=(DpiFn)(void*)GetProcAddress(GetModuleHandleW(L"user32.dll"),"GetDpiForWindow");
    UINT dpi=get&&window?get(window):0;
    if(!dpi){HDC dc=GetDC(window);if(dc){dpi=GetDeviceCaps(dc,LOGPIXELSX);ReleaseDC(window,dc);}}
    return dpi?dpi:96;
}
static inline int fl_dpi_px(int value,UINT dpi){return MulDiv(value,(int)dpi,96);}
static const int fl_zoom_presets[]={0,50,67,75,80,90,100,110,125,150,175,200};
#define FL_ZOOM_COUNT ((int)(sizeof(fl_zoom_presets)/sizeof(fl_zoom_presets[0])))
static inline int fl_zoom_valid(int percent){
    for(int i=0;i<FL_ZOOM_COUNT;i++)if(percent==fl_zoom_presets[i])return 1;
    return 0;
}
static inline double fl_zoom_factor(int percent,int huoying,int width,int height,UINT dpi){
    if(percent)return fl_zoom_valid(percent)?percent/100.0:1.0;
    if(!huoying||width<=0||height<=0)return 1.0;
    /* The official game page clamps its CSS viewport to 1020..1920 x
       600..1080. Stay at 100% inside that range. Outside it, fit without
       stretching or rewriting the game's internal stage/layout. */
    double w=width*96.0/(dpi?dpi:96),h=height*96.0/(dpi?dpi:96);
    double lower=fmax(w/1920.0,h/1080.0),upper=fmin(w/1020.0,h/600.0);
    double factor=fmin(fmax(1.0,lower),upper);
    return fmax(.25,fmin(4.0,factor));
}
static inline double fl_zoom_level(double factor){return log(factor)/log(1.2);}
#endif
