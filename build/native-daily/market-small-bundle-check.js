for(var mode of ['small_bundle','small_bundle_ascii','small_bundle_cheap','small_bundle_expensive','small_bundle_poor','small_bundle_sold','small_bundle_gold','small_bundle_three','small_bundle_wrong']){
 call('stop');m.fixture('reset',mode);var r=call('begin_market');
 var allowed=['small_bundle','small_bundle_ascii','small_bundle_cheap'].indexOf(mode)>=0;
 test(mode+' payment guard',m.fixture('market_guard').allowed===allowed);
 for(var i=0;r.running&&i<30;i++){await sleep(170);m.fixture('advance');r=call('step');}
 var c=m.fixture('stats'),b=m.fixture('balance');
 test(mode+' buys one bundle only',r.done&&c.market===(allowed?1:0)&&c.originalBuy===(allowed?1:0));
 test(mode+' charged listed total once',b.coupons===(allowed?(mode==='small_bundle_cheap'?120:80):(mode==='small_bundle_poor'?79:160))&&c.manualDialogs===0);
 for(var i=0;i<3;i++){await sleep(170);m.fixture('advance');call('step');}
 test(mode+' no duplicate after completion',m.fixture('stats').market===(allowed?1:0));
}
call('stop');m.fixture('reset','copper_mixed');var before=m.fixture('balance'),r=call('begin_market');
for(var i=0;r.running&&i<30;i++){await sleep(170);m.fixture('advance');r=call('step');}
var b=m.fixture('balance');
test('existing copper bundles and single potions preserved',r.done&&r.copperPurchases===1&&r.potionPurchases===1&&b.money===before.money-15000&&b.coupons===before.coupons-80);
var r=await task('traveling','small_bundle');
test('traveling rule unchanged',r.done&&m.fixture('stats').market===0);
