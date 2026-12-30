const fs=require('fs'),vm=require('vm'),assert=require('assert');
const source=fs.readFileSync(__dirname+'/GameTasks.as','utf8');
function extract(name){
 let start=source.indexOf('private static function '+name+'('),open=source.indexOf('{',start),depth=1,end=open+1;
 assert(start>=0);for(;depth;end++){if(source[end]==='{')depth++;if(source[end]==='}')depth--;}
 return source.slice(start,end).replace('private static function','function')
  .replace(/:(Boolean|String|Number|int|void|Object|Array|Class)\b(?!\s*\()/g,'').replace(/ as Array/g,'')
  .replace(/for each\(var (\w+) in ([^)]+)\)/g,'for(var $1 of $2)');
}
function fixture(){
 const f={now:1000,catBetEnabled:true,catBetPending:false,catBetConfirmed:false,catBetChecked:false,catBetId:0,catBetCost:0,catBetName:'',catBetNote:'',catBetStatus:'unchecked',catBetWaitAt:0,catBetSentAt:0,
  balance:200000,readInfo:{},phase:'opening',signups:0,entries:0,votes:[],confirmOwner:null,
  timedPreview:false,timedSeen:false,catSignupSent:-1,CAT_ENTRY:'entry',CAT_REWARD:'reward',
  int:Number,Date:class {get time(){return f.now;}},MouseEvent:class {static CLICK='click';},
  cls(name){
   if(name==='base.ApplicationData')return {singleton:{selfInfo:{money:f.balance}}};
   if(name==='cfgData.CFGDataLibs')return {getRowData:(key,id)=>f.noCfg?null:{name:'忍者'+id}};
   if(name==='cfgData.CFGDataEnum')return {ENUM_KnowledgeTestNpcCFG:1};throw Error(name);
  },
  go(p){f.phase=p;},timedPhase(p){f.phase=p;},stop(note){f.stopped=note;},complete(note){f.completed=note;},
  confirmKnown(){if(!f.hideConfirm)f.confirmOwner={};},catMainPanel:()=>null,
  find(name){return name==='entry'?{}:null;},read:()=>f.a,
 };
 f.rsp={state:1,voteNpcId:0,npcDataAry:[{npcId:1,voteNum:1},{npcId:2,voteNum:5},{npcId:3,voteNum:2},{npcId:4,voteNum:0}]};
 f.buttons=f.rsp.npcDataAry.map(x=>({enabled:true,mouseEnabled:true,visible:false,dispatchEvent(){f.votes.push(x.npcId);}}));
 f.a=[{mouseEnabled:true,dispatchEvent(){if(f.rsp.state===1){f.signups++;f.rsp.state=3;}else f.entries++;}},f.rsp,{signIn:{}},f.buttons,11000001,100000];
 vm.createContext(f);vm.runInContext(['catBetInfo','catBetSkip','catBetWait','catBet','catBetDecision','catStep'].map(extract).join('\n'),f);return f;
}
const f=fixture();f.a[3]=null;f.catStep();assert.equal(f.signups,0);assert.equal(f.entries,0);assert.equal(f.readInfo.betStatus,'waiting');
f.rsp.state=3;f.a[3]=f.buttons;f.now+=500;f.catStep();assert.deepEqual(f.votes,[2]);assert.equal(f.entries,0);
f.catStep();assert(f.catBetConfirmed);assert.equal(f.readInfo.betStatus,'submitted');assert.equal(f.entries,0);
f.rsp.voteNpcId=2;f.catStep();assert.equal(f.entries,1);assert.equal(f.readInfo.betStatus,'confirmed');f.catStep();assert.equal(f.entries,1);assert.deepEqual(f.votes,[2]);assert.equal(f.readInfo.betStatus,'confirmed');
const slow=fixture();slow.rsp.state=3;slow.a[3]=null;slow.catStep();slow.now+=9999;slow.catStep();assert.equal(slow.entries,0);slow.now++;slow.catStep();assert.equal(slow.entries,1);assert.equal(slow.readInfo.betStatus,'skipped');assert(slow.readInfo.betNote.includes('10 秒'));
const late=fixture();late.rsp.state=3;late.buttons.forEach(b=>b.enabled=false);late.catStep();assert.equal(late.entries,0);late.buttons.forEach(b=>b.enabled=true);late.now+=500;late.catStep();assert.deepEqual(late.votes,[2]);
const config=fixture();config.a[4]=0;config.catStep();assert.equal(config.signups,0);config.a[4]=11000001;config.catStep();assert.deepEqual(config.votes,[2]);
for(const kind of ['balance','price','currency','off','existing']){
 const x=fixture();x.rsp.state=3;if(kind==='balance')x.balance=1;if(kind==='price')x.a[5]=100001;if(kind==='currency')x.a[4]=11300003;if(kind==='off')x.catBetEnabled=false;if(kind==='existing')x.rsp.voteNpcId=4;
 x.catStep();assert.equal(x.votes.length,0);assert.equal(x.entries,1);assert(x.readInfo.betNote.length);
}
const uncertain=fixture();uncertain.catStep();uncertain.catStep();uncertain.now+=15000;uncertain.catStep();assert(uncertain.stopped);assert.deepEqual(uncertain.votes,[2]);assert.equal(uncertain.entries,0);assert.equal(uncertain.readInfo.betStatus,'unconfirmed');
console.log('PASS: delayed vote data, state-3 entry gate, background controls, bounded wait, fee guards, confirmation receipt and no duplicate votes');
