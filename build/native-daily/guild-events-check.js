for(var mode of ['ge_none','ge_closed','ge_denied','ge_cross_denied']){
 var r=await task('guild_war',mode);test(mode+' skips without joining',r.done&&m.fixture('ge_stats').entries===0);
}
for(var mode of ['ge_local','ge_cross','ge_mix']){
 call('stop');m.fixture('reset',mode);var r=call('begin_guild_war');
 for(var i=0;i<5;i++){await sleep(170);m.fixture('advance');r=call('step');}
 test(mode+' confirms entry and releases automation',r.done&&!r.running&&r.info.joined&&m.fixture('ge_stats').entries===1);
 var again=call('begin_guild_war');test(mode+' subsequent check does not reenter',again.done&&again.info.joined&&m.fixture('ge_stats').entries===1);
 var blocked=call('begin_home');test(mode+' occupied war not closed by next task',blocked.code==='unrelated_dialog');
 if(mode==='ge_local'){
  m.fixture('ge_next_round');var pending=call('begin_guild_war');
  test('retained field exposes real next-round time from the game',pending.info.round===4&&pending.message.indexOf('20:15')>=0&&m.fixture('ge_stats').entries===1);
  m.fixture('ge_round_started');var continued=call('begin_guild_war');
  test('server advances round in same field without re-entry',continued.info.round===5&&continued.info.status===3&&m.fixture('ge_stats').entries===1);
 }
 m.fixture('ge_finish');r=call('begin_guild_war');for(var i=0;i<5&&r.running;i++){await sleep(170);m.fixture('advance');r=call('step');}
 test(mode+' preserves existing field on settlement, never closes/reenters to force another round',r.done&&r.info.joined&&m.fixture('ge_stats').entries===1);
 test(mode+' never issues battle-ready or auto commands',m.fixture('tasks').ready===0&&m.fixture('tasks').auto===0);
}
call('stop');m.fixture('reset','ge_mix_queue');var r=await task('guild_war','ge_mix_queue');
test('cross-server mixed matchmaking is retained',r.done&&r.info.matching&&m.fixture('ge_stats').entries===1);
var again=call('begin_guild_war');test('next poll leaves ongoing mixed match request intact',again.done&&again.info.matching&&m.fixture('ge_stats').entries===1);
for(var mode of ['ge_no_booking','ge_future','ge_expired']){
 var r=await task('guild_beast_check',mode);test(mode+' never enters',m.fixture('ge_stats').entries===0);
 test(mode+' not falsely eligible',r.done&&r.info.open===false);
}
call('stop');m.fixture('reset','ge_bad_booking');var r=call('begin_guild_beast_check');for(var i=0;i<5&&r.running;i++){await sleep(170);m.fixture('advance');r=call('step');}test('missing time fields stop without entering',r.code==='bridge_error'&&!r.done&&!r.running&&m.fixture('ge_stats').entries===0);
var r=await task('guild_beast_check','ge_open');test('query returns guild and actual difficulty without joining',r.done&&r.info.open&&r.info.guild==='42'&&r.info.difficulty===2&&m.fixture('ge_stats').entries===0);
for(var mode of ['ge_dead','ge_mm_empty']){
 var r=await task('guild_beast',mode);test(mode+' entry then authoritative stop',r.done&&m.fixture('ge_stats').entries===1&&m.fixture('ge_stats').queries===1);
}
call('stop');m.fixture('reset','ge_open');var r=call('begin_guild_beast');
for(var i=0;i<6;i++){await sleep(170);m.fixture('advance');r=call('step');}
test('open capture waits for actual NPC without attacking unrelated targets',r.running&&r.phase==='beast_scan');call('stop');
var r=await task('guild_beast','ge_fight');test('capture uses original target navigation, battle and settlement',r.done&&r.battles===1&&m.fixture('tasks').auto===1);

call('stop');m.fixture('reset','ge_denied');var gate=call('party_11:1');
for(var i=0;gate.code==='prepare_pending'&&i<18;i++){await sleep(170);m.fixture('advance');gate=call('party_11:1');}
test('ineligible organization returns a read-only monitoring result before formation or entering',gate.code==='ok'&&gate.war&&!gate.war.joined&&m.fixture('ge_stats').entries===0);
