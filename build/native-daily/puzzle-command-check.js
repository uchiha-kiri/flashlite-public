// Exercise the production command state machine without starting a game.
const fs=require('fs'), vm=require('vm'), assert=require('assert');
const source=fs.readFileSync(__dirname+'/GameTasks.as','utf8');
function body(name){
 const start=source.indexOf('private static function '+name+'(');
 assert(start>=0,name);const open=source.indexOf('{',start);let depth=1,end=open+1;
 for(;depth;end++){if(source[end]==='{')depth++;if(source[end]==='}')depth--;}
 return source.slice(start,end).replace('private static function','function')
  .replace(/:(Boolean|void|Class|int|Array|Object|String|Number|ReferenceError)\b/g,'').replace(/:\*/g,'')
  .replace(/for each\(var (\w+) in ([^)]+)\)/g,'for(var $1 of ($2||[]))');
}
function fixture(){
 const s={phase:'idle',entered:Date.now(),groupReady:false,groupFailed:false,
  groupCmd:null,puzzleQueryRetries:0,puzzleLevel:0,puzzleClaims:{},puzzleLaunches:{},
  puzzleToken:'token',puzzleFinished:true,readInfo:{},weekendSent:{},
  JIGSAW:'game.',calls:[],notes:[],awards:[],queries:0,opens:0,cleared:0,loaded:true,pageReady:true,
  ReferenceError,Date:class extends Date {get time(){return this.getTime();}},
  ExternalInterface:{call:()=> 'finished|25'},
  clearPuzzle(){s.cleared++;},
  cls(name){assert(['game.NinjaJigsawQueryCommand','game.NinjaJigsawRecieveCommand'].includes(name));
   if(!s.loaded||s.missingClaim&&name.endsWith('RecieveCommand'))throw new ReferenceError('missing_definition:'+name);
   return function(level){this.kind=name;this.difficulty=level;this.ecode=0;};},
  groupRelease(){s.groupCmd=null;s.groupReady=false;},
  weekendChild(){return s.pageReady?{}:null;},
  groupRequest(cmd,next){s.groupCmd=cmd;s.phase=next;s.groupReady=false;s.entered=Date.now();s.calls.push(cmd);},
  weekendPending(note,error=false){s.notes.push({note,error});s.phase='weekend_query';},
  weekendOnce(key){if(s.weekendSent[key]){s.weekendPending('duplicate',true);return false;}return s.weekendSent[key]=true;},
  weekendReward(kind,items,detail){s.awards.push({kind,items,detail});},
  weekendQuery(){s.queries++;s.phase='weekend_query';},
  command(name,id){assert.equal(id,800034);s.opens++;if(s.openFails)throw new Error('fixture load error');},go(phase){s.phase=phase;s.entered=Date.now();},
 };
 vm.createContext(s);vm.runInContext(['puzzleCommandsReady','openPuzzleModule','puzzleLoadingStep','queryPuzzle','puzzleStateStep','pollPuzzle'].map(body).join('\n'),s);
 s.reply=(states)=>{s.groupCmd.list=states.map((state,difficulty)=>({difficulty,state})).reverse();s.groupReady=true;s.puzzleStateStep();};
 return s;
}
const s=fixture();s.queryPuzzle();s.reply([1,0,0]);
for(let level=0;level<3;level++){
 assert.equal(s.phase,'week_jigsaw_claim');assert.equal(s.groupCmd.difficulty,level);
 assert(s.groupCmd.kind.endsWith('NinjaJigsawRecieveCommand'));
 s.groupCmd.items=[{id:11100002,num:5}];s.groupReady=true;s.puzzleStateStep();
 assert.equal(s.phase,'week_jigsaw');assert(s.groupCmd.kind.endsWith('NinjaJigsawQueryCommand'));
 s.reply([0,1,2].map(i=>i<=level?2:0));assert.equal(s.awards.length,level+1);
 if(level<2){
  assert.equal(s.phase,'week_puzzle_open');assert.equal(s.puzzleLevel,level+1);
  s.puzzleLaunches[level+1]=true;s.pollPuzzle(); // The real mini-game completion callback.
  assert.equal(s.phase,'week_jigsaw');s.reply([0,1,2].map(i=>i<=level?2:i===level+1?1:0));
 }
}
assert.equal(s.queries,1);assert.equal(s.opens,2);assert.equal(s.cleared,2);
assert.equal(s.calls.filter(c=>c.kind.endsWith('RecieveCommand')).length,3);
const timeout=fixture();timeout.queryPuzzle();
for(let i=0;i<3;i++){timeout.entered=Date.now()-11000;timeout.puzzleStateStep();}
assert.equal(timeout.calls.length,3);assert.equal(timeout.notes.length,1);
assert(timeout.notes[0].error);
const claim=fixture();claim.queryPuzzle();claim.reply([1,2,2]);
claim.entered=Date.now()-11000;claim.puzzleStateStep();
assert.equal(claim.calls.filter(c=>c.kind.endsWith('RecieveCommand')).length,1);
assert.equal(claim.awards.length,0);assert(claim.notes[0].error);
const malformed=fixture();malformed.queryPuzzle();malformed.reply([2]);
assert.equal(malformed.opens,0);assert.equal(malformed.awards.length,0);assert(malformed.notes[0].error);
const failed=fixture();failed.queryPuzzle();failed.groupCmd.ecode=7;failed.groupReady=true;failed.puzzleStateStep();
assert(failed.notes[0].note.includes('7'));assert.equal(failed.opens,0);
const pending=fixture();pending.queryPuzzle();pending.reply([1,2,2]);
pending.groupReady=true;pending.puzzleStateStep();pending.reply([1,2,2]);
assert.equal(pending.calls.filter(c=>c.kind.endsWith('RecieveCommand')).length,1);
assert.equal(pending.awards.length,0);
const cold=fixture();cold.loaded=false;cold.pageReady=false;cold.openPuzzleModule();
assert.equal(cold.phase,'week_puzzle_loading');assert.equal(cold.opens,1);
for(let i=0;i<5;i++)cold.puzzleLoadingStep();
assert.equal(cold.calls.length,0);assert.equal(cold.opens,1);assert.equal(cold.blocked,'waiting_puzzle_module');
cold.loaded=true;cold.puzzleLoadingStep();assert.equal(cold.calls.length,0);assert.equal(cold.blocked,'waiting_puzzle_page');
cold.pageReady=true;cold.puzzleLoadingStep();assert.equal(cold.phase,'week_jigsaw');
cold.reply([1,2,2]);assert.equal(cold.phase,'week_jigsaw_claim');
const lazy=fixture();lazy.loaded=false;lazy.queryPuzzle();assert.equal(lazy.phase,'week_puzzle_loading');assert.equal(lazy.calls.length,0);
const partial=fixture();partial.missingClaim=true;partial.queryPuzzle();assert.equal(partial.phase,'week_puzzle_loading');assert.equal(partial.calls.length,0);
for(const ready of [false,true]){
 const slow=fixture();slow.loaded=ready;slow.pageReady=false;slow.openPuzzleModule();slow.entered=Date.now()-45001;slow.puzzleLoadingStep();
 assert.equal(slow.calls.length,0);assert.equal(slow.notes.length,1);assert(slow.notes[0].error);assert.equal(slow.phase,'weekend_query');
}
const broken=fixture();broken.openFails=true;broken.openPuzzleModule();assert.equal(broken.calls.length,0);assert(broken.notes[0].error);
console.log('PASS: puzzle cold/partial/delayed/failed loading, command lifecycle, three levels, rewards, retries and no duplicate claims');
