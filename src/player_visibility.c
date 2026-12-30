#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <wchar.h>
#include "player_visibility.h"
#include "player_visibility_data.h"



#include "account_state.h"
typedef struct {
    volatile LONG enabled,hits;
} AccountLocal;
static AccountLocal *account_state(void){
    static const AccountLocal defaults={};
    static __thread FLAccountState *cached_owner;static __thread AccountLocal *cached;
    FLAccountState *owner=fl_state_current();
    if(owner!=cached_owner||!cached){cached=fl_state_part(FL_STATE_PLAYERS,sizeof(*cached),&defaults);cached_owner=owner;}
    return cached;
}

void fl_players_set_enabled(int value){InterlockedExchange(&(account_state()->enabled),!!value);}
int fl_players_enabled(void){return InterlockedCompareExchange(&(account_state()->enabled),0,0)!=0;}
int fl_players_hits(void){return (int)InterlockedCompareExchange(&(account_state()->hits),0,0);}
void fl_players_record_hit(void){InterlockedIncrement(&(account_state()->hits));}
int fl_players_resource(const wchar_t *url,const unsigned char **data,size_t *size){
    if(!url)return 0;
    const wchar_t *scheme=wcsstr(url,L"://");if(!scheme)return 0;
    const wchar_t *path=wcschr(scheme+3,L'/');if(!path)return 0;
    const wchar_t *expected=L"/NarutoBeta11.33Build304/flash/player/PlayerPlugin.swf";
    size_t n=wcslen(expected);
    if(wcsncmp(path,expected,n)||(path[n]&&path[n]!=L'?'&&path[n]!=L'#'))return 0;
    if(data)*data=player_visibility_swf;if(size)*size=sizeof(player_visibility_swf);
    return 1;
}
