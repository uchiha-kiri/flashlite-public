const action = name => m.fixture('ninja_props', name);
async function waitFor(field, expected) {
 let status;
 for (let i = 0; i < 32; i++) {
  status = action('status');
  if (status[field] === expected) return status;
  await sleep(125);
 }
 throw Error('Expected ' + field + '=' + expected + ': ' + JSON.stringify(status));
}
test('training exposes a button', action('open').attached);
test('training starts via the button', action('click'));
await waitFor('tips', 1);
let status = action('outside');
test('training dismisses original instructions and waits outside perfect', status.tips === 1 && status.attempts === 0);
for (let i = 1; i <= 3; i++) {
 action('sweet');
 await waitFor('attempts', i);
 await sleep(250);
 status = action('sweet');
 test('training fires once in the sweet zone and waits for receipt ' + i,
      status.attempts === i && status.misses === 0 && status.remain === 4 - i);
 action('outside');
 action('ack');
 await sleep(150);
}
action('sweet');
await sleep(250);
test('training stops at confirmed zero attempts', action('close').attempts === 3);
action('open_empty');
action('click');
action('sweet');
await sleep(250);
test('empty quota never starts', action('close').attempts === 0);
action('open');
action('practice');
action('sweet');
action('click');
await sleep(250);
test('practice never becomes a formal throw', action('close').attempts === 0);
action('open');
action('click');
await waitFor('tips', 1);
action('sweet');
await waitFor('attempts', 1);
action('click');
action('click');
await sleep(250);
status = action('close');
test('pause and restart still wait for submitted result', status.attempts === 1 && status.remain === 3 && !status.attached);
