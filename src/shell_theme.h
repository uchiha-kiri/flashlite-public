#ifndef FLASHLITE_SHELL_THEME_H
#define FLASHLITE_SHELL_THEME_H
#include "ui_theme.h"

/* Native toolbar only. Auxiliary system dialogs use fl_panel_brush and
   fl_paint_button, which deliberately keep their original shared colors. */
typedef struct {
    COLORREF bar,rule,field,text,subtle,disabled,accent,on_accent,hot,down,active,online,warn,danger;
} FLBarPalette;
static const FLBarPalette bar_palettes[]={
    {RGB(34,39,52),RGB(57,63,77),RGB(49,54,68),RGB(245,243,239),RGB(199,207,219),RGB(141,151,170),
     RGB(255,130,53),RGB(29,30,34),RGB(57,63,78),RGB(67,75,92),RGB(49,46,49),RGB(87,221,170),RGB(255,210,111),RGB(255,135,120)},
    {RGB(255,255,255),RGB(223,230,240),RGB(244,247,251),RGB(27,42,63),RGB(69,86,110),RGB(121,135,155),
     RGB(38,100,220),RGB(255,255,255),RGB(235,241,252),RGB(214,228,250),RGB(240,246,255),RGB(15,128,90),RGB(159,91,10),RGB(190,46,52)},
    {RGB(23,43,60),RGB(160,137,86),RGB(35,59,78),RGB(249,238,213),RGB(198,214,229),RGB(144,166,181),
     RGB(255,214,113),RGB(255,248,229),RGB(40,70,93),RGB(9,30,47),RGB(43,61,70),RGB(147,231,151),RGB(255,207,101),RGB(255,149,139)}
};
static int bar_theme;
static HWND hover_tool;
static HBRUSH chrome_brush,field_brush;
static const FLBarPalette *bar_colors(void){return &bar_palettes[bar_theme];}
static void bar_setup(int id){
    if(id<0||id>2)id=0;
    bar_theme=id;
    if(chrome_brush)DeleteObject(chrome_brush);
    if(field_brush)DeleteObject(field_brush);
    chrome_brush=CreateSolidBrush(bar_colors()->bar);
    field_brush=CreateSolidBrush(bar_colors()->field);
}
static void bar_cleanup(void){
    if(chrome_brush)DeleteObject(chrome_brush);
    if(field_brush)DeleteObject(field_brush);
    chrome_brush=field_brush=NULL;
}
static void bar_apply(int id){
    if(id==bar_theme)return;
    bar_setup(id);
    fl_modern_window(shell);
    /* Nothing here resizes a view, navigates, reloads or resets input. */
    RECT band;GetClientRect(shell,&band);band.bottom=px(80);
    RedrawWindow(shell,&band,NULL,RDW_ERASE|RDW_INVALIDATE|RDW_NOCHILDREN);
    for(HWND w=GetWindow(shell,GW_CHILD);w;w=GetWindow(w,GW_HWNDNEXT))
        if(w!=body)RedrawWindow(w,NULL,NULL,RDW_ERASE|RDW_INVALIDATE|RDW_ALLCHILDREN);
    InvalidateRect(body,NULL,TRUE);
}
static void bar_choose(int id){
    if(!fl_theme_set(id)){
        MessageBoxW(shell,L"主题未能保存。请检查本机应用数据目录是否可写。",L"FlashLite",MB_OK|MB_ICONWARNING);
        return;
    }
    bar_apply(id);
}
static HMENU bar_theme_items(void){
    HMENU m=CreatePopupMenu();if(!m)return NULL;
    const wchar_t *names[]={L"木叶手记",L"简约白",L"原游戏风格"};
    for(int n=0;n<3;n++)AppendMenuW(m,MF_STRING,S_THEME_LEAF+n,names[n]);
    CheckMenuRadioItem(m,S_THEME_LEAF,S_THEME_CLASSIC,S_THEME_LEAF+bar_theme,MF_BYCOMMAND);
    return m;
}
static void bar_rect(HDC dc,RECT r,COLORREF c){
    COLORREF old=SetDCBrushColor(dc,c);
    FillRect(dc,&r,(HBRUSH)GetStockObject(DC_BRUSH));
    SetDCBrushColor(dc,old);
}
static void bar_mark(HDC dc){
    const FLBarPalette *p=bar_colors();
    static const int star[][2]={{0,1},{8,4},{11,8},{16,3},{22,0},{18,8},{15,11},{20,16},{22,22},{14,19},{11,15},{6,20},{0,22},{4,14},{7,11},{2,7}};
    static const int flash[][2]={{12,0},{1,13},{9,13},{7,22},{21,8},{13,8},{16,0}};
    POINT poly[16];int count=bar_theme==1?7:16;
    for(int i=0;i<count;i++){
        const int *pt=bar_theme==1?flash[i]:star[i];
        poly[i]=(POINT){px(12+pt[0]),px(9+pt[1])};
    }
    HGDIOBJ b=SelectObject(dc,GetStockObject(DC_BRUSH)),pen=SelectObject(dc,GetStockObject(NULL_PEN));
    SetDCBrushColor(dc,p->accent);Polygon(dc,poly,count);
    if(bar_theme!=1){
        SetDCBrushColor(dc,p->bar);
        Ellipse(dc,px(21),px(18),px(25),px(22));
    }
    SelectObject(dc,b);SelectObject(dc,pen);
    HGDIOBJ old=SelectObject(dc,font_brand);
    SetTextColor(dc,bar_theme==2?p->accent:p->text);SetBkMode(dc,TRANSPARENT);
    RECT title={px(41),0,px(118),px(40)};
    DrawTextW(dc,L"FlashLite",-1,&title,DT_LEFT|DT_SINGLELINE|DT_VCENTER|DT_NOPREFIX);
    SelectObject(dc,old);
}
static void bar_background(HDC dc,RECT r,int overlay){
    const FLBarPalette *p=bar_colors();
    FillRect(dc,&r,chrome_brush);
    if(!overlay){
        RECT line={0,px(38)-1,r.right,px(38)};
        bar_rect(dc,line,p->rule);
        if(r.right>=px(1180))bar_mark(dc);
    }
    RECT edge={0,r.bottom-1,r.right,r.bottom};bar_rect(dc,edge,p->rule);
}
static void bar_hex(HDC dc,RECT r,COLORREF fill,COLORREF edge){
    int cut=px(8),mid=(r.top+r.bottom)/2;
    POINT v[]={{r.left,mid},{r.left+cut,r.top},{r.right-cut-1,r.top},{r.right-1,mid},{r.right-cut-1,r.bottom-1},{r.left+cut,r.bottom-1}};
    HGDIOBJ b=SelectObject(dc,GetStockObject(DC_BRUSH)),pen=SelectObject(dc,GetStockObject(DC_PEN));
    SetDCBrushColor(dc,fill);SetDCPenColor(dc,edge);Polygon(dc,v,6);
    SelectObject(dc,b);SelectObject(dc,pen);
}
static void bar_button(const DRAWITEMSTRUCT *it){
    const FLBarPalette *p=bar_colors();
    HDC dc=it->hDC;RECT r=it->rcItem;int id=it->CtlID;
    int accent=id==S_MACRO||id==S_BAR_MACRO;
    int theme=id==S_THEME||id==S_BAR_THEME;
    int pressed=it->itemState&ODS_SELECTED,disabled=it->itemState&ODS_DISABLED;
    int hot=hover_tool==it->hwndItem&&!disabled;
    FillRect(dc,&r,chrome_brush);InflateRect(&r,-1,-px(2));
    COLORREF fill=disabled?p->bar:pressed?p->down:hot?p->hot:p->bar;
    COLORREF ink=disabled?p->disabled:id==S_GO?p->accent:p->text;
    if(accent&&!disabled&&bar_theme==2){
        bar_hex(dc,r,RGB(61,29,14),p->accent);InflateRect(&r,-px(3),-px(2));
        bar_hex(dc,r,pressed?RGB(142,44,9):hot?RGB(215,83,11):RGB(174,54,7),RGB(245,155,82));
    }else if(accent&&!disabled){
        if(!pressed)fill=p->accent;
        ink=pressed?p->text:p->on_accent;
        rounded(dc,r,fill,hot||pressed?p->text:fill,px(7));
    }else if(pressed||hot||theme){
        rounded(dc,r,fill,theme?p->rule:fill,px(7));
    }
    SetBkMode(dc,TRANSPARENT);SetTextColor(dc,ink);
    HGDIOBJ old=SelectObject(dc,accent?font_bold:font);
    wchar_t text[140];GetWindowTextW(it->hwndItem,text,ARRAYSIZE(text));
    if(pressed)OffsetRect(&r,0,1);
    if(theme){
        int mid=(r.top+r.bottom)/2;int x=r.right-px(11);
        POINT a[]={{x-px(3),mid-px(1)},{x+px(3),mid-px(1)},{x,mid+px(2)}};
        HGDIOBJ b=SelectObject(dc,GetStockObject(DC_BRUSH)),pen=SelectObject(dc,GetStockObject(NULL_PEN));
        SetDCBrushColor(dc,p->accent);Polygon(dc,a,3);
        SelectObject(dc,b);SelectObject(dc,pen);r.right-=px(9);
    }
    DrawTextW(dc,text,-1,&r,DT_CENTER|DT_VCENTER|DT_SINGLELINE|DT_NOPREFIX|DT_END_ELLIPSIS);
    if(it->itemState&ODS_FOCUS){InflateRect(&r,-2,-2);DrawFocusRect(dc,&r);}
    SelectObject(dc,old);
}
static LRESULT CALLBACK bar_hover_proc(HWND w,UINT msg,WPARAM wp,LPARAM lp,UINT_PTR sub_id,DWORD_PTR ref){
    (void)ref;
    if(msg==WM_MOUSEMOVE&&hover_tool!=w){
        TRACKMOUSEEVENT event={sizeof(event),TME_LEAVE,w,0};
        if(TrackMouseEvent(&event)){
            HWND prior=hover_tool;hover_tool=w;
            if(prior)InvalidateRect(prior,NULL,FALSE);
            InvalidateRect(w,NULL,FALSE);
        }
    }else if(msg==WM_MOUSELEAVE&&hover_tool==w){
        hover_tool=NULL;InvalidateRect(w,NULL,FALSE);
    }else if(msg==WM_NCDESTROY){
        if(hover_tool==w)hover_tool=NULL;
        RemoveWindowSubclass(w,bar_hover_proc,sub_id);
    }
    return DefSubclassProc(w,msg,wp,lp);
}
/* Keep native list/edit children for input, autocomplete and accessibility.
   The frame and read-only speed selection follow the same theme as the bar. */
static LRESULT CALLBACK bar_combo_proc(HWND w,UINT msg,WPARAM wp,LPARAM lp,UINT_PTR sub_id,DWORD_PTR ref){
    const FLBarPalette *p=bar_colors();(void)ref;
    if(msg==WM_CTLCOLOREDIT||msg==WM_CTLCOLORSTATIC||msg==WM_CTLCOLORLISTBOX){
        SetTextColor((HDC)wp,p->text);SetBkColor((HDC)wp,p->field);return (LRESULT)field_brush;
    }
    if(msg==WM_NCDESTROY)RemoveWindowSubclass(w,bar_combo_proc,sub_id);
    if(msg==WM_PAINT||msg==WM_PRINTCLIENT){
        COMBOBOXINFO info={sizeof(info)};
        if(GetComboBoxInfo(w,&info)){
            PAINTSTRUCT ps;HDC dc=msg==WM_PAINT?BeginPaint(w,&ps):(HDC)wp;
            if(dc){
                int saved=SaveDC(dc);
                RECT r;GetClientRect(w,&r);
                int focused=GetFocus()==w||(w==address&&GetFocus()==address_edit);
                if(w==address&&info.hwndItem)
                    ExcludeClipRect(dc,info.rcItem.left,info.rcItem.top,info.rcItem.right,info.rcItem.bottom);
                FillRect(dc,&r,chrome_brush);
                rounded(dc,r,p->field,focused?p->accent:p->rule,px(6));
                COLORREF ink=IsWindowEnabled(w)?p->text:p->disabled;
                if(w!=address){
                    wchar_t text[64];GetWindowTextW(w,text,ARRAYSIZE(text));
                    r.left+=px(3);r.right=info.rcButton.left;
                    SelectObject(dc,font);SetTextColor(dc,ink);SetBkMode(dc,TRANSPARENT);
                    DrawTextW(dc,text,-1,&r,DT_CENTER|DT_SINGLELINE|DT_VCENTER|DT_NOPREFIX);
                }
                int x=(info.rcButton.left+info.rcButton.right)/2,y=(r.bottom+r.top)/2;
                SelectObject(dc,GetStockObject(DC_PEN));SetDCPenColor(dc,ink);
                MoveToEx(dc,x-px(4),y-px(2),NULL);LineTo(dc,x,y+px(2));LineTo(dc,x+px(4),y-px(2));
                RestoreDC(dc,saved);
            }
            if(msg==WM_PAINT)EndPaint(w,&ps);
            return 0;
        }
    }
    LRESULT result=DefSubclassProc(w,msg,wp,lp);
    if(msg==CB_SETCURSEL||msg==WM_SETFOCUS||msg==WM_KILLFOCUS||msg==WM_ENABLE||msg==CB_SHOWDROPDOWN)
        InvalidateRect(w,NULL,FALSE);
    return result;
}
#endif
