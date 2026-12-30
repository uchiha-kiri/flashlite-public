#ifndef FLASHLITE_RECONNECT_H
#define FLASHLITE_RECONNECT_H
#include <stdint.h>
#include <wchar.h>
#include <string.h>

enum { FL_CONN_UNKNOWN, FL_CONN_ONLINE, FL_CONN_OFFLINE, FL_CONN_MANUAL };
enum { FL_RECON_IDLE, FL_RECON_WAIT, FL_RECON_LOADING, FL_RECON_HALTED, FL_RECON_COOLDOWN };
enum { FL_RECON_STOP=1, FL_RECON_RELOAD=2, FL_RECON_RECOVERED=4 };
#define FL_RECON_COOLDOWN_MS 120000ULL
typedef struct {
    int phase,attempts,hits;
    uint64_t deadline,online_since;
} FLReconnect;

typedef struct {
    uint64_t last_online,next_check,active_until;
    unsigned reason,hits;
} FLGameHealth;
enum { FL_HEALTH_OK, FL_HEALTH_SILENT, FL_HEALTH_BLACK };
#define FL_HEALTH_INTERVAL (30ULL*60*1000)
static void fl_health_online(FLGameHealth *s,uint64_t now){
    s->last_online=now;
    if(!s->next_check)s->next_check=now+FL_HEALTH_INTERVAL;
    if(s->reason==FL_HEALTH_SILENT)s->hits=0;
}
/* Native task traffic identifies the specific game tab, including background tabs. */
#define FL_HEALTH_ACTIVE_INTERVAL 5000ULL
static void fl_health_task(FLGameHealth *s,uint64_t now){
    if(!s->last_online)return;
    if(now>s->active_until){s->hits=0;s->reason=FL_HEALTH_OK;}
    s->active_until=now+90000;
    if(s->next_check>now+FL_HEALTH_ACTIVE_INTERVAL)s->next_check=now+FL_HEALTH_ACTIVE_INTERVAL;
}
static int fl_health_check(FLGameHealth *s,uint64_t now,int black){
    if(!s->next_check||now<s->next_check)return FL_HEALTH_OK;
    int active=s->active_until&&now<=s->active_until;
    uint64_t retry=active?FL_HEALTH_ACTIVE_INTERVAL:30000ULL;
    unsigned reason=now-s->last_online>=(active?20000ULL:60000ULL)?FL_HEALTH_SILENT:black?FL_HEALTH_BLACK:FL_HEALTH_OK;
    /* Sleep/resume cannot turn one bad observation into a confirmed crash. */
    if(now-s->next_check>=2*retry||s->reason!=reason)s->hits=0;
    s->reason=reason;
    if(reason&&++s->hits<3){s->next_check=now+retry;return FL_HEALTH_OK;}
    s->hits=0;s->next_check=now+(active?retry:FL_HEALTH_INTERVAL);
    return reason;
}

/* Exact official entry only. Keep the original URL in memory, never in logs.
   Query fields must name a numeric server, not merely mention one in a value. */
static int fl_reconnect_entry(const wchar_t *url){
    const wchar_t *p=NULL,*https=L"https://game.huoying.qq.com/main.html?",*http=L"http://game.huoying.qq.com/main.html?";
    if(!wcsncmp(url,https,wcslen(https)))p=url+wcslen(https);
    else if(!wcsncmp(url,http,wcslen(http)))p=url+wcslen(http);
    if(!p)return 0;
    while(*p){
        const wchar_t *v=NULL;
        if(!wcsncmp(p,L"zone_id=",8))v=p+8;
        else if(!wcsncmp(p,L"iServerID=",10))v=p+10;
        if(v){const wchar_t *n=v;int positive=0;while(*n>=L'0'&&*n<=L'9'){positive|=*n!=L'0';n++;}
            if(n>v&&n-v<=10&&positive&&(!*n||*n==L'&'||*n==L'#'))return 1;}
        const wchar_t *next=wcschr(p,L'&'),*hash=wcschr(p,L'#');
        if(!next||(hash&&hash<next))break;p=next+1;
    }return 0;
}
static void fl_reconnect_reset(FLReconnect *s){memset(s,0,sizeof(*s));}
static void fl_reconnect_halt(FLReconnect *s){s->phase=FL_RECON_HALTED;s->online_since=0;}
static void fl_reconnect_wait(FLReconnect *s,uint64_t now){
    static const unsigned delay[]={5000,15000,30000};
    if(s->attempts>=3){
        s->phase=FL_RECON_COOLDOWN;s->deadline=now+FL_RECON_COOLDOWN_MS;
        s->online_since=0;s->hits=0;return;
    }
    s->phase=FL_RECON_WAIT;s->deadline=now+delay[s->attempts];s->online_since=0;
}
static int fl_reconnect_sample(FLReconnect *s,int signal,uint64_t now){
    if(signal==FL_CONN_ONLINE){
        int recovered=s->phase!=FL_RECON_IDLE;
        s->phase=FL_RECON_IDLE;s->hits=0;
        if(!s->online_since)s->online_since=now;
        if(now-s->online_since>=60000)s->attempts=0;
        return recovered?FL_RECON_RECOVERED:0;
    }
    s->online_since=0;
    if(signal==FL_CONN_MANUAL){int stop=s->phase==FL_RECON_IDLE;fl_reconnect_halt(s);return stop?FL_RECON_STOP:0;}
    if(s->phase==FL_RECON_HALTED)return 0;
    if(s->phase==FL_RECON_COOLDOWN){
        if(now<s->deadline)return 0;
        // After a burst, require new confirmation on the game page before refreshing again.
        if(signal!=FL_CONN_OFFLINE)s->hits=0;
        else if(++s->hits>=2){s->attempts=0;fl_reconnect_wait(s,now);}
        return 0;
    }
    if(signal==FL_CONN_OFFLINE){
        int stop=s->phase==FL_RECON_IDLE;
        if(s->phase==FL_RECON_IDLE||s->phase==FL_RECON_LOADING){s->hits=0;fl_reconnect_wait(s,now);}
        if(s->phase==FL_RECON_WAIT&&s->hits<2)s->hits++;
        return stop?FL_RECON_STOP:0;
    }
    /* One unconfirmed read cannot trigger a refresh later by itself. */
    if(s->phase==FL_RECON_WAIT&&s->attempts==0&&s->hits<2)s->hits=0;
    return 0;
}
static int fl_reconnect_tick(FLReconnect *s,uint64_t now){
    if(s->phase==FL_RECON_WAIT&&!s->attempts&&s->hits<2&&now>=s->deadline+15000)fl_reconnect_halt(s);
    if(s->phase==FL_RECON_LOADING&&now>=s->deadline)fl_reconnect_wait(s,now);
    if(s->phase==FL_RECON_WAIT&&now>=s->deadline&&(s->hits>=2||s->attempts>0)){
        s->attempts++;s->phase=FL_RECON_LOADING;s->deadline=now+90000;s->hits=0;
        return FL_RECON_RELOAD;
    }return 0;
}
static const wchar_t *fl_reconnect_status(const FLReconnect *s){
    if(s->phase==FL_RECON_WAIT)return L"检测到游戏掉线，等待自动重连";
    if(s->phase==FL_RECON_LOADING)return L"正在自动重连原区服";
    if(s->phase==FL_RECON_COOLDOWN)return L"网络尚未稳定，2 分钟后重新核对掉线状态";
    if(s->phase==FL_RECON_HALTED)return L"自动重连已暂停，请手动登录游戏";
    return NULL;
}
#endif
