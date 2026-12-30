 var r,c;
 call('worship_team_0:0,1:3,2:6,3:1');
 for(var count of [4,1]){
  r=await task('worship','worship_fallback_'+count);c=m.fixture('worship_stats');
  test('exhausted revives deploy '+count+' survivors and finish',r.done&&c.matches===1&&c.revives===0&&c.lineup.length===count&&c.lineup.some(a=>a.sequence===0));
 }
 r=await task('worship','worship_normal');c=m.fixture('worship_stats');
 test('fallback never overwrites saved preset',r.done&&c.arranges.length===0&&c.lineup.map(a=>a.sequence).join(',')==='0,1,2,3');
