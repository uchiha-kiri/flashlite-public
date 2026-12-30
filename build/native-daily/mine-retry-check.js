for(var mode of ['','resource_mine_none','resource_mine_changed','resource_mine_empty','resource_mine_formation_fail','resource_mine_dig_unknown']){
 var r=await task('resource_mine',mode),c=m.fixture('resource_stats'),h=m.fixture('home_stats');
 test('mine completion '+mode,mode==='resource_mine_dig_unknown'?!r.done:r.done);
 test('mine gathers '+mode,c.stats.gathers===(mode==='resource_mine_none'?0:mode==='resource_mine_dig_unknown'?1:2));
 test('authoritative formation dig '+mode,c.stats.digs===(mode==='resource_mine_none'||mode==='resource_mine_dig_unknown'?1:mode==='resource_mine_empty'||mode==='resource_mine_formation_fail'?0:2));
 if(mode==='resource_mine_empty'||mode==='resource_mine_formation_fail')test('specific skipped mine reason '+mode,r.info.mineNotes.length===2);
 if(mode!=='resource_mine_dig_unknown')test('home cleanup '+mode,h.leaves===1&&h.cleanups===1);
}
for(var mode of ['','online_wait','online_done','online_unknown','online_error']){
 var r=await task('online',mode),c=m.fixture('online_stats');
 test('online explicit pending '+mode,!!r.info.retryAfterMarket===(mode===''||mode==='online_wait'));
 test('online claims '+mode,c.claims===(mode===''?2:mode==='online_error'?1:0));
}
for(var item of [['resource_cave','resource_cave_wait'],['resource_forge_4','resource_forge_wait'],['resource_ninja','']]){
 var r=await task(item[0],item[1]);test('explicit cooldown '+item.join(' '),r.done&&r.info.retryAfterMarket===true);
}
for(var item of [['resource_cave','resource_cave_missing'],['resource_forge_4','resource_forge_poor'],['resource_ninja','resource_error']]){
 var r=await task(item[0],item[1]);test('unknown or insufficient not pending '+item.join(' '),!r.info.retryAfterMarket);
}
