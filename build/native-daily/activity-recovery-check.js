var r=await task('team','recovery_team_stale');
test('team freshly queries stale remaining attempts after reward, no second battle',r.done&&m.fixture('tasks').teamEntries===1&&m.fixture('tasks').teamQueries===1);
call('stop');m.fixture('reset','ge_local');var init=m.fixture('recovery_final');test('final fixture init '+JSON.stringify(init),init===true);
var gate;
for(var i=0;i<24;i++){gate=call('party_11:1');m.fixture('advance');if(gate.war&&gate.war.finished)break;await sleep(170);}
var beijing=new Date(Date.now()+8*3600000);
var warCutoff=beijing.getUTCHours()*60+beijing.getUTCMinutes()>=21*60+10;
test('final round follows the 21:10 boundary and verified settlement',gate.war&&(warCutoff?gate.war.finished&&!gate.war.joined:gate.war.joined&&!gate.war.finished));
call('stop');m.fixture('reset','ge_local');var r=await task('guild_war','ge_local');
var gate=call('party_11:5');test('stamina tail is blocked by ongoing war too',gate.code==='activity_occupied');
var r=await task('guild_beast_check','ge_future');
var cleanup=call('party_12');test('unopened capture needs no exit',r.done&&!r.info.open&&cleanup.done&&m.fixture('ge_stats').leaves===0);
for(var mode of ['ge_dead','ge_mm_empty']){
 var r=await task('guild_beast',mode);
 test(mode+' capture confirms scene and reward quota',r.done&&m.fixture('ge_stats').entries===1&&m.fixture('ge_stats').queries===1);
 var cleanup=call('party_12');test(mode+' requests actual exit',cleanup.code==='finish_scene'&&m.fixture('ge_stats').leaves===1);
 m.fixture('advance');cleanup=call('party_12');test(mode+' waits for scene without reissuing exit',cleanup.code==='finish_scene'&&m.fixture('ge_stats').leaves===1);
 m.fixture('village_scene','1');cleanup=call('party_12');test(mode+' confirms map changed',cleanup.code==='finish_scene'&&cleanup.message.indexOf('已确认离开')>=0);
 cleanup=call('party_12');test(mode+' releases task channel',cleanup.done&&m.fixture('ge_stats').leaves===1);
}
var r=await task('guild_beast','ge_mm_exit_fail');
var cleanup=call('party_11:0');test('failed-exit fixture requests departure',cleanup.code==='prepare_pending');
m.fixture('advance');m.fixture('advance');cleanup=call('party_11:0');
test('exit rejection is reported as cleanup failure, never indefinite activity pending',cleanup.code==='prepare_failed'&&m.fixture('ge_stats').leaves===1);
m.fixture('village_scene','1');cleanup=call('party_12');
test('late scene departure clears retained beast ownership after rejection',cleanup.code==='finish_scene'&&cleanup.message.indexOf('已确认离开')>=0);
var r=await task('rebel','world_rebel_busy');
test('skip busy NPC and fight next available rebel',r.done&&m.fixture('world_stats').direct===1);
call('stop');m.fixture('reset');m.fixture('recovery_busy');var r=call('begin_rank');
test('busy response belongs to new task, never leaks old successful message',r.code==='another_game_auto_running'&&r.task==='rank'&&!r.done&&r.message.indexOf('WantedAI')>=0);
call('stop');

var r=await task('guild_beast','ge_fight');test('capture navigates and completes a real simulated battle',r.done&&r.battles===1&&m.fixture('tasks').battles===1);
var r=await task('rebel','world_rebel_reject');test('explicit rejected rebel moves on to next target',r.done&&m.fixture('world_stats').direct===1);

