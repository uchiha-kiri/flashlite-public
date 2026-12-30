for(var name of ['WORSHIP_TEST_MODE']){
 var ready=call(name+'_team_0:0,1:3,2:6,3:1,,4:0,5:3,6:6,7:1,,8:0,9:3,10:6,11:1');
 test(name+' accepts three presets',ready.code==='ok');
 call('stop');m.fixture('reset',name+'_three');var out=call('begin_'+name);
 for(var i=0;out.running&&i<360;i++){await sleep(155);m.fixture('advance');out=call('step');}
 var stats=m.fixture('worship_stats');
 test(name+' six settled fights in order',out.done&&stats.lineups.map(a=>a.join(',')).join('|')==='0,1,2,3|4,5,6,7|0,1,2,3|0,1,2,3|8,9,10,11|12,13');
 test(name+' revive whole first team twice; keep unusable ninth revival',stats.reviveHistory.join(',')==='0,0,4,8,8,8');
}
