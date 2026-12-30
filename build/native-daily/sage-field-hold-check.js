async function startSage(task, mode, phase) {
  call('stop');
  m.fixture('reset', mode);
  let status = call('begin_' + task);
  if (status.code !== 'ok') throw Error(JSON.stringify(status));
  for (let i = 0; status.running && status.phase !== phase && i < 35; i++) {
    await sleep(170);
    m.fixture('advance');
    status = call('step');
  }
  return status;
}

let r = await startSage('sage_field', 'world_entry', 'sage_field_wait');
test('original entry enters field and waits', r.phase === 'sage_field_wait' && m.fixture('world_stats').entries === 1);
for (let i = 0; i < 3; i++) {
  await sleep(170);
  r = call('step');
}
let c = m.fixture('world_stats');
test('field stays idle with eligible targets', r.running && c.queries === 0 && c.powers === 0 && c.chase === 0);
call('stop');
test('field scene blocks other tasks independently of runner', call('party_11:0').code === 'activity_occupied');
r = call('begin_sage_field');
test('field resumes from current scene', r.phase === 'sage_field_wait' && m.fixture('world_stats').entries === 1);
let settlement = m.fixture('world_sage_result');
if (!settlement.ok) throw Error(JSON.stringify(settlement));
await sleep(170);
r = call('step');
test('field end closes result and waits for actual exit', r.running && r.phase === 'sage_field_leaving' && m.fixture('world_stats').exits === 1);
m.fixture('village_scene', '2015001');
await sleep(170);
r = call('step');
test('field completion follows confirmed exit', r.done && m.fixture('world_stats').exits === 1 && call('party_11:0').done);
r = await startSage('sage_field', 'world_sage', 'sage_field_wait');
m.fixture('village_scene', '2015001');
await sleep(170);
r = call('step');
test('leaving without game result does not mark field complete', !r.running && !r.done);
r = await startSage('sage_arena', 'world_arena', 'battle');
test('arena still starts battle', r.phase === 'battle' && m.fixture('world_stats').chase === 1);
