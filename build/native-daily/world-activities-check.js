var hunt=await untilPhase('weekend_dharma','world_chase','done',100);var huntStats=m.fixture('world_stats');test('chase original map,listId,local NPC, one fight and fragment receipt',hunt.done&&!hunt.info.weekendPending&&huntStats.contacts===1&&huntStats.claim===1&&hunt.info.rewardReceipts.length===1);
var result=await task('weekend_dharma','world_weekend_rotation');var stats=m.fixture('world_stats');test('weekly server rotation: cat, dice and scroll tracked',result.done&&result.info.weekendPending&&result.info.pending.length===1&&stats.cat===1&&stats.roll===1&&stats.dice===1&&result.info.rewardReceipts.join(" ").indexOf("点券 ×8")>=0);
var r=await task('weekend_dharma','world_escort');test('finished weekend task does not start a game',r.done&&r.info.weekend[0].used===1);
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
for(var mode of ['world_escort','world_escort_refresh']){
 var r=await untilPhase('escort',mode,'escort_delay'),c=m.fixture('world_stats');test(mode+' chooses preferred SS and waits for real clock',r.phase==='escort_delay'&&c.target===3&&c.accept===1&&c.route===0);
 for(var i=0;i<3;i++){await sleep(170);m.fixture('advance');call('step');}test('steps alone never depart',m.fixture('world_stats').route===0);
 r=call('escort_depart');for(var i=0;r.running&&i<35;i++){await sleep(170);m.fixture('advance');r=call('step');}
 c=m.fixture('world_stats');test(mode+' route and claim once',r.done&&c.route===1&&c.claim===1&&c.refresh===(mode==='world_escort_refresh'?1:0));
}
var r=await untilPhase('sage_arena','world_arena','battle');test('arena does not query or filter power',r.phase==='battle'&&m.fixture('world_stats').powers===0&&m.fixture('world_stats').chase===1);
var r=await untilPhase('sage_arena','world_target_busy','sage_chase');var first=m.fixture('world_stats').firstTarget;
test('movement is not a battle',r.phase==='sage_chase'&&r.battles===0);
var busyObserved=false;
for(var i=0;i<70&&r.phase!=='battle';i++){
 await sleep(170);m.fixture('advance');r=call('step');
 if(r.phase==='sage_wait'&&r.lastAction.indexOf('目标正在战斗')>=0)busyObserved=true;
}
var c=m.fixture('world_stats');
test('target becomes busy en route: change opponent and wait for real battle start',busyObserved&&r.phase==='battle'&&c.chase===2&&c.target!==first);
var r=await task('sage_field','world_entry_closed');test('original entry state prevents joining closed event',r.done&&m.fixture('world_stats').entries===0);
var r=await untilPhase('sage_field','world_entry','sage_field_wait');test('original patched entry button enters field and waits',r.phase==='sage_field_wait'&&m.fixture('world_stats').entries===1);
for(var signup of ['world_hidden_signup','world_signed_signup']){
 var r=await untilPhase('sage_arena',signup,'battle');var c=m.fixture('world_stats');
 test(signup+' waits for confirmed signup then enables automatic entry once',r.phase==='battle'&&c.signups===(signup==='world_hidden_signup'?1:0)&&c.autoEnter===1&&c.entries===1);
}
var r=await untilPhase('rebel','world_rebel_empty','rebel_wave_wait');test('server confirmed empty wave waits for server countdown',r.phase==='rebel_wave_wait'&&r.info.waitSeconds===177);
var count=m.fixture('world_stats').queries;for(var i=0;i<8;i++){await sleep(170);m.fixture('advance');r=call('step');}test('waiting sends no more map queries',m.fixture('world_stats').queries===count);
call('rebel_next_wave');for(var i=0;i<3;i++){await sleep(170);m.fixture('advance');r=call('step');}test('next wave re-queries exactly once',m.fixture('world_stats').queries===count+1);
var r=await untilPhase('rebel','world_rebel_unknown','group_refresh');test('unknown counts never counted as cleared',r.phase!=='rebel_wave_wait'&&r.running);
var r=await task('rebel','world_rebel_direct');test('visible target original contact starts and settles battle without navigation',r.done&&m.fixture('world_stats').direct===1&&m.fixture('group_stats').starts===0&&m.fixture('tasks').battles===1);
var r=await task('rebel','world_rebel_route');test('outside viewport retains original navigation',r.done&&m.fixture('world_stats').direct===0&&m.fixture('group_stats').starts===1);
