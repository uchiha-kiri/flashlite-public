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

for (var mode of ['world_escort_robbed_resume','world_escort_robbed_claim','world_escort_robbed_unknown']) {
 var r=await untilPhase('escort',mode,'escort_delay');
 test(mode+' accepts exactly one order before departing',r.phase==='escort_delay'&&m.fixture('world_stats').accept===1);
 r=call('escort_depart');
 test(mode+' recognizes real-player robbery during departure',r.running&&r.phase==='battle'&&r.info.robbery===true);
 for(var i=0;r.running&&i<100;i++){await sleep(170);m.fixture('advance');r=call('step');}
 var c=m.fixture('world_stats');
 test(mode+' never accepts another order based on battle loss',c.accept===1);
 if(mode==='world_escort_robbed_unknown')test('missing order stays pending after fresh queries',!r.running&&!r.done&&c.claim===0&&c.route===1);
 else test(mode+' settles and claims original order once',r.done&&r.battles===1&&c.claim===1&&c.route===(mode==='world_escort_robbed_resume'?2:1));
}
