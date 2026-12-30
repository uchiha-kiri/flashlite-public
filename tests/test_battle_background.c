#include <assert.h>
#include <stdio.h>
#include "../src/battle_background.h"
int main(void){
    const wchar_t *yes[]={
        L"https://res.huoying.qq.com/NarutoBeta6.38Build302/assets/battle/scene/10033.jpg",
        L"http://res.huoying.qq.com/NarutoBeta11.31Build301/assets/battle/scene/19999.jpg?v=15",
        L"https://game.huoying.qq.com/assets/battle/scene/30004.png"
    };
    const wchar_t *no[]={
        L"https://res.huoying.qq.com/assets/scene/map/10002/ImgItem/10033.jpg",
        L"https://res.huoying.qq.com/assets/battle/scene/effect/30004SceneEffect.swf",
        L"https://res.huoying.qq.com/assets/battle/role/10033.jpg",
        L"https://res.huoying.qq.com/assets/battle/scene/10033.jpg/other",
        L"https://res.huoying.qq.com/assets/battle/scene/../10033.jpg",
        L"https://res.huoying.qq.com/assets/battle/scene/.jpg",
        L"https://res.huoying.qq.com/assets/battle/scene/10033.swf",
        L"https://res.huoying.qq.com/assets/battle/scene/10033.jpg.exe",
        L"https://res.huoying.qq.com.evil.test/assets/battle/scene/10033.jpg",
        L"https://res.huoying.qq.com@evil.test/assets/battle/scene/10033.jpg",
        L"https://evil.test/?next=https://res.huoying.qq.com/assets/battle/scene/10033.jpg",
        L"file:///assets/battle/scene/10033.jpg",
        L"http://127.0.0.1:1234/assets/battle/scene/10033.jpg"
    };
    for(size_t i=0;i<sizeof(yes)/sizeof(*yes);i++)assert(fl_battle_bg_match(yes[i],0));
    for(size_t i=0;i<sizeof(no)/sizeof(*no);i++)assert(!fl_battle_bg_match(no[i],0));
    assert(fl_battle_bg_match(L"http://127.0.0.1:1234/NarutoBeta6.38Build302/assets/battle/scene/10033.jpg",1));
    assert(!fl_battle_bg_match(L"http://127.0.0.1.evil.test/assets/battle/scene/10033.jpg",1));
    puts("battle background URL boundary checks passed");return 0;
}
