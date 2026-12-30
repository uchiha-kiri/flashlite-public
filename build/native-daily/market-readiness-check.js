for(var mode of ['screenshot','hidden','disabled','missing','poor','managed']){
 call('stop');m.fixture('reset','copper_ready_'+mode);var r=call('begin_market'),before=m.fixture('balance'),waiting=false;
 for(var i=0;r.running&&i<45;i++){
  await sleep(170);m.fixture('advance');r=call('step');
  if(r.blockedBy.indexOf('waiting_market_item:')===0)waiting=true;
 }
 var count=mode==='screenshot'?1:(mode==='poor'||mode==='managed')?3:4;
 var cost=(count===4||mode==='screenshot'?100000:0)+(mode==='screenshot'?0:92500);
 var c=m.fixture('stats'),balance=m.fixture('balance');
 test(mode+' all eligible copper goods bought',r.done&&r.copperPurchases===count&&c.market===count&&c.originalBuy===count);
 test(mode+' listed bundle total, no coupon goods',balance.money===before.money-cost&&balance.coupons===before.coupons&&c.manualDialogs===0);
 if(['screenshot','hidden','disabled','missing'].indexOf(mode)>=0)test(mode+' readiness retried instead of skipped',waiting);
 for(var i=0;i<3;i++){await sleep(170);m.fixture('advance');call('step');}
 test(mode+' no duplicate after completion',m.fixture('stats').market===count);
}
for(var mode of ['blocked','no_receipt']){
 call('stop');m.fixture('reset','copper_ready_'+mode);var r=call('begin_market');
 for(var i=0;i<14;i++){await sleep(170);m.fixture('advance');r=call('step');}
 test(mode+' remains pending, never reports completion',r.running&&!r.done);
 test(mode+' does not resend purchase',m.fixture('stats').originalBuy===(mode==='blocked'?0:1));
 test(mode+' identifies unhandled item',r.blockedBy.indexOf('烤肉')>=0);
 call('stop');
}
var r=await task('traveling','copper_ready_hidden');
test('traveling does not buy copper goods',r.done&&m.fixture('stats').market===0);
