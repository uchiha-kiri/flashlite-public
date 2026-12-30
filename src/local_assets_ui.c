#define UNICODE
#define _UNICODE
#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <shlobj.h>
#include <shellapi.h>
#include <stdio.h>
#include <wchar.h>
#include "local_assets.h"
#include "local_assets_ui.h"

static wchar_t app[1024],ini[1100],report[1200],log_file[1200];
static HANDLE builder;
static int restart_needed;
enum { LA_TOGGLE=1,LA_CHOOSE,LA_BUILD,LA_FOLDER,LA_LOG,LA_HELP };
static void tell(HWND owner,const wchar_t *text){MessageBoxW(owner,text,L"本地素材",MB_OK|MB_ICONINFORMATION);}
static void configured_root(wchar_t *out,size_t count){
    GetPrivateProfileStringW(L"LocalAssets",L"ArchiveDirectory",L"",out,(DWORD)count,ini);
}
static int save_setting(HWND owner,const wchar_t *key,const wchar_t *value){
    if(WritePrivateProfileStringW(L"LocalAssets",key,value,ini))return 1;
    tell(owner,L"无法保存 FlashLite.ini。请将播放器放在可写的文件夹后重试。");return 0;
}
void fl_local_assets_ui_init(const wchar_t *app_dir,const wchar_t *data_root){
    lstrcpynW(app,app_dir,1024);swprintf(ini,1100,L"%ls\\FlashLite.ini",app);
    swprintf(report,1200,L"%ls\\local-assets-index-build.json",data_root);
    swprintf(log_file,1200,L"%ls\\local-assets.log",data_root);
}
static void choose(HWND owner){
    HRESULT com=CoInitializeEx(NULL,COINIT_APARTMENTTHREADED);
    BROWSEINFOW info={0};info.hwndOwner=owner;info.lpszTitle=L"选择所有账号共用的素材目录，可选空文件夹";
    info.ulFlags=BIF_RETURNONLYFSDIRS|BIF_NEWDIALOGSTYLE;
    PIDLIST_ABSOLUTE item=SHBrowseForFolderW(&info);wchar_t path[MAX_PATH]=L"";
    if(item){SHGetPathFromIDListW(item,path);CoTaskMemFree(item);}
    if(SUCCEEDED(com))CoUninitialize();if(!*path)return;
    if(!save_setting(owner,L"ArchiveDirectory",path))return;
    restart_needed=1;fl_local_assets_set_enabled(0);
    tell(owner,L"已保存共用素材目录。重启 FlashLite 后，可在“素材”菜单为所有账号开启本地加载和自动缓存。已有索引的资源归档也可以直接使用。");
}
static void build(HWND owner){
    if(builder)return;
    wchar_t root[1024];configured_root(root,1024);
    if(!*root){tell(owner,L"请先选择资源归档目录。");return;}
    wchar_t inventory[1200];swprintf(inventory,1200,L"%ls\\inventory.sqlite",root);
    if(GetFileAttributesW(inventory)==INVALID_FILE_ATTRIBUTES){
        tell(owner,L"当前目录没有归档下载清单。使用空目录自动缓存时，可以直接开启全局开关。");return;
    }
    wchar_t helper[1300],command[4096];
    swprintf(helper,1300,L"%ls\\runtime\\automation\\FlashLiteAutomation.exe",app);
    if(GetFileAttributesW(helper)==INVALID_FILE_ATTRIBUTES)
        swprintf(helper,1300,L"%ls\\build\\automation-dist\\FlashLiteAutomation\\FlashLiteAutomation.exe",app);
    if(GetFileAttributesW(helper)==INVALID_FILE_ATTRIBUTES){tell(owner,L"缺少素材索引工具，请使用 FlashLite 完整版。");return;}
    swprintf(command,4096,L"\"%ls\" --index-assets \"%ls\" --index-report \"%ls\"",helper,root,report);
    STARTUPINFOW startup={sizeof(startup)};PROCESS_INFORMATION process={0};
    startup.dwFlags=STARTF_USESHOWWINDOW;startup.wShowWindow=SW_HIDE;
    if(!CreateProcessW(helper,command,NULL,NULL,FALSE,CREATE_NO_WINDOW,NULL,app,&startup,&process)){
        tell(owner,L"素材索引工具未能启动。");return;
    }
    CloseHandle(process.hThread);builder=process.hProcess;
    tell(owner,L"正在后台检查资源目录并建立索引。完成后会显示结果，期间可以继续使用播放器。");
}
void fl_local_assets_ui_poll(HWND owner){
    if(!builder||WaitForSingleObject(builder,0)!=WAIT_OBJECT_0)return;
    DWORD code=1;GetExitCodeProcess(builder,&code);CloseHandle(builder);builder=NULL;
    if(!code){restart_needed=1;tell(owner,L"素材索引已建立。请重启 FlashLite，让新索引生效。");}
    else {tell(owner,L"素材索引建立失败，当前加载方式不变。即将打开检查报告。");
        if(GetFileAttributesW(report)!=INVALID_FILE_ATTRIBUTES)ShellExecuteW(owner,L"open",report,NULL,NULL,SW_SHOWNORMAL);}
}
void fl_local_assets_ui_open(HWND owner,HWND anchor){
    FLLocalAssetStats s;fl_local_assets_stats(&s);wchar_t text[512];HMENU menu=CreatePopupMenu();if(!menu)return;
    swprintf(text,512,L"状态：%ls",restart_needed?L"更改待重启生效":s.enabled?(s.learn_ready?L"所有账号共用本地素材和自动缓存":L"本地归档可用，自动缓存目录不可用"):s.index_ready?L"已关闭（使用网络）":L"已关闭（共用目录未就绪）");AppendMenuW(menu,MF_STRING|MF_GRAYED,0,text);
    swprintf(text,512,L"索引 %I64u 项 · 本地命中 %I64u · 未命中 %I64u",(unsigned long long)s.index_count,(unsigned long long)s.hits,(unsigned long long)s.misses);AppendMenuW(menu,MF_STRING|MF_GRAYED,0,text);
    swprintf(text,512,L"磁盘缓存 %.1f MiB · 本次保存 %I64u 项 · 本地读取 %.1f MiB",(double)s.disk_bytes/1048576.0,(unsigned long long)s.new_files,(double)s.bytes_served/1048576.0);AppendMenuW(menu,MF_STRING|MF_GRAYED,0,text);
    AppendMenuW(menu,MF_SEPARATOR,0,NULL);
    AppendMenuW(menu,MF_STRING|(s.enabled?MF_CHECKED:0)|(restart_needed?MF_GRAYED:0),LA_TOGGLE,L"本地加载并自动缓存（所有账号）");
    AppendMenuW(menu,MF_STRING|(builder?MF_GRAYED:0),LA_CHOOSE,L"选择共用素材目录…");
    AppendMenuW(menu,MF_STRING|(builder?MF_GRAYED:0),LA_BUILD,builder?L"正在建立素材索引…":L"建立/更新素材索引");
    AppendMenuW(menu,MF_SEPARATOR,0,NULL);AppendMenuW(menu,MF_STRING,LA_FOLDER,L"打开共用素材目录");AppendMenuW(menu,MF_STRING,LA_LOG,L"打开本地素材统计日志");AppendMenuW(menu,MF_STRING,LA_HELP,L"使用说明");
    RECT rect;GetWindowRect(anchor,&rect);int id=TrackPopupMenu(menu,TPM_RETURNCMD|TPM_LEFTALIGN,rect.left,rect.bottom,0,owner,NULL);DestroyMenu(menu);
    if(id==LA_TOGGLE){
        int next=!s.enabled;
        if(next&&!s.index_ready){tell(owner,L"请先选择一个可写的共用素材目录，然后重启 FlashLite。空文件夹也可以。");return;}
        if(save_setting(owner,L"Enabled",next?L"1":L"0"))fl_local_assets_set_enabled(next);
    }else if(id==LA_CHOOSE)choose(owner);
    else if(id==LA_BUILD)build(owner);
    else if(id==LA_FOLDER){wchar_t root[1024];configured_root(root,1024);if(*root)ShellExecuteW(owner,L"open",root,NULL,NULL,SW_SHOWNORMAL);else tell(owner,L"请先选择共用素材目录。");}
    else if(id==LA_LOG){fl_local_assets_flush_log();if(GetFileAttributesW(log_file)!=INVALID_FILE_ATTRIBUTES)ShellExecuteW(owner,L"open",log_file,NULL,NULL,SW_SHOWNORMAL);}
    else if(id==LA_HELP)tell(owner,L"选一个可写目录，重启后开启全局开关。缺少素材时走网络，下载完成后把符合条件的素材保存到 FlashLiteCache。所有账号以及重启后的游戏都能复用。\n\n已有素材归档可直接选归档根目录。带 inventory.sqlite 的旧归档可以手动建立索引。\n\n素材按游戏资源版本区分。关闭开关对后续请求生效，保留已缓存的文件。");
}
void fl_local_assets_ui_shutdown(void){if(builder){CloseHandle(builder);builder=NULL;}}
