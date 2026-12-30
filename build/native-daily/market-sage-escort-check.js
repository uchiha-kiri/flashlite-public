async function steps(r,phase,limit=40){for(var i=0;r.running&&r.phase!==phase&&i<limit;i++){await sleep(170);m.fixture('advance');r=call('step');}return r;}
call('stop');m.fixture('reset','world_escort_resume');var r=await steps(call('party_14:99'),'done');
test('missing old escort never accepts or refreshes',!r.running&&!r.done&&m.fixture('world_stats').accept===0&&m.fixture('world_stats').refresh===0);
call('stop');m.fixture('reset','world_escort_resume');r=await steps(call('party_14:1'),'escort_delay');
test('reconciles exact accepted escort',r.phase==='escort_delay'&&m.fixture('world_stats').accept===0);
r=await steps(call('escort_depart'),'done');
test('finishes original delivery',r.done&&m.fixture('world_stats').claim===1&&m.fixture('world_stats').accept===0);
for(var mode of ['world_hidden_signup','world_lost_entry','world_stale_auto']){
 call('stop');m.fixture('reset',mode);r=await steps(call('begin_sage_arena'),'battle',140);
 var stats=m.fixture('world_stats');test(mode+' enters actual battle',r.phase==='battle'&&(mode==='world_lost_entry'?stats.entries===2:mode==='world_stale_auto'?stats.entries===1&&stats.signups===0:stats.signups===1&&stats.autoEnter===1));
}
