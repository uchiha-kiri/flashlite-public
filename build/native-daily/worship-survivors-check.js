 var r,c;
 call('worship_team_0:0,1:3,2:6,3:1');
 r=await task('worship','worship_fallback_deadmain');c=m.fixture('worship_stats');
 test('dead main does not block living reserves',r.done&&c.matches===1&&c.revives===0&&c.lineup.length===4&&!c.lineup.some(a=>a.sequence===0));
 r=await task('worship','worship_fallback_3');c=m.fixture('worship_stats');
 test('three living survivors fight without revival',r.done&&c.matches===1&&c.revives===0&&c.lineup.length===3&&c.lineup.some(a=>a.sequence===0));
