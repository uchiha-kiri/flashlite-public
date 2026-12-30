 m.fixture('reset','active_done');m.fixture('hub_data','closed');m.__flashliteHubProgressV1(20261107);
 for(var t=0;t<4;t++)m.fixture('advance');test('closed signup alone is not personal completion',m.__flashliteHubProgressV1(20261107)===0);
 m.fixture('hub_data','done');m.__flashliteHubProgressV1(20261108);for(var t=0;t<4;t++)m.fixture('advance');
 test('all 24 personal and scoped dashboard milestones are reported',m.__flashliteHubProgressV1(20261108)===0xffffff);
 var training=await task('training_record','training_open');
 test('task reward unlocks level reward and both are verified',training.done&&training.info.taskClaims===1&&training.info.levelClaims===1&&m.fixture('resource_stats').stats.claims===2);
 training=await task('training_record','training_ended');
 test('expired season sends no claim',training.done&&!m.fixture('resource_stats').stats.claims);
 for(var tm of ['training_stale','training_rejected']){
  training=await task('training_record',tm);test(tm+' avoids duplicate claims',!training.running&&!training.done&&m.fixture('resource_stats').stats.claims===1);
 }
 var r=await task('activity_rewards');
 test('five eligible rewards confirmed through new queries',r.done&&r.info.claimed===5&&r.info.received===5&&m.fixture('stats').activityClaims===5&&!r.info.retryAfterMarket);
 r=call('begin_activity_rewards');for(var i=0;r.running&&i<15;i++){await sleep(170);m.fixture('advance');r=call('step');}
 test('same-day second visit does not claim again',r.done&&r.info.received===0&&m.fixture('stats').activityClaims===5);
 r=await task('activity_rewards','active_partial');
 test('partial progress only claims eligible tiers and defers rest',r.done&&r.info.claimed===2&&r.info.pending===3&&r.info.retryAfterMarket&&m.fixture('stats').activityClaims===2);
 r=await task('activity_rewards','active_done');test('already completed rewards need no retry',r.done&&r.info.claimed===5&&!r.info.retryAfterMarket&&m.fixture('stats').activityClaims===0);
 for(var mode of ['active_query_fail','active_missing','active_unconfirmed','active_error']){
  r=await task('activity_rewards',mode);test(mode+' stops without false completion or repeated mutation',!r.done&&!r.running&&(m.fixture('stats').activityClaims||0)<2&&!r.info.retryAfterMarket);
 }
 r=await task('activity_rewards','active_locked');test('locked feature skips without claim',r.done&&!m.fixture('stats').activityClaims);
 call('stop');m.fixture('reset','active_silent');r=call('begin_activity_rewards');
 for(var i=0;i<12;i++){await sleep(170);m.fixture('advance');r=call('step');}
 test('missing claim reply waits without duplicate',r.running&&r.phase==='activity_claim'&&m.fixture('stats').activityClaims===1);call('stop');
 m.fixture('reset');r=call('begin_activity_rewards');call('stop');
 for(var i=0;i<5;i++){await sleep(170);m.fixture('advance');r=call('step');}
 test('late query response after stop cannot claim',!r.running&&!m.fixture('stats').activityClaims);
