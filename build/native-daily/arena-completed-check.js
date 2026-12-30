async function arena(mode){
 call('stop');m.fixture('reset',mode);test(mode+' preset',call('arena_team_0:0,1:3,2:6,3:1').code==='ok');
 var r=call('begin_arena');for(var i=0;r.running&&i<190;i++){await sleep(170);m.fixture('advance');m.fixture('advance');r=call('step');}
 return {r:r,c:m.fixture('arena_stats'),b:m.fixture('tasks')};
}
for(var mode of ['arena_easy','arena_half','arena_rewards','arena_empty']){
 var x=await arena(mode),expected=mode==='arena_rewards'||mode==='arena_empty'?0:mode==='arena_loss'?2:1;
 test(mode+' ends after rewards',x.r.done&&x.c.claims===(mode==='arena_empty'?0:2));
 test(mode+' casual matches only',x.c.matches===expected&&x.c.types.every(v=>v===0));
 test(mode+' automatic fights',x.b.auto===expected);
 test(mode+' no downgrade completed/easy tasks',x.c.downgrades===(mode==='arena_easy'||mode==='arena_rewards'||mode==='arena_empty'?0:2));
 if(mode==='arena_arrange')test('preset applied before match',x.c.moves===2);
}
