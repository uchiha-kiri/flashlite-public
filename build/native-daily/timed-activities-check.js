for(var type of ['fixture.TimedFixture','worldBoss.model.WBModel','com.tencent.morefun.naruto.plugin.worldBoss.executer.ViewExecuter']){await fetch('/progress',{method:'POST',body:JSON.stringify({debug:m.timedDebug(type)})});}
for(var [name,mode] of [['world_boss','world_closed'],['cat_quiz','cat_closed']]){
 call('stop');m.fixture('reset',mode);call('cat_bet_on');var r=call('begin_'+name+'_page');for(var i=0;r.running&&i<8;i++){await sleep(170);m.fixture('advance');r=call('step');}var c=m.fixture('timed_stats');
 test(name+' preview opens closed activity without entering or spending',r.done&&c.entries===0&&c.signups===0&&c.votes===0&&c.worldStarts===0);
}
var r=await task('world_boss','world_closed');test('closed boss safely skips',r.done&&m.fixture('timed_stats').entries===0);
r=await task('world_boss','world_live');var c=m.fixture('timed_stats');
test('boss two normal battles with free revival and result close',r.done&&r.battles===2&&c.results===1&&c.worldStarts===1&&c.worldExits===1);
test('boss automatic battle enabled for both real starts',m.fixture('tasks').auto===2);
call('stop');m.fixture('reset','cat_live');call('cat_bet_on');r=call('begin_cat_quiz');
for(var i=0;r.running&&i<38;i++){await sleep(170);m.fixture('advance');r=call('step');if(r.phase==='cat_answer'){test('cat exposes actual question and excluded answer',r.info.options.length===4&&r.info.excluded[0]===2);r=call('answer_0');}}
c=m.fixture('timed_stats');test('cat votes top count once, stable tie uses first',r.done&&c.votes===1&&c.confirmations===1&&c.voted===9002);
test('cat signs up, enters and moves by original command once',c.signups===1&&c.catEntries===1&&c.moves===1&&c.results===1);
call('stop');m.fixture('reset','cat_enter');call('cat_bet_on');r=call('begin_cat_quiz');
for(var i=0;r.running&&i<30;i++){await sleep(170);m.fixture('advance');r=call('step');if(r.phase==='cat_answer')r=call('answer_0');}
c=m.fixture('timed_stats');test('already eligible account enters directly without repeating signup or starting a late vote',r.done&&c.votes===0&&c.signups===0&&c.catEntries===1&&c.moves===1&&c.results===1);
call('stop');m.fixture('reset','cat_background');call('cat_bet_off');r=call('begin_cat_quiz');
for(var i=0;r.running&&i<30;i++){await sleep(170);m.fixture('advance');r=call('step');if(r.phase==='cat_answer')r=call('answer_0');}
c=m.fixture('timed_stats');test('hidden background signup page registers, enters and settles once',r.done&&c.signups===1&&c.catEntries===1&&c.moves===1&&c.results===1);
call('stop');m.fixture('reset','cat_transition');call('cat_bet_off');r=call('begin_cat_quiz');
for(var i=0;r.phase!=='cat_answer'&&i<15;i++){await sleep(170);m.fixture('advance');r=call('step');}
test('cat initial answer window detected',r.phase==='cat_answer');m.fixture('cat_transition');r=call('answer_1');
test('question transition rejects stale answer despite same display state',m.fixture('timed_stats').moves===0&&r.phase==='cat_wait');call('stop');
call('stop');m.fixture('reset','cat_lobby');call('cat_bet_off');r=call('begin_cat_quiz');
for(var i=0;r.phase!=='cat_wait'&&i<25;i++){await sleep(170);m.fixture('advance');r=call('step');}
test('nine-minute first-question countdown uses the current owner',r.phase==='cat_wait'&&r.info.remainingSeconds===540&&r.info.waitProgressAt>0);
var before=r.info.waitProgressAt;m.fixture('cat_clock','539');await sleep(200);r=call('step');
test('countdown progress extends wait watchdog',r.phase==='cat_wait'&&r.info.waitProgressAt>before);
before=r.info.waitProgressAt;await sleep(200);r=call('step');test('frozen clock retains watchdog',r.info.waitProgressAt===before);call('stop');
test('scheduled resource yields to the active quiz',call('party_11:0').code==='quiz_occupied');
test('quiz restart keeps current scene',call('party_11:8').done);r=call('begin_cat_quiz');await sleep(200);r=call('step');
test('restart attaches to existing quiz without registering twice',r.phase==='cat_wait'&&m.fixture('timed_stats').catEntries===1);call('stop');
m.fixture('cat_back_home');for(var i=0;i<8&&m.fixture('cat_huds');i++){call('party_11:8');await sleep(750);}
test('confirmed village return clears stale quiz HUD',m.fixture('cat_huds')===0);
