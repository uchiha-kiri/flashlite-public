/* Only the browser asks its own official game frame to sample its login context.
   Nothing is emitted to the console, disk, URLs or an unauthenticated peer. */
static int air_message_name(cef_process_message_t *m,const wchar_t *name){
    cef_string_userfree_t s=m->get_name(m);int match=s&&s->length==wcslen(name)&&!wmemcmp((wchar_t*)s->str,name,s->length);
    if(s)p_cef_string_userfree_utf16_free(s);return match;
}
static int air_frame(cef_frame_t *f){
    cef_string_userfree_t s=f->get_url(f);wchar_t url[4096];text_copy(url,4096,s);if(s)p_cef_string_userfree_utf16_free(s);
    return f->is_main(f)&&fl_reconnect_entry(url);
}
static void air_ipc(cef_frame_t *frame,cef_process_id_t pid,const wchar_t *name,int epoch,const cef_string_t *value){
    cef_string_t label=cef_text(name);cef_process_message_t *m=p_cef_process_message_create(&label);
    cef_list_value_t *list=m->get_argument_list(m);list->set_int(list,0,epoch);
    if(value)list->set_string(list,1,value);
    list->base.release(&list->base);frame->send_process_message(frame,pid,m);m->base.release(&m->base);
}
static const wchar_t session_js[]=
 L"(function(){try{if(location.hostname!=='game.huoying.qq.com')return '';var e=document.getElementById('entry');if(!e)return '';"
 L"var u=new URL(e.src||e.data||e.getAttribute('movie'),location.href);if(u.hostname!=='res.huoying.qq.com'||!/^\\/NarutoBeta[0-9.]+Build[0-9]+\\/entry\\.swf$/.test(u.pathname))return '';"
 L"var params=Object.fromEntries(u.searchParams),page=Object.fromEntries(new URL(location.href).searchParams);"
 L"var account=String(window.web&&web.getUin?web.getUin():'');if(!/^\\d{5,12}$/.test(account)||params.ip!=='zone.huoying.qq.com'||!/^\\d{1,6}$/.test(params.zone_id))return '';"
 L"var cookies={};document.cookie.split(';').forEach(function(p){var j=p.indexOf('=');if(j<1)return;var k=p.slice(0,j).trim();cookies[k]=typeof getCookie==='function'?getCookie(k):p.slice(j+1)});" 
 L"if(!cookies.openid||!cookies.access_token)return '';return JSON.stringify({account:account,entryURL:'https://res.huoying.qq.com'+u.pathname,parameters:params,pageParameters:page,cookies:cookies,userAgent:navigator.userAgent});}catch(e){return '';}})()";
static int CEF_CALLBACK air_render_message(cef_render_process_handler_t *self,cef_browser_t *b,cef_frame_t *f,cef_process_id_t from,cef_process_message_t *m){
    (void)self;int handled=from==PID_BROWSER&&air_message_name(m,L"FlashLite.AIR.Read");
    if(handled&&air_frame(f)){
        cef_list_value_t *list=m->get_argument_list(m);int epoch=list->get_int(list,0);list->base.release(&list->base);
        cef_v8context_t *ctx=f->get_v8context(f);
        cef_string_t code=cef_text(session_js),origin=cef_text(L"flashlite://air-session");
        cef_v8value_t *v=NULL;cef_v8exception_t *e=NULL;
        if(ctx&&ctx->eval(ctx,&code,&origin,1,&v,&e)&&v&&v->is_string(v)){
            cef_string_userfree_t value=v->get_string_value(v);
            if(value&&value->length>1&&value->length<55000)air_ipc(f,PID_BROWSER,L"FlashLite.AIR.Session",epoch,value);
            if(value)p_cef_string_userfree_utf16_free(value);
        }
        if(ctx)ctx->base.release(&ctx->base);if(v)v->base.release(&v->base);if(e)e->base.release(&e->base);
    }
    b->base.release(&b->base);f->base.release(&f->base);m->base.release(&m->base);return handled;
}
static int CEF_CALLBACK air_browser_message(cef_client_t *self,cef_browser_t *b,cef_frame_t *f,cef_process_id_t from,cef_process_message_t *m){
    FL_ACCOUNT_SCOPE(fl_state_owner(self,FL_STATE_MAIN));AccountLocal *a=account_state();
    int handled=from==PID_RENDERER&&air_message_name(m,L"FlashLite.AIR.Session");
    if(handled&&a->air_mode&&!a->closing&&!a->air.process&&!a->air.failed&&is_main_browser(b)&&air_frame(f)){
        cef_list_value_t *list=m->get_argument_list(m);
        if(list->get_int(list,0)==a->air_epoch){
            cef_string_userfree_t s=list->get_string(list,1);
            if(s&&s->length>1&&s->length<55000&&fl_air_launch(&a->air,a->window_main,a->app_dir,a->profile_dir,a->profile_id,a->air_mode,(const wchar_t*)s->str))
                a->air.browser_id=b->get_identifier(b);
            if(s)p_cef_string_userfree_utf16_free(s);
        }
        list->base.release(&list->base);embedded_status();
    }
    b->base.release(&b->base);f->base.release(&f->base);m->base.release(&m->base);return handled;
}
static void air_page_call(AccountLocal *a,const char *line){
    if(!a->browser_main||a->air.browser_id!=a->browser_main->get_identifier(a->browser_main))return;
    cef_frame_t *f=a->browser_main->get_main_frame(a->browser_main);if(!f)return;
    wchar_t json[9000];int n=MultiByteToWideChar(CP_UTF8,MB_ERR_INVALID_CHARS,line,-1,json,9000);
    if(n>1&&air_frame(f)){
        size_t capacity=1024+fl_board_string(NULL,json,n-1);wchar_t *js=malloc(capacity*sizeof(*js));
        if(js){
            wcscpy(js,L"(function(){try{var v=JSON.parse('");size_t pos=wcslen(js);
            pos+=fl_board_string(js+pos,json,n-1);
            wcscpy(js+pos,L"'),k=v.method.split('.'),o=k.length===2&&k[0]==='web'?window.web:k.length===1?window:null,m=k.pop();"
                L"if(!o||!/^[A-Za-z_$][\\w$]*$/.test(m)||/^(constructor|prototype|__proto__|eval|Function|open|close|alert|setTimeout|setInterval)$/.test(m)||!Array.isArray(v.args))return;"
                L"if(!Object.prototype.hasOwnProperty.call(o,m))return;var fn=o[m];if(typeof fn==='function'&&Function.prototype.toString.call(fn).indexOf('[native code]')<0)fn.apply(o,v.args);}catch(e){}})();");
            cef_string_t source=cef_text(L"flashlite://air-page"),code=cef_text(js);f->execute_java_script(f,&code,&source,1);free(js);
        }
    }
    f->base.release(&f->base);
}
static void air_received(const char *line){
    AccountLocal *a=account_state();char *end=NULL;
    if(!strncmp(line,"PAGE ",5)){air_page_call(a,line+5);}
    else if(!strncmp(line,"FPS ",4)){
        int fps=atoi(line+4);if(fps>=0&&fps<=10000){a->air.stage_fps10=fps;a->air.fps_at=GetTickCount64();}
    }else if(!strncmp(line,"HUB ",4)){
        unsigned day,mask;char extra;
        if(sscanf(line+4,"%u %u%c",&day,&mask,&extra)==2)fl_hub_receipt(a->profile_dir,day,mask);
    }else if(!strcmp(line,"READY 1")||!strcmp(line,"READY 0")){
        a->air.daily_ready=line[6]=='1';fl_air_status(&a->air,a->air.daily_ready?L"日常助手已连接":L"等待游戏日常模块");
    }else if(!strcmp(line,"EVENT FLASHLITE_AUTO_GATES_STATE 1")||!strcmp(line,"EVENT FLASHLITE_AUTO_GATES_STATE 0")){
        native_gates_host_enabled(line[strlen(line)-1]=='1');
    }else if(!strncmp(line,"REPLY ",6)){
        long id=strtol(line+6,&end,10);wchar_t json[4096];
        if(id>0&&end&&end[0]==' '&&end[1]=='{'&&MultiByteToWideChar(CP_UTF8,MB_ERR_INVALID_CHARS,end+1,-1,json,4096))
            fl_automation_native_reply(a->window_main,id,json);
    }else if(!strcmp(line,"EVENT FLASHLITE_DAILY_START") || !strcmp(line,"EVENT FLASHLITE_ARENA_RANK_START") || !strcmp(line,"EVENT FLASHLITE_ARENA_RANK_STOP")){
        PostMessageW(a->shell_window,WM_FL_ARENA_QUICK,strstr(line,"DAILY")?3:strstr(line,"START")?1:2,(LPARAM)a->window_main);
    }else if(!strncmp(line,"CONNECTION ",11)&&a->browser_main){
        int i=tab_index(a->browser_main),signal=atoi(line+11);
        if(i>=0&&signal>=0&&signal<=3&&a->air.browser_id==a->browser_main->get_identifier(a->browser_main)&&fl_reconnect_entry(a->tabs[i].url)){
            ULONGLONG now=GetTickCount64();
            if(signal==FL_CONN_ONLINE)fl_health_online(&a->tabs[i].health,now);
            fl_reconnect_sample(&a->tabs[i].reconnect,signal,now);
        }
    }
}
static void air_tick(void){
    AccountLocal *a=account_state();if(!a->air_mode||!a->browser_main||a->closing)return;
    int i=tab_index(a->browser_main);if(i<0)return;
    if(!fl_reconnect_entry(a->tabs[i].url)){if(a->air.process)fl_air_poll(&a->air,air_received);return;}
    if(a->air.process&&a->air.browser_id!=a->browser_main->get_identifier(a->browser_main)){fl_air_close(&a->air);a->air_epoch++;a->air_query=0;}
    ULONGLONG now=GetTickCount64();
    if(!a->air.process&&!a->air.failed&&now>=a->air_query){
        cef_frame_t *f=a->browser_main->get_main_frame(a->browser_main);
        if(f){air_ipc(f,PID_RENDERER,L"FlashLite.AIR.Read",a->air_epoch,NULL);f->base.release(&f->base);}
        a->air_query=now+1000;
    }
    fl_air_poll(&a->air,air_received);
    if(a->air.hello&&now>=a->air_sync){
        char speed[48];snprintf(speed,sizeof(speed),"SPEED %.2f",speed_get());fl_air_send(&a->air,speed);
        const char *quality=a->flash_quality==1?"low":a->flash_quality==2?"medium":"high";
        char q[28];snprintf(q,sizeof(q),"QUALITY %s",quality);fl_air_send(&a->air,q);
        fl_air_send(&a->air,a->account_audio_active?"AUDIO 1":"AUDIO 0");
        if(a->air.loaded){
            char check[48];snprintf(check,sizeof(check),"CHECK %u",fl_automation_opened()?fl_hub_day():0);fl_air_send(&a->air,check);
            wchar_t path[MAX_PATH];if(wcslen(a->profile_dir)+32<MAX_PATH){
                swprintf(path,MAX_PATH,L"%ls\\automation\\task-board.json",a->profile_dir);
                wchar_t rows[16384];int watch=fl_automation_watch_snapshot(rows,16384);
                char data[32800];int prefix=snprintf(data,sizeof(data),"BOARD2 %d ",watch);
                FILE *f=_wfopen(path,L"rb");size_t n=0;
                if(f){n=fread(data+prefix,1,32769,f);fclose(f);}
                if(n && n<=32768){
                    data[prefix+n]=0;for(char *c=data+prefix;*c;c++)if(*c=='\n'||*c=='\r')*c=' ';
                }else strcpy(data+prefix,"null");
                fl_air_send(&a->air,data);
            }
        }
        a->air_sync=now+2000;
    }
}
static void air_choose(int mode){
    AccountLocal *a=account_state();
    if(mode<FL_AIR_OFF||mode>FL_AIR_GPU||(mode==a->air_mode&&!a->air.failed))return;
    if(mode&&!fl_air_supported(a->app_dir)){
        MessageBoxW(a->window_main,L"Windows AIR 64 位运行组件未就绪，请检查 AIR_HOME 或本机 AIR 安装。",L"FlashLite",MB_ICONINFORMATION);return;
    }
    if(!WritePrivateProfileStringW(L"Player",L"AirMode",mode==FL_AIR_GPU?L"2":mode==FL_AIR_CPU?L"1":L"0",a->settings_path)){
        MessageBoxW(a->window_main,L"当前账号的渲染设置未保存，请检查账号配置目录。",L"FlashLite",MB_ICONWARNING);return;
    }
    fl_automation_cancel_target(a->window_main);fl_air_close(&a->air);a->air_epoch++;a->air_query=a->air_sync=0;
    InterlockedExchange(&a->air_mode,mode);fl_battle_bg_air(mode!=FL_AIR_OFF);
    if(mode)SetTimer(a->window_main,16,40,NULL);else KillTimer(a->window_main,16);
    if(a->browser_main)a->browser_main->reload_ignore_cache(a->browser_main);
    embedded_status();
}
