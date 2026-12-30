/* Hidden Win32 widgets exercise the production layout without CEF or a login.
   MinGW: gcc -std=gnu11 -D_WIN32_WINNT=0x0601 -Ivendor/cef -Ivendor -O2
   -flto -fwhole-program tests/test_shell_layout.c -o layout.exe -lgdi32 -static
   Repeat with -DFL_RECORDER_ONLY. */
#include "../src/shell.c"
#include <assert.h>

void fl_shared_priority(HWND view,int active){(void)view;(void)active;assert(!"no browser in fixture");}
static HWND fixture_control(HWND parent,const wchar_t *kind,int dropdown){
    return CreateWindowExW(0,kind,L"",WS_CHILD|WS_VISIBLE|(dropdown==2?CBS_DROPDOWN:dropdown?CBS_DROPDOWNLIST:0),
                           0,0,10,10,parent,NULL,GetModuleHandleW(NULL),NULL);
}
static void check_row(HWND parent){
    RECT limits;
    GetClientRect(parent,&limits);
    for(HWND a=GetWindow(parent,GW_CHILD);a;a=GetWindow(a,GW_HWNDNEXT)){
        if(a==body||a==full_bar||!(GetWindowLongPtrW(a,GWL_STYLE)&WS_VISIBLE))continue;
        RECT ra;GetWindowRect(a,&ra);MapWindowPoints(HWND_DESKTOP,parent,(POINT*)&ra,2);
        assert(ra.left>=0 && ra.right<=limits.right && ra.right>ra.left);
        assert(ra.top>=0 && ra.bottom<=(parent==shell?px(SHELL_TOP):limits.bottom));
        for(HWND b=GetWindow(a,GW_HWNDNEXT);b;b=GetWindow(b,GW_HWNDNEXT)){
            if(b==body||b==full_bar||!(GetWindowLongPtrW(b,GWL_STYLE)&WS_VISIBLE))continue;
            RECT rb,overlap;GetWindowRect(b,&rb);MapWindowPoints(HWND_DESKTOP,parent,(POINT*)&rb,2);
            assert(!IntersectRect(&overlap,&ra,&rb));
        }
    }
}
static int count_chips(int overlay){
    int total=0;
    for(int i=0;i<slot_count;i++)if(shown(overlay?slots[i].full_chip:slots[i].chip)){
        total++;assert(!opened_only||slots[i].state==2);
    }
    return total;
}
static void check_labels(void){
    wchar_t text[64];FLShellStatus s={0};s.zoom_actual=87;
    zoom_label(NULL,text);assert(!wcscmp(text,L"缩放 自动"));
    zoom_label(&s,text);assert(!wcscmp(text,L"自动 87%"));
    s.zoom_percent=150;zoom_label(&s,text);assert(!wcscmp(text,L"缩放 150%"));
    FLMemoryStatus m={0};m.private_bytes=1610612736;
    memory_label(&m,text);assert(!wcscmp(text,L"内存 1.50 GiB"));
    memory_label(NULL,text);assert(!wcscmp(text,L"内存 —"));
}
int main(void){
    check_labels();
    bar_setup(0);
    shell=CreateWindowExW(0,L"STATIC",L"",WS_POPUP,0,0,1200,600,NULL,NULL,GetModuleHandleW(NULL),NULL);
    assert(shell);body=fixture_control(shell,L"STATIC",0);full_bar=fixture_control(shell,L"STATIC",0);
    HWND *regular[]={&theme_button,&more,&manage,&close_account,&pages,&prev,&next,&volume,&macro_button,&zoom,&memory_meter,&fps_label,&shortcuts_button,&quality};
    for(unsigned i=0;i<sizeof(regular)/sizeof(*regular);i++)*regular[i]=fixture_control(shell,L"BUTTON",0);
    HWND *overlay[]={&bar_theme_button,&bar_more,&bar_prev,&bar_next,&bar_fps,&bar_volume,&bar_macro,&bar_zoom,&bar_memory,&bar_shortcuts,&bar_quality,&bar_manage};
    for(unsigned i=0;i<sizeof(overlay)/sizeof(*overlay);i++)*overlay[i]=fixture_control(full_bar,L"BUTTON",0);
    for(int i=0;i<6;i++)nav[i]=fixture_control(shell,L"BUTTON",0);
#ifndef FL_RECORDER_ONLY
    assets_button=fixture_control(shell,L"BUTTON",0);
#endif
    address=fixture_control(shell,L"COMBOBOX",2);speed=fixture_control(shell,L"COMBOBOX",1);bar_speed=fixture_control(full_bar,L"COMBOBOX",1);
    SetWindowLongPtrW(manage,GWLP_ID,S_MANAGE);
    SetWindowLongPtrW(quality,GWLP_ID,S_QUALITY);
    SetWindowLongPtrW(nav[0],GWLP_ID,S_BACK);
    SetWindowLongPtrW(bar_zoom,GWLP_ID,S_BAR_ZOOM);
    EnableWindow(quality,FALSE);
    slot_count=15;
    for(int i=0;i<slot_count;i++){
        slots[i].chip=fixture_control(shell,L"BUTTON",0);slots[i].full_chip=fixture_control(full_bar,L"BUTTON",0);
        slots[i].state=i%2?2:0;
    }
    int widths[]={320,400,423,424,459,460,479,480,509,510,640,800,944,960,999,1000,1024,1099,1100,1280,1320,1440,1920,2560};
    int scales[]={96,120,144,168,192};
    int checks=0;
    SetWindowLongPtrW(theme_button,GWLP_ID,S_THEME);
    SetWindowLongPtrW(bar_theme_button,GWLP_ID,S_BAR_THEME);
    for(int id=0;id<3;id++){
        bar_setup(id);HMENU choices=bar_theme_items();
        assert(GetMenuItemCount(choices)==3);
        for(int n=0;n<3;n++)assert(!!(GetMenuState(choices,S_THEME_LEAF+n,MF_BYCOMMAND)&MF_CHECKED)==(id==n));
        DestroyMenu(choices);
    }
    for(unsigned d=0;d<ARRAYSIZE(scales);d++){
        shell_fonts(scales[d]);
        for(opened_only=0;opened_only<=1;opened_only++)for(selected=1;selected<slot_count;selected+=2){
            int last_normal=0,last_full=0;
            for(unsigned n=0;n<ARRAYSIZE(widths);n++){
                int w=widths[n];
                MoveWindow(shell,0,0,px(w),px(600),FALSE);
                full=0;normal_reveal=1;shell_layout();check_row(shell);
                assert(shown(slots[selected].chip)&&shown(fps_label)&&shown(memory_meter));
                assert(shown(address)&&shown(speed)&&shown(nav[4]));
                assert(shown(theme_button)||shown(more));
                RECT rect;GetWindowRect(address,&rect);assert(rect.right-rect.left>=px(84));
                GetWindowRect(body,&rect);assert(rect.top==px(SHELL_TOP)&&rect.bottom==px(600));
                assert(count_chips(0)>=last_normal);last_normal=count_chips(0);
                if(w==1320&&!opened_only)assert(last_normal>=8);
                if(w<480)assert(tool_anchor(manage)==more&&shown(more));
                if(w==320){
                    HMENU menu=overflow_items(more);assert(menu);
                    assert(GetMenuState(menu,S_MANAGE,MF_BYCOMMAND)==MF_ENABLED);
                    assert(GetMenuState(menu,S_BACK,MF_BYCOMMAND)==MF_ENABLED);
                    UINT state=GetMenuState(menu,S_QUALITY,MF_BYCOMMAND);
                    assert(state!=(UINT)-1&&(state&MF_GRAYED));
                    DestroyMenu(menu);
                }
                if(w>=1100)assert(!shown(more)&&shown(shortcuts_button)&&shown(zoom)&&shown(theme_button));
                full=1;bar_open=1;full_reveal=1;shell_layout();check_row(full_bar);
                assert(shown(slots[selected].full_chip)&&shown(bar_fps)&&shown(bar_memory));
                assert(shown(bar_theme_button)||shown(bar_more));
                if(w==480){
                    HMENU menu=overflow_items(bar_more);assert(menu);
                    assert(tool_anchor(bar_zoom)==bar_more&&shown(bar_more));
                    assert(GetMenuState(menu,S_BAR_ZOOM,MF_BYCOMMAND)==MF_ENABLED);
                    DestroyMenu(menu);
                }
                GetWindowRect(body,&rect);assert(!rect.top&&rect.bottom==px(600));
                assert(count_chips(1)>=last_full);last_full=count_chips(1);
                if(w>=460){GetWindowRect(full_bar,&rect);assert(rect.bottom==px(BAR_OPEN_HEIGHT));}
                checks+=2;
            }
        }
    }
    assert(!IsWindowVisible(shell));DestroyWindow(shell);
    DeleteObject(font);DeleteObject(font_small);DeleteObject(font_bold);DeleteObject(font_brand);bar_cleanup();
    printf("PASS: %d layouts across %u widths and %u DPIs, both filters, 7 selections, labels and address sizing\n",checks,(unsigned)ARRAYSIZE(widths),(unsigned)ARRAYSIZE(scales));
    return 0;
}
