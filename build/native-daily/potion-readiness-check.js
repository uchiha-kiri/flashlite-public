 for(var mode of ['', 'potion_alpha','potion_hidden_list','potion_delayed','potion_delayed_enabled']){
  var r=await task('potion',mode),c=m.fixture('stats');
  test(mode+' original callback buys once and acknowledges',r.done&&c.potion===1);
 }
 for(var mode of ['potion_disabled','potion_stale']){
  var r=await task('potion',mode),c=m.fixture('stats');
  test(mode+' bounded skip without purchase',r.done&&r.skipped===1&&c.potion===0&&r.message.indexOf('未提交购买')>=0);
  r=await task('illusion');test(mode+' following daily can run',r.done&&r.sweeps===6);
 }
 for(var mode of ['no_points','potion_sold']){
  var r=await task('potion',mode);test(mode+' no purchase and queue released',r.done&&m.fixture('stats').potion===0);
 }
 call('stop');m.fixture('reset','potion_alpha');var r=call('begin_potion');
 await sleep(170);r=call('step');m.fixture('modal');
 for(var i=0;i<5;i++){await sleep(170);r=call('step');}
 test('unrelated modal still prevents original purchase callback',r.running&&r.blockedBy.indexOf('modal:')===0&&m.fixture('stats').potion===0);
 call('stop');m.fixture('reset','potion_no_reply');r=call('begin_potion');
 for(var i=0;i<15;i++){await sleep(170);m.fixture('advance');r=call('step');}
 test('missing receipt never retries or reports successful purchase',r.running&&!r.done&&r.phase==='potion_reply'&&m.fixture('stats').potion===1);
 call('stop');m.fixture('reset','potion_delayed');r=call('begin_potion');call('stop');
 for(var i=0;i<8;i++){await sleep(170);m.fixture('advance');r=call('step');}
 test('stop prevents delayed purchase',!r.running&&m.fixture('stats').potion===0);
