/* Hidden native windows only: no browser/game, focus changes or SendInput. */
#define UNICODE
#define _UNICODE
#include "../src/keyboard_route.h"
#include <assert.h>
#include <stdio.h>
static int escape_down,number_down,number_char,cancelled;
static LRESULT CALLBACK proc(HWND w,UINT m,WPARAM a,LPARAM b){
    if(m==WM_COMMAND&&LOWORD(a)==IDCANCEL){cancelled++;return 0;}
    if(m==WM_KEYDOWN&&a==VK_ESCAPE)escape_down++;
    if(m==WM_KEYDOWN&&a=='1')number_down++;
    if(m==WM_CHAR&&a=='1')number_char++;
    return DefWindowProcW(w,m,a,b);
}
int main(void){
    HINSTANCE instance=GetModuleHandleW(NULL);WNDCLASSW c={0};c.hInstance=instance;c.lpszClassName=L"FLKeyRouteTest";c.lpfnWndProc=proc;
    assert(RegisterClassW(&c));HWND root=CreateWindowW(c.lpszClassName,L"",0,0,0,200,100,NULL,NULL,instance,NULL);
    HWND body=CreateWindowW(c.lpszClassName,L"",WS_CHILD,0,0,100,100,root,NULL,instance,NULL);
    HWND browser=CreateWindowW(c.lpszClassName,L"",WS_CHILD,0,0,100,100,body,NULL,instance,NULL);
    HWND edit=CreateWindowW(L"EDIT",L"",WS_CHILD,0,0,100,20,root,NULL,instance,NULL);assert(root&&body&&browser&&edit);
    MSG esc={0};esc.hwnd=browser;esc.message=WM_KEYDOWN;esc.wParam=VK_ESCAPE;esc.lParam=1;
    int consumed=IsDialogMessageW(root,&esc);
    printf("old dialog route: Esc consumed=%d, game received=%d, cancel command=%d\n",consumed,escape_down,cancelled);
    assert(fl_game_message(body,&esc));
    if(fl_game_message(body,&esc)||!IsDialogMessageW(root,&esc))DispatchMessageW(&esc);
    assert(escape_down==1);
    MSG number=esc;number.wParam='1';if(fl_game_message(body,&number)||!IsDialogMessageW(root,&number))DispatchMessageW(&number);
    number.message=WM_CHAR;if(fl_game_message(body,&number)||!IsDialogMessageW(root,&number))DispatchMessageW(&number);
    assert(number_down==1&&number_char==1);
    number.hwnd=edit;assert(!fl_game_message(body,&number));number.hwnd=root;assert(!fl_game_message(body,&number));
    assert(fl_resume_game_key(WM_KEYDOWN,VK_ESCAPE,0)&&fl_resume_game_key(WM_KEYDOWN,'1',0));
    assert(!fl_resume_game_key(WM_KEYDOWN,'1',1)&&!fl_resume_game_key(WM_KEYUP,'1',0));
    assert(!fl_resume_game_key(WM_KEYDOWN,VK_TAB,0)&&!fl_resume_game_key(WM_KEYDOWN,VK_F11,0));
    DestroyWindow(root);UnregisterClassW(c.lpszClassName,instance);
    puts("PASS: game keys/characters bypass dialog navigation; toolbar, modifiers, keyup and hotkeys stay scoped");return 0;
}
