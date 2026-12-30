#include "../src/shell.c"
#include <assert.h>
void fl_shared_priority(HWND view,int active){(void)view;(void)active;assert(!"no browser in fixture");}
static LRESULT CALLBACK demo_proc(HWND w,UINT m,WPARAM wp,LPARAM lp){
    if(m==WM_ERASEBKGND){RECT r;GetClientRect(w,&r);bar_background((HDC)wp,r,0);return 1;}
    if(m==WM_CTLCOLORSTATIC){SetBkColor((HDC)wp,bar_colors()->bar);SetTextColor((HDC)wp,bar_colors()->subtle);return (LRESULT)chrome_brush;}
    if(m==WM_CTLCOLOREDIT||m==WM_CTLCOLORLISTBOX){SetBkColor((HDC)wp,bar_colors()->field);SetTextColor((HDC)wp,bar_colors()->text);return (LRESULT)field_brush;}
    if(m==WM_DRAWITEM){
        const DRAWITEMSTRUCT *item=(void*)lp;
        if(item->CtlID==S_MEMORY||item->CtlID==S_BAR_MEMORY)memory_paint(item);
        else if(item->CtlID>=S_PROFILE&&item->CtlID<S_PROFILE+(unsigned)slot_count)draw_chip(item,item->CtlID-S_PROFILE);
        else bar_button(item);
        return TRUE;
    }
    return DefWindowProcW(w,m,wp,lp);
}
int main(void){
    instance=GetModuleHandleW(NULL);bar_setup(0);
    WNDCLASSW wc={0};wc.lpfnWndProc=demo_proc;wc.lpszClassName=L"ThemeTestShell";wc.hInstance=instance;RegisterClassW(&wc);
    shell=CreateWindowExW(WS_EX_NOACTIVATE|WS_EX_TOOLWINDOW|WS_EX_LAYERED,wc.lpszClassName,L"",WS_POPUP,-31000,-31000,1320,600,NULL,NULL,instance,NULL);
    body=CreateWindowW(L"STATIC",L"",WS_CHILD,0,0,10,10,shell,NULL,instance,NULL);
    full_bar=CreateWindowW(L"STATIC",L"",WS_CHILD,0,0,10,10,shell,NULL,instance,NULL);
    shell_fonts(96);
    bar_theme_button=control_in(full_bar,L"BUTTON",L"主题",BS_OWNERDRAW|WS_TABSTOP,S_BAR_THEME);
    bar_more=control_in(full_bar,L"BUTTON",L"更多",BS_OWNERDRAW|WS_TABSTOP,S_BAR_MORE);
    bar_prev=control_in(full_bar,L"BUTTON",L"‹",BS_OWNERDRAW|WS_TABSTOP,S_BAR_PREV);
    bar_next=control_in(full_bar,L"BUTTON",L"›",BS_OWNERDRAW|WS_TABSTOP,S_BAR_NEXT);
    bar_speed=control_in(full_bar,L"COMBOBOX",L"",CBS_DROPDOWNLIST|WS_VSCROLL|WS_TABSTOP,S_BAR_SPEED);
    bar_volume=control_in(full_bar,L"BUTTON",L"音量",BS_OWNERDRAW|WS_TABSTOP,S_BAR_VOLUME);
    bar_macro=control_in(full_bar,L"BUTTON",L"键鼠",BS_OWNERDRAW|WS_TABSTOP,S_BAR_MACRO);
    bar_zoom=control_in(full_bar,L"BUTTON",L"缩放 自动",BS_OWNERDRAW|WS_TABSTOP,S_BAR_ZOOM);
    bar_memory=control_in(full_bar,L"BUTTON",L"内存 —",BS_OWNERDRAW|WS_TABSTOP,S_BAR_MEMORY);
    bar_fps=control_in(full_bar,L"STATIC",L"FPS —",SS_CENTER|SS_CENTERIMAGE,0);
    bar_shortcuts=control_in(full_bar,L"BUTTON",L"快捷键",BS_OWNERDRAW|WS_TABSTOP,S_BAR_SHORTCUTS);
    bar_quality=control_in(full_bar,L"BUTTON",L"画质 低",BS_OWNERDRAW|WS_TABSTOP,S_BAR_QUALITY);
    bar_manage=control_in(full_bar,L"BUTTON",L"账号",BS_OWNERDRAW|WS_TABSTOP,S_BAR_MANAGE);
    theme_button=control(L"BUTTON",L"主题",BS_OWNERDRAW|WS_TABSTOP,S_THEME);
    more=control(L"BUTTON",L"更多",BS_OWNERDRAW|WS_TABSTOP,S_MORE);
    const wchar_t *labels[]={L"←",L"→",L"刷新",L"首页",L"前往",L"全屏"};for(int i=0;i<6;i++)nav[i]=control(L"BUTTON",labels[i],BS_OWNERDRAW|WS_TABSTOP,S_BACK+i);
    address=control(L"COMBOBOX",L"",CBS_DROPDOWN|CBS_AUTOHSCROLL|WS_VSCROLL|WS_TABSTOP,S_ADDRESS);COMBOBOXINFO info={sizeof(info)};GetComboBoxInfo(address,&info);address_edit=info.hwndItem;
    SendMessageW(address,CB_LIMITTEXT,4095,0);SendMessageW(address,CB_SETDROPPEDWIDTH,680,0);
    speed=control(L"COMBOBOX",L"",CBS_DROPDOWNLIST|WS_VSCROLL|WS_TABSTOP,S_SPEED);
    for(int i=0;i<FL_SPEED_COUNT;i++){wchar_t text[32];_snwprintf(text,31,L"倍速  %.3g×",fl_speed_presets[i]);SendMessageW(speed,CB_ADDSTRING,0,(LPARAM)text);SendMessageW(bar_speed,CB_ADDSTRING,0,(LPARAM)text);}
    SendMessageW(speed,CB_SETCURSEL,1,0);SendMessageW(bar_speed,CB_SETCURSEL,1,0);
    manage=control(L"BUTTON",L"管理账号",BS_OWNERDRAW|WS_TABSTOP,S_MANAGE);close_account=control(L"BUTTON",L"关闭账号",BS_OWNERDRAW|WS_TABSTOP,S_CLOSE);
    pages=control(L"BUTTON",L"页面",BS_OWNERDRAW|WS_TABSTOP,S_PAGES);prev=control(L"BUTTON",L"‹",BS_OWNERDRAW|WS_TABSTOP,S_PREV);next=control(L"BUTTON",L"›",BS_OWNERDRAW|WS_TABSTOP,S_NEXT);
    volume=control(L"BUTTON",L"音量",BS_OWNERDRAW|WS_TABSTOP,S_VOLUME);macro_button=control(L"BUTTON",L"键鼠",BS_OWNERDRAW|WS_TABSTOP,S_MACRO);
    zoom=control(L"BUTTON",L"缩放 自动",BS_OWNERDRAW|WS_TABSTOP,S_ZOOM);
    memory_meter=control(L"BUTTON",L"内存 —",BS_OWNERDRAW|WS_TABSTOP,S_MEMORY);
    fps_label=control(L"STATIC",L"FPS —",SS_CENTER|SS_CENTERIMAGE,0);
    shortcuts_button=control(L"BUTTON",L"快捷键",BS_OWNERDRAW|WS_TABSTOP,S_SHORTCUTS);
    quality=control(L"BUTTON",L"画质 低",BS_OWNERDRAW|WS_TABSTOP,S_QUALITY);
#ifndef FL_RECORDER_ONLY
    assets_button=control(L"BUTTON",L"素材",BS_OWNERDRAW|WS_TABSTOP,S_ASSETS);
#endif
    shell_fonts(shell_dpi);

    SetWindowTextW(address_edit,L"https://game.huoying.qq.com");
    SetWindowTextW(macro_button,L"自动化");SetWindowTextW(quality,L"画质 高");SetWindowTextW(volume,L"已静音");SetWindowTextW(pages,L"页面 1");
    SetWindowTextW(fps_label,L"FPS 30.0");SetWindowTextW(memory_meter,L"内存 1.07 GiB");
    slot_count=5;selected=0;
    const wchar_t *names[]={L"木叶小队",L"账号 2",L"账号 3",L"账号 4",L"账号 5"};
    for(int i=0;i<slot_count;i++){
        slots[i].state=i<3?2:0;
        wcscpy(slots[i].profile.name,names[i]);
        slots[i].chip=control(L"BUTTON",names[i],BS_OWNERDRAW|WS_TABSTOP,S_PROFILE+i);
        slots[i].full_chip=control_in(full_bar,L"BUTTON",names[i],BS_OWNERDRAW|WS_TABSTOP,S_PROFILE+i);
    }
    shell_layout();SetLayeredWindowAttributes(shell,0,0,LWA_ALPHA);ShowWindow(shell,SW_SHOWNOACTIVATE);HDC h=GetDC(shell);HDC dc=CreateCompatibleDC(h);BITMAPINFO bitmapinfo={0};bitmapinfo.bmiHeader.biSize=sizeof(BITMAPINFOHEADER);
    bitmapinfo.bmiHeader.biWidth=1320;bitmapinfo.bmiHeader.biHeight=-76;bitmapinfo.bmiHeader.biPlanes=1;bitmapinfo.bmiHeader.biBitCount=32;bitmapinfo.bmiHeader.biCompression=BI_RGB;
    void *raw=NULL;HBITMAP b=CreateDIBSection(h,&bitmapinfo,DIB_RGB_COLORS,&raw,NULL,0);assert(raw);HGDIOBJ old=SelectObject(dc,b);
    for(int i=0;i<3;i++){
        bar_setup(i);
        RedrawWindow(shell,NULL,NULL,RDW_INVALIDATE|RDW_ALLCHILDREN|RDW_UPDATENOW);PrintWindow(shell,dc,PW_CLIENTONLY);
        RECT sr;GetWindowRect(address_edit,&sr);MapWindowPoints(NULL,shell,(POINT*)&sr,2);
        wchar_t found[120];int n=GetWindowTextW(address_edit,found,120);wprintf(L"Address %p %d %d,%d,%d,%d %ls\n",address_edit,n,sr.left,sr.top,sr.right,sr.bottom,found);
        int save=SaveDC(dc);SelectClipRgn(dc,NULL);SetViewportOrgEx(dc,sr.left,sr.top,NULL);
        SendMessageW(address_edit,WM_PAINT,(WPARAM)dc,PRF_ERASEBKGND|PRF_CLIENT|PRF_CHILDREN);
        RestoreDC(dc,save);
        GdiFlush();
        char path[140];sprintf(path,"build/layout-theme-%d.bmp",i);
        BITMAPFILEHEADER head={0};head.bfType=0x4d42;head.bfOffBits=sizeof(head)+sizeof(BITMAPINFOHEADER);head.bfSize=head.bfOffBits+1320*76*4;
        FILE *out=fopen(path,"wb");fwrite(&head,1,sizeof(head),out);fwrite(&bitmapinfo.bmiHeader,1,sizeof(BITMAPINFOHEADER),out);fwrite(raw,1,1320*76*4,out);fclose(out);
    }
    ShowWindow(shell,SW_HIDE);assert(!IsWindowVisible(shell));SelectObject(dc,old);DeleteObject(b);DeleteDC(dc);ReleaseDC(shell,h);DestroyWindow(shell);bar_cleanup();
    return 0;
}
