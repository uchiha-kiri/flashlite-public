var r=await task('team','recovery_team_stale');
test('team freshly queries stale remaining attempts after reward, no second battle',r.done&&m.fixture('tasks').teamEntries===1&&m.fixture('tasks').teamQueries===1);
call('stop');m.fixture('reset','ge_local');var init=m.fixture('recovery_final');test('final fixture init '+JSON.stringify(init),init===true);
var gate;
for(var i=0;i<24;i++){gate=call('party_11:1');m.fixture('advance');if(gate.war&&gate.war.finished)break;await sleep(170);}
var beijing=new Date(Date.now()+8*3600000);
test('final round requires fresh query and settled state, not round index alone',beijing.getUTCHours()<21||(gate.war&&gate.war.finished&&!gate.war.joined));
call('stop');m.fixture('reset','ge_local');var r=await task('guild_war','ge_local');
var gate=call('party_11:5');test('stamina tail is blocked by ongoing war too',gate.code==='activity_occupied');
call('stop');m.fixture('reset','ge_mm_empty');var r=await task('guild_beast','ge_mm_empty');
test('MM capture confirms actual multiplayer scene and server rewards',r.done&&m.fixture('ge_stats').entries===1&&m.fixture('ge_stats').queries===1);
var r=await task('rebel','world_rebel_busy');
test('skip busy NPC and fight next available rebel',r.done&&m.fixture('world_stats').direct===1);
call('stop');m.fixture('reset');m.fixture('recovery_busy');var r=call('begin_rank');
test('busy response belongs to new task, never leaks old successful message',r.code==='another_game_auto_running'&&r.task==='rank'&&!r.done&&r.message.indexOf('WantedAI')>=0);
call('stop');

var r=await task('guild_beast','ge_fight');test('capture navigates and completes a real simulated battle',r.done&&r.battles===1&&m.fixture('tasks').battles===1);
var r=await task('rebel','world_rebel_reject');test('explicit rejected rebel moves on to next target',r.done&&m.fixture('world_stats').direct===1);


call('stop');m.fixture('reset');var before=call('begin_team');
var reset=Math.floor(Date.now()/1000);
test('reset generation acknowledged and idempotent',m.__flashliteResetProgressV1(reset)===reset&&m.__flashliteResetProgressV1(reset)===reset&&m.__flashliteResetProgressV1(reset-1)===reset);
var after=call('read');test('resetting completion cache leaves active task intact',before.running&&after.running&&after.task==='team');call('stop');
