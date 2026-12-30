async function giftStart(mode){call('stop');m.fixture('reset',mode);await sleep(650);test(mode+' button installed',m.fixture('gift_click')===true);}
async function giftAdvance(n=1){var r;for(var i=0;i<n;i++){await sleep(110);m.fixture('advance');r=m.__flashliteTaskGiftStateV1();}return r;}
async function giftRun(mode,limit=350){await giftStart(mode);var r;for(var i=0;i<limit;i++){r=await giftAdvance();if(!r.running)break;}return r;}
var r=await giftRun('gift_flow'),s=m.fixture('gift_stats');
test('all friends attempted and server quota respected',!r.running&&r.sent===4&&r.friends===2&&s.send===6);
test('excluded own cards deleted, including drawn dungeon cards, and received card preserved',s.delete===4&&s.draw===1&&m.fixture('gift_received_preserved'));
test('only immediately completable cards are sent',s.ids.length>0&&s.ids.every(x=>x===1000));
test('original reply handlers retained',s.original===s.query+s.send+s.delete+s.draw);
var operations=s.timings.filter(t=>t.kind!=='query'),following=operations.slice(1);
test('gift requests stay paced and wait for the prior reply',following.length>3&&following.every((t,i)=>operations[i].ack>0&&t.issued>=operations[i].ack&&t.issued-operations[i].issued>=285));
test('gift pacing counts time already spent waiting for server replies',following.some((t,i)=>t.issued-operations[i].ack<450));
await fetch('/progress',{method:'POST',body:JSON.stringify({giftRequestIntervals:following.map((t,i)=>t.issued-operations[i].issued),giftIdleAfterReply:following.map((t,i)=>t.issued-operations[i].ack)})});
r=await giftRun('gift_extended');s=m.fixture('gift_stats');
var activities=[3000,3001,3002,3003,3004,3005,3006,16001,16002,16003];
test('arena and survival cards are replaced, never sent',!r.running&&r.sent===10&&s.delete===11&&s.draw===1&&s.ids.every(id=>id===1000));
r=await giftRun('gift_background');s=m.fixture('gift_stats');
test('Windows host advances without Flash timer and continues past an already full recipient',!r.running&&r.sent===2&&s.send===4&&r.history.some(line=>line.indexOf('对方任务已经满了')>=0));
r=await giftRun('gift_ten');s=m.fixture('gift_stats');test('hard bound of ten acknowledged gifts per friend',r.sent===20&&s.send===20&&!r.running);
var before=s.send;m.fixture('gift_click');for(var i=0;i<20;i++){r=await giftAdvance();if(!r.running)break;}test('second click does not resend daily ten',m.fixture('gift_stats').send===before&&!r.running);
r=await giftRun('gift_repeat');s=m.fixture('gift_stats');test('duplicate immediate task skips recipient without falling back to dungeon card',r.sent===0&&!r.running&&s.send===2&&s.ids.every(x=>x===1000));
await giftStart('gift_uncertain');for(var i=0;i<30;i++){r=await giftAdvance();if(r.phase==='send')break;}
test('daily task cannot overlap manual gift batch',call('begin_home').code==='already_running');
test('second click cancels pending batch',m.fixture('gift_click')===true&&!m.__flashliteTaskGiftStateV1().running);
m.fixture('gift_late');await giftAdvance(8);test('late success recorded without continuing cancelled batch',m.__flashliteTaskGiftStateV1().sent===1&&m.fixture('gift_stats').send===1);
r=await giftRun('gift_delete_delayed');s=m.fixture('gift_stats');
test('stale delete is confirmed by a later read without resending',!r.running&&r.deleted===1&&s.delete===1&&s.query===3&&r.sent===4);
await giftStart('gift_delete_stale');for(var i=0;i<30;i++){r=await giftAdvance();if(r.phase==='delete')break;}
test('cancel during delete preserves the outstanding record',r.phase==='delete'&&m.fixture('gift_click')===true);
r=await giftAdvance(5);test('late stale delete keeps the outstanding record',!r.running&&m.fixture('gift_stats').delete===1);
m.fixture('gift_click');for(var i=0;i<160;i++){r=await giftAdvance();if(!r.running)break;}
s=m.fixture('gift_stats');test('restart rechecks stale delete then skips it and continues gifting',!r.running&&s.query===5&&s.delete===1&&r.sent===4&&r.history.some(line=>line.indexOf('跳过该卡')>=0));
m.fixture('gift_click');for(var i=0;i<50;i++){r=await giftAdvance();if(!r.running)break;}
test('unconfirmed card stays skipped for the same account and event',!r.running&&m.fixture('gift_stats').delete===1);
r=await giftRun('gift_draw_stale');s=m.fixture('gift_stats');
test('a draw still unconfirmed after three reads is never repeated',!r.running&&s.draw===1&&s.query===4&&r.message.indexOf('领卡结果多次复查仍未确认')>=0);
await giftStart('gift_lifecycle');m.fixture('gift_destroy');await giftAdvance(3);test('closing panel releases button and stops',!m.__flashliteTaskGiftStateV1().running);
