"""Hidden, cross-domain fixtures with production bytecode getter/guard patches."""
from pathlib import Path
from http.server import ThreadingHTTPServer,BaseHTTPRequestHandler
import json,os,subprocess,threading,time,shutil,sys,tempfile
out=Path(__file__).resolve().parent;root=out.parents[1]
split_arena='--arena-split' in sys.argv
coverage_arena='--arena-coverage' in sys.argv
remix_arena='--arena-remix' in sys.argv
if split_arena or coverage_arena or remix_arena:sys.argv.append('--arena-first')
from daily_tools import ffdec_dir, java_bin
java=java_bin();imports=root/'tools/asc';lib=ffdec_dir()
args=[str(java/'java.exe'),'-jar',str(imports/'asc.jar'),'-AS3']
for p in sorted(imports.glob('playerglobal*.abc'),key=lambda p:int(p.stem[12:])):args+=['-import',p.name]
(out/'DailyProbeCombined.as').write_text('\n'.join((out/f).read_text('utf8') for f in ('DailyProbe.as','GameProbeExtras.as','HomeProbeExtras.as','GuildProbeExtras.as','OnlineProbeExtras.as','SealedProbeExtras.as','BattleOptionsProbeExtras.as','ConnectionProbeExtras.as','ResourceProbeExtras.as','ActivityRewardsProbeExtras.as','SigninProbeExtras.as','WorshipProbeExtras.as','WorshipFieldProbeExtras.as','TimedProbeExtras.as','ArenaProbeExtras.as','GroupProbeExtras.as','GuildEventsProbeExtras.as','WorldProbeExtras.as','GiftProbeExtras.as','NinjaPropsProbeExtras.as')),encoding='utf8')
r=subprocess.run(args+['-swf','DailyProbe,320,220,30',str(out/'DailyProbeCombined.as')],cwd=imports,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,check=True)
(out/'compile-probe.log').write_bytes(r.stdout);assert b'bytes written' in r.stdout,r.stdout.decode(errors='replace')
cp=str(out)+';'+str(lib/'ffdec.jar')+';'+str(lib/'lib/*');src=out/'DailyProbeCombined.swf'
gift_bridge=out/'TaskGift.swf'
if '--task-gift' in sys.argv:
    gift_fixture=tempfile.TemporaryDirectory(prefix='flashlite-gift-')
    gift_source=Path(gift_fixture.name)/'TaskGift.as'
    code=(out/'TaskGift.as').read_text(encoding='utf8')
    timer_step='   step();\n  }\n  private static function step()'
    assert code.count(timer_step)==1
    gift_source.write_text(code.replace(timer_step,'   if(cls("fixture.State")["mode"]!="gift_background")step();\n  }\n  private static function step()'),encoding='utf8')
    compiled=subprocess.run(args+['-swf','flashlite.TaskGift,1,1,1',str(gift_source)],cwd=imports,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,check=True)
    assert b'bytes written' in compiled.stdout,compiled.stdout.decode(errors='replace')
    gift_bridge=gift_source.with_suffix('.swf')
for mode in (('OperatingActivityPlugin','HudPlugin') if '--task-gift' in sys.argv else ('DungeonPlugin','AIPlugin','PrewarPlugin','WorldBossPlugin','HudPlugin') if '--team-boss-proof' in sys.argv else ('AIPlugin','PrewarPlugin','HudPlugin') if any(flag in sys.argv for flag in ('--escort-robbery','--escort-safe')) else ('DungeonPlugin','AIPlugin','PrewarPlugin','GvgPlugin','HudPlugin') if any(flag in sys.argv for flag in ('--activity-recovery','--seven-check')) else ('AIPlugin','HudPlugin') if '--guild' in sys.argv else ('PrewarPlugin','HudPlugin') if '--practice-study' in sys.argv else ('HudPlugin',) if any(flag in sys.argv for flag in ('--creation-baseline','--connection-host')) else ('TaskPlugin','ExamPlugin','DungeonPlugin','InfiniteIdolPlugin','UniverseFuzionPlugin','RankingStorePlugin','ExpeditionaryPlugin','PrewarPlugin','RankbattlePlugin','BefallDungeonPlugin','QuizPlugin','AIPlugin','Worship2Plugin','WorshipPlugin','WorldBossPlugin','KnowledgeTestPlugin','ArenaPlugin','GvgPlugin','PvpBattlefieldPlugin','PvpBattlefieldArenaPlugin','OperatingActivityPlugin','HudPlugin')):
    # All ordinary arena probes use the same four dependencies.
    if any(flag in sys.argv for flag in ('--arena-first','--arena-rank','--arena','--arena-retry','--arena-guards','--arena-completed')) and mode not in ('AIPlugin','PrewarPlugin','ArenaPlugin','HudPlugin'):continue
    if '--sage-field-hold' in sys.argv and mode not in ('AIPlugin','PrewarPlugin','PvpBattlefieldPlugin','PvpBattlefieldArenaPlugin','HudPlugin'):continue
    if '--ninja-props' in sys.argv and mode not in ('OperatingActivityPlugin','HudPlugin'):continue
    dest=out/('DailyProbe-'+mode+'.swf');bridge='CouponGuard' if mode=='RankingStorePlugin' else 'DailyBridge'
    r=subprocess.run([str(java/'java.exe'),'-Djava.awt.headless=true','-cp',cp,'PatchDaily',str(src),str(out/(bridge+'.swf')),str(dest),mode,str(out/'GameTasks.swf'),str(out/'ResourceTasks.swf'),str(gift_bridge)],stdout=subprocess.PIPE,stderr=subprocess.STDOUT);assert r.returncode==0,r.stdout.decode(errors='replace');src=dest
r=subprocess.run(args+['-swf','LoaderProbe,320,220,30',str(out/'LoaderProbe.as')],cwd=imports,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,check=True);assert b'bytes written' in r.stdout,r.stdout
html='''<!doctype html><meta charset=utf-8><object id=m type="application/x-shockwave-flash" data="http://res.huoying.qq.com:PORT/fixture.swf" width=320 height=220><param name=allowScriptAccess value=always></object><script>
var rows=[],serial=0,fixtureFailure=null;function fixtureError(s){fixtureFailure=String(s);fetch('/progress',{method:'POST',body:JSON.stringify({fixtureError:String(s)})});}
function sleep(n){return new Promise(r=>setTimeout(r,n))}
function call(op,id){if(fixtureFailure)throw Error(fixtureFailure);return m.__flashliteDailyV1(id||String(++serial),op)}
function test(n,v){rows.push({name:n,passed:!!v});fetch('/progress',{method:'POST',body:JSON.stringify({name:n,passed:!!v})});if(!v)throw Error(n)}
async function task(name,mode){call('stop');m.fixture('reset',mode||'');var r=call('begin_'+name);test('begin '+name+' '+mode+' '+(r.code==='ok'?'ok':JSON.stringify(r)),r.code==='ok');var n=0,phase='';while(r.running&&n++<150){await sleep(170);m.fixture('advance');r=call('step');if(phase!==r.phase||n%10===0){fetch('/progress',{method:'POST',body:JSON.stringify({state:r,counts:m.fixture('stats')})});phase=r.phase;}if(r.code!=='ok')throw Error(JSON.stringify(r))}return r;}
async function run(){
 await sleep(1500);await fetch('/progress',{method:'POST',body:JSON.stringify({loader:typeof m.loaderStatus,fixture:typeof m.fixture,bridge:typeof m.__flashliteDailyV1,mime:m.type,data:m.data})});
 var start=Date.now();while(typeof m.__flashliteDailyV1!=='function'&&Date.now()-start<35000)await sleep(100);
 if(typeof m.__flashliteDailyV1!=='function')throw Error('Flash fixture initialization timed out');
 var def=m.fixture('definition');test('fixture command definition '+JSON.stringify(def),def.exists);var r=await task('exam');var c=m.fixture('stats');test('exam completed and exited',r.done);test('one team sweep, one reset, one single sweep',c.team===1&&c.reset===1&&c.single===1);test('running sweep never cancelled',c.cancel===0);
 r=await task('illusion');c=m.fixture('stats');test('all illusion trials completed',r.done&&r.sweeps===6);test('exactly two per trial',c.illusion===6);test('owned optional confirmations',c.confirm===2);test('reward callbacks preserved',c.rewards===6);
 r=await task('potion');c=m.fixture('stats');test('one potion and authoritative inventory acknowledgement',r.done&&c.potion===1);
 r=await task('market');c=m.fixture('stats');test('coupon market purchase acknowledged',r.done&&c.market===1);test('original buy handler preserved and no manual dialog',c.originalBuy===1&&c.manualDialogs===0);
 r=await task('market','no_coupons');c=m.fixture('stats');test('never substitutes gold when coupons insufficient',r.done&&c.market===0&&c.originalBuy===0);
 r=await task('market','expensive');test('price cap blocks unexpectedly expensive potion',r.done&&m.fixture('stats').market===0);
 r=await task('market','wrong_item');test('non-potion never purchased',r.done&&m.fixture('stats').market===0);
 r=await task('potion','no_points');test('insufficient betting points skips without purchase',r.done&&!r.running&&m.fixture('stats').potion===0);
 call('stop');m.fixture('reset');m.fixture('connection','sync');r=call('begin_exam');test('disconnect modal blocks opening',r.code==='unrelated_dialog'&&m.__flashliteConnectionV1()===2);call('stop');m.fixture('connection','online');m.fixture('reset');
 r=call('begin_market','dedup');var again=call('begin_market','dedup');test('duplicate request returns original result',r.phase===again.phase);
 m.fixture('manual_market');test('manual buying keeps confirmation dialog',m.fixture('stats').manualDialogs===1&&m.fixture('stats').market===0);call('stop');
 m.fixture('reset');call('begin_illusion');await sleep(170);call('step');m.fixture('close');await sleep(170);r=call('step');test('manual panel closure stops automation',!r.running&&!r.done);
 call('stop');m.fixture('reset','password');call('begin_market');for(var i=0;i<5;i++){await sleep(170);m.fixture('advance');call('step')}test('second-password gate not bypassed or retried',m.fixture('stats').market===0&&m.fixture('stats').originalBuy===1);call('stop');
 await fetch('/result',{method:'POST',body:JSON.stringify({passed:true,rows:rows})});console.log('FLASHLITE_ACCOUNT_TEST PASS');
}
run().catch(async function(e){var state;try{state=call('read')}catch(ignore){}await fetch('/result',{method:'POST',body:JSON.stringify({passed:false,error:String(e),state:state,rows:rows})});console.log('FLASHLITE_ACCOUNT_TEST FAIL')});
</script>'''
if '--exam-transition' in sys.argv:
 start=html.index(" var def=m.fixture('definition')");end=html.index(" await fetch('/result'",start)
 html=html[:start]+"""
 for(var mode of ['exam_transition_done','exam_transition_remaining']){
  call('stop');m.fixture('reset',mode);var r=call('begin_exam');
  for(var i=0;r.running&&i<38;i++){await sleep(170);m.fixture('advance');r=call('step');}
  var c=m.fixture('stats');
  test(mode+' finishes after both page animations',r.done);
  test(mode+' no switch ignored during animation',c.ignoredSwitch===0&&c.teamSwitch===1&&c.singleSwitch===1);
  test(mode+' no sweep or reset during animation',c.earlyAction===0);
  test(mode+' original reset and sweep counts',c.reset===(mode==='exam_transition_done'?0:1)&&c.team===(mode==='exam_transition_done'?0:1)&&c.single===(mode==='exam_transition_done'?0:1)&&c.cancel===0);
 }
 """+html[end:]
if '--quiz-state' in sys.argv:
 start=html.index(" var def=m.fixture('definition')");end=html.index(" await fetch('/result'",start)
 html=html[:start]+"""
 for(var mode of ['quiz_claimed','quiz_reward','quiz_last','quiz_available']){
  call('stop');m.fixture('reset',mode);var r=call('begin_quiz');
  for(var i=0;r.running&&i<30;i++){await sleep(170);m.fixture('advance');r=call('step');if(r.phase==='quiz_answer')r=call('answer_0');}
  var c=m.fixture('tasks');test(mode+' completes and closes',r.done);
  test(mode+' answers only current server questions',c.answers===(mode==='quiz_available'?2:mode==='quiz_last'?1:0));
  test(mode+' claims only an unclaimed reward',c.quizRewards===(mode==='quiz_claimed'?0:1));
 }
 """+html[end:]
if '--extra' in sys.argv:
 start=html.index(" var def=m.fixture('definition')");end=html.index(" await fetch('/result'",start)
 html=html[:start]+"""
 var r=await task('survival'),c=m.fixture('tasks');test('survival two rounds reach cap and claim before reset',r.done&&c.battles===8&&c.claims===2&&c.resets===1);test('each battle original ready and auto handlers',c.ready===8&&c.auto===8);
 r=await task('team');c=m.fixture('tasks');test('team entry confirmation and reward acknowledgement',r.done&&c.battles===1&&c.claims===1);
 r=await task('strong');c=m.fixture('tasks');test('strong reward and score panels closed',r.done&&c.battles===1&&c.claims===1);
 r=await task('rank');test('rank count decrement acknowledged',r.done&&m.fixture('tasks').battles===1);
 call('stop');m.fixture('reset');r=call('begin_quiz');var n=0;while(r.running&&n++<40){await sleep(170);m.fixture('advance');r=call('step');if(r.phase==='quiz_answer'){test('question and choices come directly from game',r.info.options.length===4);r=call('answer_0');}}c=m.fixture('tasks');test('quiz answers, claims and exits',r.done&&c.answers===2&&c.quizRewards===1);
 r=await task('wanted');test('built-in wanted AI completes with its own confirmation',r.done&&m.fixture('tasks').wanted===1);
 r=await task('traveling');test('traveling uses exact original discounted price',r.done&&m.fixture('stats').market===1&&r.price===72);
 r=await task('traveling','wrong_item');test('traveling never buys other items',r.done&&m.fixture('stats').market===0);
 """+html[end:]
if '--wanted' in sys.argv:
 start=html.index(" var def=m.fixture('definition')");end=html.index(" await fetch('/result'",start)
 html=html[:start]+"""
 var r=await task('wanted'),c=m.fixture('tasks');test('ordinary wanted run finishes with retained available entries',r.done&&c.wanted===1&&c.wantedStarts===1);
 for(var mode of ['wanted_done','wanted_empty','wanted_finished']){
  r=await task('wanted',mode);c=m.fixture('tasks');test(mode+' completes without starting AI or confirmation',r.done&&r.exhausted&&c.wantedStarts===0&&c.wanted===0);
 }
 r=await task('wanted','wanted_received');c=m.fixture('tasks');test('zero quota still finishes already accepted task',r.done&&c.wanted===1&&c.wantedStarts===1);
 call('stop');m.fixture('reset','wanted_claimable');r=call('begin_wanted');await sleep(170);r=call('step');test('pending reward is never silently skipped at zero quota',!r.done&&r.info.claimable===1&&m.fixture('tasks').wantedStarts===1);call('stop');
 r=await task('wanted','wanted_unknown');test('unknown task state is not marked complete',!r.done&&!r.running&&r.info.unknown===1&&m.fixture('tasks').wantedStarts===0);
 r=await task('wanted','wanted_done');r=await task('potion');test('already completed wanted does not block next queued task',r.done&&m.fixture('stats').potion===1);
 """+html[end:]
if '--home-wish' in sys.argv:
 start=html.index(" var def=m.fixture('definition')");end=html.index(" await fetch('/result'",start)
 html=html[:start]+"""
 for(var mode of ['home_wish_limit','home_stale_wish','home_wish_after_water','home_wish_error','home_wish_bad_reply']){
  call('stop');m.fixture('reset',mode);var r=call('begin_home');
  for(var i=0;r.running&&i<25;i++){await sleep(170);m.fixture('advance');r=call('step');}
  var c=m.fixture('home_stats');test(mode+' finishes without blocking queue',r.done&&!r.running);
  test(mode+' never sends a second wish',c.wishes===1);
  if(mode==='home_wish_limit'||mode==='home_wish_error'||mode==='home_wish_bad_reply')test(mode+' no false reward or watering',r.info.coupons===0&&c.waters===0);
  else test(mode+' one confirmed coupon award',r.info.coupons===10&&c.waters===(mode==='home_wish_after_water'?1:0));
  if(mode==='home_wish_limit'){
   r=call('begin_guild');for(var j=0;r.running&&j<60;j++){await sleep(170);m.fixture('advance');r=call('step');}
   test('daily limit still permits home exit and guild donation',r.done&&m.fixture('home_stats').leaves===1&&m.fixture('guild_stats').money===2700000);
  }
 }
 call('stop');m.fixture('reset','home_wish_late');r=call('begin_home');
 for(var i=0;r.running&&r.phase!=='home_wish_wait'&&i<15;i++){await sleep(170);m.fixture('advance');r=call('step');}
 test('pending wish started once before stop',r.phase==='home_wish_wait'&&m.fixture('home_stats').wishes===1);
 var queries=m.fixture('home_stats').queries;call('stop');
 for(var i=0;i<4;i++){m.fixture('advance');await sleep(170);r=call('step');}
 test('stopped run ignores delayed reply and sends no followup',!r.running&&!r.done&&m.fixture('home_stats').queries===queries&&m.fixture('home_stats').waters===0);
 """+html[end:]
if '--home-wish-timeout' in sys.argv:
 start=html.index(" var def=m.fixture('definition')");end=html.index(" await fetch('/result'",start)
 html=html[:start]+"""
 call('stop');m.fixture('reset','home_wish_silent');var r=call('begin_home');
 for(var i=0;r.running&&i<85;i++){await sleep(170);m.fixture('advance');r=call('step');}
 test('lost wish reply ends with explicit uncertainty',r.done&&r.info.wishUnconfirmed&&r.info.coupons===0);
 test('lost reply never resends or waters',m.fixture('home_stats').wishes===1&&m.fixture('home_stats').waters===0);
 """+html[end:]
if '--home' in sys.argv:
 start=html.index(" var def=m.fixture('definition')");end=html.index(" await fetch('/result'",start)
 html=html[:start]+"""
 var r=await task('home','home_normal'),c=m.fixture('home_stats');test('eligible ninjas greeted once and tree watered',r.done&&c.greetings===1&&c.waters===1&&c.wishes===0&&r.info.greeted===2);
 r=await task('home','home_mature');c=m.fixture('home_stats');test('mature tree claims coupons before watering',r.done&&c.wishes===1&&c.coupons===10&&c.waters===1&&c.order.join(',')==='coupon,water');
 r=await task('home','home_water_mature');c=m.fixture('home_stats');test('watering to maturity then claims coupons',r.done&&c.order.join(',')==='water,coupon'&&c.coupons===10);
 r=await task('home','home_done');c=m.fixture('home_stats');test('completed daily skips all mutations',r.done&&c.greetings===0&&c.waters===0&&c.wishes===0);
 r=await task('home','home_no_coupon');c=m.fixture('home_stats');test('missing coupon option never chooses another reward',!r.done&&!r.running&&c.wishes===0&&c.waters===0);
 r=await task('home','home_water_error');c=m.fixture('home_stats');test('failed watering stops without retry',!r.done&&!r.running&&c.waters===1&&c.wishes===0);
 r=await task('home','home_stale_wish');c=m.fixture('home_stats');test('stale post-claim state completes without duplicate claim',r.done&&c.wishes===1&&c.waters===0);
 call('stop');m.fixture('reset','home_done');r=call('begin_home');await sleep(170);m.fixture('advance');await sleep(170);m.fixture('advance');r=call('step');call('stop');for(var i=0;i<3;i++){m.fixture('advance');await sleep(170);r=call('step')}c=m.fixture('home_stats');test('stop detaches pending command and never advances',!r.running&&c.queries===0&&c.greetings===0&&c.waters===0);
 """+html[end:]
if '--guild' in sys.argv:
 start=html.index(" var def=m.fixture('definition')");end=html.index(" await fetch('/result'",start)
 html=html[:start]+"""
 var r=await task('guild','guild_normal'),c=m.fixture('guild_stats');test('sufficient contribution uses both spins without donating',r.done&&c.donationQueries===0&&c.money===0&&c.starts===2&&c.claims===2);
 r=await task('guild','guild_after_free');c=m.fixture('guild_stats');test('when next paid spin is short donate once after free spin then resume',r.done&&c.money===2700000&&c.gold===0&&c.order.join(',')==='spin,claim,donate,spin,claim');
 r=await task('guild_full','guild_high_cap');c=m.fixture('guild_stats');test('full mode follows current guild limit before spinning',r.done&&c.money===3600000&&c.order.join(',')==='donate,spin,claim');
 r=await task('guild_full','guild_partial');c=m.fixture('guild_stats');test('only tops up today to 2700000',r.done&&c.money===2100000&&c.donations===1&&c.starts===2&&c.claims===2);
 r=await task('guild','guild_done');c=m.fixture('guild_stats');test('already completed daily sends no donation or spins',r.done&&c.money===0&&c.starts===0);
 r=await task('guild_full','guild_poor_money');c=m.fixture('guild_stats');test('insufficient copper skips donation but uses available spin',r.done&&c.money===0&&c.gold===0&&c.starts===1&&c.claims===1);
 r=await task('guild','guild_poor_contribution');c=m.fixture('guild_stats');test('insufficient contribution never spins or buys attempts',r.done&&r.info.guildPending&&c.starts===0&&c.money===0);
 r=await task('guild','guild_none');c=m.fixture('guild_stats');test('no guild skips all commands',r.done&&c.donationQueries===0&&c.queries===0&&c.money===0);
 r=await task('guild_full','guild_donation_error');c=m.fixture('guild_stats');test('failed donation never retried or starts wheel',!r.done&&!r.running&&c.donations===1&&c.starts===0);
 r=await task('guild_full','guild_stale_donation');c=m.fixture('guild_stats');test('unconfirmed donated total never retried',!r.done&&c.donations===1&&c.starts===0);
 r=await task('guild','guild_spin_error');c=m.fixture('guild_stats');test('uncertain spin never repeated or claimed',!r.done&&c.starts===1&&c.claims===0);
 r=await task('guild','guild_stale_spin');c=m.fixture('guild_stats');test('unchanged remaining count stops next spin',!r.done&&c.starts===1&&c.claims===1);
 """+html[end:]
if '--transitions' in sys.argv:
 start=html.index(" var def=m.fixture('definition')");end=html.index(" await fetch('/result'",start)
 html=html[:start]+"""
 var r=await task('home','home_normal');test('home daily completes',r.done);
 r=call('begin_guild_full');for(var i=0;r.running&&i<90;i++){await sleep(170);m.fixture('advance');r=call('step');}
 var c=m.fixture('home_stats');test('guild leaves home once and waits for scene arrival',r.done&&c.leaves===1&&c.cleanups===1&&c.guildEntries===1&&c.order.slice(-3).join(',')==='leave,cleanup,guild');
 test('guild donation after home exit',m.fixture('guild_stats').money===2700000);
 call('stop');m.fixture('reset','guild_home_exit_error');m.fixture('home_scene');r=call('begin_guild');for(var i=0;r.running&&i<15;i++){await sleep(170);m.fixture('advance');r=call('step')}
 test('failed home exit never enters guild or donates',!r.done&&!r.running&&m.fixture('home_stats').guildEntries===0&&m.fixture('guild_stats').money===0);
 for(var mode of ['exam_existing_done','exam_existing_running','']){
  r=await task('exam',mode);c=m.fixture('stats');test('exam resumes after '+mode,r.done&&c.team===1&&c.reset===1&&c.single===1&&c.cancel===0&&c.sweepConfirm===(mode?2:1));
 }
 """+html[end:]
if '--purchases' in sys.argv:
 start=html.index(" var def=m.fixture('definition')");end=html.index(" await fetch('/result'",start)
 html=html[:start]+"""
 var r,c;
 for(var mode of ['','online_done','online_wait','online_error','online_stale','online_unknown']){
  r=await task('online',mode);c=m.fixture('online_stats');
  if(mode==='online_error'||mode==='online_stale')test(mode+' no repeated claim',!r.done&&!r.running&&c.claims===1);
  else if(mode==='online_unknown')test('unknown gift state never claims',!r.done&&!r.running&&c.claims===0);
  else test('online gifts '+mode,r.done&&c.claims===(mode?0:2));
 }
 r=await task('market','copper_mixed');c=m.fixture('balance');test('black market buys copper bundle and coupon potion',r.done&&r.copperPurchases===1&&r.potionPurchases===1&&m.fixture('stats').market===2&&c.money===9985000&&c.coupons===80);
 r=await task('market','copper_poor');test('poor copper balance skipped',r.done&&m.fixture('stats').market===0);
 r=await task('traveling','copper_mixed');test('traveling never expands to copper or non-potion',r.done&&m.fixture('stats').market===0);
 r=await task('market','no_coupons');test('coupon shortage never uses gold',r.done&&m.fixture('stats').market===0);
 call('stop');m.fixture('reset');m.fixture('modal');r=call('begin_exam');test('unrelated dialog never acknowledged',r.code==='unrelated_dialog');
 """+html[end:]
if '--sealed' in sys.argv:
 start=html.index(" var def=m.fixture('definition')");end=html.index(" await fetch('/result'",start)
 html=html[:start]+"""
 for(var mode of ['sealed_limit','sealed_none']){
  var r=await task('sealed',mode);test(mode+' never moves or fights',r.done&&r.exhausted&&m.fixture('sealed_stats').moves===0&&m.fixture('tasks').battles===0);
 }
 for(var mode of ['','sealed_old_limit','sealed_spoof']){
  call('stop');m.fixture('reset',mode);r=call('begin_sealed');await sleep(170);r=call('step');
  test('discovery is read only '+mode,r.phase==='sealed_ready'&&!r.sealedActionSent&&m.fixture('sealed_stats').moves===0);
  r=call('sealed_fight');
  test('accepted dispatch is explicitly marked '+mode,r.sealedActionSent===true);
  for(var i=0;r.running&&i<35;i++){await sleep(170);m.fixture('advance');r=call('step');}
  test('original path, confirmation and battle complete '+mode,r.done&&r.battles===1&&m.fixture('sealed_stats').moves===1&&m.fixture('tasks').battles===1);
 }
 call('stop');m.fixture('reset');r=call('begin_sealed');await sleep(170);r=call('step');m.fixture('sealed_remove');r=call('sealed_fight');
 test('disappeared NPC reports no dispatch so reservation can be refunded',!r.running&&!r.done&&r.sealedActionSent===false&&m.fixture('sealed_stats').moves===0);
 """+html[end:]
if '--team-hours' in sys.argv:
 start=html.index(" var def=m.fixture('definition')");end=html.index(" await fetch('/result'",start)
 html=html[:start]+"""
 async function finish(r){for(var i=0;r.running&&i<50;i++){await sleep(170);m.fixture('advance');r=call('step');}return r;}
 var r=await task('team','team_closed'),c=m.fixture('tasks');
 test('closed period skips without opening, entry or spending attempts',r.done&&r.exhausted&&!r.running&&r.info.open===false&&c.teamOpens===0&&c.teamEntries===0&&m.fixture('team_remaining').remaining===5);
 r=await finish(call('begin_strong'));test('closed team releases task lock for following strong dungeon',r.done&&r.task==='strong'&&m.fixture('tasks').battles===1);
 call('stop');m.fixture('reset','team_open_ignored');r=call('begin_team');m.fixture('team_closed');await sleep(170);r=call('step');
 test('activity closes while opening: skip instead of waiting forever',r.done&&r.exhausted&&m.fixture('tasks').teamEntries===0);
 call('stop');m.fixture('reset');call('begin_team');await sleep(170);r=call('step');test('open panel is ready',r.phase==='ready');
 m.fixture('team_closed');await sleep(170);r=call('step');test('activity closes before entry: no new battle',r.done&&r.exhausted&&m.fixture('tasks').teamEntries===0);
 call('stop');m.fixture('reset','team_unknown');r=call('begin_team');test('unloaded activity state is not mistaken for closed',r.running&&!r.done&&r.blockedBy==='waiting_team_availability'&&m.fixture('tasks').teamOpens===0);
 m.fixture('team_closed');await sleep(170);r=call('step');test('unloaded then closed skips',r.done&&r.exhausted);
 call('stop');m.fixture('reset','team_unknown');r=call('begin_team');m.fixture('team_open');r=await finish(r);c=m.fixture('tasks');test('unloaded then open completes original battle and rewards',r.done&&!r.exhausted&&c.teamOpens===1&&c.teamEntries===1&&c.battles===1&&c.claims===1);
 call('stop');m.fixture('reset');r=call('begin_team');for(var i=0;m.fixture('tasks').ready===0&&i<10;i++){await sleep(170);m.fixture('advance');r=call('step');}
 m.fixture('team_closed');r=await finish(r);test('closing hours do not abandon battle settlement or rewards',r.done&&!r.exhausted&&m.fixture('tasks').claims===1);
 r=call('begin_team');test('next round after closing is skipped',r.done&&r.exhausted&&m.fixture('tasks').teamEntries===1);
 """+html[end:]
if '--task-lease' in sys.argv or '--bridge-lease' in sys.argv:
 start=html.index(" var def=m.fixture('definition')");end=html.index(" await fetch('/result'",start)
 first='team' if '--task-lease' in sys.argv else 'potion'
 second='strong' if '--task-lease' in sys.argv else 'team'
 html=html[:start]+"""
 m.fixture('reset','team_open_ignored');var r=call('begin_FIRST');test('first task running',r.running&&r.code==='ok');
 r=call('begin_SECOND');test('fresh task is not stolen by another start',r.code==='already_running');
 m.fixture('close');await sleep(10500);r=call('read');test('read expires an abandoned task without pretending completion',!r.running&&!r.done&&r.message.indexOf('10')>=0);
 m.fixture('team_closed');r=call('begin_SECOND');test('next task can begin without already_running',r.code==='ok'&&r.task==='SECOND');
 for(var i=0;r.running&&i<40;i++){await sleep(170);m.fixture('advance');r=call('step');}
 test('next task completes normally after interrupted session',r.done);call('stop');
 """.replace('FIRST',first).replace('SECOND',second)+html[end:]
if '--battle-options' in sys.argv:
 start=html.index(" var def=m.fixture('definition')");end=html.index(" await fetch('/result'",start)
 html=html[:start]+"""
 var r=await task('rank');test('rank finishes using one original quick button and confirmed count',r.done&&m.fixture('tasks').quick===1&&m.fixture('tasks').battles===1);
 for(var mode of ['quick_disabled','quick_hidden','quick_watch','quick_wrong_type']){
  r=await task('rank',mode);test(mode+' does not force quick finish',r.done&&m.fixture('tasks').quick===0);
 }
 r=await task('rank','quick_ignored');test('quick request is not repeated when response is delayed',r.done&&m.fixture('tasks').quick===1);
 r=await task('strong','strong_poor');test('insufficient strength skips before challenge',r.done&&r.exhausted&&r.info.strength===19&&r.info.requiredStrength===20&&m.fixture('tasks').battles===0);
 r=await task('strong','strong_exact');test('exactly sufficient strength proceeds and never quick-skips strong',r.done&&!r.exhausted&&m.fixture('tasks').battles===1&&m.fixture('tasks').quick===0);
 r=call('begin_strong');for(var i=0;r.running&&i<5;i++){await sleep(170);r=call('step');}
 test('next strong round skips after stamina is consumed',r.done&&r.exhausted&&m.fixture('tasks').battles===1);
 call('stop');m.fixture('reset','strong_unknown');r=call('begin_strong');for(var i=0;i<3;i++){await sleep(170);r=call('step');}
 test('missing strength data never sends a challenge',r.running&&!r.done&&r.blockedBy==='waiting_strong_strength'&&m.fixture('tasks').battles===0);call('stop');
 """+html[end:]
if '--spacetime' in sys.argv:
 start=html.index(" var def=m.fixture('definition')");end=html.index(" await fetch('/result'",start)
 html=html[:start]+"""
 var r=await task('spacetime');test('spacetime selects lowest-power original rival and confirms settlement',r.done&&!r.exhausted&&m.fixture('spacetime_stats').rank===20&&m.fixture('spacetime_stats').challenges===1&&m.fixture('spacetime_stats').closes===1&&m.fixture('tasks').quick===1);
 for(var mode of ['spacetime_closed','spacetime_empty','spacetime_no_rivals','spacetime_disabled']){
  r=await task('spacetime',mode);test(mode+' skips without challenge',r.done&&r.exhausted&&m.fixture('spacetime_stats').challenges===0);
 }
 r=await task('spacetime','spacetime_loss');test('defeat still counts a confirmed attempt without retry',r.done&&!r.exhausted&&m.fixture('spacetime_stats').challenges===1);
 call('stop');m.fixture('reset','spacetime_loading');r=call('begin_spacetime');for(var i=0;i<3;i++){await sleep(170);r=call('step');}test('unloaded rivals are not mistaken for no targets',r.running&&!r.done&&r.blockedBy==='waiting_spacetime_data');call('stop');
 m.fixture('reset','spacetime_stale');r=call('begin_spacetime');for(var i=0;i<14;i++){await sleep(170);m.fixture('advance');r=call('step');}test('no false success or extra challenge before count acknowledgement',r.running&&!r.done&&r.blockedBy==='waiting_spacetime_attempt_update'&&m.fixture('spacetime_stats').challenges===1);call('stop');
 """+html[end:]
if '--spacetime-confirm' in sys.argv:
 start=html.index(" var def=m.fixture('definition')");end=html.index(" await fetch('/result'",start)
 html=html[:start]+"""
 var r=await task('spacetime','spacetime_confirm'),c=m.fixture('spacetime_stats');
 test('formatted confirm uses original button once and never cancel',r.done&&c.confirms===1&&c.cancels===0&&c.challenges===1&&m.fixture('tasks').quick===1);
 for(var mode of ['spacetime_confirm_unknown','spacetime_confirm_disabled']){
  call('stop');m.fixture('reset',mode);r=call('begin_spacetime');for(var i=0;i<6;i++){await sleep(170);m.fixture('advance');r=call('step');}
  c=m.fixture('spacetime_stats');test(mode+' never confirms, cancels or sends a challenge',r.running&&!r.done&&c.confirms===0&&c.cancels===0&&c.challenges===0);
  test(mode+' reports a real wait reason',mode==='spacetime_confirm_unknown'?r.blockedBy.indexOf('unhandled_modal:')===0:r.blockedBy.indexOf('disabled:')===0);call('stop');
 }
 r=await task('spacetime');test('no-warning flow still completes normally',r.done&&m.fixture('spacetime_stats').challenges===1);
 """+html[end:]
if '--connection' in sys.argv:
 start=html.index(" var def=m.fixture('definition')");end=html.index(" await fetch('/result'",start)
 html=html[:start]+"""
 for(var row of [['online',1],['unknown',0],['closed',0],['offline',2],['manual',3],['similar',3],['wrong_name',1],['hidden',1],['server_down',3],['mixed',3],['sync',2],['sync_hidden',1],['sync_similar',1],['sync_mixed',3]]){
  m.fixture('connection',row[0]);test('connection '+row[0],m.__flashliteConnectionV1()===row[1]);
 }
 m.fixture('connection','online');m.fixture('reset');for(var arg of [['village_scene','0'],['announcement',''],['preflight_box','layer']]){try{m.fixture(arg[0],arg[1]);}catch(e){throw Error(arg[0]+' '+e);}}
 var cleaned=call('party_13');test('login checks layered dialogs before map ready',cleaned.preflightClosed.length>=2 && !cleaned.done);
 cleaned=call('party_13');test('login clears chained dialog without approval',m.fixture('preflight_stats').approved===0 && cleaned.code==='prepare_pending');
 m.fixture('village_scene','2015002');cleaned=call('party_13');test('login requires ready scene',cleaned.code==='ok'&&cleaned.done);
 m.fixture('announcement');cleaned=call('party_13');test('closes nonmodal activity announcement',cleaned.preflightClosed.some(x=>x.type.indexOf('OAEntryView')>=0));
 m.fixture('connection','manual');test('login preserves manual authentication',call('party_13').code==='manual_login_required');
 m.fixture('connection','sync');test('login delegates sync errors to host',call('party_13').code==='target_reconnecting');
 m.fixture('connection','sync');var blocked=call('begin_home');test('sync error retained for reconnect on task start',blocked.code==='unrelated_dialog'&&m.__flashliteConnectionV1()===2);call('stop');
 m.fixture('connection','sync');blocked=call('party_12');test('sync error retained on task finish',blocked.code==='unrelated_dialog'&&m.__flashliteConnectionV1()===2);call('stop');
 m.fixture('connection','online');m.fixture('preflight_box','purchase');var clean=call('party_12');test('finish closes stale popup without payment',clean.code==='ok'&&clean.done&&m.fixture('preflight_stats').approved===0);
 var active=call('begin_market');clean=call('party_12');test('finish cannot steal active task',active.running&&clean.code==='finish_busy');call('stop');
 m.fixture('reset','ge_local');var war=call('begin_guild_war');for(var i=0;i<5&&war.running;i++){await sleep(170);m.fixture('advance');war=call('step');}m.fixture('group_battle');clean=call('party_12');test('finish preserves admitted war even during its battle',clean.code==='ok'&&clean.done);call('stop');m.fixture('reset');
 call('stop');m.fixture('connection','online');var initial=call('begin_market');var after=m.__flashliteConnectionV1();var status=call('read');test('connection probe does not stop or advance daily tasks',after===1&&status.running&&status.phase===initial.phase);call('stop');
 """+html[end:]
if '--connection-host' in sys.argv:
 start=html.index(" var def=m.fixture('definition')");end=html.index(" await fetch('/result'",start)
 html=html[:start]+"""
 var visits=Number(sessionStorage.getItem('connectionVisits')||0);sessionStorage.setItem('connectionVisits',visits+1);
 if(visits===0){sessionStorage.setItem('originalEntry',location.href);m.fixture('connection','offline');await sleep(20000);throw new Error('host failed to reload explicit disconnect');}
 test('same account reloaded exactly once',visits===1);
 test('original server URL and query preserved',location.href===sessionStorage.getItem('originalEntry'));
 m.fixture('connection','online');await sleep(4000);
 test('recovered connection bridge online',m.__flashliteConnectionV1()===1);
 """+html[end:]
 if '--sync-host' in sys.argv:html=html.replace("m.fixture('connection','offline');await sleep(20000)","m.fixture('connection','sync');await sleep(20000)")
if '--survival-rewards' in sys.argv:
 start=html.index(" var def=m.fixture('definition')");end=html.index(" await fetch('/result'",start)
 html=html[:start]+"""
 var r=await task('survival'),c=m.fixture('tasks');
 test('two full rounds, eight fights, two rewards, one reset',r.done&&c.battles===8&&c.claims===2&&c.resets===1&&c.rewardClosed===2);
 r=await task('survival','survival_delayed_popup');c=m.fixture('tasks');
 test('delayed reward popup acknowledged before survival completes',r.done&&c.claims===1&&c.rewardPopups===1&&c.rewardClosed===1);
 r=call('begin_team');test('next task starts after delayed reward cleanup',r.code==='ok'&&r.task==='team'&&r.running);call('stop');
 r=await task('survival','survival_empty_rewards');c=m.fixture('tasks');
 test('empty rewards do not require nonexistent popup',r.done&&c.claims===1&&c.rewardPopups===0);
 call('stop');m.fixture('reset','survival_missing_popup');r=call('begin_survival');
 for(var i=0;i<10;i++){await sleep(170);m.fixture('advance');r=call('step');}
 c=m.fixture('tasks');test('model acknowledgement alone is not completion for nonempty rewards',r.running&&!r.done&&r.blockedBy==='waiting_survival_reward_popup'&&c.claims===1&&c.resets===0);call('stop');
 m.fixture('reset');m.fixture('modal');r=call('begin_team');
 test('blocked task reports current task and actual dialog instead of stale success',r.code==='unrelated_dialog'&&r.task==='team'&&!r.done&&!r.running&&!!r.info.blockingDialog.type&&r.message.indexOf('弹窗')>=0);
 r=call('begin_exam');test('other daily bridge also describes blocking dialog',r.code==='unrelated_dialog'&&r.task==='exam'&&!r.done&&!!r.info.blockingDialog.type);
 """+html[end:]
if '--wanted-tail' in sys.argv or '--wanted-tail-guards' in sys.argv:
 start=html.index(" var def=m.fixture('definition')");end=html.index(" await fetch('/result'",start)
 html=html[:start]+"""
 var r,c;
 if(MAIN){
 for(var mode of ['wanted_tail','wanted_tail_sync','wanted_tail_reward']){
  r=await task('wanted',mode);c=m.fixture('tasks');
  test(mode+' resumes accepted last task exactly once and completes',r.done&&r.exhausted&&c.wantedStarts===2&&c.wanted===2&&r.info.received===0&&r.info.claimable===0);
  if(mode==='wanted_tail_reward'){
   test('final reward handler ran',c.wantedRewardClosed===true);
   r=call('begin_home');test('home can start after wanted and reward panels close',r.code==='ok'&&r.task==='home'&&r.running);call('stop');
  }
 }
 r=await task('wanted','wanted_tail_repeat');c=m.fixture('tasks');
 test('second stop is not retried or marked complete',!r.done&&!r.running&&c.wantedStarts===2&&r.info.received===1);
 r=await task('wanted','wanted_partial_stop');c=m.fixture('tasks');
 test('ordinary interruption before final quota is not auto-restarted',!r.done&&!r.running&&c.wantedStarts===1);
 }
 if(GUARDS){
 call('stop');m.fixture('reset','wanted_tail');r=call('begin_wanted');
 for(var i=0;i<15&&r.blockedBy!=='waiting_wanted_final_sync';i++){await sleep(170);m.fixture('advance');r=call('step');}
 test('final state synchronization was reached',r.blockedBy==='waiting_wanted_final_sync');call('stop');
 for(var i=0;i<10;i++){await sleep(170);m.fixture('advance');r=call('step');}
 test('stop during recovery never starts another AI',!r.running&&m.fixture('tasks').wantedStarts===1);
 call('stop');m.fixture('reset','wanted_tail_modal');r=call('begin_wanted');
 for(var i=0;i<16;i++){await sleep(170);m.fixture('advance');r=call('step');}
 test('unrelated modal blocks recovery without confirmation',r.running&&!r.done&&m.fixture('tasks').wantedStarts===1&&r.blockedBy.indexOf('unhandled_modal:')===0);call('stop');
 for(var mode of ['wanted_done','wanted_empty','wanted_finished']){r=await task('wanted',mode);test(mode+' still skips without starting AI',r.done&&m.fixture('tasks').wantedStarts===0);}
 r=await task('wanted','wanted_received');test('already accepted zero-quota task still runs',r.done&&m.fixture('tasks').wantedStarts===1);
 r=await task('spacetime','spacetime_new_rank');c=m.fixture('spacetime_stats');
 test('delayed nonmodal new-rank notification is confirmed before completion',r.done&&c.rankNotices===1&&c.rankNoticeClosed===1&&c.challenges===1);
 call('stop');m.fixture('reset','spacetime_new_rank_disabled');r=call('begin_spacetime');
 for(var i=0;i<22;i++){await sleep(170);m.fixture('advance');r=call('step');}
 c=m.fixture('spacetime_stats');test('disabled new-rank OK is not forced or falsely completed',r.running&&!r.done&&c.rankNotices===1&&c.rankNoticeClosed===0);call('stop');
 }
 """.replace('MAIN','true' if '--wanted-tail' in sys.argv else 'false').replace('GUARDS','true' if '--wanted-tail-guards' in sys.argv else 'false')+html[end:]
reports=[];progress=[];requests=[]
if any(flag in sys.argv for flag in ('--exam-deferred','--home-notices','--sealed-world')):
 start=html.index(" var def=m.fixture('definition')");end=html.index(" await fetch('/result'",start)
 cases={
 '--exam-deferred':"""
 call('stop');m.fixture('reset','exam_defer');var r=call('begin_exam'),sawUnack=false;
 for(var i=0;r.running&&!r.sweepRunning&&i<60;i++){await sleep(170);m.fixture('advance');r=call('step');if(r.phase==='exam_sweeping'&&!r.sweepRunning)sawUnack=true;}
 test('start click alone does not publish sweepRunning',sawUnack);
 test('server running sweep is eligible for background',r.sweepRunning&&r.running&&!r.done);
 call('stop');test('detach never cancels game sweep',m.fixture('stats').cancel===0);
 r=call('begin_exam');await sleep(170);r=call('step');test('returning account resumes existing sweep',r.sweepRunning&&r.phase==='exam_existing_sweep');
 m.fixture('finish_sweep');for(var i=0;r.running&&i<35;i++){await sleep(170);m.fixture('advance');r=call('step');}
 var c=m.fixture('stats');test('return confirms completion and closes panels',r.done&&c.sweepConfirm===1);
 test('no duplicated reset sweep or cancel',c.reset===1&&c.single===1&&c.team===1&&c.cancel===0);
 """,
 '--home-notices':"""
 var r=await task('home','home_notices'),c=m.fixture('home_stats');
 test('greeting notices are closed before watering',r.done&&c.greetings===1&&c.notices===2&&c.waters===1);
 r=await task('guild','guild_done');test('following task not blocked by greeting notification',r.code==='ok');
 call('stop');m.fixture('reset','home_unknown_notice');r=call('begin_home');
 for(var i=0;i<16;i++){await sleep(170);m.fixture('advance');r=call('step');}
 c=m.fixture('home_stats');test('unrelated modal still blocks and is not clicked',r.running&&r.blockedBy.indexOf('home_modal:')===0&&c.waters===0&&c.notices===0);call('stop');
 """,
 '--sealed-world':(out/'sealed-priority-check.js').read_text('utf8')}
 html=html[:start]+next(body for flag,body in cases.items() if flag in sys.argv)+html[end:]
resource_cases={
 '--resource-free':"""
 for(var kind of ['ninja','beast','scroll']){
  var r=await task('resource_'+kind,''),c=m.fixture('resource_stats');
  test(kind+' free eligible draws only, excludes finite exhausted/no free/cooldown',r.done&&c.stats.draws===(kind==='ninja'?2:1));
 }
 var r=await task('resource_ninja','resource_missing_free');test('missing free field never draws',r.done&&m.fixture('resource_stats').stats.draws===0);
 r=await task('resource_ninja','resource_load');test('load original card rules before drawing',r.done&&m.fixture('resource_stats').stats.draws===2);
 for(var mode of ['','resource_cave_wait','resource_cave_missing']){
  r=await task('resource_cave',mode);var c=m.fixture('resource_stats');
  test('cave free guard '+mode,c.stats.explores===(mode?0:1)&&(mode==='resource_cave_missing'?!r.done:r.done));
 }
 """,
 '--resource-forge':"""
 for(var kind of [1,2,3,4]){
  var r=await task('resource_forge_'+kind,''),c=m.fixture('resource_stats');test('selected normal forge '+kind,r.done&&c.stats.forges===1&&c.stats.forgeType===kind);
 }
 for(var mode of ['resource_locked','resource_forge_wait','resource_forge_poor','resource_forge_bad_cost']){
  var r=await task('resource_forge_4',mode),c=m.fixture('resource_stats');test('forge cost/cooldown guard '+mode,c.stats.forges===0&&(mode==='resource_forge_bad_cost'?!r.done:r.done));
 }
 """,
 '--resource-mine':"""
 for(var mode of ['','resource_mine_none','resource_mine_changed']){
  var r=await task('resource_mine',mode),c=m.fixture('resource_stats'),h=m.fixture('home_stats');
  test('only mature mines harvested '+mode,r.done&&c.stats.gathers===(mode==='resource_mine_none'?0:2));
  test('restart original formation only '+mode,c.stats.digs===(mode==='resource_mine_none'?1:2));
  test('home exited once after harvesting '+mode,h.leaves===1&&h.cleanups===1);
 }
 """,
 '--resource-guards':"""
 call('stop');m.fixture('reset');var r=call('begin_resource_ninja');m.fixture('advance');m.fixture('advance');
 test('callback alone cannot submit a draw',m.fixture('resource_stats').stats.draws===0);
 call('stop');for(var i=0;i<4;i++){m.fixture('advance');r=call('step');}
 test('cancel prevents followup mutation',!r.running&&m.fixture('resource_stats').stats.draws===0);
 call('stop');m.fixture('reset','resource_foreign_reply');r=call('begin_resource_ninja');m.fixture('advance');m.fixture('advance');r=call('step');
 test('foreign or stale response not accepted',r.running&&r.blockedBy==='waiting_resource_reply'&&m.fixture('resource_stats').stats.draws===0);call('stop');
 var r=await task('resource_ninja','resource_error');test('server error stops without draw',!r.done&&!r.running&&m.fixture('resource_stats').stats.draws===0);
 call('stop');m.fixture('reset');m.fixture('modal');r=call('begin_resource_forge_4');test('unknown modal not touched',r.code==='unrelated_dialog'&&m.fixture('resource_stats').requests.length===0);m.fixture('close');
 call('stop');m.fixture('reset','resource_silent');r=call('begin_resource_ninja');var other=call('begin_home');test('cannot overlap another daily task',other.code==='already_running');
 call('stop');r=call('begin_home');test('stopped resource task releases daily channel',r.code==='ok');call('stop');
 """}
for flag,body in resource_cases.items():
 if flag in sys.argv:
  start=html.index(" var def=m.fixture('definition')");end=html.index(" await fetch('/result'",start)
  html=html[:start]+body+html[end:]
for mode in ('team-boss-proof','escort-robbery','seven-check','activity-recovery','market-sage-escort','worship-three','escort-safe','activity-rewards','potion-readiness','task-board-watch','task-board-wrap','helper-account-controls','helper-tab-village','task-preflight','task-gift','world-activities','guild-events','practice-study','group-activities','mine-retry','arena-rank','arena-first','arena','arena-retry','arena-guards','arena-completed','market-small-bundle','market-readiness','sealed-priority','timed-activities','timed-guards','worship-survivors','worship-fallback','worship-field','worship-restart','worship','worship-guards','signin','signin-timeout'):
 if '--'+mode in sys.argv:
  start=html.index(" var def=m.fixture('definition')");end=html.index(" await fetch('/result'",start)
  html=html[:start]+(out/(mode+'-check.js')).read_text('utf8')+html[end:]
for mode in ('sage-field-hold','ninja-props'):
 if '--'+mode in sys.argv:
  start=html.index(" var def=m.fixture('definition')");end=html.index(" await fetch('/result'",start)
  html=html[:start]+(out/(mode+'-check.js')).read_text('utf8')+html[end:]
import itertools
fixture_lock=threading.Lock()
worship_modes=itertools.cycle(("worship","worship_field"))
arena_suites=("remixA","remixB") if remix_arena else ("coverageLoss","coverageGuard") if coverage_arena else ("splitA","splitB") if split_arena else ("rotate","guards")
arena_first_modes=itertools.cycle(arena_suites)
class Handler(BaseHTTPRequestHandler):
 def log_message(self,*args):pass
 def do_GET(self):
  requests.append(self.headers.get("Host","")+self.path)
  if self.path.startswith('/test'):
   self.send_response(302);self.send_header('Location','http://game.huoying.qq.com/main.html?sFrom=website&zone_id=310&connectionFixture=1' if '--connection-host' in sys.argv else 'http://game.huoying.qq.com:%d/origin'%server.server_port);self.end_headers();return
  if self.path.startswith(('/origin','/main.html?')):
   page=html.replace('PORT',str(server.server_port))
   if '--arena-first' in sys.argv:
    with fixture_lock:
     page=page.replace('ARENA_FIRST_SUITE',next(arena_first_modes))
   if '--worship-three' in sys.argv:
    with fixture_lock:
     name=next(worship_modes);page=page.replace('WORSHIP_TEST_MODE',name)
   data=page.encode();mime='text/html'
  elif self.path=='/fixture.swf':data=((out/'LoaderProbe.swf') if '--loader-diagnostic' in sys.argv else src).read_bytes();mime='application/x-shockwave-flash'
  elif self.path=='/inner.swf':data=src.read_bytes();mime='application/x-shockwave-flash'
  else:self.send_error(404);return
  self.send_response(200);self.send_header('Content-Type',mime);self.send_header('Content-Length',str(len(data)));self.end_headers();self.wfile.write(data)
 def do_POST(self):
  row=json.loads(self.rfile.read(min(100000,int(self.headers['Content-Length']))));(progress if self.path=='/progress' else reports).append(row);self.send_response(200);self.end_headers();self.wfile.write(b'OK')
server=ThreadingHTTPServer(('127.0.0.1',80 if '--connection-host' in sys.argv else 0),Handler);threading.Thread(target=server.serve_forever,daemon=True).start()
group=str(time.time_ns())[:19];profile=Path(os.environ['LOCALAPPDATA'])/('FlashLiteSharedPreviewTests-'+group)
for i in range(2):
 p=profile/'profiles'/(str(i+1)*32);p.mkdir(parents=True);(p/'profile.ini').write_text('[Profile]\nName=native-daily-fixture\n',encoding='utf8');(p/'preferences.ini').write_text('[Player]\nAllMapBackgrounds=0\nWorldBackground=0\nBattleBackground=0\nSpeedPercent=100\n',encoding='utf8')
candidate=Path(sys.argv[sys.argv.index('--executable')+1]) if '--executable' in sys.argv else root/'build/FlashLite-native-daily-ready.exe'
exe=root/'FlashLite.native-daily-check.exe';assert not exe.exists();shutil.copy2(candidate,exe)
si=subprocess.STARTUPINFO();si.dwFlags=subprocess.STARTF_USESHOWWINDOW;si.wShowWindow=0
process=None;failure=None
try:
 process=subprocess.Popen([str(exe),'--isolated-test','--test-group='+group,'--shell-test=http://127.0.0.1:%d/test?fixture=daily'%server.server_port,'--disable-background-timer-throttling','--no-proxy-server','--host-resolver-rules=MAP game.huoying.qq.com 127.0.0.1, MAP res.huoying.qq.com 127.0.0.1'],cwd=root,startupinfo=si)
 process.wait(timeout=90)
 assert process.returncode==0,('exit',process.returncode)
 assert len(reports)==2 and all(r.get('passed') for r in reports),reports
 if '--arena-first' in sys.argv:
  assert {r['rows'][0]['name'] for r in reports}=={'arena first '+s for s in arena_suites},reports
except Exception as e:failure=repr(e)
finally:
 if process and process.poll() is None:
  sys.path.append(str(Path(sys.base_prefix)/'Lib/site-packages'));import psutil
  for child in psutil.Process(process.pid).children(recursive=True):
   try:child.terminate()
   except psutil.NoSuchProcess:pass
  process.terminate();process.wait(timeout=5)
 server.shutdown()
 for attempt in range(20):
  try:exe.unlink();break
  except PermissionError:time.sleep(.2)
result=dict(passed=failure is None,failure=failure,reports=reports,progress=progress,requests=requests,profile=str(profile))
if split_arena or coverage_arena or remix_arena:
 (out/('arena-remix-verification.json' if remix_arena else 'arena-coverage-verification.json' if coverage_arena else 'arena-split-verification.json')).write_text(json.dumps(result,indent=2),encoding='utf8')
 sys.argv.remove('--arena-first')
for name in ('activity-rewards','potion-readiness','task-board-watch','task-board-wrap','helper-account-controls','helper-tab-village','task-preflight','task-gift','world-activities','guild-events','practice-study','group-activities','mine-retry','arena-rank','arena-first','arena','arena-retry','arena-guards','arena-completed','market-small-bundle','market-readiness','sealed-priority','timed-activities','timed-guards','worship-survivors','worship-fallback','worship-field','worship-restart','worship','worship-guards','signin','signin-timeout','home-wish','home-wish-timeout','exam-transition','quiz-state','exam-deferred','home-notices','sealed-world','resource-free','resource-forge','resource-mine','resource-guards'):
 if '--'+name in sys.argv:(out/(name+'-verification.json')).write_text(json.dumps(result,indent=2),encoding='utf8')
if '--wanted-tail' in sys.argv:(out/'wanted-tail-verification.json').write_text(json.dumps(result,indent=2),encoding='utf8')
if '--wanted-tail-guards' in sys.argv:(out/'wanted-tail-guards-verification.json').write_text(json.dumps(result,indent=2),encoding='utf8')
if '--survival-rewards' in sys.argv:(out/'survival-rewards-verification.json').write_text(json.dumps(result,indent=2),encoding='utf8')
(out/('connection-host-verification.json' if '--connection-host' in sys.argv else 'connection-verification.json' if '--connection' in sys.argv else 'spacetime-confirm-verification.json' if '--spacetime-confirm' in sys.argv else 'battle-options-verification.json' if '--battle-options' in sys.argv else 'spacetime-verification.json' if '--spacetime' in sys.argv else 'team-hours-verification.json' if '--team-hours' in sys.argv else 'task-lease-verification.json' if '--task-lease' in sys.argv else 'bridge-lease-verification.json' if '--bridge-lease' in sys.argv else 'sealed-verification.json' if '--sealed' in sys.argv else 'purchases-verification.json' if '--purchases' in sys.argv else 'transitions-verification.json' if '--transitions' in sys.argv else 'wanted-verification.json' if '--wanted' in sys.argv else 'guild-verification.json' if '--guild' in sys.argv else 'home-verification.json' if '--home' in sys.argv else 'extra-verification.json' if '--extra' in sys.argv else 'verification.json')).write_text(json.dumps(result,indent=2),encoding='utf8')
print(json.dumps(dict(passed=result['passed'],failure=failure,reports=[{'passed':r.get('passed'),'error':r.get('error'),'checks':len(r.get('rows',[])),'state':r.get('state')} for r in reports]),ensure_ascii=False));sys.exit(1 if failure else 0)
