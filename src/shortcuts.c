#define UNICODE
#define _UNICODE
#define WIN32_LEAN_AND_MEAN
#include "shortcuts.h"
#include "shell.h"
#include "display_scale.h"
#include "compat.h"
#include <stdio.h>
#include <wchar.h>

#ifndef MOD_NOREPEAT
#define MOD_NOREPEAT 0x4000
#endif
enum {H_BOSS=0x261,H_NEXT,H_PROBE_BOSS,H_PROBE_NEXT};
enum {K_BOSS=801,K_NEXT,K_DEFAULT,K_NOTE,K_AUTO_BLUR};
typedef struct {UINT key,mods;} Shortcut;
static const Shortcut defaults[2]={{'1',MOD_ALT},{VK_TAB,0}};
static Shortcut bindings[2];
static HWND owner;
static wchar_t settings_path[MAX_PATH];
static int registered[2],failures[2],editing,auto_blur;
static ULONGLONG retry_at[2];
typedef struct {Shortcut value;WNDPROC original;} Capture;
typedef struct {Capture capture[2];HFONT font;UINT dpi;} SettingsDialog;

static int equal(Shortcut a,Shortcut b){return a.key==b.key&&a.mods==b.mods;}
static const wchar_t *validate(Shortcut key,int boss){
    if(!key.key||key.key>254||key.mods&~(MOD_ALT|MOD_CONTROL|MOD_SHIFT))return L"请选择普通按键，搭配 Ctrl、Alt、Shift；暂不使用 Windows 键。";
    if(key.key==VK_SHIFT||key.key==VK_CONTROL||key.key==VK_MENU||key.key==VK_LWIN||key.key==VK_RWIN||
       (key.key>=VK_LSHIFT&&key.key<=VK_RMENU)||key.key<=VK_XBUTTON2)return L"请按完整组合键，不能只用修饰键或鼠标按键。";
    if(key.key==VK_ESCAPE||key.key==VK_F12||(!key.mods&&(key.key==VK_F8||key.key==VK_F11||key.key==VK_F5))||
       (key.mods==MOD_CONTROL&&key.key=='L'))return L"此按键用于退出全屏、停止重放、刷新或系统功能，请换一个。";
    if((key.mods&MOD_ALT)&&(key.key==VK_TAB||key.key==VK_F4||key.key==VK_SPACE||key.key==VK_ESCAPE))return L"此组合键用于 Windows 窗口操作，请换一个。";
    if(boss&&!key.mods&&(key.key<VK_F1||key.key>VK_F24))return L"老板键请使用 Ctrl / Alt / Shift 组合键，或单独的功能键。";
    return NULL;
}
static void label(Shortcut key,wchar_t text[100]){
    wchar_t name[40]=L"";UINT scan=MapVirtualKeyW(key.key,MAPVK_VK_TO_VSC);
    if(key.key==VK_TAB)wcscpy(name,L"Tab");
    else if(key.key>=VK_F1&&key.key<=VK_F24)_snwprintf(name,39,L"F%u",key.key-VK_F1+1);
    else if((key.key>='A'&&key.key<='Z')||(key.key>='0'&&key.key<='9')){name[0]=(wchar_t)key.key;name[1]=0;}
    else{
        if(key.key==VK_LEFT||key.key==VK_RIGHT||key.key==VK_UP||key.key==VK_DOWN||key.key==VK_HOME||key.key==VK_END||key.key==VK_PRIOR||key.key==VK_NEXT||key.key==VK_DELETE||key.key==VK_INSERT)scan|=0x100;
        GetKeyNameTextW((LONG)(scan<<16),name,40);if(!*name)_snwprintf(name,39,L"Key %u",key.key);
    }
    _snwprintf(text,99,L"%ls%ls%ls%ls",key.mods&MOD_CONTROL?L"Ctrl + ":L"",key.mods&MOD_ALT?L"Alt + ":L"",key.mods&MOD_SHIFT?L"Shift + ":L"",name);text[99]=0;
}
static void unregister_one(int i){if(registered[i])UnregisterHotKey(owner,H_BOSS+i);registered[i]=0;}
void fl_shortcuts_poll(int cycle_allowed){
    if(!owner)return;ULONGLONG now=GetTickCount64();
    for(int i=0;i<2;i++){
        int want=!editing&&(i==0||cycle_allowed);
        if(!want){unregister_one(i);retry_at[i]=0;if(i)failures[i]=0;continue;}
        if(!registered[i]&&now>=retry_at[i]){
            registered[i]=RegisterHotKey(owner,H_BOSS+i,bindings[i].mods|MOD_NOREPEAT,bindings[i].key)!=0;
            failures[i]=!registered[i];retry_at[i]=now+2000;
        }
    }
}
void fl_shortcuts_init(HWND window,const wchar_t *settings){
    owner=window;lstrcpynW(settings_path,settings,MAX_PATH);
    auto_blur=!!GetPrivateProfileIntW(L"Shortcuts",L"AutoBlur",0,settings_path);
    const wchar_t *names[]={L"Boss",L"NextAccount"};
    for(int i=0;i<2;i++){
        UINT packed=GetPrivateProfileIntW(L"Shortcuts",names[i],defaults[i].key|(defaults[i].mods<<16),settings_path);
        Shortcut key={packed&65535,packed>>16};bindings[i]=validate(key,i==0)?defaults[i]:key;
    }
    if(equal(bindings[0],bindings[1])){bindings[0]=defaults[0];bindings[1]=defaults[1];}
    fl_shortcuts_poll(0);
}
int fl_shortcuts_action(WPARAM id,LPARAM keys){
    int i=id==H_BOSS?0:id==H_NEXT?1:-1;
    if(i<0||editing||!registered[i])return FL_SHORTCUT_NONE;
    /* Ignore queued notifications from a previous binding or focus scope. */
    if(HIWORD(keys)!=bindings[i].key||(LOWORD(keys)&(MOD_ALT|MOD_CONTROL|MOD_SHIFT|MOD_WIN))!=bindings[i].mods)return FL_SHORTCUT_NONE;
    return i?FL_SHORTCUT_NEXT:FL_SHORTCUT_BOSS;
}
int fl_shortcuts_problem(void){return failures[0]||failures[1];}
int fl_shortcuts_auto_blur(void){return auto_blur&&!editing;}
static LRESULT CALLBACK capture_proc(HWND window,UINT message,WPARAM wp,LPARAM lp){
    Capture *capture=(void*)GetWindowLongPtrW(window,GWLP_USERDATA);
    if(message==WM_GETDLGCODE)return DLGC_WANTALLKEYS|DLGC_WANTCHARS;
    if(message==WM_KEYDOWN||message==WM_SYSKEYDOWN){
        if(wp==VK_SHIFT||wp==VK_CONTROL||wp==VK_MENU||wp==VK_LWIN||wp==VK_RWIN)return 0;
        Shortcut key={(UINT)wp,0};
        if(GetKeyState(VK_CONTROL)&0x8000)key.mods|=MOD_CONTROL;
        if(GetKeyState(VK_MENU)&0x8000)key.mods|=MOD_ALT;
        if(GetKeyState(VK_SHIFT)&0x8000)key.mods|=MOD_SHIFT;
        if((GetKeyState(VK_LWIN)|GetKeyState(VK_RWIN))&0x8000)key.mods|=MOD_WIN;
        const wchar_t *error=validate(key,GetDlgCtrlID(window)==K_BOSS);
        if(error){SetDlgItemTextW(GetParent(window),K_NOTE,error);return 0;}
        capture->value=key;wchar_t text[100];label(key,text);SetWindowTextW(window,text);
        SetDlgItemTextW(GetParent(window),K_NOTE,L"点击保存后生效；Tab 在此输入框中用于录入按键。");return 0;
    }
    if(message==WM_CHAR||message==WM_SYSCHAR||message==WM_KEYUP||message==WM_SYSKEYUP)return 0;
    return CallWindowProcW(capture->original,window,message,wp,lp);
}
static HWND item(HWND dialog,SettingsDialog *state,const wchar_t *type,const wchar_t *text,DWORD style,int id,int x,int y,int w,int h){
    HWND control=CreateWindowExW(!wcscmp(type,L"EDIT")?WS_EX_CLIENTEDGE:0,type,text,WS_CHILD|WS_VISIBLE|style,
        MulDiv(x,state->dpi,96),MulDiv(y,state->dpi,96),MulDiv(w,state->dpi,96),MulDiv(h,state->dpi,96),dialog,(HMENU)(INT_PTR)id,GetModuleHandleW(NULL),NULL);
    SendMessageW(control,WM_SETFONT,(WPARAM)state->font,TRUE);return control;
}
static INT_PTR CALLBACK dialog_proc(HWND dialog,UINT message,WPARAM wp,LPARAM lp){
    SettingsDialog *state=(void*)GetWindowLongPtrW(dialog,DWLP_USER);
    if(message==WM_INITDIALOG){
        state=(void*)lp;SetWindowLongPtrW(dialog,DWLP_USER,lp);state->dpi=fl_window_dpi(owner);
        state->font=CreateFontW(-MulDiv(15,state->dpi,96),0,0,0,FW_NORMAL,0,0,0,DEFAULT_CHARSET,0,0,CLEARTYPE_QUALITY,0,L"Microsoft YaHei UI");
        RECT size={0,0,MulDiv(550,state->dpi,96),MulDiv(420,state->dpi,96)},parent;AdjustWindowRectEx(&size,GetWindowLongW(dialog,GWL_STYLE),FALSE,GetWindowLongW(dialog,GWL_EXSTYLE));GetWindowRect(owner,&parent);
        int width=size.right-size.left,height=size.bottom-size.top;
        SetWindowPos(dialog,NULL,parent.left+(parent.right-parent.left-width)/2,parent.top+(parent.bottom-parent.top-height)/2,width,height,SWP_NOZORDER);
        fl_modern_window(dialog);
        item(dialog,state,L"STATIC",L"点选输入框，再按下新的按键或组合键。",0,0,22,20,506,28);
        item(dialog,state,L"STATIC",L"老板键",0,0,22,65,120,28);
        item(dialog,state,L"STATIC",L"全局隐藏 / 恢复窗口；隐藏时静音。",0,0,22,105,506,28);
        item(dialog,state,L"STATIC",L"切换小号",0,0,22,148,120,28);
        item(dialog,state,L"STATIC",L"游戏区域内循环切换已打开账号；不启动未打开账号。",0,0,22,188,506,30);
        for(int i=0;i<2;i++){
            state->capture[i].value=bindings[i];wchar_t text[100];label(bindings[i],text);
            HWND edit=item(dialog,state,L"EDIT",text,WS_TABSTOP|ES_READONLY|ES_AUTOHSCROLL,K_BOSS+i,150,61+i*83,378,32);
            SetWindowLongPtrW(edit,GWLP_USERDATA,(LONG_PTR)&state->capture[i]);
            state->capture[i].original=(WNDPROC)SetWindowLongPtrW(edit,GWLP_WNDPROC,(LONG_PTR)capture_proc);
        }
        HWND blur=item(dialog,state,L"BUTTON",L"点击后自动释放游戏焦点（试验）",BS_AUTOCHECKBOX|WS_TABSTOP,K_AUTO_BLUR,22,228,506,28);
        SendMessageW(blur,BM_SETCHECK,auto_blur?BST_CHECKED:BST_UNCHECKED,0);
        item(dialog,state,L"STATIC",L"仅火影游戏页；鼠标松开后生效，聊天请先关闭。\n录制 / 重放、日常助手打开期间暂停自动失焦。",0,0,22,262,506,42);
        item(dialog,state,L"STATIC",fl_shortcuts_problem()?L"有快捷键未能注册，可能被其他软件占用，请更换。":L"单按 Shift 松开：让游戏失焦；点击游戏恢复。\nF8、F11、Esc 等已有功能按键保留。",0,K_NOTE,22,318,506,42);
        item(dialog,state,L"BUTTON",L"恢复默认",BS_OWNERDRAW|WS_TABSTOP,K_DEFAULT,22,372,110,32);
        item(dialog,state,L"BUTTON",L"保存",BS_OWNERDRAW|WS_TABSTOP,IDOK,330,372,94,32);
        item(dialog,state,L"BUTTON",L"取消",BS_OWNERDRAW|WS_TABSTOP,IDCANCEL,434,372,94,32);
        SetFocus(GetDlgItem(dialog,IDOK));return FALSE;
    }
    if(message==WM_COMMAND&&state){
        int id=LOWORD(wp);
        if(id==K_DEFAULT){for(int i=0;i<2;i++){state->capture[i].value=defaults[i];wchar_t text[100];label(defaults[i],text);SetDlgItemTextW(dialog,K_BOSS+i,text);}CheckDlgButton(dialog,K_AUTO_BLUR,BST_UNCHECKED);SetDlgItemTextW(dialog,K_NOTE,L"已填入默认值；点击保存后生效。");return TRUE;}
        if(id==IDOK){
            Shortcut a=state->capture[0].value,b=state->capture[1].value;
            if(equal(a,b)){SetDlgItemTextW(dialog,K_NOTE,L"老板键和切号键不能相同。");return TRUE;}
            const wchar_t *error=validate(a,1);if(!error)error=validate(b,0);
            if(error){SetDlgItemTextW(dialog,K_NOTE,error);return TRUE;}
            int boss_ok=RegisterHotKey(owner,H_PROBE_BOSS,a.mods|MOD_NOREPEAT,a.key)!=0;
            int next_ok=RegisterHotKey(owner,H_PROBE_NEXT,b.mods|MOD_NOREPEAT,b.key)!=0;
            if(boss_ok)UnregisterHotKey(owner,H_PROBE_BOSS);if(next_ok)UnregisterHotKey(owner,H_PROBE_NEXT);
            if(!boss_ok||!next_ok){SetDlgItemTextW(dialog,K_NOTE,!boss_ok?L"老板键被其他程序占用或系统不支持，请更换。":L"切号键被其他程序占用或系统不支持，请更换。");return TRUE;}
            int blur=IsDlgButtonChecked(dialog,K_AUTO_BLUR)==BST_CHECKED;
            wchar_t section[160];int n=_snwprintf(section,159,L"Boss=%u",a.key|(a.mods<<16));
            n+=1+_snwprintf(section+n+1,158-n,L"NextAccount=%u",b.key|(b.mods<<16));
            n+=1+_snwprintf(section+n+1,158-n,L"AutoBlur=%d",blur);section[n+1]=0;
            if(!WritePrivateProfileSectionW(L"Shortcuts",section,settings_path)){SetDlgItemTextW(dialog,K_NOTE,L"设置保存失败，原快捷键未改变。");return TRUE;}
            bindings[0]=a;bindings[1]=b;auto_blur=blur;failures[0]=failures[1]=0;EndDialog(dialog,IDOK);return TRUE;
        }
        if(id==IDCANCEL){EndDialog(dialog,0);return TRUE;}
    }
    if(message==WM_DRAWITEM&&state){fl_paint_button((void*)lp,state->font,((DRAWITEMSTRUCT*)lp)->CtlID==IDOK);return TRUE;}
    if(message==WM_CTLCOLORSTATIC){SetBkColor((HDC)wp,RGB(247,249,252));SetTextColor((HDC)wp,RGB(70,84,105));return (INT_PTR)fl_panel_brush();}
    if(message==WM_ERASEBKGND){RECT rect;GetClientRect(dialog,&rect);FillRect((HDC)wp,&rect,fl_panel_brush());return TRUE;}
    if(message==WM_CLOSE){EndDialog(dialog,0);return TRUE;}
    return FALSE;
}
void fl_shortcuts_dialog(void){
    if(!owner||editing)return;editing=1;fl_shortcuts_poll(0);
    struct {DLGTEMPLATE header;WORD menu,window_class;wchar_t title[32];} template={0};
    template.header.style=WS_POPUP|WS_CAPTION|WS_SYSMENU|DS_MODALFRAME;template.header.dwExtendedStyle=WS_EX_CONTROLPARENT;
    template.header.cx=350;template.header.cy=230;wcscpy(template.title,L"FlashLite · 快捷键设置");
    SettingsDialog state={0};DialogBoxIndirectParamW(GetModuleHandleW(NULL),&template.header,owner,dialog_proc,(LPARAM)&state);
    if(state.font)DeleteObject(state.font);editing=0;retry_at[0]=retry_at[1]=0;fl_shortcuts_poll(0);
}
void fl_shortcuts_shutdown(void){unregister_one(0);unregister_one(1);owner=NULL;}
