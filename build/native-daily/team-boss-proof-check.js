async function advanceWhileRunning(state, limit) {
 for (var i=0;state.running&&i<limit;i++) {
  await sleep(170);
  m.fixture('advance');
  state=call('step');
  if(state.code!=='ok')throw Error(JSON.stringify(state));
 }
 return state;
}

var r=await task('team','recovery_team_stale');
test('team uses public panel refresh after first claim',r.done&&r.info.remaining===4&&m.fixture('tasks').teamQueries===1);
r=await advanceWhileRunning(call('begin_team'),55);
test('remaining attempts permit the next battle and a second fresh query',r.done&&r.info.remaining===3&&m.fixture('tasks').teamEntries===2&&m.fixture('tasks').teamQueries===2);

r=await task('team','recovery_team_friendship');
test('team recognises friendship-only deduction while daily and weekly stay the same',r.done&&r.info.remaining===5&&r.info.weekly===20&&r.info.friendship===13);
r=await advanceWhileRunning(call('begin_team'),55);
test('remaining friendship attempts permit the next battle',r.done&&r.info.friendship===12&&m.fixture('tasks').teamEntries===2);

r=await task('world_boss','world_boss_verified');
test('boss starts through the native model with no checkbox on stage',m.fixture('timed_stats').worldStarts===1&&r.info.bossStarted===2);
test('confirmed boss settlements can complete',r.done&&r.info.bossSettled===2&&m.fixture('timed_stats').results===1);

for(var mode of ['world_boss_no_fight','world_boss_missing_quota']) {
 call('stop');m.fixture('reset',mode);r=call('begin_world_boss');
 r=await advanceWhileRunning(r,6);
 test(mode+' is in map with no confirmed battle',r.running&&r.info.enteredMap&&r.info.bossSettled===0);
 test(mode+' starts only when live quota is available',m.fixture('timed_stats').worldStarts===(mode==='world_boss_no_fight'?1:0));
 m.fixture('boss_ended_no_fight');await sleep(170);r=call('step');
 test(mode+' leaving the map never marks completed without fighting',!r.done&&!r.running&&r.info.bossClosed===true);
}

call('stop');m.fixture('reset','sealed_contested');
r=call('begin_sealed');await sleep(170);r=call('step');
test('sealed fixture detects the first target before dispatch',r.phase==='sealed_ready'&&r.info.npc===555);
r=call('sealed_skip');await sleep(170);r=call('step');
test('skipping a shared target finds a different NPC without sending a move',r.phase==='sealed_ready'&&r.info.npc===556&&m.fixture('sealed_stats').moves===0);
call('stop');
