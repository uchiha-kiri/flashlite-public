call('stop');m.fixture('reset','arena_rank_loss');
test('rank uses saved regular arena preset',call('arena_team_0:0,1:3,2:6,3:1').code==='ok');
var r=call('begin_arena_rank'),n=0;
await sleep(850);test('button label before first battle',m.fixture('arena_button_details').label.length>0);
while(r.running&&n++<90){await sleep(170);m.fixture('advance');m.fixture('advance');r=call('step');}
var c=m.fixture('arena_stats');
test('loss retries and ends at Six Paths server rank',r.done&&r.info.rank===9&&c.matches===2);
test('auto armed before ranked entry returns',c.readyAtEntry===2);
test('only ranked mode used',JSON.stringify(c.types)==='[1,1]');
test('no task downgrades or claims for rank activity',c.downgrades===0&&c.claims===0);
test('no challenge certificates consumed',c.certificates===0);
test('rank re-read after each result',c.rankQueries>=3);
await sleep(850);test('in-game quick button added',m.fixture('arena_button')===true);
var button=m.fixture('arena_button_details');test('button text and click handler survive battle page cleanup',button.label==='自动冲六道'&&button.hinted&&button.clickable&&button.anchored);
for(var size of ['short','short','tiny','tiny','normal']){
 m.fixture('arena_fit',size);
 var left=m.fixture('arena_button_details'),right=m.fixture('arena_first_details');
 if(size==='tiny'){
  test('very short stage pairs controls without covering either action '+JSON.stringify([left,right]),
    left.inlinePair&&right.inlinePair&&left.independent&&right.independent&&left.enabled&&right.enabled);
  continue;
 }
 test(size+' native controls fit below fight buttons '+JSON.stringify([left,right]),
   left.anchored&&right.anchored&&left.independent&&right.independent&&left.top===right.top&&
   left.enabled&&right.enabled&&right.label==='首胜轮换'&&left.label==='自动冲六道'&&
   Math.abs(left.center-(size==='short'?82:77))<=1&&Math.abs(right.center-(size==='short'?236:241))<=1&&
   (size==='short'?left.fightWidth<136:left.fightWidth===136&&right.fightWidth===136));
}
for(var mode of ['arena_rank_done','arena_rank_bad']){
 call('stop');m.fixture('reset',mode);call('arena_team_0:0,1:3,2:6,3:1');r=call('begin_arena_rank');
 for(var i=0;r.running&&i<12;i++){await sleep(170);m.fixture('advance');m.fixture('advance');r=call('step');}
 c=m.fixture('arena_stats');test(mode+' never matches',!r.running&&c.matches===0);
 test(mode+' correct completion',r.done===(mode==='arena_rank_done'));
}
call('stop');m.fixture('reset','arena_rank_wait');call('arena_team_0:0,1:3,2:6,3:1');r=call('begin_arena_rank');
for(var i=0;i<12&&r.phase!=='arena_matching';i++){await sleep(170);m.fixture('advance');m.fixture('advance');r=call('step');}
test('rank owned match can be paused',r.phase==='arena_matching');
r=call('stop_arena_rank');call('stop_arena_rank');
test('pause cancels only once and sends no more matches',!r.running&&m.fixture('arena_stats').cancels===1&&m.fixture('arena_stats').matches===1);
call('stop');m.fixture('reset','arena_easy');call('arena_team_0:0,1:3,2:6,3:1');r=call('begin_arena');
var safe=call('stop_arena_rank');test('rank stop leaves daily casual task untouched',safe.running&&safe.task==='arena');call('stop');
