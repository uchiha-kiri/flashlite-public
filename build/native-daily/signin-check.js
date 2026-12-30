 for(var mode of ['signin_normal','signin_signed','signin_done','signin_delay_only','signin_utc']){
  var r=await task('signin',mode),c=m.fixture('signin_stats');
  test(mode+' finishes from server state',r.done&&!r.running&&!r.info.skipped);
  test(mode+' free sign only when today eligible',c.signs===(mode==='signin_normal'||mode==='signin_utc'?1:0));
  test(mode+' correct eligible boxes only',c.claims.join(',')===(mode==='signin_done'?'':mode==='signin_delay_only'?'7':'7,9'));
  test(mode+' confirmed rewards counted',r.info.claimed===c.claims.length);
 }
 // A repeated run must query again, but must not sign/claim again.
 r=call('begin_signin');for(var i=0;r.running&&i<20;i++){await sleep(170);m.fixture('advance');r=call('step');}
 c=m.fixture('signin_stats');test('repeat reads server with no repeated mutation',r.done&&c.signs===1&&c.claims.length===2);
 for(var mode of ['signin_sign_error','signin_stale_sign','signin_query_error','signin_unknown','signin_malformed','signin_duplicate','signin_bad_ret','signin_day_change']){
  r=await task('signin',mode);c=m.fixture('signin_stats');
  test(mode+' bounded skip permits next task',r.done&&!r.running&&r.info.skipped);
  test(mode+' no unconfirmed rewards',r.info.claimed===0&&c.claims.length===0&&c.signs<=1);
 }
 for(var mode of ['signin_claim_error','signin_stale_claim','signin_race']){
  r=await task('signin',mode);c=m.fixture('signin_stats');
  test(mode+' completes without repeated requests',r.done&&!r.running&&c.signs<=1&&c.claims.join(',')==='7');
  test(mode+' no false confirmation',mode==='signin_race'?!r.info.signed:r.info.claimed===0&&r.info.notes.length>0);
 }
 r=await task('potion');test('next queued operation works after signin skips',r.done&&m.fixture('stats').potion===1);
