
 call('stop');m.fixture('reset','group_formation_study');call('party_9');
 async function waitParty(r) {
  for(var i=0;r.running&&i<20;i++){await sleep(180);m.fixture('advance');r=call('party_0');}
  return r;
 }
 var original=await waitParty(call('party_18'));
 test('inspect the actual original formation without switching',original.done&&original.formation.preset===3&&m.fixture('group_stats').formation===0);
 var switched=await waitParty(call('party_5:2'));
 test('switch to an existing preset and confirm it',switched.done&&switched.formation.preset===2&&m.fixture('group_stats').formation===1);
 var pending=call('party_19');
 test('only one practice request is submitted',pending.running&&call('party_19').code==='already_running'&&m.fixture('group_stats').starts===1);
 test('reject skills while the practice is still loading',call('party_20:1').code==='practice_not_ready');
 var entered=await waitParty(pending);
 test('confirm sandbox and exact Kakashi encounter before proceeding '+JSON.stringify(entered),entered.done&&entered.info.fighting&&m.fixture('group_stats').starts===1);
 var trigger=call('party_20:3'),gameStats=m.fixture('group_stats');
 test('send QWER through the game without desktop input '+JSON.stringify([trigger,gameStats.skill]),entered.practice.playable&&trigger.key==='E'&&gameStats.skill===69);
 for(var i=0;i<8;i++){m.fixture('advance');call('party_0');}
 test('return only after settlement and stop sending skills',!call('party_0').info.fighting&&call('party_20:3').code==='practice_not_ready');
 var restored=await waitParty(call('party_5:'+original.formation.preset));
 test('restore the original preset after combat',restored.done&&restored.formation.preset===3&&m.fixture('group_stats').formation===2);
 m.fixture('reset','group_study_wrong');call('party_9');
 var wrong=await waitParty(call('party_19'));
 test('reject a different battle even with the same sandbox mode',wrong.code==='party_error'&&m.fixture('group_stats').starts===1);
 test('reject skill commands in a different encounter',call('party_20:1').code==='practice_not_ready');
 m.fixture('reset','group_study');call('party_9');m.fixture('group_join');
 test('skip practice while grouped',call('party_19').code==='party_error'&&m.fixture('group_stats').starts===0);

 function rosterKey(r){return r.studyRoster.slots.flatMap(x=>[x.pos,x.seq]).join(',');}
 function edit(op,r,pos,seq){return waitParty(call(['party_22',op,r.studyRoster.preset,pos,seq,rosterKey(r)].join(':')));}
 function practice(r){return waitParty(call(['party_19',r.studyRoster.preset,rosterKey(r)].join(':')));}
 m.fixture('reset','group_formation_study');call('party_9');
 var saved=await waitParty(call('party_21'));
 test('inspect the original slots and carried candidates',saved.done&&rosterKey(saved)==='0,10,4,21,8,31'&&saved.studyRoster.bench.map(x=>x.seq).join(',')==='41,51');
 var rejected=await edit(0,saved,4,41);
 test('reject placement on an occupied slot',rejected.code==='party_error'&&m.fixture('group_stats').edits===0);
 var removed=await edit(1,saved,4,21);
 test('confirm the intended ninja left and the other slots stayed',removed.done&&rosterKey(removed)==='0,10,8,31');
 var added=await edit(0,removed,4,41);
 test('confirm replacement on the same slot',added.done&&rosterKey(added)==='0,10,4,41,8,31');
 var stale=await practice(saved);
 test('reject an outdated roster before dispatching a fight',stale.code==='party_error'&&m.fixture('group_stats').starts===0);
 var match=await practice(added);
 match=call('party_0');
 test('confirm the actual battle units match the replacement',match.practice.rosterValid===true&&match.practice.roster[1].id===11002261);
 for(var j=0;j<8;j++){m.fixture('advance');call('party_0');}
 var unplaced=await edit(1,added,4,41);
 var back=await edit(0,unplaced,4,21);
 test('confirm the complete original roster after rollback',back.done&&rosterKey(back)===rosterKey(saved)&&m.fixture('group_stats').edits===4);
 m.fixture('reset','group_study_stale');call('party_9');
 var unchanged=await edit(1,await waitParty(call('party_21')),4,21);
 test('acknowledgement without a changed roster is insufficient',unchanged.code==='party_error'&&m.fixture('group_stats').edits===1);
 m.fixture('reset','group_study_wrong_roster');call('party_9');
 var base=await waitParty(call('party_21'));
 var newTeam=await edit(0,await edit(1,base,4,21),4,51);
 await practice(newTeam);
 var mismatch=call('party_0');
 test('reject skill input after detecting the wrong battle roster',mismatch.practice.rosterValid===false&&call('party_20:1').code==='practice_not_ready');
