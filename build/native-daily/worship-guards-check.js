 call('worship_team_0:0,1:3,2:6,3:1');
 r=await task('worship','worship_closed');c=m.fixture('worship_stats');test('closed activity skipped',r.done&&c.matches===0);
 r=await task('worship','worship_large');c=m.fixture('worship_stats');test('overlapping multi-cell ninja rejected before mutation',!r.done&&!r.running&&c.arranges.length===0&&c.matches===0);
 r=await task('worship','worship_missing');test('missing preset ninja does not substitute',!r.done&&!r.running&&m.fixture('worship_stats').matches===0);
 call('worship_team_0:0,4:3,5:6,6:1');r=await task('worship','worship_normal');c=m.fixture('worship_stats');test('second preset replaces three members and preserves coordinates',r.done&&c.arranges.length===6&&c.arranges.filter(a=>a[0]===0).map(a=>a[1]+':'+a[2]).join(',')==='4:3,5:6,6:1');
 r=await task('worship','worship_arrange_stale');c=m.fixture('worship_stats');test('unconfirmed formation never matches',!r.running&&!r.done&&c.arranges.length===1&&c.matches===0);
 r=await task('worship','worship_arrange_rejected');test('rejected formation never matches',!r.running&&!r.done&&m.fixture('worship_stats').arranges.length===1);
 call('worship_team_0:0,1:3,2:6,3:1');
 call('stop');m.fixture('reset','worship_wait');r=call('begin_worship');await sleep(180);r=call('step');test('owns pending match',r.phase==='battle'&&m.fixture('worship_stats').matches===1);call('stop');test('stop cancels pending match',m.fixture('worship_stats').cancels===1);
 call('stop');m.fixture('reset','worship_normal');m.fixture('worship_open');r=call('worship_roster');test('read current four positions without actions',r.code==='ok'&&r.team.length===4&&m.fixture('worship_stats').matches===0&&m.fixture('worship_stats').arranges.length===0);
 r=call("worship_team_0:0,1:3,2:6,2:1");test('duplicate ninja rejected',r.code==='invalid_team');r=call('worship_team_0:0,1:3,2:6,3:6');test('duplicate position rejected',r.code==='invalid_team');r=call('worship_team_4294967296:0,1:3,2:6,3:1');test('overflow sequence rejected',r.code==='invalid_team');
 call('stop');m.fixture('reset','worship_normal');m.fixture('modal');r=call('begin_worship');test('unrelated modal untouched',r.code==='unrelated_dialog'&&m.fixture('worship_stats').matches===0);m.fixture('close');
 call('worship_team_0:0,4:3,5:6,6:1');m.fixture('reset','worship_late');call('begin_worship');await sleep(180);call('step');call('stop');m.fixture('worship_late_reply');for(var i=0;i<3;i++){await sleep(180);m.fixture('advance');call('step');}test('late callback after stop cannot launch more actions',m.fixture('worship_stats').arranges.length===1&&m.fixture('worship_stats').matches===0);

 call('worship_team_0:0,1:3,2:6,3:1');m.fixture('reset','worship_pending');call('begin_worship');await sleep(180);call('step');call('stop');m.fixture('advance');m.fixture('advance');test('stop before match reply cancels only after acknowledgement',m.fixture('worship_stats').cancels===1);
 r=await task('worship','worship_match_failed');test('failed matchmaking does not loop',!r.running&&!r.done&&m.fixture('worship_stats').matches===1);
