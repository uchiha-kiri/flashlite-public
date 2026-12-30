
for(var name of ['home','rank','exam','illusion','market','traveling','potion','resource_ninja','resource_mine']){
 call('stop');m.fixture('reset');m.fixture('preflight_box','purchase');m.fixture('preflight_box','purchase');
 var before=m.fixture('preflight_stats').closed,r=call('begin_'+name);
 test(name+' cleans stacked prompts before starting',r.code==='ok'&&r.running&&m.fixture('preflight_stats').closed===before+2);
 test(name+' never approves payment',m.fixture('preflight_stats').approved===0);
}
call('stop');m.fixture('reset');m.fixture('preflight_box','layer');var r=call('begin_home');
test('new layer delays task ownership',r.code==='cleanup_pending'&&!r.running);
r=call('begin_home');test('retry cleans next layer then starts',r.code==='ok'&&r.running);
call('stop');m.fixture('reset');m.fixture('preflight_box','delayed');r=call('begin_home');
test('closing animation delays task',r.code==='cleanup_pending');var closed=m.fixture('preflight_stats').closed;call('begin_home');test('pending close callback not issued twice',m.fixture('preflight_stats').closed===closed);m.fixture('advance');m.fixture('advance');r=call('begin_home');test('after close acknowledgement task starts',r.code==='ok'&&r.running);
call('stop');m.fixture('reset');m.fixture('preflight_box','disconnect');var before=m.fixture('preflight_stats').closed;r=call('begin_home');
test('disconnect delegated to reconnect, not dismissed',r.code==='unrelated_dialog'&&m.fixture('preflight_stats').closed===before);
call('stop');m.fixture('reset');r=call('begin_home');m.fixture('preflight_box','purchase');var before=m.fixture('preflight_stats').closed;r=call('begin_rank');test('running task retains its own dialog',r.code==='already_running'&&m.fixture('preflight_stats').closed===before);
call('stop');m.fixture('reset');m.fixture('preflight_box','purchase');r=call('party_10');test('gates startup shares cleanup guard',r.code==='ok'&&r.done&&m.fixture('preflight_stats').approved===0);
call('stop');
