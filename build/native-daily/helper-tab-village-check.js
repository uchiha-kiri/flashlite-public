
async function village(kind){var r=call('party_11:'+kind);for(var i=0;i<20&&r.code==='prepare_pending';i++){await sleep(170);m.fixture('advance');r=call('party_11:'+kind);}return r;}
call('stop');m.fixture('reset');m.fixture('village_scene','2015002');var r=await village(0);test('village already present no return request',r.done&&m.fixture('village_stats').returns===0);
for(var id of ['2015001','2015003','2015004']){m.fixture('village_scene',id);r=await village(0);test('all four village maps skip return '+id,r.done&&m.fixture('village_stats').returns===0);}
m.fixture('village_scene','2011001');m.fixture('preflight_box','purchase');r=call('party_11:0');test('active popup close then original return request',r.code==='prepare_pending'&&m.fixture('preflight_stats').approved===0&&m.fixture('village_stats').returns===1);
call('party_11:0');test('pending map transition does not resend',m.fixture('village_stats').returns===1);r=await village(0);test('actual village confirmed before proceeding',r.done&&r.scene===2015002);
m.fixture('village_scene','2015099');r=await village(0);test('home leaves then returns to village',r.done&&m.fixture('home_stats').leaves===1&&m.fixture('home_stats').cleanups===1&&m.fixture('village_stats').returns===2);
m.fixture('village_scene','2015005');r=await village(0);test('guild uses original leave to home command',r.done&&m.fixture('village_stats').guildLeaves===1&&m.fixture('village_stats').returns===2);
m.fixture('village_scene','901');r=await village(2);test('already entered target field is not evacuated',r.done&&m.fixture('village_stats').returns===2);
call('stop');m.fixture('reset','ge_local');r=call('begin_guild_war');for(var i=0;i<5&&r.running;i++){await sleep(170);m.fixture('advance');r=call('step');}
r=call('party_11:0');test('unrelated tasks never evacuate active war',r.code==='activity_occupied');r=call('party_11:1');test('war task preserves admitted battlefield',r.done&&r.code==='ok');
call('stop');
