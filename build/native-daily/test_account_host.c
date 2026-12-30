#include "../../src/automation.c"
_Static_assert(sizeof(FLAutomationAccount)==744,"account record layout");
_Static_assert(sizeof(FLAutomationAccounts)==47760,"account channel layout");
static HWND views[2];static int current;
static void chosen(int index){
 current=index;context->target=(UINT_PTR)views[index];context->revision++;context->tick=GetTickCount64();
 lstrcpynW(context->path,index?L"C:\\test-profiles\\B":L"C:\\test-profiles\\A",MAX_PATH);
}
static LRESULT CALLBACK test_proc(HWND hwnd,UINT msg,WPARAM wp,LPARAM lp){
 if(msg==WM_FL_AUTOMATION_ACCOUNTS){
  int op;wchar_t id[40];if(!fl_automation_accounts_begin(&op,id))return 0;
  if(op==FL_ACCOUNTS_SELECT){
   int index=!wcscmp(id,L"A")?0:!wcscmp(id,L"B")?1:-1;
   if(index<0){fl_automation_accounts_end(FL_ACCOUNTS_CLOSED,NULL,0,-1);return 0;}
   fl_automation_cancel();chosen(index);
  }
  FLAutomationAccount a[2]={0};for(int i=0;i<2;i++){
   a[i].target=(UINT_PTR)views[i];a[i].runnable=1;
   lstrcpynW(a[i].id,i?L"B":L"A",40);lstrcpynW(a[i].name,i?L"Second":L"Main",64);
   lstrcpynW(a[i].path,i?L"C:\\test-profiles\\B":L"C:\\test-profiles\\A",MAX_PATH);
  }fl_automation_accounts_end(FL_ACCOUNTS_OK,a,2,current);return 0;
 }
 if(msg==WM_APP+111){fl_automation_accounts_interrupt();chosen(1-current);return 0;}
 if(msg==WM_TIMER){if(context)context->tick=GetTickCount64();return 0;}
 if(msg==WM_CLOSE){PostQuitMessage(0);return 0;}
 return DefWindowProcW(hwnd,msg,wp,lp);
}
int main(void){
 WNDCLASSW wc={0};wc.lpfnWndProc=test_proc;wc.hInstance=GetModuleHandleW(NULL);wc.lpszClassName=L"FlashLiteAccountHostTest";RegisterClassW(&wc);
 for(int i=0;i<2;i++)views[i]=CreateWindowW(wc.lpszClassName,L"",0,0,0,0,0,HWND_MESSAGE,NULL,wc.hInstance,NULL);
 fl_automation_init(views[0],L".");helper=CreateEventW(NULL,TRUE,FALSE,NULL);
 context->target_pid=GetCurrentProcessId();context->allowed=1;context->revision=17;chosen(0);
 char name[256];WideCharToMultiByte(CP_UTF8,0,mapping_name,-1,name,sizeof(name),NULL,NULL);printf("%s\n",name);fflush(stdout);
 SetTimer(views[0],1,100,NULL);MSG msg;while(GetMessageW(&msg,NULL,0,0)>0){TranslateMessage(&msg);DispatchMessageW(&msg);}
 fl_automation_shutdown();return 0;
}
