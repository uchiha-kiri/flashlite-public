async function party(op){var r=call('party_'+op);for(var i=0;r.running&&i<120;i++){await sleep(110);m.fixture('advance');r=call('party_0');}return r;}
call('stop');m.fixture('reset','group_empty');var r=call('party_0');test('party snapshot exact identity',r.code==='ok'&&!r.info.joined&&r.info.uin===100&&r.info.role===1&&r.info.server===310);
r=await party('1');test('create acknowledged with UInt64 string id',r.done&&r.info.id==='123456789012345'&&r.info.captain);
r=await party('1');test('no duplicate create',r.code==='party_error'&&m.fixture('group_stats').create===1);
r=await party('2:101:1:310');test('invite uses exact role triple',r.done&&m.fixture('group_stats').invite===1);
r=await party('4:999');test('never leave changed party',r.code==='party_error'&&m.fixture('group_stats').leave===0);
r=await party('4:123456789012345');test('leave exact local party',r.done&&!r.info.joined);
r=await party('3:123456789012345');test('no acceptance without observed invitation',r.code==='party_error'&&m.fixture('group_stats').accept===0);
m.fixture('group_notify');r=call('party_0');test('invitation carries captain identity',r.info.invitation.uin===101&&r.info.invitation.id==='123456789012345');
r=await party('3:999');test('wrong party invitation rejected',r.code==='party_error');
r=await party('3:123456789012345');test('matching invitation accepted and model confirmed',r.done&&r.info.joined&&m.fixture('group_stats').accept===1);
r=await party('4:123456789012345');m.fixture('group_notify_ui');r=await party('3:123456789012345');test('original invitation YES handler accepts once without rejection callback',r.done&&r.info.joined&&m.fixture('group_stats').accept===2);
for(var pair of [[1,0],[2,1],[3,2],[4,5],[5,6],[6,7],[7,3],[8,4]]){
 r=await party('5:'+pair[0]);test('UI formation '+pair[0]+' maps to internal '+pair[1],r.done&&m.fixture('group_formation').index===pair[1]);
}
for(var mode of ['lag','retry','stuck','foreign']){
 call('party_9');m.fixture('reset','group_formation_'+mode);r=await party('5:1');var stats=m.fixture('group_stats');
 test('formation '+mode+' bounded confirmation',mode==='lag'||mode==='retry'?r.done&&m.fixture('group_formation').index===0:r.code==='party_error');
 test('formation '+mode+' switches bounded and no invitations on mismatch',stats.formation===(mode==='retry'||mode==='stuck'?2:1)&&stats.create===0&&stats.invite===0);
}
call('party_9');r=await task('jinchuuriki','group_jin');test('captain starts one original jin fight and confirms completion',r.done&&m.fixture('group_stats').starts===1&&m.fixture('tasks').battles===1);
r=await task('jinchuuriki','group_jin_missing');test('missing total retries three reads without battle',!r.running&&!r.done&&r.info.queryAttempt===3&&m.fixture('group_stats').starts===0);
r=await task('jinchuuriki','group_empty');test('singleton cannot enter two-player activity',r.done&&m.fixture('group_stats').starts===0);
r=await task('jinchuuriki','group_closed');test('closed activity never starts',r.done&&m.fixture('group_stats').starts===0);
r=await task('rebel','group_rebel');test('live rebel scan ignores nonbattle NPCs and private state, uses original move then battle',r.done&&m.fixture('group_stats').starts===1&&m.fixture('tasks').battles===1);
r=await task('rebel','group_empty');test('server ended rebel activity stops cleanly',r.done&&m.fixture('tasks').battles===0);
for(var name of ['jinchuuriki','rebel']){r=await task(name+'_page','group_empty');test(name+' preview does not battle',r.done&&r.info.preview&&m.fixture('tasks').battles===0);m.fixture('close');}
call('stop');m.fixture('reset','group_empty');r=call('begin_party_follow_3');test('not joined cannot arm follower',r.code==='party_not_ready'&&!r.running);
call('stop');m.fixture('reset','group_jin');r=call('begin_party_follow_3');test('captain cannot arm follower',r.code==='invalid_party_follower'&&!r.running);
call('stop');m.fixture('reset','group_follower');m.fixture('modal');r=call('begin_party_follow_3');test('joined follower arms with unrelated panel untouched',r.running&&r.phase==='party_wait'&&r.info.kind===3);
await sleep(170);r=call('step');test('waiting follower does not start battle or ready unrelated prewar',r.running&&m.fixture('tasks').battles===0&&m.fixture('tasks').ready===0);
call('stop');r=call('begin_home');test('next navigation task cleans leftover panel',r.code==='ok'&&r.running);
call('stop');m.fixture('reset','group_follower');r=call('begin_party_follow_3');test('follower begins waiting',r.running&&r.phase==='party_wait');
m.fixture('group_battle');
for(var i=0;i<25;i++){await sleep(170);m.fixture('advance');r=call('step');}
test('follower readies and settles exactly once',r.running&&r.phase==='party_wait'&&r.battles===1&&m.fixture('tasks').ready===1);
for(var i=0;i<5;i++){await sleep(170);r=call('step');}test('idle follower never recounts last battle',r.battles===1);
m.fixture('group_changed');await sleep(170);r=call('step');test('changed party stops follower',!r.running&&!r.done);
call('stop');
