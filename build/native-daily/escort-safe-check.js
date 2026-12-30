var r=await untilPhase('escort','world_escort_reserve','escort_natural_wait');test('reserved SS slots wait for natural refresh',r.running&&r.phase==='escort_natural_wait'&&m.fixture('world_stats').accept===0);
r=call('escort_depart');test('natural refresh re-reads game list',r.phase==='escort_query');
var r=await untilPhase('escort','world_escort_keep_ss','escort_delay');test('available free SS accepted before reroll',r.phase==='escort_delay'&&m.fixture('world_stats').target===1&&m.fixture('world_stats').refresh===0);
async function untilPhase(task,mode,phase,limit=35){call('stop');m.fixture('reset',mode);var r=call('begin_'+task);for(var i=0;r.running&&r.phase!==phase&&i<limit;i++){await sleep(170);m.fixture('advance');r=call('step');}return r;}
var r=await task('escort','world_escort_closed');test('closed escort skips',r.done);
var r=await untilPhase('escort','world_escort_paid','escort_natural_wait');test('paid-only board waits without spending',r.phase==='escort_natural_wait'&&m.fixture('world_stats').accept===0&&m.fixture('world_stats').refresh===0);
for(var guard of ['world_escort_no_ss','world_escort_priced_s','world_escort_bad_fee']){
 r=await untilPhase('escort',guard,'escort_natural_wait');
 test(guard+' does not send a purchase',r.phase==='escort_natural_wait'&&m.fixture('world_stats').accept===0);
}

// Continue the same run across deliveries so a reset cannot hide stale inventory reuse.
async function escortDecision(mode){
 if(mode){call('stop');m.fixture('reset','world_escort_permit_'+mode);}
 var state=call(mode?'begin_escort':'escort_depart');
 for(var i=0;state.running&&state.phase!=='escort_delay'&&state.phase!=='escort_natural_wait'&&i<50;i++){
  await sleep(170);m.fixture('advance');state=call('step');
 }
 if(state.code!=='ok'||(state.running&&state.phase!=='escort_delay'&&state.phase!=='escort_natural_wait'))throw Error(JSON.stringify(state));
 return state;
}
var r=await escortDecision('chain'),c=m.fixture('world_stats');
test('free SS comes before using the only permit',r.phase==='escort_delay'&&c.accept===1&&c.target===3&&c.freeUses===1&&c.permits===1&&c.permitUses===0);
r=await escortDecision();c=m.fixture('world_stats');
test('permit selects Fire Temple SS over S and ordinary SS',r.phase==='escort_delay'&&c.claim===1&&c.accept===2&&c.target===4&&c.freeUses===1&&c.permitUses===1&&c.permits===0&&c.bagReplies>0);
r=await escortDecision();c=m.fixture('world_stats');
test('after confirmed use the next trip takes zero-cost S',r.phase==='escort_delay'&&c.claim===2&&c.accept===3&&c.target===2&&c.permitReadsAfter>0&&c.permitUses===1&&c.ssRequests===2);
r=await escortDecision('stale');c=m.fixture('world_stats');
test('one permit selects Tanzaku Town SS over S and ordinary SS',r.phase==='escort_delay'&&c.target===3&&c.accept===1&&c.bagReplies>0&&c.permitUses===1);
r=await escortDecision();c=m.fixture('world_stats');
test('stale inventory cannot spend the same permit twice',r.phase==='escort_delay'&&c.target===2&&c.claim===1&&c.accept===2&&c.permitReadsAfter>0&&c.permitUses===1&&c.ssRequests===1);
for(var mode of ['none','none_s','empty_reply','fail']){
 r=await escortDecision(mode);c=m.fixture('world_stats');
 test(mode+' takes zero-cost S without rerolling or using cached permits',r.phase==='escort_delay'&&c.target===2&&c.accept===1&&c.ssRequests===0&&c.refresh===0);
 if(mode==='fail')test('failed inventory refresh is not retried',c.bagQueries===1&&c.bagReplies===0);
 if(mode==='empty_reply')test('fresh inventory overrides a stale positive balance',c.bagReplies>0);
}
r=await escortDecision('refresh');c=m.fixture('world_stats');
test('last trip with one permit uses a free refresh for SS',r.phase==='escort_delay'&&c.refresh===1&&c.target===3&&c.permitUses===1);
for(var mode of ['wait','zero_price','bad_price']){
 r=await escortDecision(mode);c=m.fixture('world_stats');
 test(mode+' waits for an eligible SS',r.phase==='escort_natural_wait'&&c.ssRequests===0&&c.accept===0);
}
for(var mode of ['missing','negative','fraction','nan','missing_free','missing_total','bad_free','excess_free','missing_quota','exhausted']){
 r=await escortDecision(mode);c=m.fixture('world_stats');
 test(mode+' cannot authorize an SS request',c.ssRequests===0&&c.permitUses===0&&(c.accept===0||c.target===2));
 if(mode==='exhausted')test('zero daily quota stops all acceptance',r.done&&c.accept===0&&c.refresh===0);
}
