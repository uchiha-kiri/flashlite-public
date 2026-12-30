#ifndef FLASHLITE_KEYBOARD_ROUTE_H
#define FLASHLITE_KEYBOARD_ROUTE_H
#include <windows.h>
/* Dialog navigation belongs only to the actual native controls. Browser child
   windows must receive the native key/char sequence without dialog filtering. */
static inline int fl_window_contains(HWND root,HWND window){return root&&window&&(root==window||IsChild(root,window));}
static inline int fl_game_message(HWND body,const MSG *message){return fl_window_contains(body,message->hwnd);}
static inline int fl_resume_game_key(UINT message,WPARAM key,int modifiers){
    if(message!=WM_KEYDOWN||modifiers)return 0;
    return key==VK_ESCAPE||key==VK_RETURN||key==VK_SPACE||key==VK_BACK||
        (key>=VK_PRIOR&&key<=VK_DELETE)||(key>='0'&&key<='Z')||
        (key>=VK_NUMPAD0&&key<=VK_DIVIDE);
}
#endif
