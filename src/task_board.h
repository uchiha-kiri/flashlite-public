#ifndef FLASHLITE_TASK_BOARD_H
#define FLASHLITE_TASK_BOARD_H
/* Local progress is encoded as a JSON string, never executable source text. */
static int fl_board_escape(wchar_t c){
    return c<0x20 || c==L'\'' || c==L'\\' || c==L'<' || c==0x2028 || c==0x2029 ||
           (c>=0xd800 && c<=0xdfff);
}
/* Passing NULL measures the exact length in UTF-16 code units. */
static size_t fl_board_string(wchar_t *out,const wchar_t *text,size_t length){
    static const wchar_t hex[]=L"0123456789abcdef";
    size_t n=0;
    for(size_t i=0;i<length;i++){
        wchar_t c=text[i];
        if(fl_board_escape(c)){
            if(out){
                out[n]=L'\\';out[n+1]=L'u';
                out[n+2]=hex[(c>>12)&15];out[n+3]=hex[(c>>8)&15];
                out[n+4]=hex[(c>>4)&15];out[n+5]=hex[c&15];
            }
            n+=6;
        }else{
            if(out)out[n]=c;
            n++;
        }
    }
    return n;
}
static unsigned fl_hub_day(void){
    FILETIME f;ULARGE_INTEGER ticks;SYSTEMTIME t;
    GetSystemTimeAsFileTime(&f);ticks.LowPart=f.dwLowDateTime;ticks.HighPart=f.dwHighDateTime;
    /* Beijing 05:00 reset: UTC+8 minus five hours. */
    ticks.QuadPart+=3ULL*60*60*10000000;f.dwLowDateTime=ticks.LowPart;f.dwHighDateTime=ticks.HighPart;
    if(!FileTimeToSystemTime(&f,&t))return 0;
    return t.wYear*10000u+t.wMonth*100u+t.wDay;
}
static unsigned fl_completion_reset(const wchar_t *profile){
    wchar_t path[MAX_PATH];_snwprintf(path,MAX_PATH,L"%ls\\automation\\completion-reset.json",profile);
    HANDLE f=CreateFileW(path,GENERIC_READ,FILE_SHARE_READ|FILE_SHARE_WRITE|FILE_SHARE_DELETE,NULL,OPEN_EXISTING,FILE_ATTRIBUTE_NORMAL,NULL);
    if(f==INVALID_HANDLE_VALUE)return 0;
    char buf[128]={0};DWORD bytes=0;unsigned value=0;
    if(ReadFile(f,buf,sizeof(buf)-1,&bytes,NULL))sscanf(buf,"{ \"after\" : %u",&value);
    CloseHandle(f);return value;
}
static void fl_hub_receipt(const wchar_t *profile,unsigned day,unsigned mask,unsigned reset){
    if(reset!=fl_completion_reset(profile))return;
    if(!day||day!=fl_hub_day()||!mask||mask>0xfffffffu)return;
    wchar_t dir[MAX_PATH],path[MAX_PATH],temp[MAX_PATH];
    if(wcslen(profile)+48>=MAX_PATH)return;
    swprintf(dir,MAX_PATH,L"%ls\\automation",profile);
    swprintf(path,MAX_PATH,L"%ls\\activity-hub-cycle.json",dir);
    swprintf(temp,MAX_PATH,L"%ls.tmp",path);
    CreateDirectoryW(dir,NULL);
    char buf[128]={0};DWORD bytes=0;unsigned prev_day=0,prev_mask=0,prev_reset=0;
    HANDLE f=CreateFileW(path,GENERIC_READ,FILE_SHARE_READ|FILE_SHARE_WRITE|FILE_SHARE_DELETE,NULL,OPEN_EXISTING,FILE_ATTRIBUTE_NORMAL,NULL);
    if(f!=INVALID_HANDLE_VALUE){
        if(ReadFile(f,buf,sizeof(buf)-1,&bytes,NULL)&&sscanf(buf,"{\"day\":%u,\"mask\":%u}",&prev_day,&prev_mask)==2&&prev_day==day&&prev_mask<=0xfffffffu){
            sscanf(buf,"{\"day\":%u,\"mask\":%u,\"reset\":%u}",&prev_day,&prev_mask,&prev_reset);
            if(prev_reset==reset){if((mask&prev_mask)==mask){CloseHandle(f);return;}mask|=prev_mask;}
        }
        CloseHandle(f);
    }
    int len=snprintf(buf,sizeof(buf),"{\"day\":%u,\"mask\":%u,\"reset\":%u}",day,mask,reset);
    f=CreateFileW(temp,GENERIC_WRITE,0,NULL,CREATE_ALWAYS,FILE_ATTRIBUTE_NORMAL,NULL);
    if(f==INVALID_HANDLE_VALUE)return;
    BOOL ok=WriteFile(f,buf,(DWORD)len,&bytes,NULL)&&bytes==(DWORD)len;CloseHandle(f);
    if(!ok||!MoveFileExW(temp,path,MOVEFILE_REPLACE_EXISTING|MOVEFILE_WRITE_THROUGH))DeleteFileW(temp);
}
/* Snapshot of read-only queries. Stamp is the start of this pass; the helper
   applies the correct reset rule to each individual result. */
static void fl_daily_observation(const wchar_t *profile,unsigned day,unsigned stamp,unsigned mask,unsigned reset){
    if(reset!=fl_completion_reset(profile)||stamp<reset)return;
    if(!day||day!=fl_hub_day()||!stamp||mask>8191||wcslen(profile)+60>=MAX_PATH)return;
    wchar_t dir[MAX_PATH],path[MAX_PATH],temp[MAX_PATH];
    swprintf(dir,MAX_PATH,L"%ls\\automation",profile);
    swprintf(path,MAX_PATH,L"%ls\\game-observation.json",dir);
    swprintf(temp,MAX_PATH,L"%ls.tmp",path);CreateDirectoryW(dir,NULL);
    char row[96],old[96]={0};DWORD bytes=0;
    HANDLE file=CreateFileW(path,GENERIC_READ,FILE_SHARE_READ|FILE_SHARE_WRITE|FILE_SHARE_DELETE,NULL,OPEN_EXISTING,FILE_ATTRIBUTE_NORMAL,NULL);
    if(file!=INVALID_HANDLE_VALUE){
        unsigned previous_day,previous_tick,previous_mask,previous_reset=0;
        BOOL valid=ReadFile(file,old,sizeof(old)-1,&bytes,NULL)&&
            sscanf(old,"{\"day\":%u,\"tick\":%u,\"mask\":%u}",&previous_day,&previous_tick,&previous_mask)==3&&
            previous_day==day&&previous_mask<=8191;
        CloseHandle(file);
        sscanf(old,"{\"day\":%u,\"tick\":%u,\"mask\":%u,\"reset\":%u}",&previous_day,&previous_tick,&previous_mask,&previous_reset);
        if(valid&&previous_reset==reset){
            if(previous_tick>stamp)return;
            /* Ranked/spacetime availability must be re-established on each pass. */
            if(previous_tick!=stamp)previous_mask&=~(2048u|4096u);
            mask|=previous_mask;
            if(previous_tick==stamp&&mask==previous_mask)return;
        }
    }
    int len=snprintf(row,sizeof(row),"{\"day\":%u,\"tick\":%u,\"mask\":%u,\"reset\":%u}",day,stamp,mask,reset);
    file=CreateFileW(temp,GENERIC_WRITE,0,NULL,CREATE_ALWAYS,FILE_ATTRIBUTE_NORMAL,NULL);
    if(file==INVALID_HANDLE_VALUE)return;
    BOOL ok=WriteFile(file,row,len,&bytes,NULL)&&bytes==(DWORD)len;CloseHandle(file);
    if(!ok||!MoveFileExW(temp,path,MOVEFILE_REPLACE_EXISTING|MOVEFILE_WRITE_THROUGH))DeleteFileW(temp);
}
static wchar_t *fl_task_board_script(const wchar_t *profile,int watch,const wchar_t *watch_json){
    wchar_t path[MAX_PATH];_snwprintf(path,MAX_PATH-1,L"%ls\\automation\\task-board.json",profile);path[MAX_PATH-1]=0;
    HANDLE f=CreateFileW(path,GENERIC_READ,FILE_SHARE_READ|FILE_SHARE_WRITE|FILE_SHARE_DELETE,NULL,OPEN_EXISTING,FILE_ATTRIBUTE_NORMAL,NULL);
    DWORD bytes=0;char raw[32769];int count=0;wchar_t *json=NULL;
    if(f!=INVALID_HANDLE_VALUE){
        DWORD size=GetFileSize(f,NULL);
        if(size>0&&size<=32768&&ReadFile(f,raw,size,&bytes,NULL)&&bytes==size){
            count=MultiByteToWideChar(CP_UTF8,MB_ERR_INVALID_CHARS,raw,bytes,NULL,0);
            if(count){json=malloc((count+1)*sizeof(wchar_t));if(json)MultiByteToWideChar(CP_UTF8,MB_ERR_INVALID_CHARS,raw,bytes,json,count);else count=0;}
        }
        CloseHandle(f);
    }
    if(!watch_json)watch_json=L"[]";
    size_t watch_count=wcslen(watch_json);if(watch_count>16383){watch_json=L"[]";watch_count=2;}
    const wchar_t *board=json?json:L"null";
    size_t board_count=json?(size_t)count:4;
    size_t capacity=4096+fl_board_string(NULL,board,board_count)+fl_board_string(NULL,watch_json,watch_count);
    wchar_t *script=malloc(capacity*sizeof(wchar_t));
    if(!script){free(json);return NULL;}
    wcscpy(script,L"(function(){var v=null;try{v=JSON.parse('");size_t pos=wcslen(script);
    pos+=fl_board_string(script+pos,board,board_count);
    const wchar_t middle[]=L"');}catch(e){}var rows=[];try{rows=JSON.parse('";
    size_t middle_length=sizeof(middle)/sizeof(*middle)-1;
    wmemcpy(script+pos,middle,middle_length);pos+=middle_length;
    pos+=fl_board_string(script+pos,watch_json,watch_count);
    _snwprintf(script+pos,96,L"');}catch(e){}var watch=%d,day=%u,hubs=[];",watch>=0&&watch<=4?watch:4,fl_hub_day());pos=wcslen(script);
    wcscpy(script+pos,L"function scan(w,d){if(d>4)return;try{var es=w.document.querySelectorAll('object,embed');for(var i=0;i<es.length;i++){try{if(typeof es[i].__flashliteTaskBoardV1==='function')es[i].__flashliteTaskBoardV1(v,watch,rows);if(watch&&typeof es[i].__flashliteHubProgressV1==='function')hubs.push(es[i]);}catch(e){}}for(var j=0;j<w.frames.length&&j<16;j++)scan(w.frames[j],d+1);}catch(e){}}scan(window,0);if(hubs.length===1)try{var gen=v&&v.completion_reset||0,h=hubs[0];if(gen&&!(typeof h.__flashliteResetProgressV1==='function'&&h.__flashliteResetProgressV1(gen)===gen))return;var hour=new Date(Date.now()+28800000).getUTCHours();if(hour>=5&&hour<7)return;var m=hubs[0].__flashliteHubProgressV1(day);if(Number.isInteger(m)&&m>0&&m<=0xfffffff)console.log('FLASHLITE_HUB '+day+' '+m+' '+gen);var h=hubs[0];if(typeof h.__flashliteObserveDailyV1==='function'){var s=h.__flashliteObserveDailyV1(day);if(typeof s==='string'&&/^\\d{8} \\d{10} \\d{1,4}$/.test(s))console.log('FLASHLITE_OBS '+s+' '+gen);}}catch(e){}})();");
    free(json);return script;
}
#endif
