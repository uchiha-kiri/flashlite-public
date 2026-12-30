#include "../src/reconnect.h"
#include <assert.h>
#include <stdio.h>
int main(void){
    FLGameHealth health={0};
    assert(!fl_health_check(&health,FL_HEALTH_INTERVAL,1));
    fl_health_online(&health,100);
    uint64_t due=health.next_check;
    fl_health_online(&health,due);
    assert(!fl_health_check(&health,due,1));
    fl_health_online(&health,due+30000);
    assert(!fl_health_check(&health,due+30000,1));
    fl_health_online(&health,due+60000);
    assert(fl_health_check(&health,due+60000,1)==FL_HEALTH_BLACK);
    due=health.next_check;
    assert(!fl_health_check(&health,due,0));
    assert(!fl_health_check(&health,due+120000,0)); /* system slept between probes */
    assert(!fl_health_check(&health,due+150000,0));
    assert(fl_health_check(&health,due+180000,0)==FL_HEALTH_SILENT);
    due=health.next_check;
    assert(!fl_health_check(&health,due,0));
    fl_health_online(&health,due+30000);
    assert(!fl_health_check(&health,due+30000,0)&&health.next_check==due+30000+FL_HEALTH_INTERVAL);
    FLGameHealth busy={0},idle={0};
    fl_health_online(&busy,1000);fl_health_online(&idle,1000);
    fl_health_task(&busy,1000);
    assert(idle.next_check==1000+FL_HEALTH_INTERVAL);
    assert(!fl_health_check(&busy,6000,1));
    assert(!fl_health_check(&busy,11000,0)); /* transient black cleared */
    assert(!fl_health_check(&busy,16000,1));
    fl_health_online(&busy,20000);
    assert(!fl_health_check(&busy,21000,1));
    assert(fl_health_check(&busy,26000,1)==FL_HEALTH_BLACK);
    assert(!fl_health_check(&busy,41000,0));
    assert(!fl_health_check(&busy,46000,0));
    assert(fl_health_check(&busy,51000,0)==FL_HEALTH_SILENT);
    FLReconnect a={0},b={0};
    assert(fl_reconnect_entry(L"https://game.huoying.qq.com/main.html?sFrom=website&zone_id=310&iServerID=310"));
    assert(fl_reconnect_entry(L"http://game.huoying.qq.com/main.html?iServerID=266&test=1"));
    const wchar_t *invalid[]={L"https://game.huoying.qq.com.evil/main.html?zone_id=310",L"https://huoying.qq.com/server/website/?zone_id=310",L"https://game.huoying.qq.com/main.html?x=zone_id=310",L"https://game.huoying.qq.com/main.html?zone_id=0",L"https://game.huoying.qq.com/main.html?zone_id=310abc",L"file:///main.html?zone_id=310"};
    for(unsigned i=0;i<sizeof(invalid)/sizeof(*invalid);i++)assert(!fl_reconnect_entry(invalid[i]));
    assert(!fl_reconnect_entry(L"https://game.huoying.qq.com/main.html?x=1#fragment&zone_id=310"));
    assert(!fl_reconnect_sample(&a,FL_CONN_UNKNOWN,100));assert(!fl_reconnect_tick(&a,1000000));
    assert(fl_reconnect_sample(&a,FL_CONN_OFFLINE,1000)==FL_RECON_STOP);
    assert(!fl_reconnect_tick(&a,8000)); /* one sample is insufficient */
    fl_reconnect_sample(&a,FL_CONN_UNKNOWN,8001);assert(!a.hits);
    fl_reconnect_sample(&a,FL_CONN_OFFLINE,9000);assert(!fl_reconnect_tick(&a,9001));
    fl_reconnect_sample(&a,FL_CONN_OFFLINE,12000);
    assert(fl_reconnect_tick(&a,12001)==FL_RECON_RELOAD&&a.attempts==1);
    assert(b.phase==FL_RECON_IDLE&&b.attempts==0); /* account/page isolation */
    assert(!fl_reconnect_tick(&a,102000));
    assert(!fl_reconnect_tick(&a,102001)); /* 90 s load timeout starts 15 s backoff */
    assert(!fl_reconnect_tick(&a,117000));
    assert(fl_reconnect_tick(&a,117001)==FL_RECON_RELOAD&&a.attempts==2);
    fl_reconnect_sample(&a,FL_CONN_OFFLINE,120000);
    assert(!fl_reconnect_tick(&a,149999));
    assert(fl_reconnect_tick(&a,150000)==FL_RECON_RELOAD&&a.attempts==3);
    fl_reconnect_tick(&a,240000);assert(a.phase==FL_RECON_COOLDOWN);
    assert(!fl_reconnect_tick(&a,999999999));
    assert(fl_reconnect_status(&a)!=NULL);
    fl_reconnect_sample(&a,FL_CONN_OFFLINE,1000000000);assert(a.phase==FL_RECON_COOLDOWN);
    assert(fl_reconnect_sample(&a,FL_CONN_ONLINE,1000000001)==FL_RECON_RECOVERED);
    assert(a.attempts==3); /* brief recoveries do not give infinite retries */
    fl_reconnect_sample(&a,FL_CONN_ONLINE,1000060001);assert(a.attempts==0);
    fl_reconnect_sample(&a,FL_CONN_MANUAL,1000060002);assert(a.phase==FL_RECON_HALTED);
    assert(!fl_reconnect_tick(&a,2000000000));
    fl_reconnect_reset(&a);assert(!a.attempts&&!a.phase&&!fl_reconnect_status(&a));
    fl_reconnect_sample(&a,FL_CONN_OFFLINE,1000);fl_reconnect_sample(&a,FL_CONN_UNKNOWN,5000);
    assert(!fl_reconnect_tick(&a,21000)&&a.phase==FL_RECON_HALTED);
    fl_reconnect_sample(&a,FL_CONN_OFFLINE,22000+FL_RECON_COOLDOWN_MS);
    fl_reconnect_sample(&a,FL_CONN_OFFLINE,25000+FL_RECON_COOLDOWN_MS);
    assert(a.phase==FL_RECON_HALTED); /* Authentication/manual states never rearm. */
    FLReconnect flapping={.phase=FL_RECON_LOADING,.attempts=3};
    assert(fl_reconnect_sample(&flapping,FL_CONN_ONLINE,1000)==FL_RECON_RECOVERED);
    assert(fl_reconnect_sample(&flapping,FL_CONN_OFFLINE,4000)==FL_RECON_STOP);
    assert(flapping.phase==FL_RECON_COOLDOWN);
    due=4000+FL_RECON_COOLDOWN_MS;
    fl_reconnect_sample(&flapping,FL_CONN_OFFLINE,due-100);
    assert(!fl_reconnect_tick(&flapping,due+1));
    fl_reconnect_sample(&flapping,FL_CONN_OFFLINE,due+1000);
    fl_reconnect_sample(&flapping,FL_CONN_UNKNOWN,due+4000);
    fl_reconnect_sample(&flapping,FL_CONN_OFFLINE,due+7000);
    assert(flapping.phase==FL_RECON_COOLDOWN);
    fl_reconnect_sample(&flapping,FL_CONN_OFFLINE,due+10000);
    assert(flapping.phase==FL_RECON_WAIT&&!flapping.attempts);
    assert(!fl_reconnect_tick(&flapping,due+14999));
    assert(fl_reconnect_tick(&flapping,due+15000)==FL_RECON_RELOAD&&flapping.attempts==1);
    puts("reconnect policy: URL scope, confirmation, backoff, retry cap, recovery and isolation passed");
    return 0;
}
