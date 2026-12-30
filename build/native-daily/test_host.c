/* Exercise production IPC dispatch for both original Gates and daily actions. */
#include "../../src/automation.c"
static LRESULT CALLBACK test_proc(HWND hwnd,UINT msg,WPARAM wp,LPARAM lp){
 if(msg==WM_FL_AUTOMATION_NATIVE){fl_automation_native_pump();return 0;}
 if(msg==WM_FL_CONTROL&&wp==FL_CONTROL_NATIVE_GATES){
  wchar_t code[2048];
  if(fl_automation_native_script(hwnd,(LONG)lp,code,2048)){
   int daily=wcsstr(code,L"__flashliteDailyV1")!=NULL;
   int gates=wcsstr(code,L"__flashliteGatesV1")!=NULL;
   if((daily!=gates)&&wcsstr(code,L"FLASHLITE_GATES ")&&wcsstr(code,L"hits.length===1"))
    fl_automation_native_reply(hwnd,(LONG)lp,daily?L"{\"version\":1,\"code\":\"ok\",\"daily\":true}":L"{\"version\":1,\"code\":\"ok\",\"daily\":false}");
   else fl_automation_native_reply(hwnd,(LONG)lp,L"{\"code\":\"bad_script\"}");
  }return 0;
 }
 if(msg==WM_TIMER){if(context)context->tick=GetTickCount64();fl_automation_native_pump();return 0;}
 if(msg==WM_CLOSE){PostQuitMessage(0);return 0;}
 return DefWindowProcW(hwnd,msg,wp,lp);
}
int main(void){
 WNDCLASSW wc={0};wc.lpfnWndProc=test_proc;wc.hInstance=GetModuleHandleW(NULL);wc.lpszClassName=L"FlashLiteNativeDailyHostTest";RegisterClassW(&wc);
 HWND window=CreateWindowW(wc.lpszClassName,L"",0,0,0,0,0,HWND_MESSAGE,NULL,wc.hInstance,NULL);
 fl_automation_init(window,L".");helper=CreateEventW(NULL,TRUE,FALSE,NULL);
 context->target=(UINT_PTR)window;context->target_pid=GetCurrentProcessId();context->allowed=1;context->revision=17;context->tick=GetTickCount64();
 char name[256];WideCharToMultiByte(CP_UTF8,0,mapping_name,-1,name,sizeof(name),NULL,NULL);printf("%s\n",name);fflush(stdout);
 SetTimer(window,1,100,NULL);MSG msg;while(GetMessageW(&msg,NULL,0,0)>0){TranslateMessage(&msg);DispatchMessageW(&msg);}
 KillTimer(window,1);fl_automation_shutdown();DestroyWindow(window);return 0;
}
