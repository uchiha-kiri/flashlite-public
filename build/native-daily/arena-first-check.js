// Click the real embedded buttons. Only advance simulated server callbacks
// and read snapshots. The production timer must run the rotation by itself.
var suite='ARENA_FIRST_SUITE';
var split=suite==='splitA'||suite==='splitB';
var coverage=suite==='coverageLoss'||suite==='coverageGuard';
var remix=suite==='remixA'||suite==='remixB';
test('arena first '+suite,suite==='rotate'||suite==='guards'||split||coverage||remix);
test('retired helper routes never start a rotation',call('begin_arena_first').code==='unknown_operation'&&call('begin_arena_first_leader').code==='unknown_operation');
test('idle pulse does not start a match',m.__flashliteArenaFirstV1(false)===false);
function roster(c){return c.lineup.map(n=>n.sequence+':'+n.location+':'+n.order).sort().join(',')}
function pairKey(team){return team.slice(2).sort((a,b)=>a-b).join(',')}
function advance(){m.fixture('advance');m.fixture('advance')}
async function clickFirst(mode){
 for(var i=0;i<20;i++){
  var b=m.fixture('arena_first_details');
  if(b.exists&&b.label&&b.enabled&&b.clickable&&(mode==='stop while matching'?b.label==='停止轮换':b.label==='首胜轮换'))break;
  await sleep(100);
 }
 test(mode+' standalone button alongside ranked button '+JSON.stringify(b),b.exists&&b.clickable&&b.enabled&&b.independent&&b.anchored&&b.hinted&&b.label===(mode==='stop while matching'?'停止轮换':'首胜轮换'));
 test(mode+' click dispatched',m.fixture('arena_first_click')===true);
}
async function first(mode){
 call('stop');
 var setup=m.fixture('reset',mode);
 test(mode+' reset '+(setup.fixtureError||''),!setup.fixtureError);
 var openResult=m.fixture('arena_first_open',suite==='rotate'||suite==='splitA'||suite==='coverageLoss'||suite==='remixA'?'4096':'4097');
 test(mode+' open '+JSON.stringify(openResult),openResult===true);
 var initial=m.fixture('arena_stats'),original=roster(initial);
 var historic=mode.indexOf('arena_first_short_split_badges')===0;
 var restart=mode==='arena_first_short_split_badges_restart',stoppingAfterWins=false,restarted=false;
 var empty=mode==='arena_first_short_split_badges_empty',solo=mode==='arena_first_short_split_badges_solo';
 var expectedBadges=empty?'':solo?'9':'9,10,11,12';
 var shortCancel=mode==='arena_first_remix_f8'||mode==='arena_first_short_remix_f8';
 var familyTail=mode==='arena_first_remix_family'||mode==='arena_first_remix_family_blocked';
 var teamSize=familyTail||shortCancel?3:4;
 if(coverage)test(mode+' original four, twelve available badges, one family conflict and two restricted',
  original==='0:5:2,2:8:3,3:1:4,4:2:1'&&initial.badges.join(',')==='1,2,3,5,6,7,8,9,10,11,12,13,14,15,16');
 if(split)test(mode+' distinct formation and warehouse snapshots',
  initial.detailCount===(mode==='arena_first_split_four'?4:2)&&initial.benchCount+initial.detailCount===(historic?13:9)&&!initial.wonBench.length);
 if(historic)test(mode+' previously selected pairs have no badges and late roster badges are true',
  initial.plain.join(',')==='鸣人,佐助,樱,福禄丸'&&initial.badges.join(',')===expectedBadges);
 // Wait for the real UI and the 800 ms re-click guard, not a fixed extra
 // second on every case. Both fixture accounts have a 75 s host watchdog.
 await sleep(830);await clickFirst(mode);
 var interrupted=false,recovered=false,canceled=false,started=false,phase='',r;
 for(var i=0;i<(coverage?630:370);i++){
  await sleep(95);r=call('read');
  if(r.task==='arena_first'&&r.running)started=true;
  if(r.phase!==phase||i%30===0){
   await fetch('/progress',{method:'POST',body:JSON.stringify({mode:mode,state:r})});phase=r.phase;
  }
  if(restart&&!stoppingAfterWins&&r.running&&r.phase==='settlement'){
   test('stop after first pair wins',r.battles===1&&m.__flashliteArenaFirstV1(true)===true);
   stoppingAfterWins=true;
  }
  if(!r.running){
   if(stoppingAfterWins&&!restarted){
    var partial=m.fixture('arena_stats');
    test('stopped first winners have lost their badges and other two still have theirs',
     !r.done&&partial.matches===1&&roster(partial)===original&&partial.wonBench.length===2&&
     partial.wonBench.slice().sort().join(',')===partial.firsts[0].slice().sort().join(',')&&partial.badges.length===2);
    // Keep the same simulated account and inventory. No fixture reset.
    restarted=true;started=false;await sleep(830);await clickFirst('restart after first wins');continue;
   }
   if(started||i>=3)break;
   continue;
  }
  if((mode==='arena_first_f8'||mode==='arena_first_short_f8')&&!canceled&&r.phase==='arena_arrange'){
   test('helper preflight is deferred while manual rotation owns the account',call('party_13').code==='prepare_busy'&&call('begin_arena').code==='already_running');
   test('native F8 requests orderly stop',m.__flashliteArenaFirstV1(true)===true);
   canceled=true;
  }
  if((mode==='arena_first_resume'||mode==='arena_first_short_split_resume')&&!interrupted&&r.phase==='arena_arrange'){
   // Abrupt interruption, with a formation change still in flight. The
   // original lineup must survive until the next explicit user click.
   call('stop');advance();
   test('interrupted before complete lineup',roster(m.fixture('arena_stats'))!==original);
   interrupted=true;started=false;
   await sleep(1100);await clickFirst('recover');continue;
  }
  if(mode==='arena_first_wait'&&!canceled&&r.phase==='arena_matching'){
   await sleep(800);await clickFirst('stop while matching');canceled=true;
  }
  if(!canceled&&r.phase==='arena_matching'&&(shortCancel||suite==='coverageLoss'&&r.battles===6)){
   test(mode+' F8 cancels pending match',m.__flashliteArenaFirstV1(true)===true);
   canceled=true;
  }
  if(interrupted&&r.info&&r.info.restoring&&r.battles===0)recovered=true;
  advance();
 }
 var c=m.fixture('arena_stats');
 test(mode+' driven by timer '+JSON.stringify(r),started&&!r.running&&r.task==='arena_first');
 test(mode+' restored lineup '+roster(c),roster(c)===original&&!c.editedFixed);
 test(mode+' auto active before scene callback returns, once per battle',m.fixture('tasks').auto===m.fixture('tasks').battles&&c.readyAtEntry===m.fixture('tasks').battles);
 test(mode+' daily tasks and purchases untouched',!c.claims&&!c.queries&&!c.downgrades&&!c.certificates);
 test(mode+' fixed slots, legal casual teams '+JSON.stringify(c.teams),
  c.teams.every(t=>t.length===teamSize&&t[0]===4&&t[1]===0&&!t.includes(7)&&!t.includes(8))&&
  !c.conflict&&c.types.every(t=>t===0));
 if(coverage){
  var win=suite==='coverageGuard',games=win?5:6;
  var legal=[1,2,3,5,6,9,10,11,12,13,14,15];
  var played=[].concat.apply([],c.teams.slice(0,games).map(t=>t.slice(2)));
  test(mode+' exact battle results without first-win updates',
   c.matches===(win?5:7)&&r.battles===games&&c.outcomes.length===games&&c.outcomes.every(result=>result===win)&&
   c.badges.join(',')===initial.badges.join(',')&&!c.pushed);
  test(mode+' two untried candidates per game on first pass '+JSON.stringify(c.teams),
   c.firsts.length===c.matches&&c.firsts.every(pair=>pair.length===2)&&played.length===games*2&&
   played.every((id,index)=>legal.includes(id)&&played.indexOf(id)===index));
  test(mode+' accurate counts after restoring the team '+JSON.stringify(r.info),
   !r.done&&r.info.firstTried===games*2&&r.info.firstUntried===legal.length-games*2&&
   r.info.firstBlocked===1&&r.info.skipped===2);
  if(win)test('five wins without badge changes still pause',r.message.includes('暂停')&&!c.cancels);
  else test('seventh match splits first losing pair, then F8 restores the team',
   canceled&&c.cancels===1&&!c.teams.slice(0,6).map(pairKey).includes(pairKey(c.teams[6]))&&
   c.teams[6].slice(2).filter(id=>c.teams[0].slice(2).includes(id)).length===1);
 }
 if(remix){
  test(mode+' settled matches and requests agree',r.battles===c.outcomes.length&&c.matches===r.battles+c.cancels);
  if(mode==='arena_first_remix_four'){
   var pairs=c.teams.map(pairKey);
   test('four candidates lose in separate pairs, then win with different partners '+JSON.stringify(pairs),
    r.done&&c.outcomes.join(',')==='false,false,true,true'&&c.firsts.every(p=>p.length===2)&&
    c.firsts[0].concat(c.firsts[1]).sort().join(',')==='1,2,3,6'&&
    c.firsts[2].concat(c.firsts[3]).sort().join(',')==='1,2,3,6'&&
    pairs.every((p,i)=>pairs.indexOf(p)===i)&&c.badges.join(',')==='7,8');
  }
  if(mode==='arena_first_remix_pair'){
   test('last mixed pair splits after a loss and wins with fillers '+JSON.stringify(c.teams),
    r.done&&c.outcomes.join(',')==='false,true,true'&&pairKey(c.teams[0])==='1,6'&&
    c.firsts[1].length===1&&c.firsts[2].length===1&&c.firsts[1].concat(c.firsts[2]).sort().join(',')==='1,6'&&
    pairKey(c.teams[1])!==pairKey(c.teams[0])&&c.badges.join(',')==='7,8');
  }
  if(familyTail){
   test(mode+' both same-family candidates fight separately even with spare fillers',
    c.outcomes.join(',')==='true,true'&&c.firsts.every(p=>p.length===1)&&
    c.teams.map(t=>t[2]).sort().join(',')==='2,5');
   if(mode==='arena_first_remix_family')test('same-family tail wins both badges',r.done&&c.badges.join(',')==='7,8');
  }
  if(mode==='arena_first_remix_blocked'||mode==='arena_first_remix_family_blocked'){
   test(mode+' captain conflict stops with its badge still outstanding',
    !r.done&&r.info.firstBlocked===1&&r.info.firstRemaining===1&&c.badges.join(',')==='6,7,8'&&
    (familyTail||!c.moves&&!c.matches));
  }
  if(shortCancel)test(mode+' F8 while matching with three restores original team size',
   canceled&&!r.done&&c.cancels===1&&c.matches===1&&r.battles===0&&[2,5].includes(c.teams[0][2])&&
   c.lineup.length===(mode==='arena_first_short_remix_f8'?2:4)&&m.__flashliteArenaFirstV1(false)===false);
  if(mode==='arena_first_remix_solo')test('solo badge starts with a full legal team',
   r.done&&c.matches===1&&c.firsts[0].join(',')==='6'&&c.badges.join(',')==='7,8');
 }
 if(split){
  test(mode+' returned deployed and benched counts',c.detailCount===initial.detailCount&&c.benchCount===initial.benchCount);
  if(historic){
   test(mode+' only real wins clear badges '+JSON.stringify(c.wonBench),r.done&&!c.badges.length&&c.wonBench.join(',')===expectedBadges);
   if(empty)test('no badges, no lineup edits or matches',!c.moves&&!c.matches);
   else if(solo)test('one badge gets a legal filler, not a second all-filler match',
    c.matches===1&&c.firsts[0].join(',')==='9'&&c.teams[0].slice(2).includes(9));
   else{
    var rotated=[].concat.apply([],c.teams.map(t=>t.slice(2))).sort((a,b)=>a-b);
    test(mode+' exactly two new winners per game, no unmarked historical pair '+JSON.stringify(c.teams),
     c.matches===2&&c.firsts.every(t=>t.length===2)&&rotated.join(',')===expectedBadges);
    if(restart)test('restarting skips the pair that just won',
     restarted&&c.firsts[1].every(id=>!c.firsts[0].includes(id)));
   }
  }else if(mode==='arena_first_short_split_push'){
   test('ephemeral winner IDs close the current run despite stale storage badges',
    r.done&&c.matches===1&&c.firsts[0].slice().sort().join(',')==='1,6'&&c.pushed.slice().sort().join(',')==='601,606'&&
    c.badges.join(',')==='1,6'&&!c.wonBench.length);
  }else if(mode==='arena_first_short_split_shift'){
   test('authoritative order displaced protagonist, no match and no false completion',
    c.filled&&c.shifted&&c.moves>=4&&!c.matches&&!r.done&&!c.wonBench.length);
  }else{
   test(mode+' real warehouse candidates rotated in once '+JSON.stringify(c.firsts),
    r.done&&c.matches===1&&c.teams[0].slice(2).sort().join(',')==='1,6'&&c.firsts[0].slice().sort().join(',')==='1,6');
   test(mode+' both first wins confirmed after returning to storage',c.wonBench.slice().sort().join(',')==='1,6');
  }
 }
 if(mode==='arena_first_short_split_resume')test('incomplete two-ninja start recovered before matching',
  interrupted&&recovered&&c.shortRestored&&c.matches===1&&r.done);
 if(mode==='arena_first_resume')test('recover before next match',interrupted&&recovered&&c.matches===1&&r.done);
 if(mode==='arena_first_f8'||mode==='arena_first_short_f8')test(mode+' F8 mid-move restores without matching',canceled&&!r.done&&c.matches===0&&c.moves>0&&m.__flashliteArenaFirstV1(false)===false);
 if(mode==='arena_first_wait')test('cancel own match once and restore',canceled&&!r.done&&c.cancels===1&&c.matches===1&&c.moves>0);
 if(mode==='arena_first_short_two'||mode==='arena_first_short_three'){
  var size=mode==='arena_first_short_two'?2:3;
  test(mode+' filled both vacant/replaceable turns with first-win candidates',
   r.done&&c.matches===1&&c.teams[0].slice(2).sort().join(',')==='1,6'&&c.firsts[0].slice().sort().join(',')==='1,6');
  test(mode+' original size and fixed locations restored',
   c.lineup.length===size&&original===(size===2?'0:4:2,4:8:1':'0:4:2,3:3:3,4:8:1'));
 }
 if(mode==='arena_first_complete'||mode==='arena_first_short_complete')test(mode+' all won without a match or moves',r.done&&c.matches===0&&c.moves===0);
 if(mode==='arena_first_rotate'){
  test('verified missing ninjas once each '+JSON.stringify(c.firsts),
   r.done&&c.matches===2&&c.firsts[0].length===2&&c.firsts[1].length===1&&
   [].concat.apply([],c.firsts).sort().join(',')==='1,2,5');
  await sleep(850);
  var b=m.fixture('arena_first_details');
  test('button rebuilt after battle and still clickable '+JSON.stringify(b),b.exists&&b.clickable&&b.enabled&&b.independent&&b.anchored&&b.label==='首胜轮换');
 }
 if(mode==='arena_first_zero')test('zero-based order, stale details, hero outside storage, and solo remaining ninja',r.done&&c.matches===1&&c.firsts[0].join(',')==='6');
 if(mode==='arena_first_stall')test('five fights without new wins stop without false completion',
  !r.done&&c.matches===5&&c.firsts.every(t=>t.length===2));
 if(['arena_first_unknown','arena_first_invalid','arena_first_ambiguous','arena_first_conflict','arena_first_short_hero','arena_first_short_second'].includes(mode))
  test(mode+' unsafe team rejected without modifications or false completion',!r.done&&c.matches===0&&c.moves===0);
}
var scenarios=suite==='remixA'?['arena_first_remix_four','arena_first_remix_pair']:
 suite==='remixB'?['arena_first_remix_family','arena_first_remix_family_blocked','arena_first_remix_blocked',
  'arena_first_remix_f8','arena_first_short_remix_f8','arena_first_remix_solo']:
 suite==='coverageLoss'?['arena_first_coverage_loss']:
 suite==='coverageGuard'?['arena_first_coverage_guard']:
 suite==='splitA'?['arena_first_short_split_two','arena_first_short_split_resume',
  'arena_first_short_split_badges_restart','arena_first_short_split_badges_empty','arena_first_short_split_push']:
 suite==='splitB'?['arena_first_split_four','arena_first_short_split_shift',
  'arena_first_short_split_badges','arena_first_short_split_badges_solo']:
 suite==='rotate'?
 ['arena_first_rotate','arena_first_resume','arena_first_wait','arena_first_zero','arena_first_f8',
  'arena_first_short_two','arena_first_short_complete','arena_first_short_hero']:
 ['arena_first_complete','arena_first_unknown','arena_first_invalid','arena_first_ambiguous','arena_first_conflict','arena_first_stall',
  'arena_first_short_three','arena_first_short_f8','arena_first_short_second'];
for(var scenario of scenarios)await first(scenario);
