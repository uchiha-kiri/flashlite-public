  private static const WORSHIP:String=P+"worship2.",WORSHIP_MAIN:String=WORSHIP+"view.main.MainView",WORSHIP_APPLY:String=WORSHIP+"view.apply.ApplyView",WORSHIP_CHOOSE:String=WORSHIP+"view.choose.ChooseView";
  private static var worshipCommand:Object,worshipReply:Boolean=false,worshipFailed:Boolean=false,worshipFinishEvent:String="",worshipFailEvent:String="";
  private static var worshipPreferred:Array=[],worshipLocations:Object={},worshipMatching:Boolean=false,worshipPending:Object,worshipRevived:int=0,worshipUi:Object,worshipEnding:Boolean=false,worshipEndSeen:Boolean=false;
  private static function releaseWorshipCommand():void {
   if(worshipCommand){worshipCommand.removeEventListener(worshipFinishEvent,onWorshipCommand);worshipCommand.removeEventListener(worshipFailEvent,onWorshipCommand);}
   worshipCommand=null;worshipReply=worshipFailed=false;
  }
  private static function onWorshipCommand(e:Event):void {
   if(!running||task!="worship"||e.currentTarget!==worshipCommand)return;
   worshipReply=true;worshipFailed=e.type==worshipFailEvent||Boolean(worshipCommand.errorCode)||Boolean(worshipCommand.ecode);
  }
  private static function requestWorship(cmd:Object,next:String,label:String):void {
   releaseWorshipCommand();worshipCommand=cmd;
   worshipFinishEvent=String(cls("com.tencent.morefun.framework.base.CommandEvent")["FINISH"]);worshipFailEvent=String(cls("com.tencent.morefun.framework.base.CommandEvent")["FAILD"]);
   cmd.addEventListener(worshipFinishEvent,onWorshipCommand);cmd.addEventListener(worshipFailEvent,onWorshipCommand);go(next);lastAction=label;cmd["call"]();
  }
  private static function cancelWorship():void {
   releaseWorshipCommand();
   // Only cancel a match that this run started. Never surrender a live fight.
   if(worshipMatching&&battle&&!battle.isFighting){
    var p:Object=find(WORSHIP_MAIN);if(p){var a:Array=read(p),b:Object=a[2];if(b&&b.enabled&&b.visible)b.dispatchEvent(new MouseEvent(MouseEvent.CLICK,true));}
   }
   worshipMatching=false;
  }
  private static function worshipQuery(next:String):void {
   var c:Class=cls(WORSHIP+"command.UpdateWorshipFormationInfoCommand");requestWorship(new c(),next,"读取斗祭存活忍者和阵容");
  }
  private static function worshipNinja(m:Object,seq:uint):Object {for each(var n:Object in m.packageNinjas)if(n.sequence==seq)return n;return null;}
  private static function worshipCompare(a:Object,b:Object):int {
   var ap:int=worshipPreferred.indexOf(uint(a.sequence)),bp:int=worshipPreferred.indexOf(uint(b.sequence));
   if(ap<0)ap=999;if(bp<0)bp=999;if(ap!=bp)return ap-bp;
   if(a.sequence==0)return -1;if(b.sequence==0)return 1;
   if(a.level!=b.level)return int(b.level)-int(a.level);
   return Number(a.sequence)<Number(b.sequence)?-1:1;
  }
  private static function worshipChoose(p:Object):void {
   var a:Array=read(p),m:Object=a[0],info:Object=m.chooseNinjaInfo;
   if(!info||!exposed(p)){blocked="waiting_worship_roster";return;}
   if(phase=="worship_signup"){blocked="waiting_worship_signup";return;}
   var candidates:Array=[],n:Object,exists:Boolean;
   for each(n in info.reserve_ninja_list)candidates.push(n);candidates.sort(worshipCompare);
   for each(n in candidates){
    if(info.carry_ninja_list.length>=info.max_ninja_count)break;
    exists=false;for each(var carried:Object in info.carry_ninja_list)if(carried.sequence==n.sequence)exists=true;
    if(exists||n.expeditionHasFight||n.isPackage||n.level<20||m.checkNinjaSeries(n))continue;
    // The original selection handler; never change eligibility or owned-ninja data.
    m.addCarryNinja(n);
   }
   if(info.carry_ninja_list.length!=info.max_ninja_count||!m.hasMajorNinja){stop("斗祭报名需要主角和足够的可用忍者，请先手动选择参战名单");return;}
   if(click(a[1],"确认斗祭参战名单（保留已有选择并补足）")){worshipUi=p;go("worship_signup");}
  }
  private static function worshipSlot(m:Object,n:Object):int {
   var occupied:Object={},a:Object,other:Object,row:int,col:int,h:int,w:int,r:int,c:int;
   for each(a in m.formation.arranges){
    other=worshipNinja(m,a.sequence);if(!other||!other.cfg)return -1;
    h=int(other.cfg.occupyHeight);w=int(other.cfg.occupyWidth);if(h<1||w<1||h>3||w>3)return -1;
    row=int(a.location/3);col=int(a.location)%3;
    for(r=0;r<h;r++)for(c=0;c<w;c++)occupied[(row+r)*3+col+c]=true;
   }
   h=int(n.cfg.occupyHeight);w=int(n.cfg.occupyWidth);if(h<1||w<1||h>3||w>3)return -1;
   var order:Array=[0,3,6,1,4,7,2,5,8];if(String(n.sequence) in worshipLocations)order.unshift(int(worshipLocations[String(n.sequence)]));
   for each(var slot:int in order){row=int(slot/3);col=slot%3;if(row+h>3||col+w>3)continue;var clear:Boolean=true;
    for(r=0;r<h;r++)for(c=0;c<w;c++)if(occupied[(row+r)*3+col+c])clear=false;
    if(clear)return slot;
   }return -1;
  }
  private static function worshipFormation(m:Object):Boolean {
   var n:Object,a:Object,c:Class,alive:int=0,choices:Array=[],arranged:Object={},revive:Object=null;
   for each(n in m.packageNinjas){if(n.detail&&n.detail.life>0)alive++;choices.push(n);}choices.sort(worshipCompare);
   if(!worshipPreferred.length)for each(a in m.formation.arranges){worshipPreferred.push(uint(a.sequence));worshipLocations[String(a.sequence)]=int(a.location);}
   // Prefer reviving a member of the original lineup; otherwise revive only to fill four seats.
   for each(n in choices)if(n.detail&&n.detail.life==0&&(worshipPreferred.indexOf(uint(n.sequence))>=0||alive<4)){revive=n;break;}
   var bag:Object=model("bag"),medicine:int=bag?int(bag.getTotalItemNumById(10200011)):0;
   readInfo.medicine=medicine;
   if(revive&&alive>0&&m.reviveTimes<m.maxRevive&&medicine>=40){
    worshipPending={kind:"revive",sequence:uint(revive.sequence),revives:uint(m.reviveTimes)};
    c=cls(WORSHIP+"command.ReLeftCommand");var cmd:Object=new c();cmd.ninja=revive;
    requestWorship(cmd,"worship_revive","使用已有 40 个复活药复活 "+(revive.sequence==0?"主角":String(revive.cfg.name)));return false;
   }
   c=cls("ninja.command.OperateFormationCommand");var formationType:int=int(cls("serverProto.formation.FormationType")["FORMATION_TYPE_WARWORSHIP2"]);
   for each(a in m.formation.arranges){
    n=worshipNinja(m,a.sequence);
    if(!n||!n.detail){stop("斗祭阵容中的忍者资料未加载，未调整阵容");return false;}
    if(n.detail.life<=0){
     worshipPending={kind:"remove",sequence:uint(a.sequence)};
     requestWorship(new c(1,uint(a.sequence),uint(a.location),formationType),"worship_arrange","将战败忍者移出斗祭阵容");return false;
    }arranged[String(a.sequence)]=true;
   }
   if(m.formation.arranges.length<Math.min(4,alive)){
    for each(n in choices)if(n.detail&&n.detail.life>0&&!arranged[String(n.sequence)]){
     var slot:int=worshipSlot(m,n);if(slot<0)continue;
     worshipPending={kind:"add",sequence:uint(n.sequence),location:slot};
     requestWorship(new c(0,uint(n.sequence),uint(slot),formationType),"worship_arrange","补上存活忍者 "+(n.sequence==0?"主角":String(n.cfg.name)));return false;
    }
    stop("斗祭剩余空位无法容纳可用忍者，请手动调整站位后重试");return false;
   }return alive>0;
  }
  private static function worshipStep():void {
   var m:Object=model("worship2"),p:Object=find(WORSHIP_MAIN),choose:Object=find(WORSHIP_CHOOSE),apply:Object=find(WORSHIP_APPLY),a:Array,n:Object;
   if(m&&m.rewardInfo)readInfo={battles:battles,wins:m.rewardInfo.winBattle4.current,winTarget:m.rewardInfo.winBattle4.total,finished:m.rewardInfo.finishedBattle.current,killed:m.rewardInfo.killedNinja.current,revives:m.reviveTimes,reviveLimit:m.maxRevive,revivedThisRun:worshipRevived};
   if(phase=="battle"){
    if(battleStarted)worshipMatching=false;
    if(!battleStarted){
     if(!p){blocked="waiting_worship_match";return;}
     a=read(p);if(a[3]&&a[3].m_returnStatus==0&&a[1].mouseEnabled&&new Date().time-entered>2000){stop("斗祭匹配未进入等待状态，已停止，未重复请求");return;}
     if(new Date().time-entered>180000){stop("斗祭匹配等待超过 3 分钟，已取消本轮匹配");return;}
     blocked="waiting_worship_match";
    }
    battleStep();return;
   }
   if(p)owner=p;else if(apply)owner=apply;
   // These are the two exact completion notices generated by this activity.
   if(confirmKnown(["本次斗祭竞技场中你的忍者已全部战败，无法继续战斗。","恭喜你完成了本次斗祭竞技场。"])){
    worshipEnding=true;worshipEndSeen=true;go("worship_rewards");return;
   }
   var gift:Object=find(P+"crew.module.bag.gift.CommGiftView");
   if(worshipEnding&&gift){if(rewardOwner!==gift&&click(gift.content.close_btn,"确认斗祭结算奖励"))rewardOwner=gift;return;}
   if(worshipEnding){
    if(!p&&!apply&&!gift&&worshipEndSeen){stop("斗祭竞技场已结束，已确认游戏结算与奖励窗口",true);return;}
    blocked="waiting_worship_rewards";return;
   }
   if(choose){worshipChoose(choose);return;}
   if(worshipCommand){
    if(!worshipReply){if(new Date().time-entered>15000)stop("斗祭操作回报超时，未重复提交："+lastAction);else blocked="waiting_worship_reply";return;}
    if(worshipFailed){stop("游戏拒绝斗祭操作，已停止，未重复提交："+lastAction);return;}
    var finishedPhase:String=phase;releaseWorshipCommand();
    if(finishedPhase=="worship_arrange"||finishedPhase=="worship_revive"){worshipQuery("worship_verify");return;}
    if(finishedPhase=="worship_verify"&&worshipPending){
     n=worshipNinja(m,worshipPending.sequence);var ok:Boolean=false;
     if(worshipPending.kind=="revive")ok=n&&n.detail&&n.detail.life>0&&m.reviveTimes>worshipPending.revives;
     else {var found:Boolean=false;for each(var row:Object in m.formation.arranges)if(row.sequence==worshipPending.sequence&&(worshipPending.kind=="remove"||row.location==worshipPending.location))found=true;ok=worshipPending.kind=="remove"?!found:found;}
     if(!ok){stop("斗祭操作后的阵容／复活状态未确认，未重复消耗道具或提交");return;}
     if(worshipPending.kind=="revive")worshipRevived++;worshipPending=null;
    }
    // Refresh the original UI after an acknowledged lineup change, then read its new model.
    if(p){worshipUi=m.formation;p.setupFormation();go("worship_ui_refresh");return;}
    go("opening");
   }
   if(!m||!m.chooseNinjaInfo||!m.rewardInfo){blocked="waiting_worship_data";return;}
   if(apply&&!p){
    if(!exposed(apply))return;a=read(apply);
    if(!m.isWorshipTime){complete("斗祭竞技场当前未开放，本轮跳过");return;}
    if(!m.isCanEnter){complete("斗祭竞技场本轮未开放参战，已跳过");return;}
    if(m.rewardInfo.isComplete||m.chooseNinjaNum==0){complete("斗祭本轮已完成或已无存活忍者，未发起战斗");return;}
    if(phase=="worship_enter"){blocked="waiting_worship_enter";return;}
    if(click(a[1],m.isSignIn?"进入斗祭战场":"打开斗祭报名布阵"))go("worship_enter");return;
   }
   if(!p){blocked="waiting_worship_panel";return;}
   if(!exposed(p))return;a=read(p);
   if(!a[4]||!m.formation||!m.packageNinjas){blocked="waiting_worship_roster";return;}
   if(phase=="worship_ui_refresh"&&m.formation===worshipUi){blocked="waiting_worship_roster";return;}
   if(m.rewardInfo.isComplete||m.enableFightNinjaNum==0||!m.isFightTime){worshipEnding=true;go("worship_rewards");blocked="waiting_worship_rewards";return;}
   if(phase=="settlement"){go("worship_ready");lastAction="战斗已结束，检查存活忍者与奖励进度";}
   if(m.teamModel.isJoined||m.taskModel.isEscorting){stop("组队或押镖状态不能参加斗祭，请先手动退出对应状态");return;}
   if(!worshipFormation(m))return;
   if(!a[1].visible||!a[1].mouseEnabled||!a[1].enabled){blocked="waiting_worship_start";return;}
   if(!worshipPreferred.length)for each(row in m.formation.arranges){worshipPreferred.push(uint(row.sequence));worshipLocations[String(row.sequence)]=int(row.location);}
   armBattle();worshipMatching=true;
   if(!click(a[1],"斗祭开始匹配（正常参战）")){worshipMatching=false;expectedBattle=false;go("worship_ready");}
  }
