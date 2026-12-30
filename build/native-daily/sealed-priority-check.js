for(var mode of ['all','unreachable','misnamed','found','none']){
 call('stop');m.fixture('reset','sealed_priority_'+mode);var r=call('begin_sealed'),routeLog=false;
 for(var i=0;r.running&&r.phase!=='sealed_ready'&&i<100;i++){
  await sleep(170);m.fixture('advance');r=call('step');
  if(r.phase==='sealed_route'&&r.info.priorityTarget&&r.info.targetName&&r.lastAction.indexOf('巡查刷新地点')===0)routeLog=true;
 }
 var c=m.fixture('sealed_stats');
 test(mode+' known spawn group before closer unrelated map',c.routes[0]===(mode==='unreachable'||mode==='misnamed'?1004001:2012001));
 test(mode+' route names and priority exposed',routeLog);
 test(mode+' no challenge without explicit fight',c.moves===0);
 if(mode==='all'||mode==='none')test('only five known maps, never nearby fallback '+mode,c.routes.join(',')==='2012001,1004001,2011001,2013001,2008001');
 if(mode==='unreachable'||mode==='misnamed')test(mode+' avoids unavailable or mismatched priority',c.routes.join(',')==='1004001,2011001,2013001,2008001');
 if(mode!=='found')test(mode+' marks pending, not daily completion or exhausted',r.done&&!r.exhausted&&r.info.searchPending===true&&c.moves===0);
 else test(mode+' live NPC required for ready',r.phase==='sealed_ready'&&r.info.npc===555);
 if(mode==='found'){
  test('stop searching immediately on live target',c.routes.join(',')==='2012001,1004001,2011001');
  r=call('sealed_fight');for(var i=0;r.running&&i<35;i++){await sleep(170);m.fixture('advance');r=call('step');}
  test('exactly one settled original battle',r.done&&r.battles===1&&m.fixture('sealed_stats').moves===1);
 }
}
var r=await task('sealed','sealed_limit');
test('daily two reward cap prevents routing and fighting',r.done&&r.exhausted&&m.fixture('sealed_stats').routes.length===0&&m.fixture('sealed_stats').moves===0);
call('stop');m.fixture('reset','sealed_priority_all');r=call('begin_sealed');
for(var i=0;r.running&&r.phase!=='sealed_route'&&i<15;i++){await sleep(170);m.fixture('advance');r=call('step');}
call('stop');for(var i=0;i<4;i++){m.fixture('advance');r=call('step');}
test('stop cancels navigation without challenge',!r.running&&m.fixture('sealed_stats').stops===1&&m.fixture('sealed_stats').moves===0);
call('stop');m.fixture('reset','sealed_contested');r=call('begin_sealed');
var attempted=[];
for(var i=0;r.running&&i<65;i++){
 if(r.phase==='sealed_ready'){attempted.push(r.info.npc);r=call('sealed_fight');}
 await sleep(170);m.fixture('advance');r=call('step');
}
test('busy target excluded while still present, next target wins',r.done&&r.battles===1&&r.sealedRejections===1&&attempted.join(',')==='555,556');
