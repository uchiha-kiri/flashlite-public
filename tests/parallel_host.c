/* Real production IPC, hidden local fake accounts; no game or network. */
#include "../src/automation.c"
static HWND views[2];static int calls[2];
static int valid_target(HWND target){return target==views[0]||target==views[1];}
static LRESULT CALLBACK proc(HWND hwnd,UINT msg,WPARAM wp,LPARAM lp){
 if(msg==WM_FL_AUTOMATION_NATIVE){fl_automation_native_pump();return 0;}
 if(msg==WM_FL_CONTROL&&wp==FL_CONTROL_NATIVE_GATES){
  wchar_t script[2048],reply[200];int index=hwnd==views[1];
  if(fl_automation_native_script(hwnd,(LONG)lp,script,2048)){
   calls[index]++;
   _snwprintf(reply,199,L"{\"code\":\"ok\",\"account\":%d,\"calls\":%d}",index,calls[index]);
   fl_automation_native_reply(hwnd,(LONG)lp,reply);
  }return 0;
 }
 if(msg==WM_FL_AUTOMATION_ACCOUNTS){
  int op;wchar_t id[40];if(!fl_automation_accounts_begin(&op,id))return 0;
  FLAutomationAccount accounts[2]={0};for(int i=0;i<2;i++){
   accounts[i].target=(UINT_PTR)views[i];accounts[i].runnable=1;
   wcscpy(accounts[i].id,i?L"B":L"A");wcscpy(accounts[i].name,i?L"B":L"A");
   wcscpy(accounts[i].path,i?L"C:\\fixture\\B":L"C:\\fixture\\A");
  }fl_automation_accounts_end(FL_ACCOUNTS_OK,accounts,2,0);return 0;
 }
 if(msg==WM_APP+120){fl_automation_accounts_interrupt();return 0;}
 if(msg==WM_TIMER){context->tick=GetTickCount64();return 0;}
 if(msg==WM_CLOSE){PostQuitMessage(0);return 0;}
 return DefWindowProcW(hwnd,msg,wp,lp);
}
int main(void){
 WNDCLASSW wc={0};wc.lpfnWndProc=proc;wc.hInstance=GetModuleHandleW(NULL);wc.lpszClassName=L"ParallelNativeFixture";RegisterClassW(&wc);
 for(int i=0;i<2;i++)views[i]=CreateWindowW(wc.lpszClassName,L"",0,0,0,0,0,HWND_MESSAGE,NULL,wc.hInstance,NULL);
 fl_automation_init(views[0],L".");fl_automation_target_validator(valid_target);helper=CreateEventW(NULL,TRUE,FALSE,NULL);
 FLProfile profile={0};wcscpy(profile.path,L"C:\\fixture\\A");fl_automation_tick(views[0],&profile,1,100);
 char name[256];WideCharToMultiByte(CP_UTF8,0,mapping_name,-1,name,sizeof(name),NULL,NULL);puts(name);fflush(stdout);
 SetTimer(views[0],1,100,NULL);MSG msg;while(GetMessageW(&msg,NULL,0,0)>0){TranslateMessage(&msg);DispatchMessageW(&msg);}
 fl_automation_shutdown();return 0;
}
