#define UNICODE
#define _UNICODE
#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "../src/air_host.h"
static int replies;
static int observed_rate;
static void receive(const char *line){
    if(!strncmp(line,"REPLY ",6)){
        const char *rate=strstr(line,"\"fixtureStageRate\":");
        if(rate && strstr(line,"\"code\":\"ok\"")){
            replies++;observed_rate=atoi(rate+sizeof("\"fixtureStageRate\":")-1);
        }
    }
}
int main(int argc,char **argv){
    FLAirMode mode=argc==2 && !strcmp(argv[1],"gpu")?FL_AIR_GPU:FL_AIR_CPU;
    wchar_t dir[MAX_PATH],profile[MAX_PATH];GetFullPathNameW(L"build\\air-isolated",MAX_PATH,dir,NULL);
    swprintf(profile,MAX_PATH,L"%ls\\fixture-profile",dir);CreateDirectoryW(profile,NULL);
    HWND parent=CreateWindowW(L"STATIC",L"FlashLite AIR fixture",WS_OVERLAPPEDWINDOW,0,0,800,500,NULL,NULL,NULL,NULL);
    FLAir a={0};
    const wchar_t *session=L"{\"account\":\"123456\",\"cookies\":{\"openid\":\"fixture\",\"access_token\":\"fixture\"},\"entryURL\":\"https://res.huoying.qq.com/NarutoBeta1.0Build1/entry.swf\",\"parameters\":{\"ip\":\"zone.huoying.qq.com\",\"zone_id\":\"1\"},\"pageParameters\":{}}";
    if(!fl_air_launch(&a,parent,dir,profile,mode==FL_AIR_GPU?L"face1235":L"face1234",mode,session))return 2;
    ULONGLONG start=GetTickCount64(),call=0,diag=0,observing=0;int id=1,step=0;MSG msg;
    while(GetTickCount64()-start<30000&&!a.failed&&step<4){
        while(PeekMessageW(&msg,NULL,0,0,PM_REMOVE)){TranslateMessage(&msg);DispatchMessageW(&msg);}
        fl_air_poll(&a,receive);
        if(GetTickCount64()>diag){
            printf("pid=%lu connected=%d hello=%d loaded=%d window=%p buffered=%zu\n",a.pid,a.connected,a.hello,a.loaded,a.child,a.used);fflush(stdout);diag=GetTickCount64()+3000;
        }
        if(a.loaded&&a.child&&GetTickCount64()-call>350){
            if(!step && observed_rate==19){
                fl_air_send(&a,"SPEED 1.00");observed_rate=0;step=1;observing=GetTickCount64();
            }else if(step==1 && observed_rate==19 && GetTickCount64()-observing>2300){
                fl_air_send(&a,"SPEED 2.00");observed_rate=0;step=2;
            }else if(step==2 && observed_rate==60){
                fl_air_send(&a,"SPEED 1.00");observed_rate=0;step=3;
            }else if(step==3 && observed_rate==19){step=4;}
            char packet[100];snprintf(packet,sizeof(packet),"CALL %d __flashliteDailyV1 read",id++);fl_air_send(&a,packet);call=GetTickCount64();
        }
        Sleep(15);
    }
    int passed=a.hello&&a.child&&GetParent(a.child)==parent&&a.loaded&&replies&&step==4;
    printf("mode=%s confirmed=%d embedded=%d loaded=%d read=%d failure=%d\n",mode==FL_AIR_GPU?"gpu":"cpu",a.hello,a.child&&GetParent(a.child)==parent,a.loaded,replies,a.failed);
    if(!passed)wprintf(L"state %ls\n",a.message);
    fl_air_close(&a);DestroyWindow(parent);return !passed;
}
