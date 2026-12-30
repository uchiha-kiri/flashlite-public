 for(var mode of ['signin_silent','signin_foreign']){
  var r=await task('signin',mode),c=m.fixture('signin_stats');
  test(mode+' timeout releases task without repeated mutation',r.done&&r.info.skipped&&c.signs<=1&&c.claims.length===0);
  test(mode+' never claims a confirmed sign',!r.info.signed);
 }
 call('stop');m.fixture('reset','signin_late');r=call('begin_signin');
 for(var i=0;r.running&&r.phase!=='signin_do'&&i<15;i++){await sleep(170);m.fixture('advance');r=call('step');}
 test('sign sent once before cancellation',r.phase==='signin_do'&&m.fixture('signin_stats').signs===1);
 call('stop');m.fixture('signin_late_reply');await sleep(170);r=call('step');
 test('cancelled callback cannot claim or advance',!r.running&&!r.done&&m.fixture('signin_stats').claims.length===0);
 r=call('begin_potion');test('timeout/cancel releases next task',r.code==='ok'&&r.running&&r.task==='potion');call('stop');
