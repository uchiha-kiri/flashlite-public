
 // Only ordinary arena formations. The match and reward handlers live in GameTasks.
 internal final class ArenaRotation {
  public static const FINISHED:String="竞技场首胜已核对完成，原阵容已确认";
  private var expected:String;
  private var journal:SharedObject;
  private var original:Array;
  // When the server returns only the bench in storageNinjas, a generic
  // detail query cannot prove a first win. Re-read those units off the field.
  private var checkingBench:Array;
  private var captainInStorage:Boolean=true;
  public var anchorNote:String="";
  public function get confirmingBench():Boolean{return checkingBench!=null&&!restoring;}
  public function get completion():String{
   var msg:String=skipped?"可用忍者已核对，另有 "+skipped+" 名受限，原阵容已确认":FINISHED;
   if(!captainInStorage&&!confirmed[captainId])msg=(skipped?msg:"可轮换忍者已核对，原阵容已确认")+"，带队首胜未返回";
   return msg;
  }
  // These are the last complete bench snapshot. Never treat the generic
  // formation records (which default to false) as evidence of a win.
  public var untried:Array=[],tried:Array=[],fixed:Array=[],unavailable:Array=[];
  private var lastWin:Boolean=false;
  private var tailFamily:String="";
  private var pendingPair:String="";
  private var losses:Object={};
  private var lastLoss:Object={};
  private var lossSerial:int=0;
  // Swapping the last two cells is still the same lineup. Keep loss history
  // per rotation, keyed by stable ninja ID, not by a changing bench position.
  private static function pairKey(a:Object,b:Object):String {
   var x:uint=a.id,y:uint=b?b.id:0;
   return x<y?x+"/"+y:y+"/"+x;
  }
  public function recordResult(won:Boolean):void {
   if(!pendingPair)return;
   lastWin=won;
   if(!won){
    losses[pendingPair]=++lossSerial;
    // Among equally tried candidates, rotate back to those waiting longest.
    for(var id:String in selected)lastLoss[id]=lossSerial;
   }
   pendingPair="";
  }
  private var unverifiedWins:int=0;
  private static function label(n:Object):String {
   return n.cfg.name+("title" in n.cfg&&n.cfg.title?String(n.cfg.title):"");
  }
  private static function restriction(n:Object):String {
   if(n.forbbidenFlag)return "禁用";
   if(n.hireLeftCd>0)return "雇佣";
   if(n.tryOutLeftCd>0)return "试用";
   if(n.isOtherPlayer)return "借用";
   if(n.recurited===false)return "未招募";
   return "占位未确认";
  }
  private var previous:int=-1;
  private var attempts:Object={};
  // In the ordinary Arena, true draws the red first-win opportunity badge.
  // Keep confirmed awards only for this run. A new run reads the fresh roster.
  private var confirmed:Object={};
  private var selected:Object={};
  private var captainId:uint=0;
  public var review:String="";
  public function credit(ids:Object):String {
   var list:Array=[];
   for each(var id:* in ids)if(selected[uint(id)]&&!confirmed[uint(id)]){
    confirmed[uint(id)]=true;
    list.push(selected[uint(id)]);
   }
   return list.join("、");
  }
  private function due(n:Object):Boolean {
   return n.arenaWinFlag===true&&!confirmed[n.id];
  }
  private var identity:String;
  public var target:Array;
  public var restoring:Boolean=false;
  public var reason:String="";
  public var remaining:int;
  public var names:String="";
  public var skipped:int=0;
  public var recovery:Boolean=false;

  private static function profile(u:Object):String {
   if(!u||!u.uin||!u.svrId)throw new Error("无法确认竞技场角色身份");
   return uint(u.uin)+"_"+uint(u.svrId)+"_"+uint(u.role);
  }
  public function ArenaRotation(u:Object,unused:Array=null) {
   identity=profile(u);
   journal=SharedObject.getLocal("FlashLiteArenaV1_"+identity);
  }
  public function checkOwner(u:Object):void {
   if(profile(u)!=identity)throw new Error("竞技场角色已切换，未操作阵容");
  }
  private static function snapshot(arr:Object):Array {
   var result:Array=[],used:Object={},locations:Object={};
   for each(var a:Object in arr){
    if(!a||!('sequence' in a)||!('location' in a)||a.sequence<0||a.location<0||a.location>8||
       used[a.sequence]||locations[a.location])throw new Error("无法确认竞技场站位");
    used[a.sequence]=locations[a.location]=true;
    var row:Object={sequence:uint(a.sequence),location:int(a.location)};
    if("order" in a&&a.order!=null&&a.order!==""&&Number(a.order)==int(a.order))row.order=int(a.order);
    result.push(row);
   }
   if(!used[0]||result.length>4)throw new Error("未确认普通竞技场主角站位");
   return result;
  }
  // TroopView binds arranges[].order to the action label. Location is just
  // a cell in the 3x3 grid. Do not infer action order from the storage array.
  private static function ordered(team:Array):Array {
   if(team.length<2||team.length>4)throw new Error("请先上阵带队忍者和主角，第 3、4 手可留空");
   var result:Array=team.concat();
   result.sortOn("order",Array.NUMERIC);
   var base:int=int(result[0].order);
   for(var i:int=0;i<result.length;i++)
    if((base!=0&&base!=1)||!("order" in result[i])||result[i].order!==base+i)
     throw new Error("竞技场出手顺序未确认，请重新打开普通竞技场");
   if(!result[0].sequence||result[1].sequence!=0)
    throw new Error("请让带队忍者第 1 个行动、主角第 2 个行动（当前主角第 "+heroTurn(result)+" 个行动）");
   return result;
  }
  private static function heroTurn(team:Array):int {
   for(var i:int=0;i<team.length;i++)if(team[i].sequence==0)return i+1;
   return 0;
  }
  private static function signature(arr:Object):String {
   var s:Array=[];for each(var a:Object in arr)s.push(a.sequence+":"+a.location);
   return s.sort().join(",");
  }
  private function persist(data:Object):void {
   journal.data.pending=data;
   if(journal.flush()!="flushed")throw new Error("竞技场原阵容保存失败，停止操作");
  }
  // A timeout may have happened either side of the server accepting a move.
  // Only recover a lineup we actually left. A manually edited team takes precedence.
  public function beforeMove(arr:Object,move:Object):void {
   var now:String=signature(snapshot(arr)),next:Array=[];
   if(!original||now!=expected)throw new Error("竞技场阵容已由其他操作更改，保留当前阵容");
   for each(var a:Object in arr)if(a.sequence!=move.sequence)next.push(a);
   if(move.kind=="add")next.push(move);
   var after:String=signature(next);
   persist({team:original,before:now,after:after});
   expected=after;
  }
  // GameTasks calls this only after the last arrangement reply has been checked.
  public function cancelPlan(m:Object):Boolean {
   var saved:Object=journal.data.pending;
   if(!original||!saved||!m||m.m_tabIdx!=0||!m.formation||!m.formation.arranges)return false;
   if(signature(snapshot(saved.team))!=signature(original)||saved.after!=expected||
      signature(snapshot(m.formation.arranges))!=expected)return false;
   recovery=false;
   restore("已停止首胜轮换");
   return true;
  }
  public function clear():void {
   if(journal.data.pending)persist(null);
  }
  private static function family(n:Object):String {
   return n.cfg.ninjaSeries>0?"s"+n.cfg.ninjaSeries:"n"+String(n.cfg.name).split(/[\[【（(]/)[0];
  }
  private static function allowed(n:Object):Boolean {
   return n.sequence>0&&!n.forbbidenFlag&&!(n.hireLeftCd>0)&&!(n.tryOutLeftCd>0)&&
    !n.isOtherPlayer&&n.recurited!==false&&n.cfg.occupyWidth>0&&n.cfg.occupyHeight>0;
  }
  // 3x3 footprint. A wide ninja may share neither of its cells with another member.
  private static function cells(n:Object,loc:int):int {
   var x:int=loc%3,y:int=int(loc/3),w:int=n.cfg.occupyWidth,h:int=n.cfg.occupyHeight,mask:int=0;
   if(w<1||h<1||x+w>3||y+h>3)return 0;
   for(var r:int=0;r<h;r++)for(var c:int=0;c<w;c++)mask|=1<<(loc+3*r+c);
   return mask;
  }
  // Untried combinations come first. When all compatible lineups have
  // lost, recycle the least recently defeated one rather than repeating it.
  private function consider(best:Object,a:Object,b:Object,spots:Array,rank:int):Boolean {
   var key:String=pairKey(a,b),lost:int=int(losses[key]);
   if(lost>best.lost||lost==best.lost&&rank<=best.rank)return false;
   best.team=b?[a,b]:[a];best.slots=spots;best.rank=rank;best.lost=lost;
   return lost==0;
  }
  private function pairs(best:Object,left:Array,right:Array,spots:Array,rank:int):void {
   if(best.lost==0&&best.rank>=rank)return;
   for each(var a:Object in left)if(a.third){
    for each(var b:Object in right)if(b.fourth&&a.n.id!=b.n.id&&a.kind!=b.kind&&!(a.third&b.fourth)){
     var swap:Boolean=(a.hold==4||b.hold==3)&&a.fourth&&b.third&&!(a.fourth&b.third);
     if(consider(best,swap?b.n:a.n,swap?a.n:b.n,spots,rank))return;
    }
   }
  }
  private static function byPriority(a:Object,b:Object):Number {
   return a.tries-b.tries||a.recent-b.recent||a.preference-b.preference||a.n.sequence-b.n.sequence;
  }
  public function restore(note:String):void {
   if(!original)throw new Error(note);
   reason=note;restoring=true;target=original;
  }
  // Locations are row-major, not action numbers. Try open cells behind
  // the two anchors first. Only the returned posQueue can authorize a match.
  private static const CELLS:Array=[2,5,8,1,4,7,0,3,6];
  private function placements(occupied:int):Array {
   if(original.length==4)return [[original[2].location,original[3].location]];
   var list:Array=[],i:int,j:int,hero:int=original[1].location;
   for(i=CELLS.indexOf(hero)+1;i<CELLS.length;i++)for(j=i+1;j<CELLS.length;j++){
    var a:int=CELLS[i],b:int=CELLS[j];
    if(occupied&((1<<a)|(1<<b)))continue;
    // Keep an existing third seat. Otherwise prefer the back column, and
    // leave a gap between the two companions when possible.
    var pref:int=(original.length==3&&a==original[2].location?100:0)
      +(a%3<hero%3?10:0)+(b%3<hero%3?10:0)+int(Math.abs(int(a/3)-int(b/3)));
    list.push([a,b,pref]);
   }
   // A three-person tail only needs one free cell after the two anchors.
   if(!list.length)for(i=CELLS.indexOf(hero)+1;i<CELLS.length;i++)
    if(!(occupied&(1<<CELLS[i])))list.push([CELLS[i],-1,0]);
   list.sort(function(left:Array,right:Array):Number{return right[2]-left[2];});
   return list;
  }
  private function choose(best:Object,candidates:Array,spots:Array,occupied:int,captainDue:Boolean):void {
   var marked:Array=[],spare:Array=[];
   for each(var item:Object in candidates){
    var n:Object=item.n;
    item.third=cells(n,spots[0]);item.fourth=spots[1]<0?0:cells(n,spots[1]);
    if(item.third&occupied)item.third=0;
    if(item.fourth&occupied)item.fourth=0;
    if(item.third||item.fourth)(due(n)?marked:spare).push(item);
   }
   pairs(best,marked,marked,spots,4);
   if(best.rank==4&&!best.lost)return;
   // When only versions of the same ninja remain, give each the third
   // action alone. An ordinary lone candidate can still take a filler.
   for each(item in marked){
    var rank:int=item.kind==tailFamily?3:1;
    if(consider(best,item.n,null,[item.third?spots[0]:spots[1]],rank))break;
   }
   pairs(best,marked,spare,spots,2);
   pairs(best,spare,marked,spots,2);
   if(!marked.length&&captainDue)pairs(best,spare,spare,spots,1);
  }
  public function plan(m:Object):void {
   if(target)return;
   review="";
   if(!m.storageNinjas||!m.storageNinjas.length||!m.formation_ninjas||!m.formation_ninjas.length)
    throw new Error("竞技场忍者列表未加载，未判断首胜");
   var current:Array=snapshot(m.formation.arranges),now:String=signature(current);
   if(!original){
    expected=now;
    var saved:Object=journal.data.pending;
    if(saved){
     if(saved.before!=now&&saved.after!=now){
      clear();
      throw new Error("上次中断后阵容已由其他操作更改，保留当前阵容，请核对后重试");
     }
     var previousTeam:Array=snapshot(saved.team);
     previousTeam=ordered(previousTeam);
     for(var locked:int=0;locked<2;locked++){
      var retained:Boolean=false;
      for each(var unit:Object in current)if(unit.sequence==previousTeam[locked].sequence&&unit.location==previousTeam[locked].location)retained=true;
      if(!retained)throw new Error("固定忍者已变动，未恢复旧阵容");
     }
     if(signature(previousTeam)!=now){
      original=previousTeam;recovery=true;restore("先恢复上次中断的竞技场阵容");return;
     }
     clear();
    }
    original=ordered(current);
   }
   if(now!=expected)throw new Error("竞技场阵容已由其他操作更改，保留当前阵容");
   var live:Array=ordered(current),i:int;
   for(i=0;i<2;i++)if(live[i].location!=original[i].location||live[i].sequence!=original[i].sequence)
    throw new Error("竞技场前两手已改变，未继续匹配");
   var roster:Object={},details:Object={},n:Object,a:Object;
   for each(n in m.storageNinjas){
    if(!n||!n.cfg||!("sequence" in n)||n.sequence<0||!(n.id>0)||roster[n.sequence])
     throw new Error("竞技场忍者资料不完整");
    roster[n.sequence]=n;
   }
   for each(n in m.formation_ninjas)if(n&&n.cfg&&"sequence" in n)details[n.sequence]=n;
   var pending:Array=[];
   captainInStorage=Boolean(roster[live[0].sequence]);
   for(i=0;i<live.length;i++){
    a=live[i];n=details[a.sequence];
    if(roster[a.sequence]){
     if(n&&n.id>0&&n.id!=roster[a.sequence].id)throw new Error("在阵忍者与竞技场仓库身份不一致，未操作");
    }else{
     if(!n||!(n.id>0))throw new Error("第 "+(i+1)+" 手在阵忍者资料未返回，请重新打开竞技场");
     if(i<2)roster[a.sequence]=n;
     else pending.push({sequence:a.sequence,id:n.id});
    }
   }
   var captain:Object=roster[original[0].sequence],hero:Object=roster[0];
   if(!allowed(captain)){restore("第一手带队忍者不可用");return;}
   captainId=uint(captain.id);
   var first:int=cells(captain,original[0].location),second:int=cells(hero,original[1].location);
   if(!first||!second||(first&second))throw new Error("前两手占位未确认");
   anchorNote="第 1 个行动 "+label(captain)+"（格 "+original[0].location+"），第 2 个行动 主角（格 "+original[1].location+"），原阵容 "+original.length+" 人";
   if(checkingBench){
    for each(a in checkingBench)if(!roster[a.sequence]||roster[a.sequence].id!=a.id){
     restore("轮换忍者回仓后未核对到首胜标记");return;
    }
    checkingBench=null;
   }
   if(pending.length){
    // Generic details can default to false. Only the bench proves badge status.
    checkingBench=pending;target=original.slice(0,2);names="回仓复核轮换忍者的首胜标记";return;
   }
   var occupied:int=first|second,candidates:Array=[],key:String,onlyFamily:String="",eligible:int=0;
   remaining=skipped=0;
   untried=[];tried=[];fixed=[];unavailable=[];
   for each(n in roster)if(n.sequence!=0){
    if(!allowed(n)){
     if(due(n)){skipped++;unavailable.push(label(n)+"（"+restriction(n)+"）");}
     continue;
    }
    if(n===captain&&!captainInStorage)continue;
    if(!(n.arenaWinFlag is Boolean))throw new Error("未读到竞技场首胜标记");
    if(due(n))remaining++;
    if(n===captain)continue;
    key=family(n);
    if(key==family(captain)||key==family(hero)){
     if(due(n))fixed.push(label(n));
     continue;
    }
    if(due(n)){
     (attempts[n.id]?tried:untried).push(label(n));
     if(!eligible)onlyFamily=key;
     else if(onlyFamily!=key)onlyFamily="";
     eligible++;
    }
    var hold:int=live.length>2&&live[2].sequence==n.sequence?3:live.length>3&&live[3].sequence==n.sequence?4:0;
    candidates.push({n:n,kind:key,tries:int(attempts[n.id]),recent:int(lastLoss[n.id]),
                     preference:hold?hold-3:2,hold:hold});
   }
   review="竞技场仓库复核 · 待首胜 "+(previous<0?"初次读取 "+remaining:previous+" → "+remaining);
   review+="，未尝试 "+untried.length+"，已战未获首胜 "+tried.length+"，固定同系 "+fixed.length+"，另有受限 "+skipped;
   if(!remaining){restore("");return;}
   if(fixed.length==remaining){
    restore("剩余 "+fixed.length+" 名与固定队员同系，已停止轮换："+fixed.slice(0,3).join("、"));return;
   }
   if(previous>=0){
    if(remaining<previous)unverifiedWins=0;
    else if(lastWin)unverifiedWins++;
    else review+="，败场重新搭配";
   }
   lastWin=false;previous=remaining;
   if(unverifiedWins>=5){
    restore("已有 5 场胜利未确认新增首胜，暂停匹配，未尝试 "+untried.length+" 名");return;
   }
   if(eligible>=2)tailFamily=onlyFamily;
   if(onlyFamily!=tailFamily)tailFamily="";
   candidates.sort(byPriority);
   var best:Object={team:null,slots:null,lost:int.MAX_VALUE,rank:0};
   for each(var option:Array in placements(occupied)){
    choose(best,candidates,option,occupied,captainInStorage&&due(captain));
    if(!best.lost&&best.rank==4)break;
   }
   var chosen:Array=best.team,slots:Array=best.slots;
   if(!chosen){restore("仍有 "+remaining+" 名未首胜，前两手之后缺少可用位置，请调整站位");return;}
   pendingPair=pairKey(chosen[0],chosen.length==2?chosen[1]:null);
   selected={};selected[captain.id]=label(captain);selected[hero.id]="主角";
   names=label(captain)+"、主角";
   target=[original[0],original[1]];
   for(i=0;i<chosen.length;i++){
    n=chosen[i];
    target.push({sequence:uint(n.sequence),location:slots[i]});
    selected[n.id]=label(n);
    names+="、"+selected[n.id]+(due(n)?"（待首胜）":"（补位）");
    if(due(n))attempts[n.id]=int(attempts[n.id])+1;
   }
  }
  public function verify(arr:Object):Boolean {
   var current:Array=snapshot(arr);
   if(!target||signature(target)!=signature(current)||signature(current)!=expected)
    throw new Error("竞技场目标阵容未确认");
   if(!restoring||!recovery){
    try{
     var actual:Array=ordered(current);
     for(var i:int=0;i<target.length;i++)if(actual[i].sequence!=target[i].sequence)
      throw new Error("竞技场实际出手顺序不符");
    }catch(mismatch:Error){
     if(restoring)throw mismatch;
     restore("补位后出手顺序不符，未匹配");return false;
    }
   }
   if(restoring)clear();
   return true;
  }
  public function rested():void {
   if(recovery){restoring=false;reason="";recovery=false;original=null;checkingBench=null;}
   target=null;
  }
 }
