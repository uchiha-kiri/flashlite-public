#define UNICODE
#define _UNICODE
#define WIN32_LEAN_AND_MEAN
#include "account_ui.h"
#include "shell.h"
#include "flash_versions.h"
#include <wchar.h>
#include <shlwapi.h>

enum {A_LIST=301,A_NEW,A_NAME,A_USER,A_PASSWORD,A_ENABLED,A_SAVE,A_OPEN,A_FORGET,A_CLOSE,A_NOTE,A_FLASH,A_DELETE,A_HOME,A_OPEN_ONLY};
typedef struct {
    HINSTANCE instance;HFONT font;wchar_t current_id[40];int selected,count,loading,dirty;
    FLProfile profiles[FL_PROFILE_MAX];
    int opened[FL_PROFILE_MAX];
    FLFlashVersion versions[FL_VERSION_MAX];int version_count;
    void (*open_profile)(const FLProfile*);void (*changed)(void);
} AccountDialog;
static HWND item(HWND dialog,AccountDialog *state,const wchar_t *kind,const wchar_t *text,DWORD style,
                 int id,int x,int y,int width,int height){
    if(!wcscmp(kind,L"BUTTON")&&(style&15)!=BS_AUTOCHECKBOX)style=(style&~15)|BS_OWNERDRAW;
    HWND control=CreateWindowExW(!wcscmp(kind,L"EDIT")||!wcscmp(kind,L"LISTBOX")?WS_EX_CLIENTEDGE:0,
        kind,text,WS_CHILD|WS_VISIBLE|style,x,y,width,height,dialog,(HMENU)(INT_PTR)id,state->instance,NULL);
    SendMessageW(control,WM_SETFONT,(WPARAM)state->font,TRUE);return control;
}
static void list_update(HWND dialog,AccountDialog *state){
    HWND list=GetDlgItem(dialog,A_LIST);int top=(int)SendMessageW(list,LB_GETTOPINDEX,0,0);
    SendMessageW(list,WM_SETREDRAW,FALSE,0);SendMessageW(list,LB_RESETCONTENT,0,0);
    for(int i=0;i<state->count;i++){
        state->opened[i]=fl_profile_opened(&state->profiles[i]);
        wchar_t text[120];_snwprintf(text,120,L"%ls（%ls%ls）",state->profiles[i].name,
            state->opened[i]?L"已打开":L"未打开",
            state->opened[i]&&!wcscmp(state->profiles[i].id,state->current_id)?L" · 当前":L"");
        SendMessageW(list,LB_ADDSTRING,0,(LPARAM)text);
    }
    SendMessageW(list,LB_SETCURSEL,state->selected,0);
    if(top>0)SendMessageW(list,LB_SETTOPINDEX,top,0);
    SendMessageW(list,WM_SETREDRAW,TRUE,0);InvalidateRect(list,NULL,TRUE);
}
static void paint_account(const DRAWITEMSTRUCT *item,AccountDialog *state){
    if(item->itemID==(UINT)-1||item->itemID>=(UINT)state->count)return;
    int i=(int)item->itemID,opened=state->opened[i],selected=(item->itemState&ODS_SELECTED)!=0;
    HDC dc=item->hDC;RECT row=item->rcItem;
    COLORREF fill=opened?RGB(230,246,236):RGB(241,243,247);
    COLORREF accent=opened?RGB(27,116,74):RGB(109,119,134);
    HBRUSH brush=CreateSolidBrush(fill);FillRect(dc,&row,brush);DeleteObject(brush);
    if(selected){brush=CreateSolidBrush(RGB(0,103,192));FrameRect(dc,&row,brush);DeleteObject(brush);}
    HGDIOBJ old=SelectObject(dc,state->font);SetBkMode(dc,TRANSPARENT);SetTextColor(dc,RGB(40,54,70));
    RECT name=row;name.left+=10;name.right-=116;
    DrawTextW(dc,state->profiles[i].name,-1,&name,DT_SINGLELINE|DT_VCENTER|DT_END_ELLIPSIS|DT_NOPREFIX);
    RECT status=row;status.left=status.right-110;status.right-=10;SetTextColor(dc,accent);
    const wchar_t *label=!opened?L"未打开":!wcscmp(state->profiles[i].id,state->current_id)?L"已打开 · 当前":L"已打开";
    DrawTextW(dc,label,-1,&status,DT_SINGLELINE|DT_VCENTER|DT_RIGHT|DT_NOPREFIX);
    if(item->itemState&ODS_FOCUS){InflateRect(&row,-3,-3);DrawFocusRect(dc,&row);}
    SelectObject(dc,old);
}
static void load_selected(HWND dialog,AccountDialog *state){
    state->loading=1;FLProfile *profile=&state->profiles[state->selected];FLCredentials c;
    int result=fl_credentials_read(profile,&c);
    SetDlgItemTextW(dialog,A_NAME,profile->name);SetDlgItemTextW(dialog,A_USER,c.username);SetDlgItemTextW(dialog,A_PASSWORD,c.password);
    wchar_t home[4096];fl_profile_home(profile,home);SetDlgItemTextW(dialog,A_HOME,home);
    EnableWindow(GetDlgItem(dialog,A_DELETE),wcscmp(profile->id,L"default")!=0);
    CheckDlgButton(dialog,A_ENABLED,c.enabled?BST_CHECKED:BST_UNCHECKED);
    SendDlgItemMessageW(dialog,A_FLASH,CB_SETCURSEL,fl_flash_selected(profile->path,state->versions,state->version_count),0);
    SetDlgItemTextW(dialog,A_NOTE,result<0?L"无法解密已保存的数据；可清除后重新设置。":L"仅填充 QQ 官方密码登录框，不自动点击登录。验证码请手动完成。");
    SecureZeroMemory(&c,sizeof(c));state->loading=0;state->dirty=0;
}
static int save_selected(HWND dialog,AccountDialog *state){
    if(!state->dirty)return 1;FLProfile *profile=&state->profiles[state->selected];
    wchar_t name[64],home[4096],safe_home[4096];FLCredentials c={0};c.version=1;
    GetDlgItemTextW(dialog,A_HOME,home,4096);
    if(!fl_home_url(home,safe_home)){SetDlgItemTextW(dialog,A_NOTE,L"首页请输入 http / https 网页地址；留空使用火影 OL。");return 0;}
    GetDlgItemTextW(dialog,A_NAME,name,64);GetDlgItemTextW(dialog,A_USER,c.username,256);StrTrimW(c.username,L" \r\n\t");
    GetDlgItemTextW(dialog,A_PASSWORD,c.password,512);c.enabled=IsDlgButtonChecked(dialog,A_ENABLED)==BST_CHECKED;
    if(!*name||(c.enabled&&(!*c.username||!*c.password))){
        SecureZeroMemory(&c,sizeof(c));SetDlgItemTextW(dialog,A_NOTE,L"请填写账号昵称；开启自动填充时还需填写账号和密码。");return 0;
    }
    int ok=fl_profile_name(profile,name)&&fl_credentials_write(profile,&c)&&fl_profile_home_save(profile,safe_home);SecureZeroMemory(&c,sizeof(c));
    if(!ok){SetDlgItemTextW(dialog,A_NOTE,L"保存失败，请检查目录权限及窗口名称。");return 0;}
    int version=SendDlgItemMessageW(dialog,A_FLASH,CB_GETCURSEL,0,0);
    if(version>=0&&version<state->version_count&&!fl_flash_save(profile->path,state->versions[version].filename)){
        SetDlgItemTextW(dialog,A_NOTE,L"Flash 版本保存失败，请检查目录权限。");return 0;
    }
    SetDlgItemTextW(dialog,A_HOME,safe_home);state->dirty=0;list_update(dialog,state);state->changed();SetDlgItemTextW(dialog,A_NOTE,L"已保存。下次打开该账号时使用所选首页；Flash 版本也需关闭账号后重开生效。");return 1;
}
static INT_PTR CALLBACK account_proc(HWND dialog,UINT message,WPARAM wparam,LPARAM lparam){
    AccountDialog *state=(AccountDialog*)GetWindowLongPtrW(dialog,DWLP_USER);
    if(message==WM_INITDIALOG){
        state=(AccountDialog*)lparam;SetWindowLongPtrW(dialog,DWLP_USER,lparam);
        RECT rect={0,0,550,650};AdjustWindowRectEx(&rect,GetWindowLongW(dialog,GWL_STYLE),FALSE,GetWindowLongW(dialog,GWL_EXSTYLE));
        SetWindowPos(dialog,NULL,0,0,rect.right-rect.left,rect.bottom-rect.top,SWP_NOMOVE|SWP_NOZORDER);
        fl_modern_window(dialog);
        item(dialog,state,L"STATIC",L"全部账号",0,0,20,16,140,24);
        item(dialog,state,L"BUTTON",L"账号栏只显示已打开的账号",BS_AUTOCHECKBOX|WS_TABSTOP,A_OPEN_ONLY,230,10,300,30);
        CheckDlgButton(dialog,A_OPEN_ONLY,fl_accounts_open_only()?BST_CHECKED:BST_UNCHECKED);
        item(dialog,state,L"LISTBOX",L"",LBS_NOTIFY|LBS_OWNERDRAWFIXED|LBS_HASSTRINGS|WS_VSCROLL|WS_TABSTOP,A_LIST,20,46,390,122);
        SendDlgItemMessageW(dialog,A_LIST,LB_SETITEMHEIGHT,0,32);
        item(dialog,state,L"BUTTON",L"新增账号",BS_PUSHBUTTON|WS_TABSTOP,A_NEW,422,48,108,32);
        item(dialog,state,L"BUTTON",L"删除账号",BS_PUSHBUTTON|WS_TABSTOP,A_DELETE,422,92,108,32);
        item(dialog,state,L"STATIC",L"账号昵称",0,0,20,188,92,24);
        item(dialog,state,L"EDIT",L"",ES_AUTOHSCROLL|WS_TABSTOP,A_NAME,115,184,415,30);
        item(dialog,state,L"STATIC",L"账号首页",0,0,20,232,92,24);
        item(dialog,state,L"EDIT",L"",ES_AUTOHSCROLL|WS_TABSTOP,A_HOME,115,228,415,30);
        item(dialog,state,L"STATIC",L"点击昵称打开时访问；留空使用火影 OL。",0,0,115,261,415,24);
        item(dialog,state,L"STATIC",L"QQ 账号",0,0,20,292,92,24);
        item(dialog,state,L"EDIT",L"",ES_AUTOHSCROLL|WS_TABSTOP,A_USER,115,288,415,30);
        item(dialog,state,L"STATIC",L"预设密码",0,0,20,336,92,24);
        item(dialog,state,L"EDIT",L"",ES_PASSWORD|ES_AUTOHSCROLL|WS_TABSTOP,A_PASSWORD,115,332,415,30);
        item(dialog,state,L"BUTTON",L"自动填充已保存的 QQ 账号和密码",BS_AUTOCHECKBOX|WS_TABSTOP,A_ENABLED,115,376,415,28);
        item(dialog,state,L"STATIC",L"Flash 版本",0,0,20,421,92,24);
        item(dialog,state,L"COMBOBOX",L"",CBS_DROPDOWNLIST|WS_VSCROLL|WS_TABSTOP,A_FLASH,115,415,415,200);
        state->version_count=fl_flash_versions(state->versions,FL_VERSION_MAX);
        for(int i=0;i<state->version_count;i++)SendDlgItemMessageW(dialog,A_FLASH,CB_ADDSTRING,0,(LPARAM)state->versions[i].label);
        item(dialog,state,L"STATIC",L"关闭并重新打开该账号后生效；登录状态保留。",0,0,115,449,415,24);
        item(dialog,state,L"STATIC",L"",0,A_NOTE,20,487,510,52);
        item(dialog,state,L"BUTTON",L"保存设置",BS_PUSHBUTTON|WS_TABSTOP,A_SAVE,20,552,112,34);
        item(dialog,state,L"BUTTON",L"打开 / 切换",BS_DEFPUSHBUTTON|WS_TABSTOP,A_OPEN,145,552,125,34);
        item(dialog,state,L"BUTTON",L"清除已存密码",BS_PUSHBUTTON|WS_TABSTOP,A_FORGET,283,552,125,34);
        item(dialog,state,L"BUTTON",L"关闭",BS_PUSHBUTTON|WS_TABSTOP,A_CLOSE,421,552,109,34);
        item(dialog,state,L"STATIC",L"浅绿：已打开  ·  浅灰：未打开  ·  蓝框：当前选中",0,0,20,606,510,26);
        SendDlgItemMessageW(dialog,A_NAME,EM_SETLIMITTEXT,63,0);SendDlgItemMessageW(dialog,A_USER,EM_SETLIMITTEXT,255,0);
        SendDlgItemMessageW(dialog,A_PASSWORD,EM_SETLIMITTEXT,511,0);
        SendDlgItemMessageW(dialog,A_HOME,EM_SETLIMITTEXT,4095,0);
        state->count=fl_profiles(state->profiles,FL_PROFILE_MAX);state->selected=0;
        for(int i=0;i<state->count;i++)if(!wcscmp(state->profiles[i].id,state->current_id))state->selected=i;
        list_update(dialog,state);load_selected(dialog,state);SetTimer(dialog,1,750,NULL);return TRUE;
    }
    if(!state)return FALSE;
    if(message==WM_MEASUREITEM&&((MEASUREITEMSTRUCT*)lparam)->CtlID==A_LIST){((MEASUREITEMSTRUCT*)lparam)->itemHeight=32;return TRUE;}
    if(message==WM_DRAWITEM){
        const DRAWITEMSTRUCT *item=(const DRAWITEMSTRUCT*)lparam;
        if(item->CtlID==A_LIST)paint_account(item,state);else fl_paint_button(item,state->font,item->CtlID==A_OPEN);
        return TRUE;
    }
    if(message==WM_TIMER&&wparam==1){
        for(int i=0;i<state->count;i++)if(fl_profile_opened(&state->profiles[i])!=state->opened[i]){list_update(dialog,state);break;}
        return TRUE;
    }
    if(message==WM_ERASEBKGND){RECT r;GetClientRect(dialog,&r);FillRect((HDC)wparam,&r,fl_panel_brush());return TRUE;}
    if(message==WM_CTLCOLORSTATIC||message==WM_CTLCOLORBTN){SetBkMode((HDC)wparam,TRANSPARENT);SetTextColor((HDC)wparam,RGB(45,58,76));return (INT_PTR)fl_panel_brush();}
    if(message==WM_COMMAND){
        int id=LOWORD(wparam),event=HIWORD(wparam);
        if(id==A_OPEN_ONLY&&event==BN_CLICKED){
            int enabled=IsDlgButtonChecked(dialog,A_OPEN_ONLY)==BST_CHECKED;
            if(!fl_accounts_open_only_save(enabled)){
                CheckDlgButton(dialog,A_OPEN_ONLY,fl_accounts_open_only()?BST_CHECKED:BST_UNCHECKED);
                SetDlgItemTextW(dialog,A_NOTE,L"账号栏选项保存失败，请检查个人数据目录权限。");
            }else{
                state->changed();SetDlgItemTextW(dialog,A_NOTE,enabled?L"已记住：普通和全屏账号栏只显示已打开账号。可在这里打开其他账号。":L"已记住：账号栏显示全部账号。");
            }
            return TRUE;
        }
        if((id==A_NAME||id==A_USER||id==A_PASSWORD||id==A_HOME)&&event==EN_CHANGE&&!state->loading){state->dirty=1;return TRUE;}
        if(id==A_ENABLED&&event==BN_CLICKED){state->dirty=1;return TRUE;}
        if(id==A_FLASH&&event==CBN_SELCHANGE&&!state->loading){state->dirty=1;return TRUE;}
        if(id==A_LIST&&event==LBN_SELCHANGE){
            int selected=SendDlgItemMessageW(dialog,A_LIST,LB_GETCURSEL,0,0);
            if(selected>=0&&selected<state->count){
                if(!save_selected(dialog,state)){SendDlgItemMessageW(dialog,A_LIST,LB_SETCURSEL,state->selected,0);return TRUE;}
                state->selected=selected;SendDlgItemMessageW(dialog,A_LIST,LB_SETCURSEL,selected,0);load_selected(dialog,state);
            }return TRUE;
        }
        if(id==A_NEW){
            if(!save_selected(dialog,state))return TRUE;
            if(state->count>=FL_PROFILE_MAX){SetDlgItemTextW(dialog,A_NOTE,L"账号数量已达到上限。");return TRUE;}
            wchar_t name[64];_snwprintf(name,64,L"账号 %d",state->count+1);
            if(!fl_profile_create(name,&state->profiles[state->count])){SetDlgItemTextW(dialog,A_NOTE,L"无法创建账号目录。");return TRUE;}
            state->selected=state->count++;list_update(dialog,state);load_selected(dialog,state);state->changed();SetFocus(GetDlgItem(dialog,A_NAME));return TRUE;
        }
        if(id==A_DELETE){
            FLProfile profile=state->profiles[state->selected];if(!wcscmp(profile.id,L"default"))return TRUE;
            int opened=0;HANDLE lock=fl_profile_lock(&profile,&opened);if(lock)CloseHandle(lock);
            if(!lock||opened){SetDlgItemTextW(dialog,A_NOTE,L"请先关闭该账号，等昵称变灰后再删除。");return TRUE;}
            wchar_t message[400];_snwprintf(message,400,L"从列表删除「%ls」？\n\n该账号数据会移到本机个人数据目录的 deleted-profiles 文件夹，可恢复；其他账号不受影响。",profile.name);
            if(MessageBoxW(dialog,message,L"删除账号",MB_YESNO|MB_ICONQUESTION|MB_DEFBUTTON2)!=IDYES)return TRUE;
            int result=fl_profile_remove(&profile);
            if(result!=1){SetDlgItemTextW(dialog,A_NOTE,result==-2?L"该账号正在运行，请关闭后重试。":L"删除失败，账号数据已保留。请稍后重试。");return TRUE;}
            state->count=fl_profiles(state->profiles,FL_PROFILE_MAX);
            if(state->selected>=state->count)state->selected=state->count-1;
            list_update(dialog,state);load_selected(dialog,state);state->changed();
            SetDlgItemTextW(dialog,A_NOTE,L"已从账号列表删除；数据保留在本机 deleted-profiles 文件夹。");return TRUE;
        }
        if(id==A_SAVE){save_selected(dialog,state);return TRUE;}
        if(id==A_OPEN||id==IDOK){if(save_selected(dialog,state)){FLProfile selected=state->profiles[state->selected];EndDialog(dialog,0);state->open_profile(&selected);}return TRUE;}
        if(id==A_FORGET){
            if(fl_credentials_forget(&state->profiles[state->selected])){load_selected(dialog,state);state->changed();SetDlgItemTextW(dialog,A_NOTE,L"已清除该账号保存的账号密码；网站登录状态保持不变。");}
            else SetDlgItemTextW(dialog,A_NOTE,L"清除失败，请检查文件权限。");return TRUE;
        }
        if(id==A_CLOSE||id==IDCANCEL){EndDialog(dialog,0);return TRUE;}
    }
    if(message==WM_CLOSE){EndDialog(dialog,0);return TRUE;}
    if(message==WM_DESTROY){KillTimer(dialog,1);SetDlgItemTextW(dialog,A_PASSWORD,L"");return TRUE;}
    return FALSE;
}
void fl_account_dialog(HWND owner,HINSTANCE instance,HFONT font,const wchar_t *current_id,
                       void (*open_profile)(const FLProfile*),void (*changed)(void)){
    struct {DLGTEMPLATE header;WORD menu,window_class;wchar_t title[32];} template={0};
    template.header.style=WS_POPUP|WS_CAPTION|WS_SYSMENU|DS_MODALFRAME|DS_CENTER;
    template.header.dwExtendedStyle=WS_EX_CONTROLPARENT;template.header.cx=360;template.header.cy=330;
    wcscpy(template.title,L"多账号与自动填充");
    AccountDialog state={0};state.instance=instance;state.font=font;lstrcpynW(state.current_id,current_id,40);
    state.open_profile=open_profile;state.changed=changed;
    DialogBoxIndirectParamW(instance,&template.header,owner,account_proc,(LPARAM)&state);SecureZeroMemory(&state,sizeof(state));
}
