for(var mode of ['cat_poor','cat_voted','cat_wrong_currency','cat_expensive','cat_closed']){
 call('stop');m.fixture('reset',mode);call('cat_bet_on');var r=call('begin_cat_quiz');
 for(var i=0;r.running&&i<25;i++){await sleep(170);m.fixture('advance');r=call('step');if(r.phase==='cat_answer')r=call('answer_1');}
 var c=m.fixture('timed_stats');test(mode+' no spending but eligible quiz continues',r.done&&c.votes===0&&c.confirmations===0&&c.moves===(mode==='cat_closed'?0:1));
}
call('stop');m.fixture('reset','cat_wait');call('cat_bet_off');var r=call('begin_cat_quiz');
for(var i=0;r.phase!=='cat_answer'&&i<15;i++){await sleep(170);m.fixture('advance');r=call('step');}
r=call('answer_2');test('eliminated option blocked without movement',r.code==='bridge_error'&&!r.running&&m.fixture('timed_stats').moves===0);
call('stop');m.fixture('reset','cat_wait');call('cat_bet_off');r=call('begin_cat_quiz');
for(var i=0;r.phase!=='cat_answer'&&i<15;i++){await sleep(170);m.fixture('advance');r=call('step');}
call('answer_0');call('answer_0');test('duplicate answer never repeats movement',m.fixture('timed_stats').moves===1);call('stop');m.fixture('advance');call('step');test('stop does not resume answering',m.fixture('timed_stats').moves===1);
call('stop');m.fixture('reset','world_idle');r=call('begin_world_boss');for(var i=0;i<4;i++){await sleep(170);m.fixture('advance');r=call('step');}
test('native boss loop active before stop',r.running&&m.fixture('timed_stats').worldStarts===1);call('stop');test('stop disables owned native boss loop',m.fixture('timed_stats').worldStops>0);
