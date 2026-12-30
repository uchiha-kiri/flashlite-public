async function arena(mode){
 call('stop');m.fixture('reset',mode);test(mode+' preset',call('arena_team_0:0,1:3,2:6,3:1').code==='ok');
 var r=call('begin_arena');for(var i=0;r.running&&i<190;i++){await sleep(170);m.fixture('advance');m.fixture('advance');r=call('step');}
 return {r:r,c:m.fixture('arena_stats'),b:m.fixture('tasks')};
}
for(var mode of ['arena_downgrade_fail','arena_downgrade_stale','arena_claim_stale']){
 var x=await arena(mode);test(mode+' uncertain action stops without repeats',!x.r.done&&!x.r.running&&(mode==='arena_claim_stale'?x.c.claims===1:x.c.downgrades===1&&x.c.matches===0));
}
call('stop');m.fixture('reset','arena_wait');call('arena_team_0:0,1:3,2:6,3:1');var r=call('begin_arena');
for(var i=0;r.running&&r.phase!=='arena_matching'&&i<80;i++){await sleep(170);m.fixture('advance');m.fixture('advance');r=call('step');}
test('waiting casual opponent',r.phase==='arena_matching');call('stop');test('stop cancels own match once',m.fixture('arena_stats').cancels===1);call('stop');test('stop does not send duplicate cancel',m.fixture('arena_stats').cancels===1);
test('reject missing main character',call('arena_team_4:0,1:3,2:6,3:1').code==='invalid_team');
