package flashlite {
 import flash.display.DisplayObject;
 import flash.display.DisplayObjectContainer;
 import flash.display.Sprite;
 import flash.external.ExternalInterface;
 import flash.net.SharedObject;
 import flash.text.TextFormat;
 import flash.events.Event;
 import flash.events.KeyboardEvent;
 import flash.geom.Point;
 import flash.geom.Rectangle;
 import flash.events.TextEvent;
 import flash.events.TimerEvent;
 import flash.utils.Timer;
 import flash.events.MouseEvent;
 import flash.text.TextField;
 import flash.utils.getDefinitionByName;
 import flash.utils.getQualifiedClassName;
 // Use the game's original handlers and protocol classes. No screen coordinates,
 // forged game replies or writes to inventory/attempt counters.
 public class GameTasks {
  private static const P:String="com.tencent.morefun.naruto.plugin.";
  private static const PANELS:Object={plenty:P+"dungeon.view.specialDungeon.DailySpecialDungeonWindow",arena:P+"arena.view.MainView",survival:P+"expeditionary.newExpedition.view.ExpeditionaryMainView",team:P+"dungeon.view.teamNewDungeon.TeamNewDungeonPanel",strong:P+"befallDungeon.view.window.BefallDungeonChallengeWindow",rank:P+"rankbattle.view.RankbattlePanelView",spacetime:P+"universeFuzion.MainPanelView",quiz:P+"quiz.view.QuizPanel",online:P+"welfare.views.WelfareHallPanel"};
  private static const OPEN:Object={plenty:"dungeon.command.OpenDailySpecialDungeonCommand",arena:"arena.command.OpenArenaCommand",survival:"expeditionary.command.OpenExpeditionaryCommand",team:"dungeon.command.OpenTeamDungeonPanelCommand",strong:"befallDungeon.command.OpenBefallDungeonCommand",rank:"rankbattle.command.OpenRankbattleCommand",spacetime:"universeFuzion.command.OpenUFRankbattleCommand",quiz:"quiz.command.OpenQuizPanelCommand",online:"welfare.commands.OpenWelfareHallPanelCommand"};
  public static var active:Boolean=false;
  private static var task:String="",phase:String="idle",message:String="",lastAction:String="",blocked:String="";
  private static var running:Boolean=false,done:Boolean=false,exhausted:Boolean=false;
  private static var owner:Object,battle:Object,quizSnapshot:Object,quizSent:Object,aiOwned:Object;
  private static var wantedStartSent:Boolean=false;
  private static var wantedTailResumeSent:Boolean=false,wantedIdleAt:Number=0,wantedIdleSignature:String="";
  private static const WANTED_DIALOG:String=P+"npc.views.WantedNpcDialog";
  private static const WANTED_CONFIRM:String=P+"npc.views.WantedNpcConfirm";
  private static const WANTED_REWARD:String=P+"RSModel.modules.popup.system.ItemIconBox";
  private static var entered:Number=0,lastStep:Number=0,battleAt:Number=0;
  private static var expectedBattle:Boolean=false,battleStarted:Boolean=false,battleFinished:Boolean=false,battleEnded:Boolean=false,battleWon:Boolean=false,fightScene:Boolean=false,readySent:Boolean=false,destroySent:Boolean=false;
  private static var quickSent:Boolean=false;
  private static var spacetimeSettledAt:Number=0;
  private static var before:int=0,beforeScore:int=0,rounds:int=0,battles:int=0,resets:int=0,stageId:int=0;
  private static var rewardSeen:Boolean=false,rewardOwner:Object,confirmOwner:Object,readInfo:Object={};
  private static var homeCommand:Object,homeReady:Boolean=false,homeEvent:String="",homeStarted:Number=0,homePollAt:Number=0;
  private static var homeGreetingSent:Boolean=false,homeWaterSent:Boolean=false,homeWishSent:Boolean=false,homeGreetings:int=0,homeWishes:int=0,homeCouponId:int=0,homeCoupons:int=0;
  private static var homeWishReply:Object,homeWishCallback:Function,homeWishProtocol:int=0,homeWishSequence:int=0;
  private static var guildCommand:Object,guildReady:Boolean=false,guildFailed:Boolean=false,guildFinishEvent:String="",guildFailEvent:String="",guildStarted:Number=0;
  private static var guildAlwaysDonate:Boolean=false,guildDonationChecked:Boolean=false;
  private static var guildDonationSent:Boolean=false,guildDonationBefore:Number=0,guildDonationAmount:int=0,guildDonationToday:Number=0,guildDonationNote:String="";
  private static var guildSpins:int=0,guildFirstRemaining:int=-1,guildBeforeSpin:int=0,guildSpinLimit:int=0,guildRemaining:int=-1,guildAwardCount:int=0;
  private static var onlineCommand:Object,onlineData:Object,onlineReady:Boolean=false,onlineFailed:Boolean=false,onlineClaimed:int=0,onlineIndex:int=-1,onlineSeen:Object={};
  private static var signinReply:Object,signinCallback:Function,signinProtocol:int=0,signinSequence:int=0;
  private static var signinSent:Boolean=false,signinAccepted:Boolean=false,signinConfirmed:Boolean=false,signinToday:int=-1,signinDay:int=-1;
  private static var signinClaimId:Number=-1,signinClaimAccepted:Boolean=false,signinClaimed:int=0,signinSeen:Object={},signinNotes:Array=[];
  private static var sealedNpc:Object,sealedId:int=0,sealedScene:int=0,sealedMoveSent:Boolean=false,sealedActionSent:Boolean=false;
  private static var sealedCommand:Object,sealedReady:Boolean=false,sealedFailed:Boolean=false,sealedFinishEvent:String="",sealedFailEvent:String="";
  private static var sealedVisited:Object={},sealedMaps:Array,sealedTarget:int=0,sealedChecks:int=0,sealedSearchAt:Number=0,sealedRouteAt:Number=0;
  private static var sealedRouting:Boolean=false,sealedLastScene:int=0;
  private static var sealedSkipped:Object={},sealedRejections:int=0,sealedRejectedTarget:String="";
  private static var partyCmd:Object,partyReady:Boolean=false,partyFailed:Boolean=false,partyPhase:String="idle",partyAt:Number=0,partyDesired:int=-1;
  private static var partyFormationBefore:int=-1,partyFormationObserved:int=-1,partyFormationReads:int=0,partySwitches:int=0;
  private static var partyVerifyUntil:Number=0,partyVerifyAfter:Number=0;
  private static const FORMATION_SLOTS:Array=[-1,0,1,2,5,6,7,3,4];
  // Game NPC menu: 对战【卡卡西分身】 → openui,45,23,90050002.
  private static const PRACTICE_TYPE:int=23,PRACTICE_ID:int=90050002;
  private static var practiceBattle:Object,practiceReady:Object;
  private static var practicePlayable:Boolean=false,practiceSettled:Boolean=false,practiceExitSent:Boolean=false;
  private static var studyRoster:Object,studyChange:Object,practiceExpected:String="";
  private static var practiceActual:Array,practiceRosterValid:Object;
  private static var partyInvite:Object,partyListening:Boolean=false,partyInviteAt:Number=0,partyMessage:String="";
  private static var partyFollowKind:int=0;
  private static var partyAcceptId:String="";
  private static var partyAcceptBox:Object=null;
  private static function inviteYes(root:DisplayObjectContainer):Object {
   if(!root)return null;
   var yes:Object=root.getChildByName("yesBtn");if(yes)return yes;
   for(var i:int=0;i<root.numChildren;i++){
    yes=inviteYes(root.getChildAt(i) as DisplayObjectContainer);if(yes)return yes;
   }
   return null;
  }
  private static function tryAcceptInvite(snapshot:Object):void {
   if(!partyAcceptBox||!partyAcceptBox.isShow)return;
   if(!snapshot.invitation||snapshot.invitation.id!=partyAcceptId)throw new Error("目标队伍邀请已失效，未确认");
   var yes:Object=inviteYes(partyAcceptBox.content as DisplayObjectContainer);
   if(!yes||("enabled" in yes&&!yes.enabled))return;
   // The game's named YES button owns the original invitation callback.
   // The containing account window does not need to be foreground or visible.
   partyAcceptBox=null;partyInvite=null;partyMessage="已确认指定队伍邀请，等待入队回执";
   yes.dispatchEvent(new MouseEvent(MouseEvent.CLICK,true));
  }
  private static var taskPartyId:String="",taskPartyMembers:String="";
  private static function partyMembers(tm:Object):String {var ids:Array=[];for each(var m:Object in tm.members)ids.push(m.uin+":"+m.roleId+":"+m.svrId);ids.sort();return ids.join(",");}
  private static function partyStillReady():Boolean {
   if(!taskPartyId)return true;
   var tm:Object=partyModel();
   if(!tm||!tm.isJoined||String(tm.id)!=taskPartyId||partyMembers(tm)!=taskPartyMembers){stop("本组队伍或成员发生变化，已停止本项，未重新拉队");return false;}
   for each(var m:Object in tm.members)if(m.state!=1){stop("本组有队员离线或离队跟随，已停止本项");return false;}
   return true;
  }
  private static function partyModel():Object {return model("team");}
  private static function partyDetach():void {
   if(partyCmd){partyCmd.removeEventListener("finish",partyEvent);partyCmd.removeEventListener("faild",partyEvent);}
   partyCmd=null;partyReady=partyFailed=false;
  }
  private static function partyEvent(e:Event):void {if(e.currentTarget===partyCmd){partyReady=true;partyFailed=e.type=="faild"||("errorCode" in partyCmd&&Boolean(partyCmd.errorCode));}}
  private static function partyRequest(cmd:Object,next:String):void {
   partyDetach();partyCmd=cmd;partyPhase=next;partyAt=new Date().time;partyMessage="";
   cmd.addEventListener("finish",partyEvent);cmd.addEventListener("faild",partyEvent);cmd.call();
  }
  private static function partyInvitation(p:Object):void {if(p&&p.serverMessage){partyInvite=p.serverMessage;partyInviteAt=new Date().time;}}
  private static function partyQueryFormation(next:String):void {var c:Class=cls("ninja.command.RequestFormationCommand");partyRequest(new c(0),next);}
  private static function studyFormation(next:String):void {
   var c:Class=cls("ninja.command.RequestFormationTroopCommand");
   partyRequest(new c(cls("serverProto.inc.NinjaSourceType")["NINJA_SOURCE_TYPE_DEFAULT"],c["PACKAGE"],0),next);
  }
  private static function studySignature(slots:Array,identity:String):String {
   var rows:Array=[];
   for each(var entry:Object in slots)rows.push(entry.pos+","+entry[identity]);
   return rows.join(",");
  }
  private static function studyRead(formation:Object,carried:Object=null):Object {
   if(!formation||!formation.arranges)throw new Error("游戏未返回完整出战名单");
   var preset:int=FORMATION_SLOTS.indexOf(int(formation.formationIndex)),slots:Array=[],bench:Array=[],seen:Object={},positions:Object={};
   if(preset<1||!formation.arranges.length||formation.arranges.length>9)throw new Error("无法确认当前阵容");
   for each(var row:Object in formation.arranges){
    if(!("location" in row)||!("sequence" in row)||row.location>8||!row.ninjaId||seen[row.sequence]||positions[row.location])throw new Error("出战名单有无效或重复阵位");
    seen[row.sequence]=true;positions[row.location]=true;
    slots.push({pos:int(row.location),id:uint(row.ninjaId),seq:uint(row.sequence)});
   }
   for each(var candidate:Object in carried){
    if(candidate&&candidate.id&&candidate.sequence&&!seen[candidate.sequence]&&!candidate.forbbidenFlag)
     bench.push({id:uint(candidate.id),seq:uint(candidate.sequence)});
   }
   slots.sortOn("pos",Array.NUMERIC);return {preset:preset,slots:slots,bench:bench};
  }
  private static function studyEdit():void {
   if(studyRoster.preset!=studyChange.preset||studySignature(studyRoster.slots,"seq")!=studyChange.before)
    throw new Error("当前队员或阵位已经变化，未修改");
   var slots:Array=studyRoster.slots.concat(),index:int=-1,candidate:Object;
   for(var i:int=0;i<slots.length;i++)if(slots[i].pos==studyChange.pos)index=i;
   if(studyChange.remove){
    if(index<0||slots[index].seq!=studyChange.seq||slots.length<=1)throw new Error("待下阵忍者与当前阵位不符");
    slots.splice(index,1);
   }else{
    if(index>=0)throw new Error("目标阵位已有忍者，未覆盖");
    for each(var standby:Object in studyRoster.bench)if(standby.seq==studyChange.seq)candidate=standby;
    if(!candidate)throw new Error("待上阵忍者不在随身候补中");
    slots.push({pos:studyChange.pos,id:candidate.id,seq:candidate.seq});slots.sortOn("pos",Array.NUMERIC);
   }
   studyChange.after=studySignature(slots,"seq");
   var c:Class=cls("ninja.command.OperateFormationCommand"),cmd:Object=new c(studyChange.remove?1:0,studyChange.seq,studyChange.pos,0);
   cmd.respondNeedRefreshNinjaPackage=true;
   partyRequest(cmd,"study_change");
  }
  private static function releasePractice(keepRoster:Boolean=false):void {
   if(practiceBattle)practiceBattle.removeEventListener("update",practiceEvent);
   practiceBattle=practiceReady=null;practicePlayable=practiceSettled=practiceExitSent=false;
   if(!keepRoster){practiceExpected="";practiceActual=null;practiceRosterValid=null;}
  }
  private static function isPractice(b:Object):Boolean {
   return b&&b.isFighting&&!b.isWatch&&int(b.type)==PRACTICE_TYPE&&int(b.id)==PRACTICE_ID;
  }
  private static function practiceEvent(e:Event):void {
   var key:String=String(Object(e).key);
   if(key=="end"||key=="fail"){if(partyPhase=="done")releasePractice(true);return;}
   if(!isPractice(practiceBattle))return;
   if(key=="showFightScene")practicePlayable=true;
   else if(key=="showResult"){practicePlayable=false;practiceSettled=true;}
  }
  private static function practiceStep():void {
   if(!isPractice(practiceBattle))return;
   if(practiceSettled){
    if(!practiceExitSent){practiceExitSent=true;practiceBattle.destroyBttle();}
    return;
   }
   if(practicePlayable&&practiceExpected&&practiceRosterValid===null){
    try{
     var self:Object=cls(P+"battle.data.UIData")["singleton"].self;
     if(self&&self.ninjas&&self.ninjas.length){
      var seen:Array=[];
      for each(var member:Object in self.ninjas)if(!member.isPetNinja)seen.push({pos:int(member.pos),id:uint(member.id)});
      seen.sortOn("pos",Array.NUMERIC);practiceActual=seen;
      practiceRosterValid=studySignature(seen,"id")==practiceExpected;
     }
    }catch(notLoaded:*){}
   }
   var pre:Object=executer("prewarLogic"),data:Array=pre?read(pre):null,view:Object=data?data[0]:null;
   if(data&&data[1]&&view&&view.stage&&view!==practiceReady&&click(read(view)[0],"准备进入卡卡西练习"))practiceReady=view;
  }
  private static function startPractice(expected:String=""):void {
   releasePractice();practiceExpected=expected;practiceBattle=model("battleStart");
   if(!practiceBattle)throw new Error("练习战界面尚未加载");
   practiceBattle.addEventListener("update",practiceEvent);
   var c:Class=cls("battle.command.RequestPveFightStartCommand");
   partyRequest(new c(PRACTICE_TYPE,PRACTICE_ID),"practice_request");
  }
  private static function partySwitchFormation():void {
   var c:Class=cls("ninja.command.RequestSwitchFormationCommand"),cmd:Object=new c();
   cmd.reqIndex=partyDesired;cmd.reqType=0;partySwitches++;partyRequest(cmd,"formation_switch");
  }
  private static function partySnapshot():Object {
   var tm:Object=partyModel(),u:Object=cls("base.ApplicationData")["singleton"].selfInfo,bb:Object=model("battleStart"),members:Array=[];
   if(!tm||!u)throw new Error("队伍／角色信息未加载");
   for each(var m:Object in tm.members)members.push({uin:m.uin,role:m.roleId,server:m.svrId,captain:m.isCaptain,state:m.state});
   var inv:Object=null;
   if(partyInvite&&new Date().time-partyInviteAt<30000)inv={id:partyInvite.teamId.toString(),uin:partyInvite.captain.uin,role:partyInvite.captain.roleId,server:partyInvite.captain.svrId};
   return {uin:u.uin,role:u.role,server:u.svrId,joined:tm.isJoined,id:tm.isJoined?String(tm.id):"",captain:tm.isCaptain,members:members,invitation:inv,war:warPresence(),fighting:bb&&bb.isFighting};
  }
  private static function partyFollowStep():void {
   readInfo={following:true,kind:partyFollowKind,battles:battles,fighting:Boolean(battle&&battle.isFighting)};
   var p:Object;
   if(partyFollowKind==5){
    if(beastInScene())beastExitScene=int(cls("base.ApplicationData")["singleton"].globelInfo.sceneId);
    p=find(P+"guildBeast.view.scene.GuildBeastSceneRewardPanel");if(p){p.close();lastAction="队员关闭抓捕奖励通知";return;}
   }
   if(partyFollowKind==3&&confirmKnown(["你已成功拯救了人柱力！奖励将会在活动结束后按排名发放","你已成功拯救人柱力！但由于活动时间已过"]))return;
   if(partyFollowKind==1){p=find(P+"dungeon.view.teamNewDungeon.EnterConfirmWindow");if(p){if(confirmOwner!==p&&click(read(p)[0].confirmBtn,"队员确认进入组队副本"))confirmOwner=p;return;}}
   if(phase=="battle"||phase=="party_wait"){battleStep();if(phase!="settlement")return;}
   if(phase=="settlement"){
    if(partyFollowKind==1){p=find(P+"dungeon.view.reward.TeamNewDungeonRewardPanel");if(p){if(rewardOwner!==p&&click(read(p)[0].backBtn,"队员领取组队奖励"))rewardOwner=p;return;}}
    if(partyFollowKind==2){
     p=find(P+"befallDungeon.view.window.BefallDungeonAwardPanel");if(p){if(rewardOwner!==p&&click(read(p)[0],"队员领取强者奖励"))rewardOwner=p;return;}
     p=find(P+"befallDungeon.view.window.BefallDungeonScorePanel");if(p){click(read(p)[0].content_mc.ok_btn,"队员关闭强者评分");return;}
    }
    battleEnded=false;go("party_wait");lastAction="本场队员战斗已结束，等待队长下一步";
   }
  }
  // Read the same first open dungeon that the game's challenge window displays.
  private static var strongQuotaOpened:Boolean;
  private static function queryStrongQuota(start:Boolean,snapshot:Object):Object {
   var panel:Object;
   if(start){
    if(running||partyCmd||partyPhase=="accept_ui"||partyPhase=="formation_wait"||snapshot.fighting)
     return {version:1,code:"already_running",message:"当前账号仍在执行任务或战斗"};
    strongQuotaOpened=false;partyPhase="strong_quota_load";partyAt=new Date().time;
   }
   if(partyPhase=="strong_quota_load"){
    var c:Class;
    try{c=cls(P+"befallDungeon.command.BefallDungeonQueryCommand");}catch(notLoaded:ReferenceError){}
    if(!c){
     if(start){strongQuotaOpened=true;command(OPEN.strong);}
     if(new Date().time-partyAt>30000)throw new Error("强者降临次数模块未就绪");
    }else if(!strongQuotaOpened||find(PANELS.strong)){
     partyRequest(new c(),"strong_quota_wait");
    }else if(new Date().time-partyAt>30000)throw new Error("强者降临入口未就绪");
   }
   if(partyPhase=="strong_quota_wait"&&partyReady){
    if(partyFailed||partyCmd.ecode!=0||!partyCmd.dungeons)throw new Error("强者降临次数查询失败");
    var entries:Object=partyCmd.dungeons;
    if(entries.length==0)snapshot.strongClosed=true;
    else if(entries[0]&&entries[0].remainCount is uint)snapshot.weekly=entries[0].remainCount;
    else throw new Error("强者降临周次数未确认");
    partyDetach();partyPhase="done";
    if(strongQuotaOpened){panel=find(PANELS.strong);if(panel)panel.close();}
    return {version:1,code:"ok",done:true,info:snapshot};
   }
   if(partyPhase=="failed")throw new Error("强者降临次数查询超时");
   return {version:1,code:"ok",running:true,phase:partyPhase};
  }
  include "TeamQuota.asinc"
  private static var returnedTeamReward:Object;
  public static function teamReturnStatus():Object {
   var info:Object=partySnapshot(),panel:Object=find(P+"dungeon.view.reward.TeamNewDungeonRewardPanel");
   info.reward=Boolean(panel && panel.isShow);
   if(!info.reward)returnedTeamReward=null;
   else if(!info.fighting && returnedTeamReward!==panel && click(read(panel)[0].backBtn,"领取组队副本翻牌奖励并返回"))returnedTeamReward=panel;
   return {version:1,code:"ok",info:info};
  }
  public static function partyControl(op:String):Object {
   var context:String="注册组队邀请监听";
   try {
    if(!partyListening){facade().retrievePlugin("server.INarutoServer").socketConnecter.addProtocolListener(cls("def.ProtocolCmdDef")["TEAM_INVITE_MEMBER_NOTIFY"],partyInvitation);partyListening=true;}
    context="读取角色与队伍状态";
    var args:Array=op.substr(6).split(":"),action:int=int(args[0]),snapshot:Object=partySnapshot(),c:Class,cmd:Object;
    if((partyCmd||partyPhase=="accept_ui")&&new Date().time-partyAt>15000){partyDetach();partyPhase="failed";partyMessage="队伍操作回报超时，未重发";}
    if(action==0&&partyPhase=="accept_ui"){
     if(snapshot.joined){
      if(snapshot.id!=partyAcceptId)throw new Error("加入的队伍与目标不符");
      partyPhase="done";partyAcceptBox=null;
     }else tryAcceptInvite(snapshot);
    }
    if(partyPhase=="failed")partyAcceptBox=null;
    if(action==9){resetTeamQuota();partyDetach();releasePractice();studyRoster=studyChange=null;partyAcceptBox=null;partyPhase="idle";return {version:1,code:"ok",done:true,info:snapshot};}
    if(action==17||action==0&&(partyPhase=="strong_quota_load"||partyPhase=="strong_quota_wait"))
     return queryStrongQuota(action==17,snapshot);
    if(action==16||action==0&&(partyPhase=="quota_load"||partyPhase=="quota_wait"))
     return queryTeamQuota(action==16,snapshot);
    if(action==0&&partyPhase=="formation_wait"&&new Date().time>=partyVerifyAfter)partyQueryFormation("formation_verify");
    if(action==0&&partyCmd&&partyReady){
     if(partyFailed){partyDetach();releasePractice();partyPhase="failed";partyMessage="游戏拒绝队伍／阵容操作";}
     else if(partyPhase=="study_read"||partyPhase=="study_preflight"||partyPhase=="study_verify"||partyPhase=="practice_formation"){
      var next:String=partyPhase;
      studyRoster=studyRead(partyCmd.formation,next=="study_read"||next=="study_preflight"?partyCmd.packageNinjas:null);
      partyDetach();
      if(next=="study_preflight"){
       if(snapshot.fighting||snapshot.war||snapshot.joined)throw new Error("已离开单人待机状态，未修改阵容");
       studyEdit();
      }else if(next=="study_verify"){
       if(studyRoster.preset!=studyChange.preset||studySignature(studyRoster.slots,"seq")!=studyChange.after)
        throw new Error("游戏回读的阵容与这次修改不一致");
       partyPhase="done";partyMessage="已回读确认出战名单";
      }else if(next=="practice_formation"){
       if(snapshot.fighting||snapshot.war||snapshot.joined||studyRoster.preset!=studyChange.preset||
          studySignature(studyRoster.slots,"seq")!=studyChange.before)throw new Error("出战名单已变化，未开始练习");
       startPractice(studySignature(studyRoster.slots,"id"));
      }else partyPhase="done";
     }else if(partyPhase=="study_change"){
      partyQueryFormation("study_verify");
     }
     else if(partyPhase=="formation_inspect"){
      var original:Object=partyCmd.formation;
      if(!original||!original.arranges||!("formationIndex" in original)||
         FORMATION_SLOTS.indexOf(int(original.formationIndex))<1)throw new Error("无法确认当前忍者预设");
      partyFormationObserved=int(original.formationIndex);partyFormationReads++;
      partyDetach();partyPhase="done";
     }else if(partyPhase=="practice_request"){
      partyDetach();partyPhase="practice_wait";partyAt=new Date().time;partyMessage="练习战请求已受理，等待入场";
     }else if(partyPhase=="formation_query"||partyPhase=="formation_verify"){
      var f:Object=partyCmd.formation;
      if(!f||!f.arranges||!("formationIndex" in f)||partyDesired<0)throw new Error("所选阵容数据未返回");
      partyFormationObserved=int(f.formationIndex);partyFormationReads++;
      if(int(f.formationIndex)==partyDesired){partyDetach();partyPhase="done";}
      else if(partyPhase=="formation_verify"){
       if(snapshot.fighting)throw new Error("确认阵容时进入战斗，未继续切换或组队");
       if(partyFormationObserved!=partyFormationBefore)throw new Error("阵容被改成其他小队，已停止，未覆盖手动选择");
       if(new Date().time<partyVerifyUntil){partyDetach();partyPhase="formation_wait";partyVerifyAfter=new Date().time+400;}
       else if(partySwitches<2)partySwitchFormation();
       else throw new Error("两次切换后游戏仍返回原阵容，未组队／开战；目标索引="+partyDesired+"，游戏返回="+partyFormationObserved+"，复查次数="+partyFormationReads);
      }
      else {partyFormationBefore=partyFormationObserved;partySwitchFormation();}
     }else if(partyPhase=="formation_switch"){
      partyDetach();partyPhase="formation_wait";partyVerifyAfter=new Date().time+400;partyVerifyUntil=new Date().time+3000;
     }
     else {partyDetach();partyPhase="done";}
    }
    if(action==0&&partyPhase=="practice_wait"){
     if(snapshot.fighting){
      if(!isPractice(practiceBattle))throw new Error("进入了其他战斗，停止录制流程");
      partyPhase="done";partyMessage="已确认进入卡卡西分身练习";
     }else if(new Date().time-partyAt>=15000){
      throw new Error("练习战入场未确认，未重发");
     }
    }
    if(action==0&&partyPhase=="done"&&practiceBattle)practiceStep();
    if(action==20){
     var key:int=int(args[1]);
     if(args.length!=2||key<1||key>4||running||partyPhase!="done"||!practicePlayable||!isPractice(practiceBattle)||
        practiceExpected&&practiceRosterValid!==true)
      return {version:1,code:"practice_not_ready",message:"当前不在可操作的卡卡西练习战中"};
     var stage:DisplayObjectContainer=cls(P+"ui.layer.LayerManager")["singleton"].stage as DisplayObjectContainer;
     if(!descendants(stage,P+"battle.view.BattleView"))return {version:1,code:"practice_not_ready",message:"战斗技能栏尚未加载"};
     // Invoke the game's QWER handling on this Flash stage without desktop input.
     stage.dispatchEvent(new KeyboardEvent(KeyboardEvent.KEY_UP,false,false,0,"QWER".charCodeAt(key-1)));
     return {version:1,code:"ok",key:"QWER".charAt(key-1),message:"已交给游戏技能处理器"};
    }
    if(action!=0){
     context="组队操作 "+action;
     if(running||partyCmd||partyPhase=="accept_ui"||partyPhase=="formation_wait"||partyPhase=="practice_wait")return {version:1,code:"already_running",message:"当前账号仍在执行任务"};
     if(action==5&&snapshot.war)return {version:1,code:"ok",done:true,info:snapshot,message:"已在忍战场内，保留当前阵容"};
     if(snapshot.fighting)throw new Error("正在战斗，不能调整队伍");
     if(action==1||action==5){var clean:Object=cleanStart("party_prepare");if(clean)return clean;}
     var tm:Object=partyModel(),u:Object=cls("base.ApplicationData")["singleton"].selfInfo;
     if(action==1){
      if(tm.isJoined)throw new Error("已有队伍，未重复建队");
      c=cls("team.cmd.RequestCreateTeamCommand");partyRequest(new c(u.name+"的队伍",1,0),"create");
     }else if(action==2){
      if(args.length!=4||!tm.isCaptain||tm.members.length>=3)throw new Error("队长／队伍人数不符合邀请条件");
      c=cls("team.cmd.RequestInviteMemberCommand");partyRequest(new c(uint(args[1]),uint(args[2]),uint(args[3])),"invite");
     }else if(action==3){
      if(tm.isJoined||args.length!=2||!snapshot.invitation||snapshot.invitation.id!=args[1])throw new Error("未收到目标队伍邀请，未接受其他邀请");
      var inviteBox:Object=null;
      for each(var box:Object in boxes())if(box.isShow&&(("subName" in box&&String(box.subName)=="RespondInviteMemberTextBox")||String(box.name)=="RespondInviteMemberTextBox")){
       if(inviteBox||textOf(box.content as DisplayObject).indexOf(String(partyInvite.captainName))<0)throw new Error("邀请弹窗与指定队长不一致，未操作");
       inviteBox=box;
      }
      if(inviteBox){
       partyPhase="accept_ui";partyAt=new Date().time;partyAcceptId=String(args[1]);partyAcceptBox=inviteBox;partyMessage="等待指定邀请的确认按钮就绪";
       tryAcceptInvite(snapshot);
      }else{c=cls(P+"team.cmd.RequestRespondInviteMemberCommand");partyInvite=null;partyRequest(new c(String(args[1]),true),"accept");}
     }else if(action==4){
      if(args.length!=2||!tm.isJoined||String(tm.id)!=args[1])throw new Error("队伍已变化，未退出其他队伍");
      c=cls("team.cmd.RequestExitTeamCommand");partyRequest(new c(),"leave");
     }else if(action==5){
      if(args.length!=2||int(args[1])<1||int(args[1])>8)throw new Error("阵容编号必须为1至8");
      var number:int=int(args[1]),level:int=int(u.level);
      if(number<=6&&level<[0,0,45,65,75,85,90][number])throw new Error("等级尚未解锁所选阵容");
      if(number>=7&&u.vip!=cls("player.def.VipLevelDef")["HIGH_LEVEL_VIP"])throw new Error("所选勋章阵容尚未解锁");
      partyDesired=int(FORMATION_SLOTS[number]);partyFormationBefore=partyFormationObserved=-1;partyFormationReads=partySwitches=0;partyQueryFormation("formation_query");
     }else if(action==18){
      if(args.length!=1)throw new Error("读取当前阵容不接受额外参数");
      partyDesired=partyFormationBefore=partyFormationObserved=-1;partyFormationReads=partySwitches=0;
      partyQueryFormation("formation_inspect");
     }else if(action==19){
      if(snapshot.war||snapshot.joined||tm.inMatchDungeon)throw new Error("卡卡西练习仅可在单人待机时发起");
      if(args.length==1)startPractice();
      else if(args.length==3){studyChange={preset:int(args[1]),before:String(args[2])};partyQueryFormation("practice_formation");}
      else throw new Error("缺少预期出战名单");
     }else if(action==21||action==22){
      if(snapshot.war||snapshot.joined||tm.inMatchDungeon)throw new Error("练习阵容仅可在单人待机时调整");
      if(action==21&&args.length==1){studyRoster=null;studyFormation("study_read");}
      else if(action==22&&args.length==6&&/^[01]$/.test(args[1])&&/^[1-8]$/.test(args[2])&&
              /^[0-8]$/.test(args[3])&&/^[1-9][0-9]{0,9}$/.test(args[4])&&Number(args[4])<=4294967295){
       for each(var studyBox:Object in boxes())if(studyBox.isShow&&studyBox.modal)throw new Error("游戏中有弹窗，未调整阵容");
       studyChange={remove:args[1]=="1",preset:int(args[2]),pos:int(args[3]),seq:uint(args[4]),before:String(args[5])};
       studyFormation("study_preflight");
      }else throw new Error("单阵位调整参数无效");
     }else throw new Error("未知组队操作");
    }
    return {version:1,code:"ok",task:"party",phase:partyPhase,running:partyCmd!=null||partyPhase=="accept_ui"||partyPhase=="formation_wait"||partyPhase=="practice_wait",done:partyPhase=="done",message:partyMessage,info:partySnapshot(),studyRoster:studyRoster,practice:{playable:practicePlayable,settled:practiceSettled,roster:practiceActual,rosterValid:practiceRosterValid},formation:{desired:partyDesired,observed:partyFormationObserved,preset:partyFormationObserved>=0?FORMATION_SLOTS.indexOf(partyFormationObserved):0,reads:partyFormationReads,switches:partySwitches}};
   }catch(error:*){resetTeamQuota();partyDetach();releasePractice();partyAcceptBox=null;partyPhase="failed";partyMessage=context+"："+String(error);return {version:1,code:"party_error",phase:partyPhase,message:partyMessage};}
  }
  // User-provided spawn locations, verified against the world SceneCFG.
  // These are search priorities, not proof that an NPC is currently alive.
  private static const SEALED_SPAWN_MAPS:Object={1004001:"木叶训练场",2012001:"死亡森林",2011001:"热沙荒野",2013001:"五封结界",2008001:"风之国沙漠"};
  private static var sealedTargetName:String="",sealedPriorityTarget:Boolean=false;
  private static var groupCmd:Object,groupReady:Boolean=false,groupFailed:Boolean=false,groupReply:Object,groupCallback:Function,groupProtocol:int=0,groupSerial:int=0;
  private static var groupTarget:int=0,groupWait:Number=0,groupScenes:Array=[],groupVisited:Object={},groupPreview:Boolean=false,groupStarting:Boolean=false,groupInitial:int=-1,jinCountRetries:int=0;
  private static var rebelWaitSeconds:int=0;
  private static var groupNpcPrompt:String="";
  private static const JIN_PANEL:String=P+"activity.saveTheJinchuuriki.SaveTheJinchuurikiView",REBEL_PANEL:String=P+"activity.rebelninja.RebelNinjaEnterPanel";
  private static function groupRelease():void {
   groupSerial++;
   if(groupCmd){groupCmd.removeEventListener("finish",groupEvent);groupCmd.removeEventListener("faild",groupEvent);}
   if(groupCallback)cls("base.ProtocalUtil")["instance"].removeMessage(groupProtocol,groupCallback);
   groupCmd=null;groupCallback=null;groupReply=null;groupReady=groupFailed=false;
  }
  private static function groupEvent(e:Event):void {if(running&&e.currentTarget===groupCmd){groupReady=true;groupFailed=e.type=="faild";}}
  private static function groupRequest(cmd:Object,next:String):void {
   groupRelease();groupCmd=cmd;groupCmd.addEventListener("finish",groupEvent);groupCmd.addEventListener("faild",groupEvent);go(next);cmd.call();
  }
  private static function groupQuery():void {
   groupRelease();var c:Class,cmd:Object;
   if(task=="jinchuuriki") {c=cls(P+"activity.saveTheJinchuuriki.GetSaveTheJinchuurikiInfoCommand");groupRequest(new c(),"jin_query");return;}
   c=cls("serverProto.rebelNinja.ProtoGetRebelNinjaInfoRequest");var req:Object=new c(),sequence:int=groupSerial;
   groupProtocol=int(cls("def.ProtocolCmdDef")["CMD_GUILD_GET_REBEL_NINJA_INFO"]);
   groupCallback=function(p:Object):void{if(running&&task=="rebel"&&groupSerial==sequence&&p&&p.clientMessage===req)groupReply=p;};
   go("rebel_query");cls("base.ProtocalUtil")["instance"].sendMessageAndRsp(groupProtocol,req,cls("serverProto.rebelNinja.ProtoGetRebelNinjaInfoResponse"),groupCallback,null,false,2);
  }
  private static function groupOpen():Boolean {
   var hub:Object=model("activityHub");if(!hub||!hub.itemDatas||!hub.itemDatas.length){blocked="waiting_activity_state";return false;}
   if(!hub.isDoingByActivityId(task=="jinchuuriki"?1901:2501)){complete("活动当前未开放，已跳过");return false;}return true;
  }
  private static function groupActivityStep():void {
   var now:Number=new Date().time,g:Object=cls("base.ApplicationData")["singleton"].globelInfo,tm:Object=partyModel(),c:Class,p:Object;
   readInfo={targetScene:groupTarget,battles:battles,preview:groupPreview};
   if(phase=="rebel_wave_wait"){readInfo.waitSeconds=rebelWaitSeconds;lastAction="本波叛忍已清空，等待服务器下一波刷新";return;}
   if(phase=="battle"){
    if(task=="rebel"&&activityTargetStep())return;
    battleStep();return;
   }
   if(task=="jinchuuriki"&&confirmKnown(["你已成功拯救了人柱力！奖励将会在活动结束后按排名发放","你已成功拯救人柱力！但由于活动时间已过"]))return;
   if(phase=="settlement"){
    if(!battleWon){stop("本场战斗失败，已停止该组活动，不重复挑战");return;}
    groupStarting=false;groupWait=now+1500;go("group_refresh");return;
   }
   if(phase=="group_refresh"){if(now<groupWait)return;groupQuery();return;}
   if(groupPreview){p=find(task=="jinchuuriki"?JIN_PANEL:REBEL_PANEL);if(p){owner=p;stop("活动原生页面已打开（仅测试入口）",true);}return;}
   if(!groupOpen())return;
   if(tm&&tm.isJoined&&!tm.isCaptain){complete("本账号为队员，由队长统一发起挑战");return;}
   if(phase=="opening"){
    if(task=="jinchuuriki"){
     try{cls(P+"activity.saveTheJinchuuriki.GetSaveTheJinchuurikiInfoCommand");}catch(missing:ReferenceError){blocked="waiting_activity_page";return;}
    }
    p=find(task=="jinchuuriki"?JIN_PANEL:REBEL_PANEL);if(p){owner=p;p.close();owner=null;}
    groupQuery();return;
   }
   if(phase=="jin_query"){
    if(!groupReady){blocked="waiting_activity_state";return;}if(groupFailed){stop("人柱力状态读取失败，未发起挑战");return;}
    var data:Object=groupCmd.saveTheJinchuurikiInfo;
    if(data){
     readInfo.hasTotal=data.hasTotalTimes;readInfo.total=data.totalTimes;
     readInfo.hasUsed=data.hasChallengeTimes;readInfo.used=data.challengeTimes;
     readInfo.hasFight=data.hasIsInFight;readInfo.inFight=data.isInFight;readInfo.errCode=data.errCode;
     if(data.errCode!=0){complete("拯救人柱力队伍暂不可进入，游戏状态码："+data.errCode);return;}
    }
    // The native view reads optional challengeTimes/isInFight as zero/false on first entry.
    if(!data||!data.hasTotalTimes||data.totalTimes<0||data.challengeTimes<0||data.challengeTimes>data.totalTimes){
     readInfo.queryAttempt=++jinCountRetries;
     if(jinCountRetries<3){groupWait=now+1000;go("group_refresh");lastAction="人柱力次数不完整，重新读取";return;}
     stop("连续三次未确认人柱力次数，未发起挑战");return;
    }
    jinCountRetries=0;
    readInfo.remaining=int(data.totalTimes)-int(data.challengeTimes);
    if(groupInitial<0)groupInitial=int(data.challengeTimes);
    // Attempts may be charged on entry; do not mistake that for the last wave.
    if(data.isInFight){if(battles&&now-battleAt<120000){groupWait=now+3000;go("group_refresh");lastAction="等待人柱力后续战斗或结算";return;}stop("人柱力仍有未结束战斗，等待游戏恢复；未重复发起");return;}
    if(data.challengeTimes>=data.totalTimes){complete("拯救人柱力挑战次数已用完，奖励以游戏邮件为准");return;}
    if(battles&&data.challengeTimes>groupInitial){complete("已确认拯救人柱力通关，奖励以游戏邮件为准");return;}
    if(!tm||!tm.isJoined||!tm.isCaptain||!tm.members||tm.members.length<2){complete("拯救人柱力需要2至3人且由队长发起，本组人数不足／未就绪");return;}
    if(battles){stop("人柱力战后次数未确认，未重复发起");return;}
    c=cls("battle.command.RequestPveFightStartCommand");groupRelease();armBattle();groupStarting=true;
    new c(cls("serverProto.fight.FightStartType")["FIGHT_START_TYPE_SAVE_JINCHUURIKI"],0,0).call();lastAction="队长发起拯救人柱力";return;
   }
   if(phase=="rebel_query"){
    if(!groupReply){blocked="waiting_activity_state";return;}
    var packet:Object=groupReply;if(packet.error!=0||!packet.serverMessage){stop("叛忍活动查询失败，未继续寻路");return;}
    data=packet.serverMessage.protoRebelNinjaInfo;
    if(!data||!data.hasRemainTime||data.remainTime<=0){complete("叛忍活动当前已结束／未开启");return;}
    groupScenes=data.sceneInfoList as Array;if(!groupScenes){stop("叛忍地图列表缺失");return;}
    var cleared:Boolean=groupScenes.length>0;
    for each(var row:Object in groupScenes)if(!row.hasNpcNum||row.npcNum!=0)cleared=false;
    if(cleared&&data.hasNextRefreshRemainTime){rebelWaitSeconds=Math.max(2,Math.min(int(data.remainTime),int(data.nextRefreshRemainTime)+2));groupRelease();go("rebel_wave_wait");readInfo.waitSeconds=rebelWaitSeconds;return;}
    groupRelease();go("rebel_scan");
   }
   if(phase=="rebel_route"){
    if(!g||g.sceneId!=g.sceneToId){blocked="waiting_scene_transition";return;}
    if(g.sceneId==groupTarget){groupRelease();rebelScanAt=now;rebelScanScene=int(g.sceneId);go("rebel_scan");}
    else if(groupFailed||now-entered>45000){command("player.commands.StopSelfMoveCommand");groupVisited[groupTarget]=now+60000;groupQuery();return;}
    else {blocked="waiting_sealed_route";return;}
   }
   if(phase=="rebel_scan"){
    if(!g||g.sceneId!=g.sceneToId){blocked="waiting_scene_transition";return;}
    for each(var box:Object in boxes())if(box.isShow&&box.modal){blocked="rebel_modal:"+type(box);return;}
    if(rebelScanScene!=int(g.sceneId)){rebelScanScene=int(g.sceneId);rebelScanAt=now;}
    var npcs:Object=model("npc.NpcModel");
    if(npcs&&npcs.npcs)for each(var npc:Object in npcs.npcs){
     if(npcUnavailable(npc))continue;var cfg:Object=npc.getCfg();
     if(!cfg||!("battleNpcType" in cfg)||cfg.battleNpcType!=7||groupVisited["npc"+g.sceneId+":"+cfg.id]>now)continue;
     groupVisited["npc"+g.sceneId+":"+cfg.id]=now+20000;groupRelease();startActivityTarget(npc,cfg);return;
    }
    if(now-rebelScanAt<5000){blocked="waiting_rebel_npcs";lastAction="已到地图，等待叛忍列表加载／可交互";return;}
    groupVisited[g.sceneId]=now+20000;var best:Object=null,score:Number=-1;
    for each(var scene:Object in groupScenes){
     if(scene.mapId==g.sceneId||groupVisited[scene.mapId]>now||scene.npcNum<=0)continue;
     var weight:Number=Number(scene.npcNum)/(Number(scene.playerNum)+1);if(weight>score){best=scene;score=weight;}
    }
    if(best){groupTarget=int(best.mapId);c=cls("player.commands.CrossSceneGotoNpcCommand");groupRequest(new c(groupTarget,0),"rebel_route");lastAction="前往有叛忍的地图 "+groupTarget;return;}
    go("group_refresh");groupWait=now+10000;lastAction="当前无可挑战叛忍，10秒后重查";
   }
  }
  // Eligibility is read from the game, never inferred from a weekday alone.
  private static var warKind:String="",warJoined:Boolean=false,beastMM:Boolean=false,beastCheck:Boolean=false;
  private static var guildPollAt:Number=0,beastScene:int=0,beastExitScene:int=0,beastNpcId:int=0,beastData:Object;
  include "ActivityRecovery.asinc"
  private static const WAR_LOCAL:String=P+"gvg.view.GVGMainView",WAR_MIX:String=P+"gvg.view.MixGvgMainView",WAR_CROSS:String=P+"crossgvg.view.CrossgvgQualifiersView";
  private static function guildId():String {var u:Object=cls("base.ApplicationData")["singleton"].selfInfo;return u&&u.guild&&u.guild.guildId?u.guild.guildId.toString():"";}
  private static function beastInScene():Boolean {
   var app:Object=cls("base.ApplicationData")["singleton"],g:Object=app.globelInfo,sc:Class=cls("world.SceneConfig");
   if(!g||g.sceneId!=g.sceneToId)return false;
   if(sc["isGuildBeastDungeon"](g.sceneId))return true;
   var owned:Boolean=beastScene==int(g.sceneId)||(running&&task=="guild_beast"&&phase=="beast_enter"&&groupReady)||(running&&task=="party_follow"&&partyFollowKind==5);
   return owned&&Boolean(app.guildBeastMMDungeonOpenFlag)&&sc["isMultiPlayerDungeon"](g.sceneId);
  }
  private static function guildPacket(req:String,rsp:String,id:int,next:String,fields:Object=null):void {
   groupRelease();var c:Class=cls(req),r:Object=new c();if(fields)for(var k:String in fields)r[k]=fields[k];
   groupProtocol=id;var serial:int=groupSerial;
   groupCallback=function(p:Object):void{if(running&&serial==groupSerial)groupReply=p;};
   go(next);cls("base.ProtocalUtil")["instance"].sendMessageAndRsp(id,r,cls(rsp),groupCallback,null,false,2);
  }
  private static function beastBooking():void {
   guildPacket("serverProto.guild.ProtoGuildBeastCaptureBookingRequest","serverProto.guild.ProtoGuildBeastCaptureBookingResponse",cls("def.ProtocolCmdDef")["CMD_ZONE_GUILD_BEAST_CAPTURE_BOOKING"],"beast_booking",{type:1});
  }
  private static function beastQuery():void {
   if(beastMM)guildPacket("serverProto.mmDungeon.ProtoGetMMDungeonShowInfoRequest","serverProto.mmDungeon.ProtoGetMMDungeonShowInfoResponse",261122,"beast_query",{type:1});
   else guildPacket("serverProto.guild.ProtoGetGuildBeastDungeonShowInfoRequest","serverProto.guild.ProtoGetGuildBeastDungeonShowInfoResponse",cls("def.ProtocolCmdDef")["CMD_ZONE_GUILD_GET_BEAST_DUNGEON_INFO"],"beast_query");
  }
  private static function guildEventBegin():void {
   groupRelease();warKind="";warJoined=false;beastScene=beastNpcId=0;beastData=null;guildPollAt=0;beastCheck=task=="guild_beast_check";
   if(!guildId()||guildId()=="0"){readInfo={open:false,guild:""};stop("本账号未加入组织，已跳过",true);return;}
   if(task=="guild_war"){
    var p:Object=find(WAR_LOCAL)||find(WAR_CROSS)||find(WAR_MIX);
    if(p&&warPresence()){owner=p;warJoined=true;readInfo=warPresence();stop("已入场，交由游戏自动进行忍战",true);return;}
    var c:Class=cls("gvg.command.RequestGvgInfoCommand");groupRequest(new c(),"war_query");lastAction="查询忍界大战类型、阶段与参战资格";
   }else beastBooking();
  }
  private static function warStep():void {
   var c:Class,info:Object,p:Object,now:Number=new Date().time;

   if(phase=="war_query"){
    if(!groupReady){blocked="waiting_guild_reply";return;}if(groupFailed){stop("忍界大战资格查询失败，未入场");return;}
    info=groupCmd.gvgInfo;if(!info)throw new Error("忍界大战资格数据缺失");
    readInfo={status:info.status,round:info.round,canEnter:info.canEnter,cross:info.signedUpCrossGvg,mix:info.canEnterMixGvg};
    if(info.canEnterMixGvg){
     groupRelease();warKind="mix";c=cls(P+"gvg.view.MixGvgEnterView");new c().show();go("war_enter");lastAction="进入混合忍界大战匹配";return;
    }
    if(info.signedUpCrossGvg==1){c=cls("crossgvg.command.QueryCrossGvgInfoCommand");groupRequest(new c(0),"war_cross_query");return;}
    if(!info.canEnter||info.status!=2&&info.status!=3){stop("本服忍战当前不可参与（阶段="+info.status+"，资格="+info.can_enter_status+"）；等待下次计划检查",true);return;}
    groupRelease();warKind="local";command("gvg.command.OpenGvgPanelCommand");go("war_enter");lastAction="按游戏资格进入本服忍界大战";return;
   }
   if(phase=="war_cross_query"){
    if(!groupReady){blocked="waiting_guild_reply";return;}if(groupFailed){stop("跨服忍战资格查询失败，未入场");return;}
    info=model("crossGvg");if(!info)throw new Error("跨服忍战数据缺失");
    readInfo={kind:"cross",status:info.gvgBattleStatus,canEnter:info.canEnter,round:info.round};
    if(info.canEnter!=1||info.gvgBattleStatus!=2&&info.gvgBattleStatus!=3){stop("跨服忍战当前无入场资格／未开放；等待下次计划检查",true);return;}
    groupRelease();warKind="cross";command("crossgvg.command.OpenCrossgvgBattleFieldCommand",0);go("war_enter");lastAction="按游戏资格进入跨服忍界大战";return;
   }
   if(phase=="war_enter"){
    p=find(warKind=="mix"?WAR_MIX:warKind=="cross"?WAR_CROSS:WAR_LOCAL);
    if(!p){
     var matching:Object=warPresence(true);
     if(matching&&matching.matching){readInfo=matching;stop(matching.message,true);return;}
     if(new Date().time-entered>15000){stop("忍战入场未确认／匹配已退出，停止本轮等待");return;}blocked="waiting_guild_entry";return;}owner=p;warJoined=true;go("war_wait");
   }
   if(phase=="war_wait"){
    info=warPresence(true);
    if(!info){stop("忍战页面已关闭，等待下次资格检查",true);return;}
    readInfo=info;stop(info.message,true);
   }
  }
  // Called by task preparation before returning to the village or selecting a formation.
  private static var warProbeCmd:Object,warProbeCross:Boolean,warProbeAt:Number=0,warProbeResult:Object;
  private static function releaseWarProbe():void {
   if(warProbeCmd){warProbeCmd.removeEventListener("finish",warProbeReply);warProbeCmd.removeEventListener("faild",warProbeReply);warProbeCmd=null;}
  }
  private static function requestWarProbe(cross:Boolean):void {
   var c:Class=cls(cross?"crossgvg.command.QueryCrossGvgInfoCommand":"gvg.command.RequestGvgInfoCommand");
   warProbeCross=cross;warProbeAt=new Date().time;warProbeCmd=cross?new c(0):new c();
   warProbeCmd.addEventListener("finish",warProbeReply);warProbeCmd.addEventListener("faild",warProbeReply);warProbeCmd.call();
  }
  private static function warProbeReply(event:Event):void {
   if(event.currentTarget!==warProbeCmd)return;
   var cmd:Object=warProbeCmd;releaseWarProbe();
   if(event.type!="finish"||("errorCode" in cmd&&cmd.errorCode)){warProbeResult={code:"prepare_failed",message:"忍战资格查询失败，本次未入场"};return;}
   var info:Object=warProbeCross?model("crossGvg"):cmd.gvgInfo;
   if(!info){warProbeResult={code:"prepare_failed",message:"忍战资格数据未返回"};return;}
   if(!warProbeCross&&!info.canEnterMixGvg&&info.signedUpCrossGvg==1){requestWarProbe(true);return;}
   var s:int=warProbeCross?info.gvgBattleStatus:info.status;
   if(!warProbeCross){warServerStatus=s;warServerCanEnter=Boolean(info.canEnter)||Boolean(info.canEnterMixGvg)||info.signedUpCrossGvg==1;warServerAt=new Date().time;}
   var allowed:Boolean=(!warProbeCross&&info.canEnterMixGvg)||((warProbeCross?info.canEnter==1:info.canEnter)&&(s==2||s==3));
   var label:String=(warProbeCross?"跨服积分赛":"本服忍战")+" · 服务端轮次 "+info.round+"，当前不可入场，等待下一次资格检查";
   warProbeResult=allowed?{code:"eligible"}:{code:"ok",done:true,war:{joined:false,message:label},message:label};
  }
  private static function warPreflight():Object {
   var guild:String=guildId();
   if(!guild||guild=="0")return {code:"ok",done:true,war:{joined:false,message:"未加入组织，本轮不入场"},message:"未加入组织，本轮不入场"};
   var now:Number=new Date().time;
   if(warProbeResult&&now-warProbeAt<15000)return warProbeResult;
   if(warProbeCmd&&now-warProbeAt>=12000){releaseWarProbe();warProbeResult=null;return {code:"prepare_failed",message:"等待忍战资格回执超时"};}
   if(!warProbeCmd){warProbeResult=null;requestWarProbe(false);}
   return {code:"prepare_pending",message:"查询本服、跨服与混战入场资格"};
  }
  private static function beastStep():void {
   var now:Number=new Date().time,c:Class,p:Object,data:Object,g:Object=cls("base.ApplicationData")["singleton"].globelInfo;
   if(phase=="battle"){
    if(activityTargetStep())return;
    battleStep();return;
   }
   if(phase=="settlement"){
    battleEnded=false;if(!battleWon){stop("通灵兽抓捕本场失败，停止挑战；未自动消耗复活道具");return;}
    guildPollAt=now+1500;go("beast_refresh");return;
   }
   if(phase=="beast_booking"){
    if(!groupReply){blocked="waiting_guild_reply";return;}
    if(groupReply.error!=0||!groupReply.serverMessage){stop("组织抓捕计划查询失败："+groupReply.errorStr);return;}
    data=groupReply.serverMessage;
    if(!data.hasCaptureEndSec||!data.hasCaptureBookingTimes||!data.hasServerTime)throw new Error("组织预约时间字段未返回");
    var open:Boolean=data.captureBookingTimes>0&&data.serverTime>=data.captureBookingTimes&&data.captureEndSec>0;
    beastMM=Boolean(data.useMmDungeon);readInfo={open:open,guild:guildId(),booking:Number(data.captureBookingTimes),remaining:data.captureEndSec,difficulty:data.difficulty,mm:beastMM};
    cls("base.ApplicationData")["singleton"].guildBeastMMDungeonOpenFlag=beastMM;
    if(beastCheck){stop(open?"组织抓捕已开放，可按预设组队":"组织未预约／尚未开放／已结束；下次计划再检查",true);return;}
    if(!open){stop("组织通灵兽抓捕当前未开放；等待组织安排",true);return;}
    groupVisited={};groupNpcPrompt="";
    if(beastInScene()){beastScene=beastExitScene=int(g.sceneId);beastQuery();return;}
    c=cls("guildBeast.command.RequestEnterGuildBeastDungeonCommand");groupRequest(new c(),"beast_enter");lastAction="队长进入组织已开放的通灵兽副本";return;
   }
   if(phase=="beast_enter"){
    if(groupFailed){stop("游戏拒绝进入通灵兽副本，未重试入场");return;}
    readInfo={scene:g.sceneId,destination:g.sceneToId,entryReply:groupReady,entryFailed:groupFailed,mm:beastMM};
    if(!groupReady||!beastInScene()){blocked="waiting_guild_entry";lastAction="抓捕入场确认：地图="+g.sceneId+"，目标="+g.sceneToId+"，回执="+groupReady+"，多人="+beastMM;return;}
    beastScene=beastExitScene=int(g.sceneId);beastQuery();return;
   }
   if(!beastInScene()||int(g.sceneId)!=beastScene){stop("已离开通灵兽副本，停止自动挑战");return;}
   if(phase=="beast_refresh"){if(now<guildPollAt)return;beastQuery();return;}
   if(phase=="beast_query"){
    if(!groupReply){blocked="waiting_guild_reply";return;}
    if(groupReply.error!=0||!groupReply.serverMessage){stop("通灵兽副本状态读取失败，未继续挑战");return;}
    data=beastMM?groupReply.serverMessage.beastDungeon:groupReply.serverMessage;
    if(!data||!data.hasRemainderSecond||!data.hasGuildBeastCurrentHp||!data.hasGuildBeastMaxHp)throw new Error("通灵兽生命／剩余时间数据缺失");
    beastData=data;readInfo={remaining:data.remainderSecond,hp:data.guildBeastCurrentHp,battles:battles,mm:beastMM};
    if(data.remainderSecond<=0){stop("通灵兽抓捕结束，已停止挑战",true);return;}
    if(beastMM&&data.hasRemainderPrizeTimes&&data.remainderPrizeTimes<=0){stop("通灵兽抓捕奖励次数已用完",true);return;}
    groupRelease();guildPollAt=now+5000;go(data.guildBeastCurrentHp<=0?"beast_refresh":"beast_scan");
   }
   if(phase=="beast_scan"){
    p=find(P+"guildBeast.view.scene.GuildBeastSceneRewardPanel");if(p){p.close();lastAction="关闭抓捕奖励通知";return;}
    if(now>=guildPollAt){beastQuery();return;}
    for each(var box:Object in boxes())if(box.isShow&&box.modal){blocked="beast_modal:"+type(box);return;}
    var npcs:Object=model("npc.NpcModel");
    if(npcs&&npcs.npcs)for each(var npc:Object in npcs.npcs){
     if(npcUnavailable(npc))continue;
     var cfg:Object=npc.getCfg();if(!cfg||!("battleNpcType" in cfg)||[1,2,6].indexOf(int(cfg.battleNpcType))<0||groupVisited[cfg.id]>now)continue;
     if(!beastMM&&cfg.battleNpcType!=6)continue;
     groupVisited[cfg.id]=now+20000;beastNpcId=cfg.id;startActivityTarget(npc,cfg);return;
    }
    lastAction="等待通灵兽副本目标刷新";locateBeastTarget();
   }
  }

  private static var escortId:int=0,escortRefreshBefore:int=0,escortReceived:Boolean=false,escortRouted:Boolean=false,escortClaims:int=0;
  private static var worldWait:Number=0,escortRouteAt:Number=0,escortLastClaim:int=0,escortTripRefreshes:int=0;
  private static const ESCORT_PANEL:String=P+"task.views.escort.EscortTaskPanel";
  private static var escortSSCeiling:int,escortSSBefore:int;
  private static const ESCORT_PERMIT_ID:int=10190196;
  private static var escortPermitBefore:int,escortPermitLimit:int;
  private static var escortResumeId:int,escortRouteTries:int,escortTravelAt:Number;
  private static var escortRobbery:Boolean,escortRobberyChecks:int;
  public static function expectEscort(id:int):void{escortResumeId=id;}
  private static function escortQuery(next:String="escort_query"):void{var c:Class=cls("task.commands.RequestTaskListCommand");groupRequest(new c(),next);}
  private static function escortBegin():void {
   escortId=escortClaims=escortLastClaim=escortTripRefreshes=0;escortReceived=escortRouted=false;escortRouteAt=0;worldWait=0;
   escortSSCeiling=2;escortSSBefore=escortPermitBefore=0;escortPermitLimit=int.MAX_VALUE;
   escortResumeId=escortRouteTries=0;escortTravelAt=0;
   escortRobbery=false;escortRobberyChecks=0;
   if(!guildId()||guildId()=="0"){stop("未加入组织，跳过押镖",true);return;}escortQuery();
  }
  private static function escortEntries():Array {var m:Object=model("task");return m.getTaskInfosByType(cls("task.defs.TaskTypeDef")["ESCORT"]) as Array;}
  private static function escortItem(id:int):Object{for each(var t:Object in escortEntries())if(t.id==id)return t;return null;}
  private static function escortCount(v:*):Boolean {
   return v is Number && isFinite(v) && v>=0 && v==int(v);
  }
  // An unreadable counter is not an exhausted free allowance. Only an
  // explicit zero in a valid server reply can unlock the permit path.
  private static function escortFreeQuota(m:Object):int {
   if(!("escortFreeAcceptRemainderNum" in m)||!("escortFreeAcceptTotalNum" in m))return -1;
   var left:* = m.escortFreeAcceptRemainderNum,total:* = m.escortFreeAcceptTotalNum;
   if(!escortCount(left)||!escortCount(total)||total<=0||left>total)return -1;
   return int(left);
  }
  private static function escortPermitCount():int {
   try{
    var count:* = cls("bag.utils.BagUtils")["model"].getTotalItemNumById(ESCORT_PERMIT_ID);
    if(escortCount(count))return int(count);
   }catch(unavailable:*){}
   return -1;
  }
  private static function escortPriority(t:Object,freeSS:int,usePermit:Boolean):int {
   if(!t||!t.cfg)return 0;var cfg:Object=t.cfg;
   if(!("receiveDeductYuanbao" in cfg)||!(cfg.receiveDeductYuanbao is Number))return 0;
   var cost:Number=Number(cfg.receiveDeductYuanbao);
   if(!isFinite(cost)||cost<0||cost!=int(cost))return 0;
   if(cfg.hard==5){if(freeSS<=0&&(!usePermit||cost<=0))return 0;}
   else if(cfg.hard!=4||cost!=0)return 0;
   var text:String=String(cfg.name),scene:Object=cfg.commitNpcSceneId>0?cls("world.SceneConfig")["getSceneInfo"](cfg.commitNpcSceneId):null;
   if(scene)text+=" "+scene.name;for each(var condition:Object in cfg.conditions)text+=" "+condition.text;
   return cfg.hard==5?(text.indexOf("短册街")>=0||text.indexOf("火之寺")>=0?3:2):1;
  }
  private static function escortDepart():void {
   if(!running||task!="escort"||phase!="escort_delay")return;
   var t:Object=escortItem(escortId);if(!t||t.state!=cls("task.defs.TaskStateDef")["RECEIVED"]){escortQuery();return;}
   if(!t.cfg.conditions||!t.cfg.conditions.length||!t.cfg.conditions[0].data)throw new Error("押镖目的地未返回");
   var p:Object=find(ESCORT_PANEL);if(p)p.close();p=find(P+"task.views.escort.EscortTaskSupportPanel");if(p)p.close();
   escortRouted=true;escortTravelAt=new Date().time;worldWait=escortTravelAt+3000;
   go("escort_travel");lastAction="按已接押镖任务路线出发";
   command("task.commands.HrefEventCommand",String(t.cfg.conditions[0].data));
  }
  private static function escortStep():void {
   var now:Number=new Date().time,m:Object=model("task"),t:Object,c:Class,p:Object,g:Object=cls("base.ApplicationData")["singleton"].globelInfo;
   if(phase=="battle"){battleStep();return;}
   if(phase=="settlement"){
    battleEnded=false;escortRouted=false;
    if(escortRobbery){
     escortRobberyChecks=0;worldWait=now+1000;go("escort_robbery_wait");
     lastAction="劫镖战斗已退出，等待原镖单状态更新";return;
    }
    escortQuery();return;
   }
   if(phase=="escort_robbery_wait"){
    if(battle.isFighting||!g||g.sceneId!=g.sceneToId||now<worldWait)return;
    escortQuery("escort_robbery_check");lastAction="劫镖后复核原镖单 "+escortId;return;
   }
   if(phase=="escort_delay"){readInfo={taskId:escortId,awaitDeparture:true,claims:escortClaims};return;}
   if(phase=="escort_natural_wait"){
    var activity:Object=model("activityHub");
    if(activity&&activity.itemDatas&&activity.itemDatas.length&&!activity.isDoingByActivityId(1801))stop("押镖时段已结束",true);
    return;
   }
   if(phase=="escort_travel"){if(now>=worldWait)escortQuery();return;}
   if(phase=="escort_route"){
    if(g&&g.sceneId==g.sceneToId&&cls("world.SceneConfig")["isGuild"](g.sceneId)){escortRouteAt=0;p=find(ESCORT_PANEL);if(p){owner=p;p.close();owner=null;}escortQuery();return;}
    blocked="waiting_escort_guild";return;
   }
   var permitReply:Boolean=phase=="escort_permit";
   if(!groupReady&&(!permitReply||now-entered<8000)){blocked="waiting_escort_reply";return;}
   var permitFailed:Boolean=permitReply&&(!groupReady||groupFailed);
   if(groupFailed&&!permitReply){stop("押镖操作被游戏拒绝，未重发接取／刷新／领奖");return;}
   if(phase=="escort_accept"){escortReceived=true;escortQuery("escort_accept_check");return;}
   if(phase=="escort_refresh"){escortQuery("escort_refresh_check");return;}
   if(phase=="escort_claim"){escortLastClaim=escortId;escortClaims++;escortQuery("escort_claim_check");return;}
   if(phase=="escort_accept_check"){
    t=escortItem(escortId);if(!t||t.state!=cls("task.defs.TaskStateDef")["RECEIVED"]){stop("押镖接取结果未确认，未再次接取");return;}
    var receipt:String="已确认接取";
    if(escortSSBefore>0){
     if(escortFreeQuota(m)==escortSSBefore-1)escortSSCeiling=escortSSBefore-1;
     else {escortSSCeiling=escortPermitLimit=0;receipt+="，免费次数变动异常，本轮不再接 SS";}
     escortSSBefore=0;
    }
    if(escortPermitBefore>0){
     var after:int=escortPermitCount();
     if(after==escortPermitBefore-1)receipt+="，押运许可证 "+escortPermitBefore+" → "+after;
     else {escortPermitLimit=0;receipt+="，押运许可证消耗未确认，本轮不再用证";}
     escortPermitBefore=0;
    }
    groupRelease();go("escort_delay");lastAction=receipt+"，在组织等待出发";readInfo={taskId:escortId,awaitDeparture:true,claims:escortClaims};return;
   }
   if(phase=="escort_refresh_check"&&m.escortRefreshNum>=escortRefreshBefore){stop("免费刷新次数未减少，未重复刷新");return;}
   if(phase=="escort_claim_check"){
    t=escortItem(escortLastClaim);if(t&&(t.state==cls("task.defs.TaskStateDef")["COMMIT_ABLE"]||t.state==cls("task.defs.TaskStateDef")["RECEIVED"])){stop("押镖领奖后任务状态未确认，未重复领取");return;}
    escortId=escortLastClaim=escortTripRefreshes=0;escortRouted=escortReceived=false;escortRouteAt=0;
    escortRouteTries=0;
   }
   groupRelease();var entries:Array=escortEntries();if(!entries)throw new Error("押镖任务列表缺失");
   if(phase=="escort_robbery_check"){
    t=escortItem(escortId);
    var states:Class=cls("task.defs.TaskStateDef");
    if(t&&t.state==states["RECEIVED"]){
     escortRobbery=false;escortRouteTries=0;go("escort_delay");escortDepart();
     if(phase=="escort_travel")lastAction="劫镖后原镖单仍在途，重新寻路："+escortId;
     return;
    }
    if(t&&t.state==states["COMMIT_ABLE"]){
     escortRobbery=false;entries=[t];
    }else if(t&&t.state==states["FAILED"]){
     escortRobbery=false;escortReceived=false;escortId=escortTripRefreshes=escortRouteTries=0;
     lastAction="原镖单已被游戏标为失败，按剩余免费次数检查下一单";
    }else{
     if(++escortRobberyChecks>=3){stop("劫镖后未查到原镖单的明确结果，保留待检查");return;}
     worldWait=now+2000;go("escort_robbery_wait");return;
    }
   }
   if(escortResumeId){
    t=escortItem(escortResumeId);
    if(!t||(t.state!=cls("task.defs.TaskStateDef")["RECEIVED"]&&t.state!=cls("task.defs.TaskStateDef")["COMMIT_ABLE"])){
     if(m.escortRemainderNum===0&&m.escortTotalNum>0)stop("押镖今日次数已用完，午间和晚间共用每日额度",true);
     else stop("服务器未确认原镖单仍可续跑，停止补跑并保留次数");
     return;
    }
    escortReceived=true;entries=[t];escortResumeId=0;
   }
   for each(t in entries){
    if(t.state==cls("task.defs.TaskStateDef")["COMMIT_ABLE"]){escortId=t.id;c=cls("task.commands.RequestRewardTaskCommand");groupRequest(new c(t.id),"escort_claim");lastAction="领取服务器已确认可交付的押镖奖励";return;}
    if(t.state==cls("task.defs.TaskStateDef")["RECEIVED"]){
     escortId=t.id;if(!escortRouted){if(cls("world.SceneConfig")["isGuild"](g.sceneId)){go("escort_delay");lastAction="已有押镖任务，组织等待后出发";return;}go("escort_delay");escortDepart();return;}
     if(now-escortTravelAt>=90000&&g&&g.sceneId==g.sceneToId&&!battle.isFighting){
      if(escortRouteTries>=2){readInfo={escortTravelRetry:escortId};stop("同一镖单两次恢复寻路后仍不可交付，等待本账号恢复再查");return;}
      escortRouteTries++;go("escort_delay");escortDepart();lastAction="同一镖单仍在途，重新寻路 "+escortRouteTries+"/2";return;
     }
     if(now-escortTravelAt>=150000&&g&&g.sceneId!=g.sceneToId){
      readInfo={escortTravelRetry:escortId};stop("押镖切图超过 150 秒未完成，待页面恢复后续跑原镖单");return;
     }
     worldWait=now+5000;go("escort_travel");lastAction="等待押镖到达与服务器交付条件";readInfo={taskId:escortId,claims:escortClaims};return;
    }
   }
   if(escortReceived){stop("已接取押镖任务消失／失败，请查看游戏提示；未自动重接");return;}
   var hub:Object=model("activityHub");if(!hub||!hub.itemDatas||!hub.itemDatas.length)throw new Error("押镖开放状态未加载");
   if(m.escortRemainderNum===0 && (m.escortTotalNum>0 || escortClaims>=3)){
    stop("押镖今日次数已用完，午间和晚间共用每日额度",true);return;
   }
   if(!("escortRemainderNum" in m)||!escortCount(m.escortRemainderNum)){stop("押镖剩余次数不明，未接取");return;}
   if(!hub.isDoingByActivityId(1801)||m.escortRemainderNum<=0){stop("本时段押镖不可接取，已领取 "+escortClaims+" 次",true);return;}
   if(!g||g.sceneId!=g.sceneToId||!cls("world.SceneConfig")["isGuild"](g.sceneId)){
    if(escortRouteAt){stop("返回组织未确认，停止本轮押镖");return;}
    escortRouteAt=now;command("task.commands.HrefEventCommand","gotoGuild,26900601");go("escort_route");lastAction="前往组织接取押镖";return;
   }
   var remaining:int=m.escortRemainderNum,quota:int=escortFreeQuota(m);
   var freeSS:int=Math.max(0,Math.min(quota,escortSSCeiling));
   var best:Object=null,priority:int=0;
   // Ask the game to refresh inventory before trusting its balance. The
   // normal accept command has no separate permit-only payment selector.
   var permits:int=permitReply&&!permitFailed?escortPermitCount():0;
   if(permits<0||permits>escortPermitLimit){permits=0;permitFailed=true;}
   var usePermit:Boolean=quota===0&&permits>0;
   for each(t in entries)if(t.state==cls("task.defs.TaskStateDef")["RECEIVE_ABLE"]){
    var n:int=escortPriority(t,freeSS,usePermit);if(n>priority){priority=n;best=t;}
   }
   // A spare trip with only S on the board may still be worth reserving
   // for a permit. Never delay an available free SS for an inventory query.
   if(!permitReply&&quota>=0&&quota==freeSS&&remaining>freeSS&&priority<2&&escortPermitLimit>0){
    try{
     c=cls("bag.command.GetBagTabDataCommand");
     groupRequest(new c(cls("bag.def.ItemTabs")["ALL"],true),"escort_permit");
     lastAction="押镖：向游戏刷新背包，核对押运许可证";return;
    }catch(noBag:*){groupRelease();permitFailed=true;}
   }
   readInfo={remaining:remaining,freeRefresh:m.escortRefreshNum,freeSS:freeSS,claims:escortClaims,permits:permits,permitQueryFailed:permitFailed};
   var mustTakeSS:Boolean=permits>0||freeSS>0&&remaining<=freeSS;
   readInfo.tripRefreshes=escortTripRefreshes;readInfo.ssOnly=mustTakeSS;
   // Two rolls per trip is the normal budget. When only reserved SS slots
   // remain, the only useful action on a board without SS is another free roll.
   var shouldRefresh:Boolean=priority<2 && escortCount(m.escortRefreshNum) && m.escortRefreshNum>0 &&
     (mustTakeSS || (escortTripRefreshes<2 && (!best || (freeSS>0 && m.escortRefreshNum>=freeSS))));
   if(shouldRefresh){
    ++escortTripRefreshes;readInfo.tripRefreshes=escortTripRefreshes;escortRefreshBefore=m.escortRefreshNum;
    c=cls("task.commands.RequestRefreshTaskCommand");groupRequest(new c(cls("task.defs.TaskTypeDef")["ESCORT"]),"escort_refresh");
    lastAction="免费刷新找 SS，本趟第 "+escortTripRefreshes+" 次；免费 SS 还剩 "+freeSS+" 次";return;
   }
   if(!best || (mustTakeSS && priority<2)){
    // The native panel casts this unsigned countdown to int. It can briefly
    // wrap below zero around refresh. Allow the server time to publish the list.
    var countdown:int=int(m.escortRefreshTime);
    readInfo.waitSeconds=countdown>0 && countdown<=10800?countdown+2:30;
    go("escort_natural_wait");
    lastAction="等待押镖自然刷新，约 "+readInfo.waitSeconds+" 秒后重查；剩余 "+remaining+" 趟，免费 SS 剩 "+freeSS+" 次";return;
   }
   var method:String="零元宝 S";
   escortPermitBefore=escortSSBefore=0;
   if(best.cfg.hard==5){
    if(freeSS>0){method="免费 SS";escortSSBefore=freeSS;}
    else{
     // Do not reuse a stale balance, even if the acceptance reply is late.
     if(!usePermit||escortFreeQuota(m)!==0||escortPermitCount()!=permits){
      escortPermitLimit=0;escortQuery();lastAction="许可证数量变化，禁用本轮用证，重新核对镖单";return;
     }
     escortPermitBefore=permits;escortPermitLimit=permits-1;
     method="押运许可证 SS（背包 "+permits+" 张）";
    }
   }else if(permitFailed)method+="（背包未确认，跳过用证）";
   escortId=best.id;readInfo.taskId=best.id;readInfo.escortMethod=method;
   // The second argument toggles the protection badge, not the permit.
   c=cls("task.commands.RequestReceiveTaskCommand");groupRequest(new c(best.id,0),"escort_accept");
   lastAction="接取 "+method+" 押镖："+best.cfg.name+"，剩余免费 SS "+freeSS;
  }
  private static var sagePrefix:String="",sageModelId:String="",sageEntry:String="",sageArena:Boolean=false,sageJoined:Boolean=false;
  private static var sageTried:Object={},sageEntryToken:String="";
  private static var sageSentAt:Number=0,sageAutoAt:Number=0,sageAutoTries:int=0;
  private static var sageMissingAt:Number=0,sageReopens:int=0,sageSigned:Boolean=false;
  private static var sageOpenCheckAt:Number=0;
  private static var sageChaseKey:String="",sageChaseName:String="",sageChaseId:Object,sageUnavailableAt:Number=0;
  private static function sageInScene():Boolean{var g:Object=cls("base.ApplicationData")["singleton"].globelInfo;return g&&g.sceneId==g.sceneToId&&cls("world.SceneConfig")[sageArena?"isPvpBattleFieldArena":"isPvpBattleField"](g.sceneId);}
  private static function sageKey(key:Object):String{return key.uin+":"+key.roleId+":"+key.svrId;}
  private static function sageBegin():void{
   sageArena=task=="sage_arena";sagePrefix=P+(sageArena?"pvpBattlefieldArena.":"pvpBattlefield.");sageModelId=sageArena?"pvpBattleFileArenaModel":"pvpBattleFileModel";sageEntry=sagePrefix+"view.mainView.MainView";
   sageTried={};sageJoined=false;sageEntryToken="";
   sageSentAt=sageAutoAt=0;sageAutoTries=0;
   sageMissingAt=0;sageReopens=0;sageSigned=false;sageOpenCheckAt=0;
   if(sageInScene()){sageEnterScene();return;}
   command(sageArena?"pvpBattlefieldArena.command.OpenPvpBattlefieldArenaEntranceViewCmd":"pvpBattlefield.command.OpenPvpBattlefieldEntranceViewCmd");go("sage_entry");
  }
  private static function sageEnterScene():void {
   sageJoined=true;groupRelease();
   if(sageArena){sageQuery();return;}
   go("sage_field_wait");readInfo={};lastAction="仙界战场已入场，挂机等待活动结束";
  }
  private static function sageFieldScene(id:int):Boolean {
   return id>0&&cls("world.SceneConfig")["isPvpBattleField"](id);
  }
  private static function sageFieldOccupied():Boolean {
   var g:Object=cls("base.ApplicationData")["singleton"].globelInfo;
   return g&&(sageFieldScene(g.sceneId)||sageFieldScene(g.sceneToId));
  }
  private static function sageFieldEnded():Boolean {
   var m:Object=model("pvpBattleFileModel");
   return Boolean(m&&m.catch_overNotify);
  }
  private static function sageFieldStep(now:Number):void {
   var g:Object=cls("base.ApplicationData")["singleton"].globelInfo;
   if(!g||!g.sceneId||g.sceneId!=g.sceneToId||battle.isFighting)return;
   var inside:Boolean=sageFieldScene(g.sceneId),ended:Boolean=phase!="sage_field_wait"||sageFieldEnded();
   if(!inside){
    stop(ended?"仙界战场活动已结束，已确认离场":"已离开仙界战场，未确认活动结束",ended);return;
   }
   if(!ended||phase=="sage_field_leaving")return;
   if(phase=="sage_field_wait"){go("sage_field_result");lastAction="仙界战场已结束，等待结算界面";}
   var panel:Object=find(P+"pvpBattlefield.view.fightResultView.FightResultPanel");
   if(!panel&&now-entered>=10000)panel=find(P+"pvpBattlefield.view.battlefieldInfoView.BattlefieldInfoView");
   if(panel){
    go("sage_field_leaving");lastAction="已关闭仙界战场结算，等待离场";panel.close();return;
   }
   if(now-entered>=10000){
    var result:Object=prepareVillage();
    if(result.code=="prepare_failed")stop(result.message);
    else lastAction="仙界战场已结束，等待返回木叶村";
   }
  }
  private static function sageQuery():void{var c:Class=cls(sagePrefix+"command.ProtoGetBattleRoyaleFieldInfoCmd");groupRequest(new c(),"sage_query");}
  private static function sageAllowed(candidate:Object,m:Object):Boolean{
   return candidate&&candidate.playerid&&m&&m.m_selfInfo&&candidate.camp!=m.m_selfInfo.camp&&!candidate.isOutPvpScene&&candidate.isEnter&&!candidate.isFighting&&!candidate.isDead&&candidate.rebirthTime<=0&&
    ((m.campLiveNumArr[candidate.camp]>10&&candidate.winStreakTime>=3)||m.campLiveNumArr[candidate.camp]<=10);
  }
  private static function sageWait(seconds:int,why:String):void{groupRelease();worldWait=new Date().time+seconds*1000;go("sage_wait");lastAction=why;}
  private static function leaveSageTarget(reason:String):void {
   expectedBattle=false;sageTried[sageChaseKey]=new Date().time+60000;
   command("player.commands.StopSelfMoveCommand");
   sageWait(1,sageChaseName+"："+reason+"，重新选敌");
  }
  private static function sageChaseStep(m:Object,now:Number):void {
   battleStep();
   if(phase!="sage_chase")return;
   if(battleStarted){go("battle");return;}
   if(battle.isFighting||readySent)return;
   var current:Object=m?m.getBattleFieldPlayerInfo(sageChaseId.uin,sageChaseId.roleId,sageChaseId.svrId):null;
   if(current&&sageAllowed(current,m))sageUnavailableAt=0;
   else{
    if(!sageUnavailableAt)sageUnavailableAt=now;
    // Fight-state pushes can precede our own battle-start event.
    if(now-sageUnavailableAt>=1500){
     leaveSageTarget(!current?"目标已离开玩家列表":current.isFighting?"目标正在战斗":current.isDead||current.rebirthTime>0?"目标正在复活":"目标已不可挑战");return;
    }
   }
   if(now-battleAt>=15000)leaveSageTarget("寻路 15 秒未收到开战回执");
  }
  private static function sageStep():void {
   var now:Number=new Date().time,m:Object=model(sageModelId),c:Class,p:Object,a:Array,info:Object;
   if(phase=="sage_chase"){sageChaseStep(m,now);return;}
   if(phase=="battle"){battleStep();return;}
   if(phase=="settlement"){battleEnded=false;sageWait(2,"本场结算完成，重新读取排名与玩家状态");return;}
   if(phase=="sage_entry"){
     if(sageInScene()){sageEnterScene();return;}
    p=find(sageEntry);
    if(!p){
     if(!sageMissingAt)sageMissingAt=now;
     var scene:Object=cls("base.ApplicationData")["singleton"].globelInfo;
     var overlay:Object=find(sagePrefix+"view.battlefieldInfoView.BattlefieldInfoView");
     readInfo.entryPanel=false;readInfo.fieldPanel=Boolean(overlay);
     readInfo.scene=scene?scene.sceneId:0;readInfo.destination=scene?scene.sceneToId:0;
     readInfo.mapError=m&&("changeMapError" in m)?Boolean(m.changeMapError):null;
     if(overlay||scene&&scene.sceneId!=scene.sceneToId){
      blocked="waiting_sage_map";lastAction="仙界正在切换地图，等待实际入场";
      if(now-sageMissingAt>=90000)stop("仙界切图超过 90 秒未确认，保留已经报名的状态");
      return;
     }
     blocked="waiting_sage_entry";
     if(now-sageMissingAt>=15000){
      if(sageReopens>=2){stop("仙界入口已关闭且尚未入场，两次重新查询后仍未恢复");return;}
      sageReopens++;sageMissingAt=now;sageEntryToken="";sageAutoTries=0;
      lastAction=sageSigned?"已报名但未入场，重新打开入口核对资格":"重新打开仙界入口读取报名状态";
      command(sageArena?"pvpBattlefieldArena.command.OpenPvpBattlefieldArenaEntranceViewCmd":"pvpBattlefield.command.OpenPvpBattlefieldEntranceViewCmd");
     }
     return;
    }
    sageMissingAt=0;a=read(p);info=a[0]?a[0].result:null;
    if(!info){blocked="waiting_sage_schema";return;}
    var box:Object=a[2]?a[2].checkBox_auto:null;
    var automatic:Boolean=info.autoPoll===true||Boolean(box&&box.selected);
    readInfo={entryPanel:true,status:info.status,playerState:info.playerState,autoEnter:automatic,
              cross:Boolean(info.isCross),serverAuto:info.autoPoll,checked:Boolean(box&&box.selected)};
    if(info.status==0 && info.signUpTime && info.now){
     var untilSignup:Number=info.signUpTime.toNumber()-info.now.toNumber();
     if(untilSignup>=0 && untilSignup<=2400){blocked="waiting_sage_signup";lastAction="等待游戏报名倒计时结束";return;}
    }
    if(info.status==0||info.status==3){stop("仙界活动当前未开放／本场无法开启",true);return;}
    var token:String=info.status+":"+info.playerState;
    if(info.status==1&&info.playerState==1){
     sageSigned=true;
     // Flash's registration panel uses a timer to refresh its server snapshot.
     // A background tab can retain the old signup state after opening time.
     if(!sageOpenCheckAt&&info.nextOpenTime&&info.now){
      var remaining:Number=info.nextOpenTime.toNumber()-info.now.toNumber();
      if(isFinite(remaining))sageOpenCheckAt=now+Math.max(0,remaining)*1000+3000;
     }
     if(sageOpenCheckAt&&now>=sageOpenCheckAt){
      if(sageReopens>=2){stop("已到开场时间，重新查过两次仍未读到入场资格");return;}
      sageOpenCheckAt=0;p.close();sageMissingAt=now-15000;
      lastAction="已报名，到点仍在场外，重新查询手动入场资格";return;
     }
     if(!automatic&&box&&box.visible&&sageAutoTries<2&&now-sageAutoAt>10000){
      sageAutoAt=now;sageAutoTries++;lastAction="已确认报名，勾选战场开启时自动进入";
      box.dispatchEvent(new MouseEvent(MouseEvent.CLICK,true));return;
     }
     if(!automatic&&sageAutoTries==2&&now-sageAutoAt>15000){
      if(sageReopens>=2){stop("报名已确认，自动进入未收到勾选回执");return;}
      p.close();sageMissingAt=now-15000;return;
     }
     lastAction=automatic?"已确认报名和自动进入，等待战场开放":"已确认报名，等待自动进入勾选回执";return;
    }
    if(a[1]&&a[1].enabled&&token!=sageEntryToken){
     // The original panel handler checks the server's state and refreshes the
     // schema on reply. In a background account its ancestors may be hidden.
     if(info.status!=1){
      var g:Object=cls("base.ApplicationData")["singleton"].globelInfo;
      if(!g||g.sceneId!=g.sceneToId||battle.isFighting){blocked="waiting_sage_map";lastAction="等待当前战斗或切图结束，再手动入场";return;}
     }
     sageEntryToken=token;sageSentAt=now;
     lastAction=info.status==1?"已提交仙界报名，等待服务器确认":"仍在场外，已点击游戏的「进入战场」，等待场景确认";
     a[1].dispatchEvent(new MouseEvent(MouseEvent.CLICK,true));return;
    }
    if(token==sageEntryToken&&now-sageSentAt>30000){
     if(sageReopens>=2){stop("仙界报名／入场未收到状态变化，请查看当前活动状态");return;}
     p.close();sageMissingAt=now-15000;return;
    }
    if(info.status==2&&a[1]&&!a[1].enabled&&sageEntryToken!=token){
     if(info.playerState==1&&!info.signUpTime&&!info.reconnectTooLate&&!info.reconnectTimes&&!info.fieldState){
      if(!sageOpenCheckAt)sageOpenCheckAt=now+15000;
      if(now>=sageOpenCheckAt){
       if(sageReopens>=2){stop("已报名，但重新查询后手动入场按钮仍不可用");return;}
       sageOpenCheckAt=0;p.close();sageMissingAt=now-15000;
      }
      lastAction="已报名，等待手动进入战场按钮可用";return;
     }
     stop("游戏当前未开放本账号的入场资格");return;
    }
    lastAction=info.status==1?(sageEntryToken==token?"等待仙界报名回执":"等待报名按钮可用"):"等待仙界入场";return;
   }
    if(!sageArena){sageFieldStep(now);return;}
    if(!sageInScene()){if(m&&m.catch_overNotify){stop("仙界活动已结束",true);return;}stop("已离开仙界战场，停止自动挑战");return;}
   if(m&&m.catch_overNotify){p=find(sagePrefix+"view.fightResultView.FightResultPanel");if(p)p.close();stop("仙界活动已结束，奖励以游戏结算为准",true);return;}
   if(phase=="sage_wait"){if(now>=worldWait)sageQuery();return;}
   if(phase=="sage_query"){
    if(!groupReady){blocked="waiting_sage_reply";return;}if(groupFailed){stop("仙界玩家状态读取失败，停止本轮");return;}
    if(!m||!m.m_selfInfo||!m.m_campPlayerLists)throw new Error("仙界玩家／阵营数据缺失");
    info=m.m_selfInfo;if(info.quitFlag||info.outFlag){stop("本账号已出局，停止仙界挑战",true);return;}
    if(info.rebirthCdTime>0||info.protectCd>0){sageWait(3,"等待免费复活／保护时间结束");return;}
    var rank:int=0,own:Array=m.m_campPlayerLists[info.camp] as Array,available:Array=[];
    if(own)for(var i:int=0;i<own.length;i++)if(sageKey(own[i].playerid)==sageKey(info.playerId)){rank=i+1;break;}
    readInfo={rank:rank,rankScope:"本阵营积分榜",battles:battles,fighting:0,reviving:0};
    for each(a in m.m_campPlayerLists)for each(p in a){
     if(!p||p.camp==info.camp||!p.isEnter||p.isOutPvpScene)continue;
     if(p.isFighting)readInfo.fighting++;
     else if(p.isDead||p.rebirthTime>0)readInfo.reviving++;
     else if(sageAllowed(p,m)){
      var k:String=sageKey(p.playerid);
      if(!sageTried[k]||sageTried[k]<=now)available.push({player:p,retryAt:k in sageTried?sageTried[k]:0,key:k});
     }
    }
    groupRelease();
    if(!available.length){sageWait(5,"没有可挑战目标；已入场对手中 "+readInfo.fighting+" 人战斗中，"+readInfo.reviving+" 人复活中");return;}
    available.sortOn("retryAt",Array.NUMERIC);info=available[0];p=info.player;
    sageChaseKey=info.key;sageChaseName=p.playerName;sageUnavailableAt=0;sageTried[sageChaseKey]=now+30000;
    sageChaseId={uin:p.playerid.uin,roleId:p.playerid.roleId,svrId:p.playerid.svrId};
    armBattle();go("sage_chase");lastAction="正在追赶 "+sageChaseName+"，尚未开战";
    c=cls("player.commands.SelfMoveToPlayerCommand");new c(p.playerid.uin,p.playerid.roleId,p.playerid.svrId).call();return;
   }
  }

  private static var WORSHIP:String=P+"worship2.",WORSHIP_MAIN:String=WORSHIP+"view.main.MainView",WORSHIP_APPLY:String=WORSHIP+"view.apply.ApplyView",WORSHIP_CHOOSE:String=WORSHIP+"view.choose.ChooseView";
  private static var worshipField:Boolean=false,worshipModelId:String="worship2",worshipLabel:String="斗祭竞技场";
  private static function isWorship(name:String):Boolean {return name=="worship"||name=="worship_field";}
  private static function setWorshipMode(field:Boolean):void {
   worshipField=field;worshipModelId=field?"worship":"worship2";worshipLabel=field?"斗祭战场":"斗祭竞技场";
   WORSHIP=P+worshipModelId+".";WORSHIP_MAIN=WORSHIP+"view.main.MainView";WORSHIP_APPLY=WORSHIP+"view.apply.ApplyView";WORSHIP_CHOOSE=WORSHIP+"view.choose.ChooseView";
  }
  private static var worshipCommand:Object,worshipReply:Boolean=false,worshipFailed:Boolean=false,worshipFinishEvent:String="",worshipFailEvent:String="";
  private static var worshipPreferred:Array=[],worshipLocations:Object={},worshipMatching:Boolean=false,worshipPending:Object,worshipRevived:int=0,worshipUi:Object,worshipEnding:Boolean=false,worshipEndSeen:Boolean=false;
  private static function releaseWorshipCommand():void {
   if(worshipCommand){worshipCommand.removeEventListener(worshipFinishEvent,onWorshipCommand);worshipCommand.removeEventListener(worshipFailEvent,onWorshipCommand);}
   worshipCommand=null;worshipReply=worshipFailed=false;
  }
  private static function onWorshipCommand(e:Event):void {
   if(!running||!isWorship(task)||e.currentTarget!==worshipCommand)return;
   worshipReply=true;worshipFailed=e.type==worshipFailEvent||("errorCode" in worshipCommand&&Boolean(worshipCommand.errorCode))||("ecode" in worshipCommand&&Boolean(worshipCommand.ecode));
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
    var p:Object=find(WORSHIP_MAIN);
    if(p){var a:Array=read(p),b:Object=a[2],pending:Object=a[3];
     if(b&&b.enabled&&b.visible)b.dispatchEvent(new MouseEvent(MouseEvent.CLICK,true));
     else if(pending&&("addEventListener" in pending)){
      // If Stop precedes the match acknowledgement, cancel only after that exact
      // command succeeds. Never send a second match or cancel a new run's match.
      var finishEvent:String=String(cls("com.tencent.morefun.framework.base.CommandEvent")["FINISH"]),failEvent:String=String(cls("com.tencent.morefun.framework.base.CommandEvent")["FAILD"]);
      var cancelWhenReady:Function=function(e:Event):void {
       pending.removeEventListener(finishEvent,cancelWhenReady);pending.removeEventListener(failEvent,cancelWhenReady);
       if(e.type==finishEvent&&!running&&p.isShow&&read(p)[3]===pending&&pending.m_returnStatus==1&&battle&&!battle.isFighting&&b&&b.enabled&&b.visible)b.dispatchEvent(new MouseEvent(MouseEvent.CLICK,true));
      };
      pending.addEventListener(finishEvent,cancelWhenReady);pending.addEventListener(failEvent,cancelWhenReady);
     }
    }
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
  private static var worshipTeams:Array=[],worshipIndex:int,worshipPresets:Object={worship:[],worship_field:[]},worshipStarts:Object={};
  private static function worshipConfiguration(op:String):Object {
   try{
    var field:Boolean=op.indexOf("worship_field_")==0,key:String=field?"worship_field":"worship",snapshot:Boolean=op==key+"_roster";
    var lease:Number=Math.max(0,10000-(new Date().time-(lastStep>0?lastStep:entered)));
    if(running&&(!snapshot||lease>0))return {version:1,code:"already_running",task:task,phase:phase,leaseRemainingMs:lease,message:"上次任务仍在运行或等待通道超时释放"};
    if(snapshot){
     var id:String=field?"worship":"worship2",panel:Object=find(P+id+".view.main.MainView"),m:Object=model(id),team:Array=[];
     if(!panel||!read(panel)[4]||!m||!m.formation||m.formation.arranges.length!=4)return {version:1,code:"roster_unavailable",message:"请在游戏斗祭布阵页面摆好 4 人阵容，等待加载完成后再读取"};
     for each(var a:Object in m.formation.arranges){var n:Object=worshipNinja(m,uint(a.sequence));if(!n||!n.cfg)throw new Error("忍者资料尚未加载");team.push({sequence:uint(a.sequence),location:int(a.location),name:a.sequence==0?"主角":String(n.cfg.name)});}
     return {version:1,code:"ok",team:team};
    }
    // A request only configures this movie's next run; it cannot send game commands.
    var teams:Array=[],groups:Array=op.substr((key+"_team_").length).split(",,");
    var startSlot:int=groups[0]==="2"?1:0;
    if(startSlot)groups.shift();
    if(groups.length>3)throw new Error("最多三套斗祭队伍");
    for each(var group:String in groups){
     var preset:Array=[],seen:Object={},slots:Object={};
     teams.push(preset);if(!group)continue;
     var parts:Array=group.split(",");
     if(parts.length!=4)throw new Error("预设必须有 4 位忍者");
     for each(var pair:String in parts){
     if(!/^\d{1,10}:[0-8]$/.test(pair))throw new Error("队伍格式无效");
     var values:Array=pair.split(":"),seq:Number=Number(values[0]),loc:int=int(values[1]);
     if(seq>4294967295||seen[String(seq)]||slots[String(loc)])throw new Error("队伍忍者或位置重复／无效");
     seen[String(seq)]=true;slots[String(loc)]=true;preset.push({sequence:uint(seq),location:loc});
    }
    }
    if(!teams.some(function(t:Array,...rest):Boolean{return t.length>0;}))throw new Error("缺少首发队伍");
    if(startSlot&&(!teams[startSlot]||!teams[startSlot].length))throw new Error("首发队伍为空");
    worshipStarts[key]=startSlot;worshipPresets[key]=teams;return {version:1,code:"ok"};
   }catch(error:*){return {version:1,code:"invalid_team",message:String(error).substr(0,180)};}
  }
  private static var worshipActiveTeam:Array=[],worshipFallback:Boolean=false,worshipSearchBudget:int=0;
  private static function worshipPlace(candidates:Array,index:int,left:int,used:int,plan:Array,locations:Object):Boolean {
   if(left==0)return true;
   if(index>=candidates.length||candidates.length-index<left||--worshipSearchBudget<=0)return false;
   var n:Object=candidates[index],h:int=int(n.cfg.occupyHeight),w:int=int(n.cfg.occupyWidth);
   if(h>=1&&h<=3&&w>=1&&w<=3){
    var slots:Array=[0,3,6,1,4,7,2,5,8];if(String(n.sequence) in locations)slots.unshift(int(locations[String(n.sequence)]));
    for each(var slot:int in slots){
     var row:int=int(slot/3),col:int=slot%3,mask:int=0;if(row+h>3||col+w>3)continue;
     for(var r:int=0;r<h;r++)for(var j:int=0;j<w;j++)mask|=1<<((row+r)*3+col+j);
     if(mask&used)continue;
     plan.push({sequence:uint(n.sequence),location:slot});
     if(worshipPlace(candidates,index+1,left-1,used|mask,plan,locations))return true;
     plan.pop();
    }
   }
   // Prefer the living main character. Its absence never prevents using the survivors.
   return n.sequence!=0&&worshipPlace(candidates,index+1,left,used,plan,locations);
  }
  private static function worshipSurvivors(m:Object):Array {
   var candidates:Array=[],locations:Object={},plan:Array=[];
   for each(var n:Object in m.packageNinjas)if(n.detail&&n.detail.life>0&&n.cfg)candidates.push(n);
   candidates.sort(function(a:Object,b:Object):int{if(a.sequence==0)return -1;if(b.sequence==0)return 1;return worshipCompare(a,b);});
   for each(var a:Object in m.formation.arranges)locations[String(a.sequence)]=int(a.location);
   for(var size:int=Math.min(4,candidates.length);size>0;size--){
    worshipSearchBudget=20000;
    if(worshipPlace(candidates,0,size,0,plan,locations))return plan;
   }
   return [];
  }
  private static var worshipRebuilding:Boolean=false;
  // Count only confirmed casualties. A missing fighter cannot be revived into this preset.
  private static function worshipCasualties(m:Object,slot:int):int {
   var team:Array=worshipTeams[slot] as Array;
   if(!team||team.length!=4)return 5;
   var dead:int=0;
   for each(var target:Object in team){
    var n:Object=worshipNinja(m,target.sequence);
    if(!n||!n.cfg||!n.detail)return 5;
    if(n.detail.life<=0)dead++;
   }
   return dead;
  }
  private static function selectWorshipLineup(m:Object,cost:int,medicine:int):Boolean {
   var capacity:int=Math.min(Math.max(0,int(m.maxRevive)-int(m.reviveTimes)),int(medicine/cost));
   if(!worshipFallback){
    var dead:int=worshipCasualties(m,worshipIndex);
    if(worshipIndex==0&&!worshipRebuilding&&dead){
     if(worshipCasualties(m,1)==0)worshipIndex=1;
     else worshipRebuilding=true;
    }
    if(worshipIndex==1 && worshipCasualties(m,1)>0){worshipIndex=0;worshipRebuilding=true;}
    if(worshipIndex==0 && worshipRebuilding){
     dead=worshipCasualties(m,0);
     if(dead>4||dead>capacity){
      if(worshipTeams.length==1 && (dead>4||m.reviveTimes<m.maxRevive)){
       stop("首发预设无法完整上阵或复活药不足，未配置后备队");return false;
      }
      worshipIndex=2;
     }
    }
    if(worshipIndex==2){
     dead=worshipCasualties(m,2);
     if(worshipTeams[2] && worshipTeams[2].length && (dead>4||dead>capacity)){
      stop("一队无法复原，三队也凑不齐完整预设；已停止匹配，保留现有忍者和复活药");return false;
     }
     if(!worshipTeams[2]||!worshipTeams[2].length)worshipFallback=true;
    }
   }
   if(worshipFallback){
    worshipActiveTeam=worshipSurvivors(m);
    if(!worshipActiveTeam.length){stop("剩余忍者无法上阵");return false;}
   }else worshipActiveTeam=worshipTeams[worshipIndex];
   readInfo.formationPlan=worshipFallback?"survivors":worshipIndex==0&&worshipRebuilding?"revive_first":"preset";
   return true;
  }
  private static function worshipFormation(m:Object):Boolean {
   var n:Object,a:Object,c:Class,desired:Object={},target:Object,arranged:Object={},alive:int=0;
   for each(n in m.packageNinjas)if(n.detail&&n.detail.life>0)alive++;
   var bag:Object=model("bag"),medicine:int=bag?int(bag.getTotalItemNumById(10200011)):0,cost:int=40;
   if(worshipField){
    var tech:Object=model(String(cls("def.ModelDef")["GUILD_TECH"]));
    if(!tech){stop("组织科技资料尚未加载，无法确认斗祭复活费用");return false;}
    cost=tech.isAlivedPolicyEffect([cls("serverProto.guild.ProtoGuildTechEffectId")["PROTO_GUILD_TECH_EFFECT_ID_WAR_WORSHIP_REVIVE_COST"]])?40:50;
   }
   if(!selectWorshipLineup(m,cost,medicine))return false;
   readInfo.medicine=medicine;readInfo.reviveCost=cost;readInfo.team=worshipActiveTeam;readInfo.fallback=worshipFallback;
   readInfo.presetSlot=worshipFallback?0:worshipIndex+1;
   // Validate the complete preset before changing any position or consuming an item.
   var occupied:Object={};
   for each(target in worshipActiveTeam){
    n=worshipNinja(m,target.sequence);if(!n||!n.cfg||!n.detail){stop("所选队伍中有未携带的忍者，请在斗祭中选好该队伍后再开始");return false;}
    desired[String(target.sequence)]=target;
    var h:int=int(n.cfg.occupyHeight),w:int=int(n.cfg.occupyWidth),row:int=int(target.location/3),col:int=int(target.location)%3;
    if(h<1||w<1||h>3||w>3||row+h>3||col+w>3){stop("所选队伍站位不适合当前忍者体型，请重新保存阵容");return false;}
    for(var r:int=0;r<h;r++)for(var j:int=0;j<w;j++){var cell:String=String((row+r)*3+col+j);if(occupied[cell]){stop("所选队伍的忍者占位重叠，请重新保存阵容");return false;}occupied[cell]=true;}
   }
   for each(target in worshipActiveTeam){
    n=worshipNinja(m,target.sequence);
    if(n.detail.life<=0){
     if(alive==0||m.reviveTimes>=m.maxRevive||medicine<cost){stop("所选队伍成员已战败，复活药不足；已停止（仍有复活次数，未自动购买）");return false;}
     worshipPending={kind:"revive",sequence:uint(n.sequence),revives:uint(m.reviveTimes)};
     c=cls(WORSHIP+"command.ReLeftCommand");var cmd:Object=new c();cmd.ninja=n;
     requestWorship(cmd,"worship_revive","使用已有 "+cost+" 个复活药复活 "+(n.sequence==0?"主角":String(n.cfg.name)));return false;
    }
   }
   c=cls("ninja.command.OperateFormationCommand");var ft:int=int(cls("serverProto.formation.FormationType")[worshipField?"FORMATION_TYPE_WARWORSHIP":"FORMATION_TYPE_WARWORSHIP2"]);
   for each(a in m.formation.arranges){
    target=desired[String(a.sequence)];
    if(!target||int(a.location)!=int(target.location)){
     worshipPending={kind:"remove",sequence:uint(a.sequence)};
     requestWorship(new c(1,uint(a.sequence),uint(a.location),ft),"worship_arrange","移出与所选队伍或站位不同的忍者");return false;
    }arranged[String(a.sequence)]=true;
   }
   for each(target in worshipActiveTeam)if(!arranged[String(target.sequence)]){
    worshipPending={kind:"add",sequence:uint(target.sequence),location:int(target.location)};
    requestWorship(new c(0,uint(target.sequence),uint(target.location),ft),"worship_arrange","按预设忍者与站位布阵");return false;
   }
   return true;
  }
  private static function worshipStep():void {
   var m:Object=model(worshipModelId),p:Object=find(WORSHIP_MAIN),choose:Object=find(WORSHIP_CHOOSE),apply:Object=find(WORSHIP_APPLY),a:Array,n:Object;
   if(m&&m.rewardInfo)readInfo={battles:battles,wins:m.rewardInfo.winBattle4.current,winTarget:m.rewardInfo.winBattle4.total,finished:m.rewardInfo.finishedBattle.current,killed:m.rewardInfo.killedNinja.current,revives:m.reviveTimes,reviveLimit:m.maxRevive,revivedThisRun:worshipRevived,fallback:worshipFallback,teamSize:worshipActiveTeam.length};
   if(phase=="battle"){
    if(battleStarted)worshipMatching=false;
    if(!battleStarted){
     a=p?read(p):null;if(a&&a[3]&&a[3].m_returnStatus==0&&a[1].mouseEnabled&&new Date().time-entered>2000){stop("斗祭匹配未进入等待状态，已停止，未重复请求");return;}
     if(new Date().time-entered>180000){stop("斗祭匹配等待超过 3 分钟，已取消本轮匹配");return;}
     blocked="waiting_worship_match";
    }
    battleStep();return;
   }
   if(p)owner=p;else if(apply)owner=apply;
   // These are the two exact completion notices generated by this activity.
   if(confirmKnown(worshipField?["本次斗祭战场中你的忍者已全部战败，无法继续战斗。已经达成的奖励会在战场结束后以邮件形式发送至邮箱，期待下次斗祭战场中你的活跃。","恭喜你完成了本次斗祭战场，所有已达成的挑战奖励会在战场结束时以邮件形式发送至邮箱，期待下次斗祭战场中你的活跃。"]:["本次斗祭竞技场中你的忍者已全部战败，无法继续战斗。","恭喜你完成了本次斗祭竞技场。"])){
    worshipEnding=true;if(confirmOwner)worshipEndSeen=true;if(phase!="worship_rewards")go("worship_rewards");return;
   }
   var gift:Object=find(P+"crew.module.bag.gift.CommGiftView");
   if(worshipEnding&&gift){if(rewardOwner!==gift&&click(gift.content.close_btn,"确认斗祭结算奖励"))rewardOwner=gift;return;}
   if(worshipEnding){
    if(!p&&!apply&&!gift&&worshipEndSeen){stop(worshipField?"斗祭战场已结束，已确认提示；已达成奖励由游戏活动结束后发邮件":"斗祭竞技场已结束，已确认游戏结算与奖励窗口",true);return;}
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
    if(phase=="worship_signup"&&!m.isSignIn){stop("斗祭报名结果未确认，未重复报名，请查看游戏提示");return;}
    if(!exposed(apply))return;a=read(apply);
    if(!m.isWorshipTime){complete(worshipLabel+"当前未开放，本轮跳过");return;}
    if(!m.isCanEnter){complete(worshipLabel+"本轮未开放参战，已跳过");return;}
    if(m.rewardInfo.isComplete||m.chooseNinjaNum==0){complete("斗祭本轮已完成或已无存活忍者，未发起战斗");return;}
    if(phase=="worship_enter"){blocked="waiting_worship_enter";return;}
    if(click(a[1],m.isSignIn?"进入"+worshipLabel:"打开斗祭报名布阵"))go("worship_enter");return;
   }
   if(!p){blocked="waiting_worship_panel";return;}
   if(!exposed(p))return;a=read(p);
   if(!a[4]||!m.formation||!m.packageNinjas){blocked="waiting_worship_roster";return;}
   if(phase=="worship_ui_refresh"&&m.formation===worshipUi){blocked="waiting_worship_roster";return;}
   if(m.rewardInfo.isComplete||m.enableFightNinjaNum==0||!m.isFightTime){worshipEnding=true;go("worship_rewards");blocked="waiting_worship_rewards";return;}
   if(phase=="settlement"){
    if(!worshipFallback&&(!battleWon||worshipCasualties(m,worshipIndex)>0)){
     if(worshipIndex==0&&!worshipRebuilding)worshipIndex=1;
     else if(worshipIndex==1){worshipIndex=0;worshipRebuilding=true;}
     else if(worshipIndex==2&&(!battleWon||worshipCasualties(m,2)==4))worshipFallback=true;
    }
    go("worship_ready");lastAction="战斗已结束，检查存活忍者与奖励进度";
   }
   if(m.teamModel.isJoined||m.taskModel.isEscorting){stop("组队或押镖状态不能参加斗祭，请先手动退出对应状态");return;}
   if(!worshipFormation(m))return;
   if(!a[1].visible||!a[1].mouseEnabled||!a[1].enabled){blocked="waiting_worship_start";return;}
   if(!worshipPreferred.length)for each(row in m.formation.arranges){worshipPreferred.push(uint(row.sequence));worshipLocations[String(row.sequence)]=int(row.location);}
   armBattle();worshipMatching=true;
   if(!click(a[1],"斗祭开始匹配（正常参战）")){worshipMatching=false;expectedBattle=false;go("worship_ready");}
  }

  // Timed activities use the original entry, movement and battle handlers.
  private static const WB_ENTRY:String=P+"worldBoss.view.EntryPanelView";
  private static const WB_REWARD:String=P+"worldBoss.view.reward.WorldBossRewardWindow";
  private static const CAT_ENTRY:String=P+"knowledgeTest.view.panel.KnowledgeTestSignupView";
  private static const CAT_MAIN:String=P+"knowledgeTest.view.scene.KnowledgeTestMainView";
  private static const CAT_REWARD:String=P+"knowledgeTest.view.panel.KnowledgeTestAwardView";
  private static var timedPreview:Boolean=false,timedSeen:Boolean=false,worldBossOwned:Boolean=false,catMoveOwned:Boolean=false;
  private static var timedStarted:Number=0,timedActionAt:Number=0,catSignupSent:int=-1;
  private static var catQuestion:Object,catQuestionKey:String="",catAnsweredKey:String="";
  private static var timedLease:Timer;
  private static var catBetEnabled:Boolean=false,catBetPending:Boolean=false,catBetConfirmed:Boolean=false,catBetChecked:Boolean=false;
  private static var catBetId:int=0,catBetCost:int=0,catBetName:String="",catBetNote:String="",catBetStatus:String="unchecked";
  private static var catBetWaitAt:Number=0,catBetSentAt:Number=0;
  private static var bossEnterAttempts:int=0,bossStarted:int=0,bossSettled:int=0,bossRouteRetries:int=0;
  private static var bossProgressAt:Number=0;
  private static function bossScene(id:int):Boolean {return id>0&&cls("world.SceneConfig")["isWorldBoss"](id);}
  private static function bossOccupied():Boolean {
   var g:Object=cls("base.ApplicationData")["singleton"].globelInfo;
   return g&&(bossScene(g.sceneId)||bossScene(g.sceneToId));
  }
  private static function isTimed(name:String):Boolean {return name=="world_boss"||name=="cat_quiz";}
  private static function timedModel():Object {return cls("worldBoss.model.WBModel")["getInstance"]();}
  private static function worldBossMap():Object {var e:Object=executer("worldBoss.IWorldBoss");return e?read(e)[0]:null;}
  private static function timedPhase(name:String):void {if(phase!=name)go(name);}
  private static function timedHeartbeat(e:Event):void {
   if(running&&isTimed(task)&&new Date().time-(lastStep>0?lastStep:timedStarted)>10000)stop("活动通道中断，已停止自动推进");
  }
  private static function timedRelease():void {
   if(timedLease){timedLease.stop();timedLease.removeEventListener(TimerEvent.TIMER,timedHeartbeat);timedLease=null;}
   if(worldBossOwned){worldBossOwned=false;var m:Object=timedModel();m.stopAutoBattle();if(m.autoBattleFlag)m.autoBattleFlag=false;}
   if(catMoveOwned){catMoveOwned=false;command("player.commands.StopSelfMoveCommand");}
  }
  private static function timedBegin(preview:Boolean):void {
   timedPreview=preview;timedSeen=false;worldBossOwned=catMoveOwned=false;timedStarted=new Date().time;timedActionAt=0;
   catSignupSent=-1;catQuestion=null;catWaitSeconds=-1;catWaitRound=-1;catQuestionKey=catAnsweredKey="";readInfo={preview:preview};
   catBetPending=catBetConfirmed=catBetChecked=false;catBetId=catBetCost=0;catBetName=catBetNote="";catBetStatus="unchecked";catBetWaitAt=catBetSentAt=0;
   timedLease=new Timer(1000);timedLease.addEventListener(TimerEvent.TIMER,timedHeartbeat);timedLease.start();
   if(task=="world_boss"){
    bossEnterAttempts=bossStarted=bossSettled=bossRouteRetries=0;bossProgressAt=0;
    if(preview&&!owner&&!bossOccupied()){
     var data:Object=timedModel();
     if(!data.worldBossList||!data.worldBossList.length||!data.nextWorldBoss){stop("九尾介绍页数据尚未加载；仅预览不发起入场");return;}
     command("worldBoss.command.OpenWorldBossCommand");
    }
   }else if(!owner&&catScene()!=1)command("knowledgeTest.command.OpenKnowledgeTestCommand");
   lastAction=preview?"打开活动页面（仅测试，不自动报名或战斗）":"打开活动原生入口";
  }
  private static function finishWorldBoss():void {
   readInfo.bossSettled=bossSettled;readInfo.bossClosed=true;
   if(bossSettled>0)stop("九尾已结束，确认结算 "+bossSettled+" 场战斗",true);
   else stop("九尾已结束并离场，未确认任何战斗结算，保留待检查");
  }
  private static function worldBossStep():void {
   var reward:Object=find(WB_REWARD),m:Object=timedModel();
   var g:Object=cls("base.ApplicationData")["singleton"].globelInfo;
   var inside:Boolean=g&&g.sceneId==g.sceneToId&&bossScene(g.sceneId);
   readInfo={preview:timedPreview,state:int(m.state),remaining:int(m.todayLeftTimes),revivalSeconds:int(m.revivalTime),battles:battles,
    scene:g?g.sceneId:0,targetScene:g?g.sceneToId:0,enteredMap:inside,entryAttempts:bossEnterAttempts,
    autoBattle:Boolean(m.autoBattleFlag),statusReady:Boolean(m.status),bossStarted:bossStarted,bossSettled:bossSettled};
   if(timedPreview){
    var map:Object=worldBossMap();
    if(find(WB_ENTRY)||map&&map.showing||reward)stop("九尾页面已打开，供手动测试；未启动自动战斗",true);
    return;
   }
   if(phase=="battle"){
    battleStep();
    if(phase=="settlement"){
     if(battleFinished&&bossStarted>bossSettled)bossSettled++;
     go("world_boss_wait");bossProgressAt=new Date().time;
     lastAction="九尾已确认战斗结算 "+bossSettled+" 场";readInfo.bossSettled=bossSettled;
    }
    return;
   }
   if(reward&&(inside||timedSeen)){
    timedPhase("world_boss_reward");
    if(click(read(reward)[0].exitBtn,"九尾结算后退出"))finishWorldBoss();
    return;
   }
   if(inside){
    if(!timedSeen){timedSeen=true;lastAction="已确认进入九尾地图";}
    if(m.isFinish||int(m.state)==3){
     timedPhase("world_boss_reward");
     // Let the game's own reward notification open its result window first.
     if(new Date().time-entered>8000){command("worldBoss.command.GetOutWorldBossMapCommand");finishWorldBoss();}return;
    }
    if(!m.status||("hasTodayLeftTimes" in m.status&&!m.status.hasTodayLeftTimes)){
     timedPhase("world_boss_wait");blocked="waiting_world_boss_status";return;
    }
    if(int(m.todayLeftTimes)<=0&&!m.waitForSpecialBattle){
     timedPhase("world_boss_wait");lastAction="九尾剩余次数为零，留在场内等待结算";return;
    }
    if(int(m.state)!=1&&int(m.state)!=2){timedPhase("world_boss_wait");blocked="waiting_world_boss_open";return;}
    if(battle.isFighting)return;
    if(!worldBossOwned){
     for each(var box:Object in boxes())if(box.isShow&&box.modal){blocked="modal:"+type(box);return;}
     worldBossOwned=true;
     // Same model setter as TC_View.autoBattleClickHandler, independent of checkbox rendering.
     if(!m.autoBattleFlag)m.autoBattleFlag=true;
     if(!m.autoBattleFlag){worldBossOwned=false;stop("九尾自动战斗未启用，请检查游戏状态");return;}
     bossProgressAt=new Date().time;lastAction="已启用九尾原生自动战斗，等待实际开战";
     readInfo.autoBattle=true;
    }
    // Some encounters expose the normal preparation panel before the START event.
    var pre:Object=executer("prewarLogic"),prep:Array=pre?read(pre):null;
    if(prep&&prep[1]&&prep[0]&&prep[0].stage&&!expectedBattle&&!battle.isFighting){armBattle();battleStep();return;}
    if(phase=="battle")return;
    if(!m.autoBattleFlag){stop("九尾原生自动战斗已关闭，已结算 "+bossSettled+" 场");return;}
    if(int(m.state)==2&&m.status.isDead==0&&!m.waitForSpecialBattle&&g.sceneId==1602001&&
       bossRouteRetries<2&&new Date().time-bossProgressAt>=20000){
     for each(var routeBox:Object in boxes())if(routeBox.isShow&&routeBox.modal){blocked="modal:"+type(routeBox);return;}
     bossRouteRetries++;bossProgressAt=new Date().time;
     lastAction="九尾尚未开战，重新启动游戏原生寻路（"+bossRouteRetries+"/2）";
     m.startAutoBattle();
    }
    timedPhase(int(m.state)==1?"world_boss_preheat":m.status&&int(m.status.isDead)==1?"world_boss_revive":"world_boss_wait");
    return;
   }
   if(timedSeen&&(m.isFinish||int(m.state)==3)){finishWorldBoss();return;}
   if(timedSeen){timedSeen=false;worldBossOwned=false;}
   timedPhase("world_boss_entry");
   if(!g||!g.sceneId||g.sceneId!=g.sceneToId||bossScene(g.sceneToId)){blocked="waiting_activity_enter";return;}
   if(bossEnterAttempts&&m.status&&int(m.state)==3){
    stop("游戏已报告九尾活动结束，未确认入场");return;
   }
   var now:Number=new Date().time;
   if(now-timedActionAt>=15000){
    timedActionAt=now;bossEnterAttempts++;
    lastAction="第 "+bossEnterAttempts+" 次尝试九尾入场，等待地图确认";
    // EntryPanelView.onMatchBtn uses this command. The game owns the status check and scene transition.
    command("worldBoss.command.GoIntoWorldBossMapCommand");
   }
   blocked="waiting_activity_enter";
  }
  private static function catSignature(q:Object):String {return q?String(q.no)+"|"+String(q.question)+"|"+q.answerList.join("\u001f"):"";}
  private static function catBetInfo():void {
   readInfo.betEnabled=catBetEnabled;readInfo.betName=catBetName;readInfo.betCost=catBetCost;
   readInfo.betNote=catBetNote;readInfo.betStatus=catBetStatus;readInfo.betNpcId=catBetId;
  }
  private static function catBetSkip(note:String):Boolean {
   catBetChecked=true;catBetStatus="skipped";catBetNote=note;return false;
  }
  private static function catBetWait(note:String):Boolean {
   var now:Number=new Date().time;if(!catBetWaitAt)catBetWaitAt=now;
   if(now-catBetWaitAt>=10000)return catBetSkip(note+"，等待 10 秒仍未就绪，继续报名／入场");
   catBetStatus="waiting";catBetNote=note;timedPhase("cat_vote_ready");
   lastAction="喵问答押注准备："+note;blocked="waiting_cat_vote_ready";return true;
  }
  private static function catBet(a:Array):Boolean {
   var waiting:Boolean=catBetDecision(a);catBetInfo();return waiting;
  }
  private static function catBetDecision(a:Array):Boolean {
   var rsp:Object=a[1],balance:Number=Number(cls("base.ApplicationData")["singleton"].selfInfo.money);
   if(!catBetEnabled){catBetStatus="disabled";catBetNote="自动押注未启用";return false;}
   if(int(rsp.voteNpcId)>0){
    catBetStatus=(catBetPending||catBetStatus=="confirmed")&&int(rsp.voteNpcId)==catBetId?"confirmed":"already_supported";
    catBetPending=false;catBetChecked=true;catBetId=int(rsp.voteNpcId);
    catBetNote=catBetStatus=="confirmed"?"游戏已确认支持成功":"本期已支持，不重复押注";return false;
   }
   if(catBetPending){
    timedPhase("cat_vote");
    if(new Date().time-catBetSentAt>=15000){catBetStatus="unconfirmed";catBetNote="押注确认或回执超过 15 秒，未重发";stop(catBetNote);return true;}
    if(!catBetConfirmed){
     if(int(a[4])!=11000001||int(a[5])!=catBetCost||!isFinite(balance)||balance<catBetCost){catBetStatus="unconfirmed";catBetNote="押注确认前费用或铜币发生变化";stop("喵问答"+catBetNote+"，请手动处理确认框");return true;}
     confirmKnown(["确定要花费"+catBetCost+"铜币支持"+catBetName+"(一期只能支持一位忍者哦！)"]);
     if(confirmOwner)catBetConfirmed=true;
    }
    catBetStatus=catBetConfirmed?"submitted":"confirming";
    catBetNote=catBetConfirmed?"已确认铜币押注，等待游戏回执":"等待铜币押注确认窗口";
    blocked="waiting_cat_vote_reply";return true;
   }
   if(catBetChecked)return false;
   if(int(a[4])==0||int(a[5])<=0)return catBetWait("押注费用尚未加载");
   if(int(a[4])!=11000001||int(a[5])>100000)return catBetSkip("费用不符合最多 10 万铜币规则，跳过押注");
   catBetCost=int(a[5]);
   if(!isFinite(balance))return catBetWait("铜币余额尚未就绪");
   if(balance<catBetCost)return catBetSkip("铜币不足，跳过押注");
   var rows:Array=rsp.npcDataAry as Array,index:int=-1,votes:Number=-1;
   if(!rows||rows.length!=4)return catBetWait("候选忍者与票数尚未加载");
   for(var i:int=0;i<4;i++){
    if(!rows[i]||!isFinite(Number(rows[i].voteNum))||Number(rows[i].voteNum)<0)return catBetWait("候选忍者票数尚未就绪");
    if(Number(rows[i].voteNum)>votes){votes=Number(rows[i].voteNum);index=i;}
   }
   catBetId=int(rows[index].npcId);
   var cfg:Object=cls("cfgData.CFGDataLibs")["getRowData"](cls("cfgData.CFGDataEnum")["ENUM_KnowledgeTestNpcCFG"],catBetId);
   if(!cfg||!cfg.name)return catBetWait("支持对象信息尚未加载");
   catBetName=String(cfg.name);
   var button:Object=a[3]&&a[3].length>index?a[3][index]:null;
   if(!button||!button.enabled||!button.mouseEnabled)return catBetWait("支持按钮尚不可用或押注已截止");
   // Same per-account enabled control and handler as a manual click; hidden
   // background tabs must not silently skip betting while signup still runs.
   catBetPending=true;catBetSentAt=new Date().time;confirmOwner=null;go("cat_vote");
   catBetStatus="confirming";catBetNote="已选择当前得票最高者，等待铜币确认";
   lastAction="喵问答支持当前得票最高者："+catBetName+"（"+catBetCost+" 铜币）";
   button.dispatchEvent(new MouseEvent(MouseEvent.CLICK,true));return true;
  }
  private static function catReady(a:Array):Boolean {
   var q:Object=a[0]?a[0].question:null,ui:Object=a[3];
   // SHOW_ANSWER temporarily shares state 1. The live timer callback distinguishes
   // it from the real answer window, including the old-panel fade-out interval.
   return q&&q.hasQuestion&&int(a[1])==1&&int(a[2])>0&&a[5]===a[6]&&ui&&ui.content.visible&&ui.content.alpha>=.99&&!ui.answer.visible&&!ui.nextQuestion.visible;
  }
  private static var catWaitSeconds:int=-1,catWaitRound:int=-1;
  private static var outsideQuizSince:Number=0;
  private static function catScene():int {
   var g:Object=cls("base.ApplicationData")["singleton"].globelInfo,sc:Class=cls("world.SceneConfig");
   if(!g||!g.sceneId||g.sceneId!=g.sceneToId||!sc["getSceneInfo"](g.sceneId))return -1;
   return sc["isKnowledge"](g.sceneId)?1:0;
  }
  private static function pruneQuizPanels():void {
   var panels:Array=[];
   for each(var box:Object in boxes())if(box.isShow&&type(box)==CAT_MAIN)panels.push(box);
   if(!panels.length){outsideQuizSince=0;return;}
   var handler:Object=executer(cls("def.ExecuterDef")["KNOWLEDGE_TEST_VIEW"]);
   if(!handler)return;
   var live:Object=read(handler)[0];
   var now:Number=new Date().time;
   if(catScene()==0){
    if(!outsideQuizSince)outsideQuizSince=now;
   }else outsideQuizSince=0;
   for each(box in panels){
    if(box===live){
     if(!outsideQuizSince||now-outsideQuizSince<4000)continue;
     handler.__flDetachMainView();
    }
    cls(P+"ui.box.BoxManager")["hide"](box);box.destroy();
   }
  }
  private static function catMainPanel():Object {
   // The game may leave an old FullSceneMapBox in showingList when it creates
   // another one. Start/next-question events go only to the view executer's owner.
   for each(var box:Object in boxes())if(box.isShow&&type(box)==CAT_MAIN){
    var handler:Object=executer(cls("def.ExecuterDef")["KNOWLEDGE_TEST_VIEW"]);
    var live:Object=handler?read(handler)[0]:null;
    return live&&live.isShow&&type(live)==CAT_MAIN&&boxes().indexOf(live)>=0?live:null;
   }
   return null;
  }
  private static function catStep():void {
   var award:Object=find(CAT_REWARD),p:Object=catMainPanel(),signup:Object=(!award&&!p)?find(CAT_ENTRY):null,a:Array,q:Object;
   if(timedPreview){if(signup||p||award)stop("喵问答页面已打开，供手动测试；未自动报名或作答",true);return;}
   if(award){timedPhase("cat_reward");if(click(read(award)[0].confirmBtn,"确认喵问答结算"))stop("喵问答结算已确认",true);return;}
   if(p&&catScene()!=0){
    timedSeen=true;owner=p;a=read(p);q=a[0]?a[0].question:null;
    readInfo={preview:false,number:q?int(q.no)+1:0,remainingSeconds:int(a[2]),score:a[0]?a[0].userScore:0};catBetInfo();
    if(!catReady(a)){
     timedPhase("cat_wait");
     var seconds:int=int(a[2]),round:int=int(readInfo.number);
     if(seconds>=0&&(round!=catWaitRound||seconds<catWaitSeconds||catWaitSeconds<0))entered=new Date().time;
     catWaitRound=round;catWaitSeconds=seconds;
     readInfo.waitProgressAt=entered;
     lastAction=seconds>0?"等待游戏倒计时":"等待游戏发布题目";
     return;
    }
    var key:String=catSignature(q);
    if(catAnsweredKey==key){timedPhase("cat_answer_wait");return;}
    // FullSceneMapBox's UI is in a separate layer; inspect unrelated modal boxes
    // instead of treating that UI as a child of the scene box.
    for each(var b:Object in boxes())if(b.isShow&&b.modal&&b!==p){blocked="modal:"+type(b);return;}
    catQuestion=q;catQuestionKey=key;
    readInfo.question=String(q.question);readInfo.options=q.answerList.concat();readInfo.excluded=q.dislodgeErrAnswerList.concat();readInfo.hasImage=Boolean(q.hasIcon);
    timedPhase("cat_answer");return;
   }
   if(timedSeen){timedPhase("cat_reward");blocked="waiting_cat_result";return;}
   if(!signup){blocked="waiting_activity_page";return;}
   owner=signup;a=read(signup);var response:Object=a[1];
   if(!response){blocked="waiting_activity_state";return;}
   var stateId:int=int(response.state);readInfo={preview:false,state:stateId};catBetInfo();
   if(stateId==0||stateId==4){complete("喵问答当前不能报名／进入，已跳过；可用测试按钮打开页面");return;}
   if(catBet(a))return;
   if(stateId==2){timedPhase("cat_signup_wait");lastAction="服务器已确认报名，等待开放入场";return;}
   if(stateId!=1&&stateId!=3){stop("喵问答返回未知报名状态，未继续");return;}
   if(catSignupSent==stateId){blocked="waiting_activity_enter";return;}
   if(!a[0].mouseEnabled){blocked="waiting_activity_state";return;}
   // Native eligibility and the signup handler are per account. A background
   // tab may hide the whole panel even when its signup button is enabled.
   if(!a[2]||!a[2].signIn){blocked="waiting_activity_state";return;}
   catSignupSent=stateId;go("timed_enter");
   lastAction=stateId==1?"喵问答免费报名":"进入喵问答场地";
   a[0].dispatchEvent(new MouseEvent(MouseEvent.CLICK,true));
  }
  private static function catAnswer(index:int):void {
   if(!running||task!="cat_quiz"||phase!="cat_answer")return;
   var p:Object=catMainPanel(),a:Array=p?read(p):null;
   if(!a||!catReady(a)||a[0].question!==catQuestion||catSignature(catQuestion)!=catQuestionKey){catQuestion=null;go("cat_wait");return;}
   if(index<0||index>=catQuestion.answerList.length||catQuestion.dislodgeErrAnswerList.indexOf(index)>=0)throw new Error("无效或已排除的喵问答选项");
   for each(var b:Object in boxes())if(b.isShow&&b.modal&&b!==p){blocked="modal:"+type(b);return;}
   var npcs:Object=model("npc.NpcModel"),npc:Object=npcs?npcs.getNpcByListId(27000501+index):null;
   var cfg:Object=npc?npc.getCfg():null;
   if(!cfg){blocked="waiting_cat_answer_npc";return;}
   // Exactly the same command and 50px approach radius as StrangerNpc.onMouseDown.
   var c:Class=cls("player.commands.SelfMoveToNpcCommand"),move:Object=new c(cfg.id,50);
   catMoveOwned=true;catAnsweredKey=catQuestionKey;lastAction="喵问答：走向选项 "+String.fromCharCode(65+index);go("cat_answer_wait");move["call"]();
  }


  private static var boardData:Object,boardHost:Object,boardText:TextField,boardOriginal:String="",boardRendered:String="",boardClickAt:Number=0,boardConsumeClick:Boolean=false;
  private static var boardWatch:int=0,boardWatchRows:Array=[];
  private static var hubDay:int=0,hubMask:int=0,hubQuery:Object,hubQueryAt:Number=0;
  private static var progressReset:int=0,hubTasksReady:Boolean=false;
  public static function resetProgressCache(epoch:int):int {
   if(epoch<=progressReset)return progressReset;
   progressReset=epoch;releaseHubRead();hubMask=0;hubQueryAt=0;hubTasksReady=false;
   releaseObservation();observationStart=0;observationPublished="";observationMask=0;
   return progressReset;
  }
  private static function hubTasksReply(e:Event):void {
   if(e.currentTarget!==hubQuery)return;
   releaseHubRead();hubTasksReady=e.type=="finish";hubQueryAt=hubTasksReady?0:new Date().time;
  }
  private static function releaseHubRead():void {
   if(hubQuery){hubQuery.removeEventListener("finish",hubReply);hubQuery.removeEventListener("faild",hubReply);hubQuery.removeEventListener("finish",hubTasksReply);hubQuery.removeEventListener("faild",hubTasksReply);hubQuery=null;}
  }
  // Bit positions correspond to the helper's HUB_RESULTS. Keep the first five stable.
  private static const hubDailyBits:Array=[5,6,7,8,9,10,1,11,2]; // 55090–55098
  private static const hubPoints:Object={2101:12,1901:15,601:16,1401:17,401:18,402:18,403:18,404:18,201:19,2501:20,3001:22,2901:23,1501:3,2801:4};
  private static function hubReply(e:Event):void {
   if(e.currentTarget!==hubQuery)return;
   releaseHubRead();
   if(e.type!="finish")return;
   try{
    var m:Object=model("activityHub");
    var prizes:Object=m&&m.dailyItemStore?m.dailyItemStore.items:null;
    if(prizes&&prizes.length>0&&prizes.length<=32){
     var allClaimed:Boolean=true,prizeIds:Object={};
     for each(var prize:Object in prizes){
      if(!prize||!prize.hasId||prizeIds[prize.id]||!prize.hasExchangeCount||prize.exchangeCount<=0){allClaimed=false;break;}
      prizeIds[prize.id]=true;
     }
     if(allClaimed)hubMask|=1<<27;
    }
    for each(var row:Object in m.itemDatas){
     if(row.type!=2||!row.id)continue; // TYPE_TODAY_ITEM, as displayed by the game.
     var cfg:Object=cls("hud.data.ActivityHubConfig")["instance"].getCfg(row.id);
     if(!cfg)continue;
     if(cfg.aid==101&&row.allTime>0&&row.remainderTime==0)hubMask|=1;
     if(row.finish===true&&cfg.aid in hubPoints)hubMask|=1<<int(hubPoints[cfg.aid]);
     if((row.status==2||row.status==3)&&row.allTime>0&&row.remainderTime==0){
      if(cfg.aid==2601)hubMask|=1<<21;
      if(cfg.aid==1801&&(row.id==3||row.id==4))hubMask|=1<<(row.id==3?13:14);
     }
    }
    // DailyActivityView constructs its rows from the DAILY task conditions.
    var tasks:Object=model("task");
    for each(var t:Object in tasks.getTaskInfosByType(cls("task.defs.TaskTypeDef")["DAILY"])){
     if(t.id<55090||t.id>55098)continue;
     if(!t.conditions||!t.conditions.length||!t.cfg||!t.cfg.conditions||!t.cfg.conditions.length)continue;
     var target:int=int(t.cfg.conditions[0].num),values:Object=t.conditions[0].data;
     if(t.state==cls("task.defs.TaskStateDef")["FAILED"]||target<=0||!values||!values.length||int(values[0])<target)continue;
     hubMask|=1<<int(hubDailyBits[t.id-55090]);
    }
    if((hubMask&(1<<11))&&!running&&tasks.wantedRemainderNum===0){
     var states:Class=cls("task.defs.TaskStateDef");
     var wantedRows:Array=tasks.getTaskInfosByType(cls("task.defs.TaskTypeDef")["WANTED"]);
     var settled:Boolean=wantedRows&&wantedRows.length>0;
     for each(var line:Object in wantedRows){
      if(!line||(line.state!==states["RECEIVE_ABLE"]&&line.state!==states["COMMITED"]))settled=false;
     }
     if(settled&&!find(WANTED_REWARD)&&!find(WANTED_CONFIRM))hubMask|=1<<24;
    }
    if(!(hubMask&(1<<26))&&sealedLimit(false))hubMask|=1<<26;
    if((hubMask&(1<<9))&&!running){
     var view:Object=find(PANELS.survival);
     if(view&&view.isShow&&exposed(view)){
      var controls:Array=read(view),exp:Object=controls[0].expeditionInfo;
      if(exp&&exp.maxScore>0&&exp.score>=exp.maxScore&&exp.remainResetCount===0&&
         exp.boxDataAry&&exp.boxDataAry.length>0&&!controls[4]()&&!find(P+"crew.module.bag.gift.CommGiftView"))hubMask|=1<<25;
     }
    }
   }catch(dataError:*){}
  }
  include "DailyObservation.asinc"
  public static function dailyHubProgress(day:int):int {
   if(hubDay!=day){releaseHubRead();hubDay=day;hubMask=0;hubQueryAt=0;hubTasksReady=false;}
   var now:Number=new Date().time;
   if(hubQuery&&now-hubQueryAt>=30000)releaseHubRead();
   if(!hubQuery&&(!hubQueryAt||now-hubQueryAt>=90000)){
    hubQueryAt=now;
    try{
     var c:Class=cls(hubTasksReady?"hud.command.RequestActivityHubItemDataCommand":"task.commands.RequestTaskListCommand");hubQuery=new c();
     var reply:Function=hubTasksReady?hubReply:hubTasksReply;
     hubQuery.addEventListener("finish",reply);hubQuery.addEventListener("faild",reply);hubQuery.call();
    }catch(unavailable:*){releaseHubRead();}
   }
   return hubMask;
  }
  public static function updateTaskBoard(data:Object,watch:int=-1,watchRows:Array=null):void {
   if(watch>=0&&watch<=4){boardWatch=watch;boardWatchRows=watchRows&&watchRows.length<=64?watchRows:[];}
   boardData=data&&data.rows is Array&&data.rows.length<=64?data:null;if(!boardHost)boardScanAt=0;taskBoardTick();
  }
  private static function boardEscape(s:String):String{return s.replace(/&/g,"&amp;").replace(/</g,"&lt;").replace(/>/g,"&gt;").replace(/"/g,"&quot;");}
  private static var boardBudget:int=0,boardScanAt:Number=0;
  private static function boardFind(root:DisplayObjectContainer,depth:int=0):Object {
   if(depth>15||boardBudget<=0)return null;
   for(var i:int=root.numChildren-1;i>=0;i--){
    if(--boardBudget<0)return null;var child:DisplayObject=root.getChildAt(i);
    if(type(child)==P+"task.views.TaskTrackPanel")return child;
    if(child is DisplayObjectContainer){var found:Object=boardFind(child as DisplayObjectContainer,depth+1);if(found)return found;}
   }return null;
  }
  private static function boardLink(e:TextEvent):void {
   if(e.text!="flashlite_daily_start"&&e.text!="flashlite_daily_bag")return;
   e.stopImmediatePropagation();boardConsumeClick=true;
   if(new Date().time-boardClickAt<1200)return;boardClickAt=new Date().time;
   if(e.text=="flashlite_daily_bag"){
    try{var c:Class=cls("crew.cmd.OpenCrewCommand");var cmd:Object=new c(1,1,null,0);cmd.call();}catch(bagError:*){}return;
   }
   try{ExternalInterface.call("console.log","FLASHLITE_DAILY_START");}catch(error:*){}
  }
  private static function boardMouse(e:MouseEvent):void {
   var index:int=boardText?boardText.getCharIndexAtPoint(e.localX,e.localY):-1;
   var url:String=index>=0?boardText.getTextFormat(index,index+1).url:"";
   var own:Boolean=url=="event:flashlite_daily_start"||url=="event:flashlite_daily_bag";
   if(boardConsumeClick||own){boardConsumeClick=false;e.stopImmediatePropagation();}
  }
  private static function boardStamina():String {
   try{
    var bag:Object=cls("bag.utils.BagUtils")["model"];
    if(!bag)return "储备体力：读取中";
    var normal:Number=Number(bag.getTotalItemNumById(10200009)),small:Number=Number(bag.getTotalItemNumById(10200010));
    if(isNaN(normal)||isNaN(small)||!isFinite(normal)||!isFinite(small)||normal<0||small<0)return "储备体力：读取中";
    return "储备体力："+String(50*normal+10*small)+"<br>药水："+normal+"／小药水："+small;
   }catch(error:*){return "储备体力：读取中";}
  }
  private static function boardDetach():void {
   if(boardText){boardText.removeEventListener(TextEvent.LINK,boardLink);boardText.removeEventListener(MouseEvent.CLICK,boardMouse);}
   boardHost=null;boardText=null;boardOriginal=boardRendered="";
  }
  private static function taskBoardTick():void {
   try{
    var root:DisplayObjectContainer=cls(P+"ui.layer.LayerManager")["singleton"].stage as DisplayObjectContainer;
    if(!root)return;
    if(!boardHost||!boardHost.stage){
     if(new Date().time-boardScanAt<3000)return;boardScanAt=new Date().time;boardBudget=2500;boardDetach();boardHost=boardFind(root);
    }
    if(!boardHost||!("__flDailyRead" in boardHost))return;
    var access:Array=boardHost.__flDailyRead(),ui:Object=access[0];
    if(!ui||!ui.body||!(ui.body.txt is TextField))return;
    var field:TextField=ui.body.txt;
    if(boardText!==field){
     if(boardText){boardText.removeEventListener(TextEvent.LINK,boardLink);boardText.removeEventListener(MouseEvent.CLICK,boardMouse);}
     boardText=field;boardOriginal=field.htmlText;boardRendered="";
     field.addEventListener(TextEvent.LINK,boardLink,false,1000);field.addEventListener(MouseEvent.CLICK,boardMouse,false,1000);
    }
    if(field.htmlText!=boardRendered)boardOriginal=field.htmlText;
    var layoutChanged:Boolean=!field.wordWrap||!field.multiline;
    field.wordWrap=true;field.multiline=true;
    // Keep text inside the content area, clear of the original scrollbar.
    if("scrollBar" in ui.body&&ui.body.scrollBar){
     var available:Number=Number(ui.body.scrollBar.x)-field.x-4;
     if(available>80&&field.width>available){field.width=available;layoutChanged=true;}
    }
    var html:String='<p><font color="#6EE5FF"><a href="event:flashlite_daily_start"><u>自动完成</u></a></font></p>';
    html+='<p><font color="#66FF66"><a href="event:flashlite_daily_bag"><u>'+boardStamina()+'</u></a></font></p>';
    if(boardWatch==2)html+='<p><font color="#FFE06B">黑市监视中</font></p>';
    if(boardData&&Number(boardData.expires)>new Date().time){
     for each(var row:Object in boardData.rows){
      if(row.status=="completed")continue;
      var expired:Boolean=row.status=="running"&&new Date().time-Number(row.tick)>90000;
      var color:String=expired||row.status=="stopped"?"#FF9B88":row.status=="running"?"#FFE06B":"#CCCCCC";
      html+='<p><font color="'+color+'">'+boardEscape(String(row.label).substr(0,40))+'</font></p>';
     }
    }else html+=boardOriginal;
    // Flash normalizes HTML. Compare a separate source signature to avoid
    // rewriting every tick, resetting scroll, or duplicating the prefix.
    var signature:String=html;
    if(!layoutChanged&&boardRendered&&field.htmlText==boardRendered&&boardSignature==signature)return;
    var scroll:int=field.scrollV;field.htmlText=html;boardRendered=field.htmlText;boardSignature=signature;
    access[1]();field.scrollV=Math.min(scroll,field.maxScrollV);access[2]();access[3]();
   }catch(error:*){}
  }
  private static var boardSignature:String="";
  private static const ARENA:String=P+"arena.view.MainView";
  private static function isArena(name:String):Boolean{return name=="arena"||name=="arena_rank"||name=="arena_first";}
  include "ArenaControls.asinc"
  include "ArenaFirstButton.asinc"
  include "BattleEntry.asinc"
  public static function installArenaButton():void {
   bindBattleEntry();
   if(arenaButtonTimer)return;arenaButtonTimer=new Timer(750);arenaButtonTimer.addEventListener(TimerEvent.TIMER,arenaButtonTick);arenaButtonTimer.start();
  }
  private static function arenaButtonClick(e:MouseEvent):void {
   e.stopImmediatePropagation();
   var p:Object=find(ARENA);if(!p||!exposed(p)||p.model.m_tabIdx!=0||read(p)[1]!==arenaButtonHost||new Date().time-arenaButtonPending<1000)return;
   if(running&&task!="arena_rank")return;
   arenaButtonPending=new Date().time;
   // The host routes this explicit user click to the helper for this account.
   // Team presets stay in the existing private settings, never inside a SWF.
   try{ExternalInterface.call("console.log",running?"FLASHLITE_ARENA_RANK_STOP":"FLASHLITE_ARENA_RANK_START");}catch(error:*){}
   arenaButtonTick(null);
  }
  private static function arenaButtonTick(e:TimerEvent):void {
   try{flCollectionTick();}catch(flCollectionError:*){}
   bindBattleEntry();
   taskBoardTick();
   try{pruneQuizPanels();}catch(quizCleanupError:*){}
   try{
    var p:Object=find(ARENA),ui:Object=p?read(p)[1]:null;
    if(!p||!p.stage||!ui||!ui.stage||p.model.m_tabIdx!=0){releaseArenaButton();return;}
    paintArenaControls(ui);
   }catch(error:*){releaseArenaButton();}
  }
  private static var arenaFirst:ArenaRotation;
  private static var arenaPreset:Array=[],arenaCommand:Object,arenaReply:Boolean=false,arenaFailed:Boolean=false,arenaFinishEvent:String="",arenaFailEvent:String="";
  private static var arenaPending:Object,arenaClaims:int=0,arenaDowngrades:int=0,arenaMoves:int=0,arenaMatching:Boolean=false;
  private static function arenaRelease():void {
   if(arenaCommand){arenaCommand.removeEventListener(arenaFinishEvent,arenaResponse);arenaCommand.removeEventListener(arenaFailEvent,arenaResponse);}arenaCommand=null;arenaReply=arenaFailed=false;
  }
  private static function arenaResponse(e:Event):void {if(!running||!isArena(task)||e.currentTarget!==arenaCommand)return;arenaReply=true;arenaFailed=e.type==arenaFailEvent||("errorCode" in arenaCommand&&Boolean(arenaCommand.errorCode));}
  private static function arenaRequest(cmd:Object,next:String,label:String):void {
   arenaRelease();arenaCommand=cmd;arenaFinishEvent=String(cls("com.tencent.morefun.framework.base.CommandEvent")["FINISH"]);arenaFailEvent=String(cls("com.tencent.morefun.framework.base.CommandEvent")["FAILD"]);
   cmd.addEventListener(arenaFinishEvent,arenaResponse);cmd.addEventListener(arenaFailEvent,arenaResponse);go(next);lastAction=label;cmd["call"]();
  }
  private static function arenaQueryTasks():void {var c:Class=cls("task.commands.RequestTaskListCommand");arenaRequest(new c(),"arena_tasks","读取竞技场剩余任务和可领状态");}
  private static function arenaQueryTeam():void {var c:Class=cls(P+"arena.command.GetFormationPackageNinjaCommand");arenaRequest(new c(0),"arena_roster","读取竞技场忍者与阵容");}
  private static function arenaQueryNext():void {
   // First wins are granted by the game and confirmed via arenaWinFlag.
   // Leave ordinary daily quests untouched, including claims and difficulty.
   if(arenaFirst){arenaQueryTeam();return;}
   if(task!="arena_rank"){arenaQueryTasks();return;}
   var c:Class=cls(P+"arena.command.RequestNinjaTroopCommand");arenaRequest(new c(0),"arena_rank_status","重新读取服务器段位");
  }
  private static function arenaReached(m:Object):Boolean {
   var r:Object=m&&m.baseResponse?m.baseResponse.rankInfo:null;
   if(!r||int(r.rank)<1||int(r.rank)>9){stop("竞技场段位信息不完整，未继续匹配");return true;}
   var name:String=m.arenaBadgeDict&&m.arenaBadgeDict[int(r.rank)]?String(m.arenaBadgeDict[int(r.rank)].name):"段位 "+int(r.rank);
   readInfo={rank:int(r.rank),rankName:name,score:r.score,goal:"六道仙人",mode:"段位"};
   // The original Arena UI treats rank 9 as its terminal Six Paths tier.
   if(int(r.rank)>=9){stop("已达到六道仙人，停止段位匹配",true);return true;}
   return false;
  }
  private static function arenaNinja(m:Object,seq:uint):Object {for each(var list:Object in [m.formation_ninjas,m.storageNinjas])if(list)for each(var n:Object in list)if(uint(n.sequence)==seq)return n;return null;}
  private static function arenaConfiguration(op:String):Object {
   try{
    if(running)return state("already_running");
    if(op=="arena_roster"){
     var p:Object=find(ARENA),m:Object=p?p.model:null,team:Array=[];
     if(!m||m.m_tabIdx!=0||!m.formation||m.formation.arranges.length!=4||!exposed(p)||read(p)[2].visible)return {version:1,code:"roster_unavailable",message:"请在普通竞技场页面摆好 4 人阵容，退出匹配后读取"};
     for each(var a:Object in m.formation.arranges){var n:Object=arenaNinja(m,uint(a.sequence));if(!n||!n.cfg)throw new Error("忍者资料未加载");team.push({sequence:uint(a.sequence),location:int(a.location),name:a.sequence==0?"主角":String(n.cfg.name)});}
     return {version:1,code:"ok",team:team};
    }
    var parts:Array=op.substr("arena_team_".length).split(","),seen:Object={},slots:Object={},preset:Array=[];
    if(parts.length!=4)throw new Error("竞技场预设需要 4 位忍者");
    for each(var pair:String in parts){if(!/^\d{1,10}:[0-8]$/.test(pair))throw new Error("队伍格式无效");var v:Array=pair.split(":"),seq:Number=Number(v[0]),loc:int=int(v[1]);if(seq>4294967295||seen[String(seq)]||slots[String(loc)])throw new Error("队伍忍者或位置重复／无效");seen[String(seq)]=true;slots[String(loc)]=true;preset.push({sequence:uint(seq),location:loc});}
    if(!seen["0"])throw new Error("竞技场队伍需要主角");arenaPreset=preset;return {version:1,code:"ok"};
   }catch(e:*){return {version:1,code:"invalid_team",message:String(e).substr(0,180)};}
  }
  private static function arenaCancel():void {
   arenaRelease();if(!arenaMatching)return;arenaMatching=false;
   var p:Object=find(ARENA);if(!p||!p.isShow||!battle||battle.isFighting||battleStarted)return;
   var a:Array=read(p);if(a[2].visible&&a[1].pkMatching.cancleBTN.enabled){var fn:Function=a[3] as Function;if(fn!=null)fn(new MouseEvent(MouseEvent.CLICK,true));}
  }
  private static function arenaClaimable(t:Object):Boolean {
   if(t.state==2)return true;
   if(!t.cfg||!t.conditions||!t.conditions.length||!t.cfg.conditions||!t.cfg.conditions.length)return false;
   var condition:Object=t.conditions[0],cfg:Object=t.cfg.conditions[0];
   return condition&&condition.data&&condition.data.length&&int(cfg.num)>0&&int(condition.data[0])>=int(cfg.num);
  }
  private static function arenaFindTask(items:Array,id:int):Object {for each(var t:Object in items)if(int(t.id)==id)return t;return null;}
  private static function arenaArrange(m:Object):Boolean {
   var desired:Object={},occupied:Object={},arranged:Object={},a:Object,n:Object,target:Object;
   var desiredTeam:Array=arenaFirst?arenaFirst.target:arenaPreset;
   for each(target in desiredTeam){
    n=arenaNinja(m,target.sequence);if(!n||!n.cfg){stop("竞技场预设中有不可用忍者，请重新保存队伍");return false;}desired[String(target.sequence)]=target;
    var h:int=int(n.cfg.occupyHeight),w:int=int(n.cfg.occupyWidth),row:int=int(target.location/3),col:int=int(target.location)%3;
    if(h<1||w<1||row+h>3||col+w>3){stop("竞技场预设站位不适合忍者体型");return false;}
    for(var r:int=0;r<h;r++)for(var j:int=0;j<w;j++){var key:String=String((row+r)*3+col+j);if(occupied[key]){stop("竞技场预设站位重叠");return false;}occupied[key]=true;}
   }
   var c:Class=cls("ninja.command.OperateFormationCommand"),ft:int=int(cls("serverProto.formation.FormationType")["SINGLE_ARENA_INFERIOR"]);
   for each(a in m.formation.arranges){target=desired[String(a.sequence)];if(!target||int(target.location)!=int(a.location)){
    if(++arenaMoves>16){stop("竞技场布阵未稳定，未继续修改");return false;}
    arenaPending={kind:"remove",sequence:uint(a.sequence)};
    if(arenaFirst)arenaFirst.beforeMove(m.formation.arranges,arenaPending);
    arenaRequest(new c(1,uint(a.sequence),0,ft),"arena_arrange","移出不符合竞技场预设的忍者／站位");return false;
   }arranged[String(a.sequence)]=true;}
   for each(target in desiredTeam)if(!arranged[String(target.sequence)]){
    if(++arenaMoves>16){stop("竞技场布阵未稳定");return false;}
    arenaPending={kind:"add",sequence:uint(target.sequence),location:int(target.location)};
    if(arenaFirst)arenaFirst.beforeMove(m.formation.arranges,arenaPending);
    arenaRequest(new c(0,uint(target.sequence),uint(target.location),ft),"arena_arrange","按竞技场预设上阵");return false;
   }return true;
  }
  private static function arenaStep():void {
   if(arenaFirst)arenaFirst.checkOwner(cls("base.ApplicationData")["singleton"].selfInfo);
   if(phase=="battle"){battleStep();return;}
   var p:Object=find(ARENA),a:Array,m:Object,c:Class,t:Object;
   if(phase=="settlement"){
    arenaMatching=false;
    if(new Date().time-entered<1200)return;
    for each(var box:Object in boxes())if(box.isShow&&(type(box)==P+"arena.view.ladder.LadderResultFailureBox"||type(box)==P+"arena.view.ladder.LadderResultSuccessBox")){if(exposed(box))box.close();return;}
    if(!p){command("arena.command.OpenArenaCommand");go("opening");return;}owner=p;arenaQueryNext();return;
   }
   if(phase=="opening"){
    if(!p||!p.model||!p.model.baseResponse||!exposed(p)){blocked="waiting_arena_page";return;}owner=p;a=read(p);
    if(a[2].visible){stop("竞技场已有匹配，未接管或重复匹配");return;}
    if(p.model.m_tabIdx!=0){p.setTab(0);go("arena_tab");return;}
    arenaQueryNext();return;
   }
   if(!p||!p.isShow){if(phase=="arena_matching"&&expectedBattle){go("battle");battleStep();return;}stop("竞技场页面已关闭");return;}
   owner=p;m=p.model;a=read(p);
   if(phase=="arena_matching"){
    if(battleStarted||battle.isFighting){go("battle");battleStep();return;}
    if(arenaFirst&&firstStop&&a[2].visible&&!firstCancelSent&&a[1].pkMatching.cancleBTN.enabled){
     firstCancelSent=true;arenaCancel();lastAction="取消本轮休闲匹配，等待服务器确认";return;
    }
    if((firstCancelSent||new Date().time-entered>1500)&&!a[2].visible){
     arenaMatching=false;
     if(arenaFirst){firstStop=true;expectedBattle=false;arenaQueryTeam();return;}
     stop("竞技场匹配被取消或未成功，请稍后重试");return;
    }
    blocked="waiting_arena_opponent";return;
   }
   if(!exposed(p))return;
   if(phase=="arena_tab"){if(m.m_tabIdx==0&&new Date().time-entered>500)arenaQueryNext();return;}
   if(arenaCommand){
    if(!arenaReply){blocked="waiting_arena_reply";return;}
    if(arenaFailed){stop("竞技场操作被游戏拒绝，未重复提交："+phase);return;}
    if(phase=="arena_downgrade"){
     t=arenaCommand.newTaskInfo;if(!t||!t.cfg||int(t.cfg.hard)!=1){stop("任务降难度回报未确认，未匹配");return;}
     arenaPending.newId=int(t.id);arenaRelease();arenaQueryTasks();return;
    }
    if(phase=="arena_claim"){arenaRelease();arenaQueryTasks();return;}
    if(phase=="arena_arrange"){arenaRelease();arenaQueryTeam();return;}
    arenaRelease();
   }
   if(phase=="arena_rank_status"){
    if(arenaReached(m))return;arenaQueryTeam();return;
   }
   if(phase=="arena_tasks"){
    var tm:Object=model("task"),items:Array=tm?tm.getTaskInfosByType(8):null;
    if(items===null){stop("无法读取竞技场任务列表");return;}
    if(arenaPending){
     if(arenaPending.kind=="claim"){
      if(arenaFindTask(items,arenaPending.id)){stop("竞技场领奖后任务仍存在，未重复领取");return;}arenaClaims++;
     }else if(arenaPending.kind=="downgrade"){
      t=arenaFindTask(items,arenaPending.newId);if(!t||!t.cfg||int(t.cfg.hard)!=1){stop("任务降难度后状态未确认");return;}arenaDowngrades++;
     }arenaPending=null;
    }
    readInfo={remaining:items.length,claimed:arenaClaims,downgrades:arenaDowngrades,mode:"休闲",freeDowngrades:tm.arenaTaskDownNum};
    if(!arenaFirst&&!items.length){complete("竞技场任务奖励已全部领取，停止休闲匹配");return;}
    // Only the first two tasks are active, as in the original task list UI.
    var activeTasks:Array=items.slice(0,2);
    for each(t in activeTasks)if(arenaClaimable(t)){
     arenaPending={kind:"claim",id:int(t.id)};c=cls("task.commands.RequestRewardTaskCommand");arenaRequest(new c(int(t.id)),"arena_claim","领取已完成的竞技场任务奖励");return;
    }
    for each(t in activeTasks){
     if(!t.cfg||int(t.cfg.hard)<1){stop("竞技场任务难度资料不完整，未匹配");return;}
     if(int(t.cfg.hard)!=1){arenaPending={kind:"downgrade",id:int(t.id)};c=cls("RSModel.command.RequestArenaTaskDownGradeCommand");arenaRequest(new c(int(t.id)),"arena_downgrade","降低为任意阵容胜利 1 场"+(tm.arenaTaskDownNum>0?"（无损机会）":"（游戏规则：奖励减半）"));return;}
    }
    arenaQueryTeam();return;
   }
   if(phase=="arena_roster"){
    if(!m||m.m_tabIdx!=0||!m.formation||!m.formation.arranges){stop("竞技场阵容尚未就绪");return;}
    if(arenaPending){var found:Object=null;for each(t in m.formation.arranges)if(uint(t.sequence)==arenaPending.sequence)found=t;
     if(arenaPending.kind=="remove"&&found||arenaPending.kind=="add"&&(!found||int(found.location)!=arenaPending.location)){stop("竞技场布阵回报未确认");return;}arenaPending=null;}
    if(arenaFirst){
     if(firstStop&&!arenaFirst.restoring){
      arenaMoves=0;
      if(!arenaFirst.cancelPlan(m)){stop("已停止首胜轮换，保留当前阵容");return;}
     }
     if(!arenaFirst.target){
      arenaMoves=0;arenaFirst.plan(m);
      if(arenaFirst.anchorNote&&battles==0&&!arenaFirst.confirmingBench)firstLog(arenaFirst.anchorNote);
      if(arenaFirst.review)firstLog(arenaFirst.review);
     }
     readInfo={firstRemaining:arenaFirst.remaining,restoring:arenaFirst.restoring,claimed:arenaClaims,
      skipped:arenaFirst.skipped,firstBlocked:arenaFirst.fixed.length,firstUntried:arenaFirst.untried.length,
      firstTried:arenaFirst.tried.length,lineup:arenaFirst.names,mode:"首胜休闲",battles:battles};
    }
    if(!arenaArrange(m))return;
    if(arenaFirst){
     if(!arenaFirst.verify(m.formation.arranges)){arenaMoves=0;lastAction="补位改变出手顺序，恢复原阵容";return;}
     if(arenaFirst.confirmingBench){
      arenaFirst.rested();lastAction="轮换忍者已离阵，复核竞技场首胜标记";return;
     }
     if(arenaFirst.restoring){
      if(firstStop){stop("已停止首胜轮换，原阵容已确认");return;}
      if(arenaFirst.recovery){arenaFirst.rested();arenaQueryTeam();return;}
      if(arenaFirst.reason){stop(arenaFirst.reason+"，已确认原阵容");return;}
      stop(arenaFirst.completion,true);return;
     }
    }
    if(task=="arena_rank"){
     if(arenaReached(m))return;
     if(!a[1].pk_mc.clickEnabled||!a[1].pk_mc.visible){blocked="arena_rank_disabled";return;}
     if(a[2].visible){stop("游戏已有匹配，未重复发起");return;}
     var start:Function=a[4] as Function;if(start==null){stop("缺少竞技场原生匹配接口");return;}
     armBattle();arenaMatching=true;go("arena_matching");lastAction="按预设队伍开始段位匹配，不使用挑战券";
     m.arenaType=int(cls("arena.model.ArenaModel")["TYPE_DUAN"]);start(m.arenaType,false);return;
    }
    if(!a[1].restPK_mc.clickEnabled||!a[1].restPK_mc.visible){blocked="arena_casual_disabled";return;}
    if(a[2].visible){stop("游戏已有匹配，未重复发起");return;}
    armBattle();arenaMatching=true;go("arena_matching");
    if(!click(a[1].restPK_mc.restPKBtn,arenaFirst?"首胜轮换开始休闲匹配":"按预设队伍开始休闲模式匹配")){arenaMatching=false;expectedBattle=false;go("arena_roster");}
    else if(arenaFirst){
     firstModel=m;
     firstLog("第 "+(battles+1)+" 场匹配 · "+arenaFirst.names);
     arenaFirst.rested();
    }
   }
  }

  public static function supports(op:String):Boolean {return op.indexOf("begin_")==0 && (op.substr(6) in OPEN || op=="begin_arena_rank" || op=="begin_arena_first" || op=="begin_wanted" || op=="begin_home" || op=="begin_commission" || op=="begin_skill_books" || op=="begin_awake_materials" || op=="begin_spring" || op=="begin_guild" || op=="begin_guild_full" || op=="begin_sealed" || op=="begin_signin" || op=="begin_worship" || op=="begin_worship_field" || op=="begin_world_boss" || op=="begin_cat_quiz" || op=="begin_world_boss_page" || op=="begin_cat_quiz_page" || op=="begin_jinchuuriki" || op=="begin_rebel" || op=="begin_jinchuuriki_page" || op=="begin_rebel_page" || op=="begin_weekend_dharma" || op=="begin_escort" || op=="begin_sage_field" || op=="begin_sage_arena" || op=="begin_guild_war" || op=="begin_guild_beast" || op=="begin_guild_beast_check" || /^begin_party_follow_[1-5]$/.test(op));}
  public static function gameAutoRunning():Boolean {var e:Object=executer("aiLogic");return Boolean(e&&read(e)[0]);}
  private static function cls(name:String):Class {try{return getDefinitionByName(name) as Class;}catch(error:ReferenceError){throw new ReferenceError("missing_definition:"+name);}}
  private static function type(o:Object):String {return o?getQualifiedClassName(o).replace("::","."):"";}
  private static function read(o:Object):Array {if(!o||!("__flDailyRead" in o))throw new Error("module_not_patched:"+type(o));return o.__flDailyRead();}
  private static function boxes():Array {return cls(P+"ui.box.BoxManager")["showingList"] as Array;}
  private static function find(name:String):Object {var result:Object;for each(var b:Object in boxes())if(b.isShow&&type(b)==name){if(result&&result!==b)throw new Error("ambiguous_panel:"+name);result=b;}return result;}
  private static function exposed(o:Object):Boolean {
   blocked="";var d:DisplayObject=o as DisplayObject;if(!d||!d.stage){blocked="not_on_stage:"+type(o);return false;}
   for(var p:DisplayObject=d;p;p=p.parent)if(!p.visible||p.alpha<=0){blocked="hidden:"+type(o);return false;}
   var a:Array=boxes();for(var i:int=a.length-1;i>=0;i--){var b:Object=a[i];if(!b.isShow)continue;var c:DisplayObjectContainer=b as DisplayObjectContainer;var v:DisplayObjectContainer=b.content as DisplayObjectContainer;if(b===o||(c&&c.contains(d))||(v&&v.contains(d)))return true;if(b.modal){blocked="modal:"+type(b);return false;}}
   return true;
  }
  private static function click(o:Object,label:String):Boolean {if(!exposed(o))return false;if("enabled" in o&&!o.enabled){blocked="disabled:"+label;return false;}lastAction=label;o.dispatchEvent(new MouseEvent(MouseEvent.CLICK,true));return true;}
  private static function command(name:String,arg:Object=null):void {var c:Class=cls(name);var o:Object=arg===null?new c():new c(arg);o["call"]();}
  private static function facade():Object {return cls("com.tencent.morefun.framework.apf.core.facade.Facade")["getInstance"]();}
  private static function model(id:String):Object {return facade().model.retrieveModel(id);}
  private static function executer(id:String):Object {return facade().commandManager.retrieveExecuter(id);}
  private static function go(s:String):void {phase=s;entered=new Date().time;blocked="";}
  private static function stop(s:String,success:Boolean=false):void {
   if(task=="weekend_dharma"){clearPuzzle();releaseDharma();}
   if(task=="team")resetTeamQuota();
   groupRelease();releaseActivityTarget();
   if(task=="rebel"&&!battle.isFighting)command("player.commands.StopSelfMoveCommand");
   if(task=="sealed"&&sealedRouting){command("player.commands.StopSelfMoveCommand");sealedRouting=false;}
   if(isTimed(task))timedRelease();
   releaseSealedCommand();
   if((task=="sage_arena"||task=="escort")&&!battleStarted&&battle&&!battle.isFighting)command("player.commands.StopSelfMoveCommand");
   if(task=="guild_beast"&&beastNpcId&&!battleStarted&&battle&&!battle.isFighting)command("player.commands.StopSelfMoveCommand");
   if(task=="sealed"&&sealedMoveSent&&!battleStarted&&battle&&!battle.isFighting){command("player.commands.StopSelfMoveCommand");sealedMoveSent=false;}
   running=false;done=success;message=s;phase=success?"done":"stopped";
   releaseHomeCommand();
   releaseGuildCommand();
   releaseOnlineCommand();
   releaseSignin();
   if(isWorship(task))cancelWorship();
   if(task=="arena_first")firstFinish(s);
   if(isArena(task))arenaCancel();
   if(battle)battle.removeEventListener("update",onBattle);
   if(task=="wanted"&&aiOwned){var e:Object=executer("aiLogic");if(e&&read(e)[0]===aiOwned)command(P+"ai.commands.StopAICommand","wanted");}
   aiOwned=null;expectedBattle=false;
  }
  private static function complete(s:String):void {if(owner&&owner.isShow){if(!exposed(owner))return;if(task=="spacetime")command("universeFuzion.command.CloseUFRankbattleCommand");else owner.close();}stop(s,true);}
  private static function textOf(o:DisplayObject,depth:int=0):String {
   if(!o||!o.visible||depth>16)return "";if(o is TextField)return TextField(o).text;
   var c:DisplayObjectContainer=o as DisplayObjectContainer,s:String="";
   if(c)for(var i:int=0;i<c.numChildren;i++)s+=textOf(c.getChildAt(i),depth+1);return s;
  }
  private static function labelButton(o:DisplayObject,labels:Array,depth:int=0):Object {
   if(!o||!o.visible||depth>16)return null;
   if("label" in o){
    // ButtonNormalYellow stores <font><b>...</b></font> in its inherited label getter.
    // Compare its rendered caption, not the HTML source, while returning the button itself.
    var label:String=String(Object(o).label);
    if(label.indexOf("<")>=0||label.indexOf("&")>=0){var plain:TextField=new TextField();plain.htmlText=label;label=plain.text;}
    if(labels.indexOf(label.replace(/\s/g,""))>=0)return o;
   }
   var c:DisplayObjectContainer=o as DisplayObjectContainer;if(c)for(var i:int=0;i<c.numChildren;i++){var b:Object=labelButton(c.getChildAt(i),labels,depth+1);if(b)return b;}return null;
  }
  private static function confirmKnown(texts:Array,ignored:Array=null):Boolean {
   var a:Array=boxes();for(var i:int=a.length-1;i>=0;i--){var p:Object=a[i];if(!p.isShow||!p.modal||p===owner)continue;
    if(ignored&&ignored.indexOf(type(p))>=0)continue;
    var text:String=textOf(p.content as DisplayObject).replace(/\s/g,"");
    for each(var exact:String in texts)if(text.indexOf(exact.replace(/\s/g,""))>=0){
     if(confirmOwner===p){blocked="waiting_confirmation_reply";return true;}
     var button:Object=labelButton(p.content as DisplayObject,["是","确定","确认","继续"]);
     if(!button){blocked="waiting_confirmation_button";return true;}
     if(button&&click(button,"确认："+exact)){confirmOwner=p;return true;}
     return true;
    }
    blocked="unhandled_modal:"+type(p)+":"+text.substr(0,100);return false;
   }return false;
  }
  // Only runs before ownership is acquired, never in a task's active step.
  // Closing TextBox without clicking YES leaves closeFlag unset: no purchase,
  // invite acceptance or consumption callback is approved by this cleanup.
  public static var preflightClosed:Array=[];
  private static var preflightClosing:Object,preflightCloseAt:Number=0;
  private static var villageCmd:Object,villagePhase:String="",villageAt:Number=0,villageFrom:int=0,villageReady:Boolean=false,villageFailed:Boolean=false;
  private static function villageRelease():void {
   if(villageCmd){villageCmd.removeEventListener("finish",villageEvent);villageCmd.removeEventListener("faild",villageEvent);}
   villageCmd=null;villagePhase="";villageReady=villageFailed=false;
  }
  private static function villageEvent(e:Event):void{if(e.currentTarget===villageCmd){villageReady=true;villageFailed=e.type=="faild";}}
  private static function villageRequest(cmd:Object,kind:String):void {
   villageRelease();villageCmd=cmd;villagePhase=kind;villageAt=new Date().time;villageFrom=int(cls("base.ApplicationData")["singleton"].globelInfo.sceneId);
   cmd.addEventListener("finish",villageEvent);cmd.addEventListener("faild",villageEvent);cmd.call();
  }
  private static function finishBeastScene(pendingCode:String):Object {
   if(!beastExitScene)return null;
   var g:Object=cls("base.ApplicationData")["singleton"].globelInfo;
   if(g&&g.sceneId&&g.sceneId==g.sceneToId&&g.sceneId!=beastExitScene){
    beastExitScene=0;if(villagePhase=="beast")villageRelease();
    return {version:1,code:pendingCode,message:"已确认离开通灵兽抓捕副本"};
   }
   if(villagePhase=="beast"){
    // A failed exit is a cleanup error, not an ongoing activity to defer forever.
    var retryCode:String="prepare_failed";
    if(villageFailed){villageRelease();return {version:1,code:retryCode,message:"游戏拒绝离开通灵兽抓捕副本"};}
    if(new Date().time-villageAt>18000)return {version:1,code:retryCode,message:"退出通灵兽抓捕副本超时，等待原请求完成或账号刷新"};
    return {version:1,code:pendingCode,message:"已请求离开通灵兽抓捕副本，等待地图切换"};
   }
   if(!g||!g.sceneId||g.sceneId!=g.sceneToId)return {version:1,code:pendingCode,message:"等待抓捕副本地图切换完成"};
   var reward:Object=find(P+"guildBeast.view.scene.GuildBeastSceneRewardPanel");
   if(reward){reward.close();return {version:1,code:pendingCode,message:"已关闭抓捕奖励通知，随后核对离场"};}
   var leave:Class=cls("guildBeast.command.RequestLeaveGuildBeastDungeonCommand");
   villageRequest(new leave(),"beast");
   return {version:1,code:pendingCode,message:"已请求离开通灵兽抓捕副本，等待地图切换"};
  }
  private static function inVillage(id:int):Boolean {
   if(id>=2015001&&id<=2015004)return true;
   var cfg:Object=cls("world.SceneConfig")["getSceneInfo"](id);
   return cfg&&int(cfg.type)==int(cls("world.data.SceneType")["WORLD_SCENE"])&&String(cfg.name).indexOf("木叶村")==0;
  }
  public static function prepareVillage(kind:int=0):Object {
   var app:Object=cls("base.ApplicationData")["singleton"],g:Object=app.globelInfo,fight:Object=model("battleStart");
   if(sageFieldOccupied()){
    if(kind==2)return {version:1,code:g.sceneId==g.sceneToId?"ok":"prepare_pending",done:g.sceneId==g.sceneToId,message:"已在仙界战场，保留活动进度"};
    if(!sageFieldEnded())return {version:1,code:"activity_occupied",done:false,message:"本账号正在仙界战场挂机，等待活动结束"};
   }
   if(bossOccupied()){
    if(kind==7&&g.sceneId!=g.sceneToId)return {version:1,code:"prepare_pending",message:"等待九尾地图切换完成"};
    return {version:1,code:kind==7?"ok":"boss_occupied",done:kind==7,message:kind==7?"已在九尾地图，保留活动进度":"本账号正在九尾入侵，待离场后补做"};
   }
   var war:Object=warPresence(kind==1);
   if(war){
    if(war.finished){var endedPanel:Object=find(WAR_LOCAL)||find(WAR_CROSS)||find(WAR_MIX);if(endedPanel)endedPanel.close();
     if(kind==1)return {version:1,code:"ok",done:true,war:war,message:war.message};
    }else return {version:1,code:kind==1?"ok":"activity_occupied",done:kind==1,war:war,message:war.message};
   }
   if(kind==1){var eligibility:Object=warPreflight();if(eligibility.code!="eligible")return eligibility;}
   if(fight&&fight.isFighting)return {version:1,code:"prepare_battle",message:"任务准备：等待当前战斗正常结束"};
   var quizScene:int=catScene();
   if(quizScene==1||catMainPanel()||find(CAT_REWARD)){
    if(quizScene!=0||find(CAT_REWARD))
     return {version:1,code:kind==8?"ok":"quiz_occupied",done:kind==8,message:kind==8?"已在喵问答，继续当前题目或结算":"本账号正在喵问答，待离场后补查"};
    pruneQuizPanels();
    if(catMainPanel())return {version:1,code:"prepare_pending",message:"已离开喵问答场景，正在清理残留题目栏"};
   }

   if(kind==5)return {version:1,code:"ok",done:true};
   var beastExit:Object=finishBeastScene("prepare_pending");if(beastExit)return beastExit;
   var aiBusy:Object=automationBusy("prepare",kind>0&&kind!=5);
   if(aiBusy)return aiBusy.code=="prepare_pending"?aiBusy:{version:1,code:"activity_occupied",done:false,message:aiBusy.message};
   if(!g||!g.sceneId||!g.sceneToId)return {version:1,code:"prepare_pending",message:"任务准备：等待地图信息"};
   if(kind==9)return {version:1,code:g.sceneId==g.sceneToId?"ok":"prepare_pending",done:g.sceneId==g.sceneToId,message:"押镖续跑：保留当前地图，等切图完成"};
   var sc:Class=cls("world.SceneConfig"),c:Class,cmd:Object;
   if(g.sceneId==g.sceneToId&&((kind==2&&sc["isPvpBattleField"](g.sceneId))||(kind==3&&sc["isPvpBattleFieldArena"](g.sceneId))||(kind==4&&beastInScene()))){
    villageRelease();return {version:1,code:"ok",done:true,message:"已在当前活动场景，保留进度，不重复回村"};
   }
   if(villageCmd){
    if(villageFailed){villageRelease();return {version:1,code:"prepare_failed",message:"游戏拒绝离开当前场景，未启动后续任务"};}
    if(villagePhase=="home"&&(villageReady||g.sceneId==g.sceneToId&&!homeScene())){
     command("home.cmd.LeaveHomeCommand");villageRelease();
    }else if(g.sceneId==g.sceneToId&&(inVillage(g.sceneId)||villagePhase!="village"&&g.sceneId!=villageFrom)){villageRelease();}
    else if(new Date().time-villageAt>45000){villageRelease();return {version:1,code:"prepare_failed",message:"回木叶村未在45秒内确认，未重复发送返回指令或开始任务"};}
    else return {version:1,code:"prepare_pending",message:"任务准备：已发出返回请求，等待地图切换完成",scene:g.sceneId,destination:g.sceneToId};
   }
   if(g.sceneId!=g.sceneToId)return {version:1,code:"prepare_pending",message:"任务准备：等待地图切换完成",scene:g.sceneId,destination:g.sceneToId};
   var cleanup:Object=cleanStart("回木叶村前准备");if(cleanup)return cleanup;
   var cfg:Object=sc["getSceneInfo"](g.sceneId);
   if(!cfg)return {version:1,code:"prepare_failed",message:"当前场景配置不可读，未盲目发起任务"};
   if(inVillage(g.sceneId))
    return {version:1,code:"ok",done:true,message:"已在木叶村，跳过返回",scene:g.sceneId};
   if(homeScene()){
    c=cls("world.command.RequestEnterHomeCommand");cmd=new c();cmd.type=cls("serverProto.zone.FamilySceneOperateType")["FAMILY_SCENE_OPERATE_TYPE_LEAVE"];villageRequest(cmd,"home");
   }else if(sc["isGuild"](g.sceneId)){
    c=cls("guide.command.RequestEnterOrQuitGuildBaseCommand");villageRequest(new c(cls("guide.def.GuildSceneRequestTypeDef")["LEAVE_GO_HOME"]),"guild");

   }else if(sc["isRumorScene"](g.sceneId)){
    c=cls("rumorPlot.command.CloseRumorCommand");villageRequest(new c(c["TYPE_CHANGE_SCENE"]),"rumor");
   }else {
    app.dispatchEvent(new Event("HUD_statebarview_goHome"));c=cls("player.commands.RequestGohomeCommand");villageRequest(new c(),"village");
   }
   return {version:1,code:"prepare_pending",message:"任务准备：离开当前场景并返回木叶村",scene:g.sceneId};
  }
  public static function cleanGatesStart():Object {
   var gate:Object=find(P+"huntlife.view.PracticePanel"),r:Object=cleanStart("gates",gate?[gate]:[]);
   return r?r:{version:1,code:"ok",done:true,message:"八门启动弹窗检查完成"};
  }
  public static function finishCleanup():Object {
   // Never evacuate a battlefield just because its entry task has completed.
   if(bossOccupied())return {version:1,code:"ok",done:true,message:"保留九尾活动界面"};
   if(warPresence())return {version:1,code:"ok",done:true,message:"任务收尾：保留已入场的忍战挂机"};
   if(sageFieldOccupied())return {version:1,code:"ok",done:true,message:"保留仙界战场场内界面"};
   var battle:Object=model("battleStart");
   if(battle&&battle.isFighting)return {version:1,code:"finish_battle",message:"任务收尾：仍在战斗，未关闭界面"};
   var beastExit:Object=finishBeastScene("finish_scene");if(beastExit)return beastExit;
   var app:Object=cls("base.ApplicationData")["singleton"],g:Object=app.globelInfo;
   if(!g||!g.sceneId||g.sceneId!=g.sceneToId)return {version:1,code:"finish_scene",message:"任务收尾：等待地图切换完成"};
   var clean:Object=cleanStart("任务收尾");
   return clean?clean:{version:1,code:"ok",done:true,message:"任务收尾已确认：无阻塞弹窗、战斗已退出、通道已释放"};
  }
  // The activity announcement is a FullScreenBox with its own close handler.
  // It can be visible without being modal, and announcement mode disables Esc.
  private static function cleanableBox(b:Object):Boolean {
   var t:String=type(b);
   return b.modal||t.indexOf("TextBox")>=0||t==P+"operatingActivity.core.OAEntryView"||t==P+"activity.comebackV2.ComebackV2Panel";
  }
  public static function loginCleanup():Object {
   var signal:int=DailyBridge.connection();
   if(signal==2||signal==3)return {version:1,code:signal==2?"target_reconnecting":"manual_login_required",message:signal==2?"游戏掉线，等待原账号重连":"登录需要人工处理"};
   if(bossOccupied())return {version:1,code:"ok",done:true,message:"保留九尾活动界面"};
   if(warPresence(true))return {version:1,code:"ok",done:true,message:"保留忍战场内界面"};
   if(sageFieldOccupied())return {version:1,code:"ok",done:true,message:"保留仙界战场场内界面"};
   if(catScene()==1||catMainPanel()||find(CAT_REWARD))return {version:1,code:"ok",done:true,message:"保留喵问答活动界面"};
   var fight:Object=model("battleStart");
   if(fight&&fight.isFighting)return {version:1,code:"ok",done:true,message:"保留战斗界面"};
   var clean:Object=cleanStart("登录弹窗检查");if(clean)return clean;
   var app:Object=cls("base.ApplicationData")["singleton"],g:Object=app.globelInfo;
   if(!g||!g.sceneId||g.sceneId!=g.sceneToId)return {version:1,code:"prepare_pending",message:"等待角色进入地图"};
   return {version:1,code:"ok",done:true,message:"登录弹窗已检查"};
  }
  public static function cleanStart(name:String,keep:Array=null):Object {
   var fight:Object=model("battleStart");if(fight&&fight.isFighting)return {version:1,code:"already_in_battle",task:name,message:"游戏正在战斗，未关闭战斗弹窗"};
   var a:Array=boxes().concat();a.reverse();var count:int=0;
   for each(var b:Object in a){
    if(!b.isShow||!cleanableBox(b)||keep&&keep.indexOf(b)>=0)continue;
    var text:String=textOf(b.content as DisplayObject).replace(/\s/g,"");
    if(DailyBridge.connectionBoxSignal(b)||/你已掉线|连接.*断开|重新登录|重新登陆|异地登录|数据.*同步异常|实名认证|二级密码|验证码/.test(text))return blockedStart(name,b);
    // Never close an occupied battlefield to start a different scheduled job.
    if((type(b)==WAR_LOCAL||type(b)==WAR_CROSS||type(b)==WAR_MIX||type(b)==P+"gvg.view.MixGvgEnterView")&&warPresence())return blockedStart(name,b);
    if(++count>16)return {version:1,code:"cleanup_pending",task:name,message:"等待弹窗清理完成"};
    if(preflightClosing===b){
     if(new Date().time-preflightCloseAt>12000){preflightClosing=null;return blockedStart(name,b);}
     return {version:1,code:"cleanup_pending",task:name,message:"已主动关闭，等待界面确认："+type(b)};
    }
    preflightClosing=b;preflightCloseAt=new Date().time;
    try{b.close();}catch(e:*){preflightClosing=null;return blockedStart(name,b);}
    preflightClosed.push({type:type(b),text:text.substr(0,80)});
    try{flash.external.ExternalInterface.call("console.log","FLASHLITE_PREFLIGHT "+name+" close "+type(b)+" "+text.substr(0,80));}catch(ignored:*){}
    if(b.isShow)return {version:1,code:"cleanup_pending",task:name,message:"已主动关闭，等待弹窗消失："+type(b)};
    preflightClosing=null;
   }
   for each(b in boxes())if(b.isShow&&cleanableBox(b)&&(!keep||keep.indexOf(b)<0))return {version:1,code:"cleanup_pending",task:name,message:"弹窗关闭后出现下一层，继续检查"};
   return null;
  }
  private static function warPresence(keepFinished:Boolean=false):Object {
   var p:Object=find(WAR_LOCAL)||find(WAR_CROSS)||find(WAR_MIX);
   if(!p)return find(P+"gvg.view.MixGvgEnterView")?{kind:"mix",joined:false,matching:true,message:"跨服混战：正在匹配，等待游戏分配战场"}:null;
   var kind:String=type(p)==WAR_LOCAL?"local":type(p)==WAR_CROSS?"cross":"mix",data:Object;
   if(kind=="local")data=read(p)[0];
   else {var m:Object=model(kind=="cross"?"crossGvg":"mixGvg");data=m?(kind=="cross"?m.battleFiledData:m.battleFieldData):null;}
   var status:int=data?int(kind=="local"?data.battleStatus:data.status):-1;
   var finalState:Boolean=status==(kind=="mix"?3:5);
   var next:Object=data&&("show_next_time_boo" in data)&&data.show_next_time_boo?data.show_next_time:null;
   var ended:Boolean=warMayLeave(kind,data,status,next);
   if(ended)return {joined:false,finished:true,kind:kind,status:status,round:data&&("battleRound" in data)?data.battleRound:0,message:"忍战本轮已结算，已核对无后续场次，可恢复日常"};
   var round:int=kind=="local"&&data&&("battleRound" in data)?int(data.battleRound):kind=="cross"&&m?int(m.round):0;
   var note:String=(kind=="local"?"本服忍战":kind=="cross"?"跨服积分赛":"跨服混战")+(round>0?" · 服务端轮次 "+round:"");
   note+=next?" · 下场 "+int(next.startHour)+":"+(int(next.startMin)<10?"0":"")+int(next.startMin):
         finalState?" · 游戏已结算":status==4?" · 本场已结束，正在核对后续场次":" · 已入场";
   return {joined:true,kind:kind,status:status,round:round,message:note+"，保留战场页面"};
  }
  public static function blockedStart(name:String,box:Object):Object {
   var detail:Object={type:type(box),name:String(box.name),text:textOf(box.content as DisplayObject).replace(/\s+/g," ").substr(0,160)};
   return {version:1,code:"unrelated_dialog",task:name,phase:"blocked",running:false,done:false,
    message:"启动任务前仍有弹窗未关闭："+detail.type+" ["+detail.name+"] "+detail.text,
    blockedBy:"modal:"+detail.type,info:{blockingDialog:detail,connectionSignal:DailyBridge.connectionBoxSignal(box)},lastAction:"检查任务开始前的弹窗"};
  }
  private static function onBattle(e:Object):void {
   if(!running)return;
   var key:String=String(e.key);
   if(task=="weekend_dharma"&&weekendID==2&&key=="start"){
    var chaseScene:Object=cls("base.ApplicationData")["singleton"].globelInfo;
    if(phase!="week_chase_fight"||int(battle.type)!=2||chaseScene.sceneId!=chaseMap){stop("进入其他战斗，停止追击代操作");return;}
    go("battle");
   }
    if(task=="sage_field")return;
    if((task=="sage_arena"||task=="escort")&&key=="start"){
    // The game's robbery intro interrupts movement before the battle scene loads.
    var robbery:Boolean=task=="escort"&&int(battle.type)==29&&escortId>0&&!battle.isWatch&&
     (phase=="escort_travel"||phase=="escort_query"&&escortRouted);
    var ownFight:Boolean=task=="escort"?(robbery||[13,25].indexOf(int(battle.type))>=0):sageJoined&&sageInScene()&&int(battle.type)==60;
    if(!ownFight){stop("进入了其他类型战斗，停止本项代操作");return;}
    groupRelease();expectedBattle=true;battleStarted=battleFinished=battleEnded=fightScene=readySent=destroySent=quickSent=false;go("battle");
    if(robbery){escortRobbery=true;lastAction="当前镖单遭遇真人劫镖，等待战斗结算";readInfo={taskId:escortId,robbery:true};}
   }
   if(task=="guild_war")return;
   if(task=="guild_beast"&&key=="start"){
    if(!beastInScene()||[2,34,39,43].indexOf(int(battle.type))<0){stop("离开抓捕场景或进入其他战斗，停止代操作");return;}
    expectedBattle=true;battleStarted=battleFinished=battleEnded=fightScene=readySent=destroySent=quickSent=false;go("battle");
   }
   if(task=="world_boss"&&key=="start"){
    if(!bossOccupied()||battle.isWatch||[14,38].indexOf(int(battle.type))<0){
     expectedBattle=false;if(phase=="battle")go("world_boss_wait");return;
    }
    bossStarted++;bossProgressAt=new Date().time;bossRouteRetries=0;
    expectedBattle=true;battleStarted=battleFinished=battleEnded=fightScene=readySent=destroySent=quickSent=false;
    go("battle");lastAction="九尾已确认开战，第 "+bossStarted+" 场";
   }
   if((task=="party_follow"||task=="jinchuuriki")&&key=="start"){
    if(task=="jinchuuriki"&&int(battle.type)!=37){stop("进入了其他类型战斗，未代操作");return;}
    if(task=="party_follow"){
     var allowed:Array=partyFollowKind==1?[40,41]:partyFollowKind==2?[26]:partyFollowKind==3?[37]:partyFollowKind==4?[52]:[2,34,39,43];
     if(allowed.indexOf(int(battle.type))<0||partyFollowKind==5&&!beastInScene()){stop("队员进入了其他类型战斗，未代操作");return;}
    }
    rewardOwner=confirmOwner=null;expectedBattle=true;battleStarted=battleFinished=battleEnded=fightScene=readySent=destroySent=quickSent=false;go("battle");
   }
   if(!expectedBattle)return;
   if(key=="start"){battleStarted=true;battleAt=new Date().time;}
   else if(key=="showFightScene"){
    battleStarted=true;fightScene=true;
    if(task=="arena_first"){
     try{
      var entryKind:int=cls(P+"battle.data.BattleData")["singleton"].fightType;
      var entryMode:Class=cls(P+"battle.data.BattleTypeGroup");
      firstLog("进入战斗 · "+(!entryMode["isEnableAutoType"](entryKind)?"本场未开放自动":entryMode["getAutoStatus"](entryKind)?"自动战斗已设为开启":"自动战斗未确认"));
     }catch(noMode:*){}
    }
   }
   else if(key=="showResult"){
    battleStarted=true;battleFinished=true;battleWon=Boolean(battle.isWin);
    if(task=="arena_first"&&arenaFirst){
     arenaFirst.recordResult(battleWon);
     firstLog("第 "+(battles+1)+" 场结算 · "+(battleWon?"胜利":"未胜")+" · 等待首胜复核");
    }
   }
   else if(key=="end"&&battleStarted)battleEnded=true;
   else if(key=="fail"){
    if(task=="escort"&&escortRobbery&&!battle.isFighting){expectedBattle=false;go("settlement");}
    else if((task=="rebel"||task=="guild_beast")&&!battleStarted&&!battle.isFighting)retryActivityTarget("游戏拒绝进入战斗，重新查询并更换目标");
    else if(task=="sealed"&&phase=="battle"&&sealedActionSent&&!battleStarted&&!battle.isFighting)skipSealedTarget("游戏拒绝进入战斗");
    else if(phase=="sage_chase"&&!battleStarted&&!battle.isFighting)leaveSageTarget("游戏未受理本次挑战");
    else stop("游戏报告战斗进入失败，未重复发起挑战");
   }
  }
  private static function armBattle():void {
   if(battle.isFighting)throw new Error("已有战斗，不能发起新挑战");
   if(isArena(task))bindBattleEntry();
   expectedBattle=true;battleStarted=battleFinished=battleEnded=fightScene=readySent=destroySent=false;
   quickSent=false;
   rewardSeen=false;rewardOwner=confirmOwner=null;battleAt=new Date().time;go("battle");
  }
  private static function battleStep():void {
   var capture:Boolean=task=="guild_beast"||task=="party_follow"&&partyFollowKind==5;
   if(capture&&battleStarted){
    var rewardPanel:Object=find(P+"guildBeast.view.scene.GuildBeastSceneRewardPanel");
    if(rewardPanel){rewardPanel.close();lastAction="关闭通灵抓捕奖励通知，继续核对战斗结算";}
    // The result and scene teardown notifications may arrive separately.
    if(battleFinished&&!battleEnded&&battle&&!battle.isFighting&&beastInScene()){
     battleEnded=true;lastAction="抓捕战果已返回，确认已回到副本";
    }
   }
   if(task=="survival"||capture){
    var progressRound:int=-1;
    try{if(fightScene)progressRound=int(cls(P+"battle.data.BattleData")["singleton"].curRound);}catch(notLoaded:*){}
    readInfo.battleProgress=[battleStarted,fightScene,battleFinished,battleEnded,readySent,destroySent,progressRound].join(":");
   }
   if(task=="sealed"){
    readInfo.battleStarted=battleStarted;readInfo.fightScene=fightScene;readInfo.battleFinished=battleFinished;
    if(!battleStarted){
     if(sealedLimit()){exhausted=true;stop("系统提示今日封印忍者奖励已达上限，未继续挑战",true);return;}
     if(confirmKnown(["曾被封印的他们十分强大，为了自身安全起见，建议组队！"]))return;
    }
   }
   var e:Object=executer("prewarLogic"),a:Array,p:Object;
   if(e){a=read(e);p=a[0];if(a[1]&&p&&p.stage&&!readySent){var ready:Object=read(p)[0];if(click(ready,"开战（游戏原有准备按钮）"))readySent=true;return;}}
   if(task=="team"||task=="party_follow"&&partyFollowKind==1){
    p=find(P+"dungeon.view.teamNewDungeon.EnterConfirmWindow");
    if(p){if(confirmOwner!==p&&click(read(p)[0].confirmBtn,"确认进入组队副本"))confirmOwner=p;return;}
   }
   if(task=="rank"&&confirmKnown(["你某个队伍的出战忍者不足4人，要继续挑战吗？","当前阵容比之前参与排位战阵容的战斗力低，要继续挑战吗？"]))return;
   if(task=="spacetime"&&!battleStarted&&confirmKnown(["目前战斗力低于挑战时的战斗力，是否继续？"]))return;

   if(fightScene&&!battleFinished&&battle.isFighting&&!quickSent&&(task=="rank"||task=="spacetime"))quickBattle();
   if(battleFinished&&!destroySent&&battle.isFighting){destroySent=true;lastAction="战斗已结算，返回游戏";battle.destroyBttle();return;}
   if(!battleEnded)return;
   expectedBattle=false;battles++;go("settlement");
  }
  private static function quickBattle():void {
   // Dispatch the actual enabled quick-finish button. Its original handler sends
   // QuickBattleRequestNotice and retains the game's response/settlement handling.
   // QuickEndBattleCommand is an unused legacy command; never use the retreat button.
   var kind:int=int(cls("serverProto.fight.FightStartType")[task=="rank"?"FIGHT_START_TYPE_RANK_BATTLE":"FIGHT_START_TYPE_UNI_FUZ_PRE"]);
   if(int(battle.type)!=kind||battle.isWatch)return;
   var root:DisplayObjectContainer=cls(P+"ui.layer.LayerManager")["singleton"].stage as DisplayObjectContainer;
   var view:Object=descendants(root,P+"battle.view.BattleView");if(!view)return;
   var ui:Object=descendants(view as DisplayObjectContainer,"ui.battle.BattleViewUI");
   if(!ui||!("giveUpArea" in ui)||!ui.giveUpArea||!("quickBattle_btn" in ui.giveUpArea))return;
   var button:Object=ui.giveUpArea.quickBattle_btn;
   if(!button||!button.mouseEnabled||!("enabled" in button)||!button.enabled)return;
   quickSent=true;if(!click(button,"结束战斗：跳过播放，等待游戏结算"))quickSent=false;
  }
  private static function descendants(o:DisplayObjectContainer,name:String):Object {
   if(!o)return null;if(type(o)==name)return o;
   for(var i:int=0;i<o.numChildren;i++){var result:Object=descendants(o.getChildAt(i) as DisplayObjectContainer,name);if(result)return result;}return null;
  }
  private static const WEEK:String=P+"operatingActivity.activitys.zhouMoFuLi.ZhouMoFuLiView";
  private static const DHARMA:String=P+"operatingActivity.activitys.daMoTiaoZhan.DaMoTiaoZhanView";
  private static var dharmaView:DisplayObject, dharmaPage:Object, dharmaGame:Object, awardBefore:Object;
  private static var startReply:Object, dharmaRemaining:int, dharmaHits:int;
  private static var puzzleToken:String="",puzzleLevel:int,puzzleFinished:Boolean,puzzleSentAt:Number;
  private static var puzzleClaims:Object,puzzleLaunches:Object,diceChecked:Boolean;
  private static const JIGSAW:String=P+"operatingActivity.activitys.ninjaJigsaw.";
  private static var puzzleQueryRetries:int=0;
  private static var dharmaLastAward:Object,weekAwardKind:String="";
  private static function weekendReward(kind:String,items:Object,detail:String=""):void {
   var labels:Array=[];
   for each(var item:Object in items){
    var label:String=int(item.id)==11100002?"点券":"道具 "+item.id;
    try{var data:Object=cls("bag.utils.BagUtils")["createItemData"](item.id,item.num);if(data&&data.name)label=String(data.name);}catch(ignored:*){}
    labels.push(label+" ×"+item.num+"（"+item.id+"）");
   }
   if(!readInfo.rewardReceipts)readInfo.rewardReceipts=[];
   readInfo.rewardReceipts.push(kind+"："+(labels.length?labels.join("、"):detail||"领奖回执成功，未列出道具"));
  }
  private static function dharmaReceipt(reply:Object):void {
   if(awardBefore&&reply&&reply!==awardBefore&&reply!==dharmaLastAward){
    dharmaLastAward=reply;weekendReward("达摩第 "+dharmaHits+" 层",reply.award);
   }
  }
  private static function clearPuzzle():void {
   if(puzzleToken){
    try{ExternalInterface.call("function(t){if(window.__flPuzzleRun&&window.__flPuzzleRun.token===t)delete window.__flPuzzleRun;}",puzzleToken);}catch(ignored:*){}
    puzzleToken="";
   }
  }
  private static function playPuzzle():void {
   var view:Object=weekendChild(P+"operatingActivity.activitys.ninjaJigsaw.NinjaJigsawActivityView");
   if(!view)return;
   var lib:Class=cls("cfgData.CFGDataLibs"),codes:Class=cls("cfgData.CFGDataEnum");
   var images:Array=[];
   for each(var pic:Object in lib["getAllData"](codes["ENUM_ActivityJigsawCFG"]))if(pic.isopen)images.push(pic);
   if(!images.length)return;
   var cfg:Object=images[int(Math.random()*images.length)];
   var c:Class=cls("miniGame.cmds.StartupMiniGameCommand"),level:int=puzzleLevel;
   var token:String=String(new Date().time)+String(100+int(Math.random()*900));
   var ok:Object=ExternalInterface.call("function(t){var m=document.getElementById('miniGame');if(m||window.__flPuzzleRun&&Date.now()-window.__flPuzzleRun.time<6000)return false;window.__flPuzzleRun={token:t,time:Date.now(),status:'loading',placed:0};return true;}",token);
   if(ok!==true){weekendPending("已有小游戏正在运行或网页通道不可用");return;}
   puzzleToken=token;puzzleFinished=false;puzzleSentAt=new Date().time;
   var params:Object={num:[4,5,6][level],time:[90,120,180][level],
    oftx:cfg[["simpleX","normalX","hardX"][level]],ofty:cfg[["simpleY","normalY","hardY"][level]],
    url:cls("com.tencent.morefun.framework.loader.FileManager")["getQualifiedUrl"]("assets/miniGame/800034/"+cfg.id+".jpg"),flPuzzle:token,
    flBoardPath:encodeURIComponent(cls("com.tencent.morefun.framework.loader.FileManager")["getQualifiedUrl"]("assets/miniGame/800034.swf"))};
   puzzleLaunches[level]=true;go("week_puzzle_play");lastAction="启动忍者拼图 "+params.num+"×"+params.num;
   var finish:Function=function():void{if(puzzleToken==token)puzzleFinished=true;};
   new c(800034,finish,params,level).call();
  }
  private static function pollPuzzle():void {
   var progress:Object=ExternalInterface.call("function(t){var a=window.__flPuzzleRun;if(!a||a.token!==t)return '';a.time=Date.now();return a.status+'|'+a.placed;}",puzzleToken);
   var fields:Array=String(progress).split("|"),status:String=fields[0];
   if(puzzleFinished){clearPuzzle();queryPuzzle();return;}
   if(status!="loading"&&status!="playing"&&status!="finished"||new Date().time-puzzleSentAt>(status=="loading"?20000:210000)){
    clearPuzzle();weekendPending("拼图未确认完成："+status,true);return;
   }
   lastAction="拼图已归位 "+(int(fields[1]))+" / "+[16,25,36][puzzleLevel]+" 块";
  }
  private static function puzzleCommandsReady():Boolean {
   try{return cls(JIGSAW+"NinjaJigsawQueryCommand")!=null&&cls(JIGSAW+"NinjaJigsawRecieveCommand")!=null;}
   catch(error:ReferenceError){return false;}
  }
  private static function openPuzzleModule():void {
   groupRelease();go("week_puzzle_loading");lastAction="打开忍者拼图，等待活动模块和页面加载";
   try{command("operatingActivity.command.OpenOperatingActivityCommand",800034);}
   catch(error:*){weekendPending("拼图页面加载请求失败："+String(error),true);}
  }
  private static function puzzleLoadingStep():void {
   var ready:Boolean=puzzleCommandsReady();
   if(ready&&weekendChild(JIGSAW+"NinjaJigsawActivityView")){queryPuzzle();return;}
   blocked=ready?"waiting_puzzle_page":"waiting_puzzle_module";
   if(new Date().time-entered>=45000){
    weekendPending("忍者拼图"+(ready?"页面":"模块")+"加载超过 45 秒，保留待重试",true);
   }
  }
  private static function queryPuzzle(retry:Boolean=false):void {
   // The original executer requires storeCommand(response, command). Raw
   // protocol requests leave getCommand(response) null in its global listener.
   if(!puzzleCommandsReady()){openPuzzleModule();return;}
   if(!retry)puzzleQueryRetries=0;
   var c:Class=cls(JIGSAW+"NinjaJigsawQueryCommand");
   groupRequest(new c(),"week_jigsaw");
   lastAction="查询拼图各难度完成和领奖状态"+(retry?"（重试 "+puzzleQueryRetries+" / 2）":"");
  }
  private static function puzzleStateStep():void {
   var claiming:Boolean=phase=="week_jigsaw_claim";
   if(!groupReady){
    if(new Date().time-entered<10000)return;
    if(!claiming&&puzzleQueryRetries<2){puzzleQueryRetries++;queryPuzzle(true);return;}
    weekendPending(claiming?"拼图领奖回执超时，保留待核对，不重复领取":"拼图状态查询三次未返回",true);return;
   }
   if(groupFailed||groupCmd.ecode!=0){
    weekendPending("拼图"+(claiming?"领奖":"查询")+"失败："+groupCmd.ecode,true);return;
   }
   if(claiming){
    puzzleClaims[puzzleLevel]=groupCmd.items||[];queryPuzzle();return;
   }
   var levels:Array=[null,null,null];
   for each(var entry:Object in groupCmd.list){
    if(!entry||entry.difficulty>2||levels[entry.difficulty]||entry.state>2){weekendPending("拼图难度状态不完整，未继续操作",true);return;}
    levels[entry.difficulty]=entry;
   }
   if(!levels[0]||!levels[1]||!levels[2]){weekendPending("拼图难度状态不完整，未继续操作",true);return;}
   readInfo.puzzleStates=[levels[0].state,levels[1].state,levels[2].state];
   for(var level:int=0;level<3;level++)if(puzzleClaims[level]&&levels[level].state==2){
    weekendReward("忍者拼图",puzzleClaims[level],["简单","普通","困难"][level]+"奖励已领取");delete puzzleClaims[level];
   }
   for(var i:int=0;i<3;i++)if(levels[i].state==1){
    if(!puzzleCommandsReady()){openPuzzleModule();return;}
    if(!weekendOnce("jigsaw:"+i))return;
    puzzleLevel=i;var c:Class=cls(JIGSAW+"NinjaJigsawRecieveCommand");
    groupRequest(new c(i),"week_jigsaw_claim");lastAction="领取忍者拼图"+["简单","普通","困难"][i]+"奖励";return;
   }
   for(i=0;i<3;i++)if(levels[i].state==0&&!puzzleLaunches[i]){
    puzzleLevel=i;command("operatingActivity.command.OpenOperatingActivityCommand",800034);go("week_puzzle_open");return;
   }
   if(levels[0].state==2&&levels[1].state==2&&levels[2].state==2){weekendQuery();return;}
   weekendPending("拼图已运行，尚未确认达到领奖条件");
  }
  private static var weekendNotes:Object,weekendSent:Object,weekendID:int;
  private static var weekendVisited:Object,weekendMap:int,weekendAt:Number;
  private static const WEEK_NAMES:Array=["","忍者拼图","追击任务","寻找真卷轴","忍の宝箱","福禄丸送礼","骰子手气王","达摩挑战"];
  private static function weekendPending(note:String,problem:Boolean=false):void {
   if(problem){if(!readInfo.weekendErrors)readInfo.weekendErrors={};readInfo.weekendErrors[weekendID]=note;}
   weekendNotes[weekendID]=note;weekendQuery();
  }
  private static function weekendOnce(key:String):Boolean {
   if(weekendSent[key]){weekendPending("操作后进度尚未变化",true);return false;}
   weekendSent[key]=true;return true;
  }
  private static function weekendPacket(proto:String,request:String,response:String,next:String,fields:Object=null):void {
   guildPacket(request,response,cls("def.ProtocolCmdDef")[proto],next,fields);
  }
  private static function weekendDispatch(weekly:Object):void {
   var pending:Array=[],selected:Object;
   readInfo.weekend=[];
   for each(var item:Object in weekly.weekActInfo){
    var id:int=item.id;
    readInfo.weekend.push({id:id,desc:item.desc,used:item.count,max:item.maxCount});
    if(id==1&&readInfo.puzzleStates&&readInfo.puzzleStates.join(",")=="2,2,2")continue;
    if(item.maxCount>0&&item.count>=item.maxCount&&(id!=6||diceChecked))continue;
    if(item.maxCount<=0){weekendNotes[id]="次数未就绪";}
    if(weekendNotes[id])pending.push((WEEK_NAMES[id]||String(id))+"："+weekendNotes[id]);
    else if(!selected)selected=item;
   }
   readInfo.pending=pending;
   if(!selected){
    readInfo.weekendPending=pending.length>0;
    stop(pending.length?"周末福利待处理："+pending.join("；"):"本期周末福利均已处理",true);return;
   }
   weekendID=selected.id;lastAction="处理"+WEEK_NAMES[weekendID];
   switch(weekendID){
    case 1:openPuzzleModule();return;
    case 2:weekChaseList();return;
    case 3:weekendPending("等待组队副本掉落真卷轴");return;
    case 4:weekBoxQuery();return;
    case 5:
     if(!selected.hasData1||selected.data1<=0){weekendPending("当前无可领礼物");return;}
     if(!weekendOnce("cat:"+selected.count+":"+selected.data1))return;
     weekAwardKind="福禄丸";weekendPacket("CMD_ACTIVITY_WEEK_ACT_AWARD","serverProto.activity.ProtoWeekActAwardReq","serverProto.activity.ProtoWeekActQueryRsp","week_result",{id:5,data1:0});return;
    case 6:weekendPacket("CMD_ACTIVITY_DICE_QUERY","serverProto.inc.EmptyMessage","serverProto.activity.ProtoDiceQueryRsp","week_dice");return;
    case 7:command("operatingActivity.command.OpenOperatingActivityCommand",800125);go("weekend_open");return;
    default:weekendPending("未知活动编号");return;
   }
  }
  private static var chaseMap:int,chaseListId:int,chaseTaskId:int;
  private static var chaseLocalId:int,chaseConfirm:String="";
  private static function chasePause(reason:String):void {
   expectedBattle=false;
   readInfo.chase.wait=reason;blocked=reason;
   if(new Date().time-weekendAt>45000)weekendPending(reason);
  }
  private static function chaseTargetReady():void {
   var g:Object=cls("base.ApplicationData")["singleton"].globelInfo;
   if(!g||g.sceneId!=chaseMap||g.sceneToId!=chaseMap){chasePause("等待目标地图加载");return;}
   var npcs:Object=model("npc.NpcModel"),npc:Object=npcs?npcs.getNpcByListId(chaseListId):null;
   if(!npc||("isDestroyed" in npc&&npc.isDestroyed)){chasePause("追击目标尚未出现");return;}
   var cfg:Object=npc.getCfg();
   if(!cfg||cfg.listId!=chaseListId||cfg.id<=0){chasePause("追击 NPC 身份未确认");return;}
   var tm:Object=model("task"),active:Boolean=false;
   for each(var t:Object in tm.getTaskInfosByType(cls("task.defs.TaskTypeDef")["PRACTICE"]))if(t.id==chaseTaskId&&t.state==cls("task.defs.TaskStateDef")["RECEIVED"])active=true;
   if(!active){weekChaseList();return;}
   readInfo.chase.localId=cfg.id;
   var pm:Object=model("player.PlayerModel"),player:Object=pm?pm.selfPlayer:null;
   var distance:Number=player&&("x" in npc)&&("y" in npc)?Point.distance(new Point(player.x,player.y),new Point(npc.x,npc.y)):NaN;
   if(!isNaN(distance))readInfo.chase.distance=Math.round(distance);
   if(phase=="week_chase_target"){
    chaseLocalId=cfg.id;weekendAt=new Date().time;
    if(isNaN(distance)||distance>132){
     var walk:Class=cls("player.commands.SelfMoveToNpcCommand");
     groupRequest(new walk(chaseLocalId,75,false,false),"week_chase_near");
     lastAction="已找到 "+cfg.name+"，正在走近";return;
    }
    groupRelease();groupReady=true;go("week_chase_near");
   }
   if(cfg.id!=chaseLocalId){weekendPending("目标实例已变化，等待下一轮");return;}
   if(groupFailed&&(isNaN(distance)||distance>132)){weekendPending("走近追击 NPC 失败",true);return;}
   if(isNaN(distance)?!groupReady:distance>132){chasePause("正在走近 "+cfg.name);return;}
   if(("visible" in npc&&!npc.visible)||!("isInViewPoint" in npc)||!npc.isInViewPoint){chasePause("目标尚未显示在游戏视野中");return;}
   var flags:Object;try{flags=getDefinitionByName("dungeon.data.dungeonFlags");}catch(unavailable:*){}
   if(flags&&(flags.getFlag(2)||flags.getFlag(3)||flags.getFlag(4))){weekendPending("游戏正在扫荡，无法发起追击战斗");return;}
   var team:Object=partyModel();if(team&&team.inMatchDungeon){weekendPending("游戏正在匹配组队副本");return;}
   if(!("contacted" in npc)){weekendPending("目标缺少游戏挑战入口",true);return;}
   if(!weekendOnce("fight:"+chaseTaskId+":"+chaseListId+":"+tm.getPraticeRemainderNum()))return;
   groupRelease();expectedBattle=true;battleStarted=battleFinished=battleEnded=fightScene=readySent=destroySent=false;
   weekendAt=new Date().time;go("week_chase_fight");
   chaseConfirm=cfg.prewarConfirmation?String(cfg.prewarConfirmation):(cfg.confirmbox?"你将进入一场有较大难度的战斗，要挑战吗？":"");
   readInfo.chase.contacted=true;lastAction="已走到 "+cfg.name+" 并调用 NPC 的挑战动作，等待开战";
   npc.contacted();
  }
  private static function weekChaseList():void {
   var c:Class=cls("task.commands.RequestTaskListCommand");groupRequest(new c(),"week_chase_list");
  }
  private static var chaseRoute:Object;
  // Track actual maps, not the requested destination or a command callback.
  private static function chaseRouteStep(route:Object,now:Number,scene:int,destination:int,failed:Boolean):String {
   if(scene==route.target&&destination==route.target)return "arrived";
   if(failed)return "failed";
   if(now-route.start>=180000)return "limit";
   if(scene>0&&scene!=route.scene){
    route.scene=scene;route.progress=now;
   }
   if(scene<=0||scene!=destination||now-route.progress<30000)return "wait";
   if(route.retried)return "stalled";
   route.retried=true;route.progress=now;
   return "retry";
  }
  private static function startChaseWalk(note:String):void {
   var walk:Class=cls("player.commands.CrossSceneGotoNpcCommand");
   groupRequest(new walk(chaseMap,0),"week_chase_map");lastAction=note+chaseMap;
  }
  private static function weekChaseStep():void {
   if(phase=="battle"){battleStep();return;}
   if(phase=="settlement"){weekChaseList();return;}
   if(phase=="week_chase_map"){
    var location:Object=cls("base.ApplicationData")["singleton"].globelInfo;
    var scene:int=location?int(location.sceneId):0, destination:int=location?int(location.sceneToId):0;
    var action:String=chaseRouteStep(chaseRoute,new Date().time,scene,destination,groupFailed);
    readInfo.chase.scene=scene;readInfo.chase.destination=destination;
    readInfo.chase.routeFinished=groupReady;
    if(action=="arrived"){
     groupRelease();weekendAt=new Date().time;go("week_chase_target");return;
    }
    if(action=="retry"){
     readInfo.chase.replanned=true;
     startChaseWalk("追击停留 30 秒，从当前地图 "+scene+" 重新寻路至 ");return;
    }
    if(action=="wait")return;
    groupRelease();
    var reason:String=action=="failed"?"游戏拒绝寻路":action=="limit"?"赶路达到 180 秒":"重新寻路后仍无进展";
    weekendPending("追击地图未到达（"+reason+"，当前 "+scene+"，目标 "+chaseMap+"），先处理其余福利",true);
    return;
   }
   if(phase=="week_chase_target"||phase=="week_chase_near"){chaseTargetReady();return;}
   if(phase=="week_chase_fight"){
    if(!groupFailed&&new Date().time-weekendAt<=30000){if(chaseConfirm&&confirmKnown([chaseConfirm]))return;battleStep();return;}
    if(groupFailed||new Date().time-weekendAt>30000){
     expectedBattle=false;weekendPending("已调用目标 NPC 的挑战动作，游戏未确认开战",true);
    }
    return;
   }
   if(!groupReady)return;
   if(groupFailed){weekendPending("游戏拒绝了追击操作",true);return;}
   if(phase=="week_chase_reward"){weekendReward("追击忍者",groupCmd.awards);weekendQuery();return;}
   if(phase=="week_chase_accept"){weekChaseList();return;}
   var tasks:Object=model("task"), states:Object=cls("task.defs.TaskStateDef");
   var list:Object=tasks.getTaskInfosByType(cls("task.defs.TaskTypeDef")["PRACTICE"]);
   var best:Object;
   for each(var t:Object in list)if(!best||t.state>best.state)best=t;
   if(!best){weekendPending("追击目标未返回");return;}
   if(best.state==states.RECEIVED){
    for(var i:int=0;i<best.conditions.length;i++){
     if(best.conditions[i].state!=cls("task.defs.TaskConditionStateDef")["UNFINISH"])continue;
     var condition:Object=best.cfg.conditions[i];
     var target:Array=/^(\d+);(\d+)$/.exec(String(condition.args));
     if(condition.type!=20||!target||!int(target[1])||!int(target[2])){weekendPending("追击条件未提供有效地图和 NPC 编号",true);return;}
     chaseMap=int(target[1]);chaseListId=int(target[2]);chaseTaskId=best.id;
     var g:Object=cls("base.ApplicationData")["singleton"].globelInfo;
     weekendAt=new Date().time;
     readInfo.chase={task:chaseTaskId,map:chaseMap,listId:chaseListId};
     if(g.sceneId==chaseMap&&g.sceneToId==chaseMap){go("week_chase_target");return;}
     chaseRoute={start:weekendAt,progress:weekendAt,scene:int(g.sceneId),target:chaseMap,retried:false};
     startChaseWalk("前往追击地图 ");return;
    }
    weekendPending("追击目标尚未确认");return;
   }
   if(best.state!=states.RECEIVE_ABLE&&best.state!=states.COMMIT_ABLE){weekendPending("追击状态尚未就绪");return;}
   if(!weekendOnce("chase:"+best.id+":"+best.state+":"+tasks.getPraticeRemainderNum()))return;
   var claim:Boolean=best.state==states.COMMIT_ABLE;
   var c:Class=cls(claim?"task.commands.RequestRewardTaskCommand":"task.commands.RequestReceiveTaskCommand");
   groupRequest(new c(best.id),claim?"week_chase_reward":"week_chase_accept");
  }
  private static function weekBoxQuery():void {
   weekendPacket("CMD_ACTIVITY_TREASURE_QUERY","serverProto.zone.ProtoGetSceneRewardBoxActivityRequest","serverProto.zone.ProtoGetSceneRewardBoxActivityResponse","week_boxes");
  }
  private static function weekBoxes(r:Object):void {
   var small:Boolean=r.smallCurrentCount<r.smallTotalCount,big:Boolean=r.bigCurrentCount<r.bigTotalCount;
   if(!small&&!big){weekendPending("宝箱已收完，等待周末进度同步");return;}
   var g:Object=cls("base.ApplicationData")["singleton"].globelInfo,npcs:Object=model("npc.NpcModel");
   if(!g||!npcs||g.sceneId!=g.sceneToId)return;
   var maps:Array=[2008001,1006001,1005001,2015005],route:Class;
   if(maps.indexOf(int(g.sceneId))>=0){
    for each(var npc:Object in npcs.npcs){
     if(!npc||("isDestroyed" in npc&&npc.isDestroyed))continue;
     var cfg:Object=npc.getCfg();
     if(!cfg||!("listId" in cfg)||!(small&&cfg.listId==22000928||big&&cfg.listId==22000929))continue;
     if(!weekendOnce("box:"+cfg.id+":"+g.sceneId+":"+r.smallCurrentCount+":"+r.bigCurrentCount))return;
     route=cls("player.commands.CrossSceneGotoNpcCommand");
     
     groupRequest(new route(g.sceneId,cfg.id),"week_box_open");return;
    }
    weekendVisited[g.sceneId]=true;
   }
   for each(var scene:int in maps)if(!weekendVisited[scene]){
    weekendMap=scene;route=cls("player.commands.CrossSceneGotoNpcCommand");
    groupRequest(new route(scene,0),"week_box_map");return;
   }
   weekendPending("四张地图暂未找到可领宝箱");
  }
  private static function weekOtherStep():void {
   if(phase=="week_puzzle_loading"){puzzleLoadingStep();return;}
   if(phase=="week_jigsaw"||phase=="week_jigsaw_claim"){puzzleStateStep();return;}
   if(phase=="week_puzzle_open"){playPuzzle();return;}
   if(phase=="week_puzzle_play"){pollPuzzle();return;}
   if(weekendID==2){weekChaseStep();return;}
   if(phase=="week_box_open"||phase=="week_box_map"){
    if(!groupReady)return;
    if(groupFailed){weekendPending("宝箱寻路未成功",true);return;}
    if(phase=="week_box_map"){weekendVisited[weekendMap]=true;weekendAt=new Date().time+2500;go("week_box_settle");}
    else{weekendAt=new Date().time+3500;go("week_box_check");}
    return;
   }
   if(phase=="week_box_settle"||phase=="week_box_check"){
    if(new Date().time<weekendAt)return;
    if(phase=="week_box_check"){weekendQuery();return;}
    weekBoxQuery();return;
   }
   if(!groupReply)return;
   var r:Object=groupReply.serverMessage;
   if(groupReply.error||!r){weekendPending("游戏回执未确认",true);return;}
   var ret:Object="retInfo" in r?r.retInfo:"ret" in r?r.ret:null;
   if(ret&&ret.code!=0){weekendPending(String(ret.msg||"游戏未受理"),true);return;}
   if(phase=="week_result"){
    if(weekAwardKind)weekendReward(weekAwardKind,weekAwardKind=="骰子"?r.itemList:r.award);
    weekAwardKind="";weekendQuery();return;
   }
   if(phase=="week_boxes"){weekBoxes(r);return;}
   if(phase=="week_dice"){
    var d:Object=r.diceInfo;if(!d){weekendPending("骰子状态未返回",true);return;}
    var claim:Boolean=d.blockId!=0&&d.blockState==1;
    var needRoll:Boolean=false;for each(var info:Object in readInfo.weekend)if(info.id==6&&info.used<info.max)needRoll=true;
    if(!claim&&!needRoll){diceChecked=true;weekendQuery();return;}
    if(d.blockId!=0&&d.blockState==0){weekendPending("当前格子另有任务");return;}
    if(!claim&&d.restTimes<=0){weekendPending("骰子次数已用完");return;}
    if(!weekendOnce("dice:"+d.blockId+":"+d.blockState+":"+d.restTimes))return;
    weekAwardKind=claim?"骰子":"";
    weekendPacket(claim?"CMD_ACTIVITY_DICE_AWARD":"CMD_ACTIVITY_DICE_PUT_DICE","serverProto.inc.EmptyMessage",
     claim?"serverProto.activity.ProtoDiceAwardRsp":"serverProto.activity.ProtoDicePutDiceRsp","week_result");return;
   }
  }
  private static function weekendChild(name:String):Object {
   for each(var box:Object in boxes())if(box.isShow){
    var child:Object=descendants(box.content as DisplayObjectContainer,name);
    if(child&&exposed(child))return child;
   }
   return null;
  }
  private static function releaseDharma():void {
   if(dharmaView)dharmaView.removeEventListener(Event.ENTER_FRAME,dharmaFrame);
   dharmaView=null;dharmaPage=dharmaGame=awardBefore=startReply=dharmaLastAward=null;
  }
  private static function weekendQuery():void {
   guildPacket("serverProto.inc.EmptyMessage","serverProto.activity.ProtoWeekActQueryRsp",
    cls("def.ProtocolCmdDef")["CMD_ACTIVITY_WEEK_ACT_QUERY"],"weekend_query");
   lastAction="查询本期周末福利及角色进度";
  }
  private static function dharmaFrame(e:Event):void {
   try{
    if(!running||phase!="dharma_play"||!lastStep||new Date().time-lastStep>3000||!dharmaView.stage)return;
    var g:Array=read(dharmaGame);
    if(g[4]||!dharmaGame.isStart||!g[1].isPerfect()||!exposed(dharmaView))return;
    var reply:Object=read(dharmaPage)[1];
    dharmaReceipt(reply);
    if(!reply||reply===awardBefore)return;
    for each(var cylinder:Object in g[2]){
     if(cylinder.floor<=0||cylinder.floor>=7)continue;
     var top:Point=cylinder.topGlobal,bottom:Point=cylinder.bottomGlobal;
     awardBefore=reply;
     var beforeHit:int=g[6];
     g[3](Point.interpolate(top,bottom,0.5));
     if(int(read(dharmaGame)[6])!=beforeHit+1){stop("达摩敲击未获游戏确认");return;}
     ++dharmaHits;lastAction="达摩已击出 "+dharmaHits+" 层，等待游戏奖励回执";
     return;
    }
   }catch(error:*){stop("达摩出手停止："+String(error));}
  }
  private static function dharmaStep():void {
   if(phase=="weekend_query"){
    if(!groupReply)return;
    var weekly:Object=groupReply.serverMessage;
    if(groupReply.error!=0||!weekly||!weekly.ret||weekly.ret.code!=0){stop("周末福利查询失败："+(weekly&&weekly.ret?weekly.ret.msg:groupReply.errorStr));return;}
    if(weekly.currTime<weekly.beginTime||weekly.currTime>=weekly.endTime){stop("周末福利当前未开放",true);return;}
    weekendDispatch(weekly);return;
   }
   if(weekendID!=7){weekOtherStep();return;}
   if(phase=="weekend_open"){
    var week:Object=weekendChild(WEEK);
    if(!week||!week.weekRsp)return;
    var access:Array=read(week);
    for each(var cell:Object in access[0])if(cell.id==7&&cell.totalCount>cell.currentCount){
     access[1](cell);go("dharma_ready");return;
    }
    weekendPending("达摩面板当前无剩余次数");return;
   }
   var panel:Object=weekendChild(DHARMA);
   if(!panel){if(phase!="dharma_ready")stop("达摩页面已关闭或被遮挡");return;}
   var page:Object=read(panel)[0];if(!page)return;
   var data:Array=read(page),reply:Object=data[1];
   if(!reply)return;
   var game:Object=data[0],controls:Array=read(game);
   var view:Object=controls[0];
   if(phase=="dharma_ready"){
    if(reply.remainCount<=0){
     command("operatingActivity.command.CloseOperatingActivityCommand");weekendPending("达摩今日剩余次数为零");return;
    }
    if(!view.btn_start.visible||!exposed(view.btn_start))return;
    dharmaRemaining=reply.remainCount;startReply=reply;dharmaPage=page;dharmaGame=game;dharmaHits=0;
    go("dharma_start");click(view.btn_start,"开始一场达摩挑战");return;
   }
   if(phase=="dharma_start"){
    if(reply===startReply)return;
    if(controls[5].visible){click(controls[5],"继续首次达摩教学");return;}
    if(!game.isStart||controls[4])return;
    dharmaView=view as DisplayObject;go("dharma_play");
    dharmaView.addEventListener(Event.ENTER_FRAME,dharmaFrame,false,-10);
    return;
   }
   if(phase=="dharma_play"&&controls[4]&&view.btn_start.visible){
    dharmaReceipt(reply);
    if(awardBefore&&reply===awardBefore){blocked="waiting_dharma_reward";return;}
    if(dharmaHits!=6||reply.remainCount>=dharmaRemaining){stop("达摩本局结束，击中数或剩余次数未确认，保留待检查");return;}
    releaseDharma();rounds++;lastAction="达摩本局六层已完成";
    command("operatingActivity.command.CloseOperatingActivityCommand");weekendQuery();
   }
  }
  private static const PLENTY_REWARD:String=P+"dungeon.view.reward.SimpleDungeonRewardsWindow";
  private static var plentyReceipt:SharedObject;
  private static var plentyDay:int;
  private static function plentyGameDay():int {
   // The dungeon UI advertises the daily reset at 05:00 Beijing time.
   return int((new Date().time+3*3600000)/86400000);
  }
  private static function loadPlentyReceipt():void {
   var u:Object=cls("base.ApplicationData")["singleton"].selfInfo;
   if(!u||!u.uin||!u.svrId)throw new Error("丰饶之间未取得角色身份，等待补查");
   plentyReceipt=SharedObject.getLocal("FlashLitePlentyV1_"+uint(u.uin)+"_"+uint(u.svrId)+"_"+uint(u.role));
   var previous:Object=plentyReceipt.data.pending;
   plentyDay=plentyGameDay();
   plentyPrev=-1;plentyGroup=0;
   if(previous&&previous.day==plentyDay){plentyGroup=uint(previous.id);plentyPrev=int(previous.used);}
  }
  private static function recordPlentyPending(pending:Object):void {
   plentyReceipt.data.pending=pending;
   if(plentyReceipt.flush()!="flushed")throw new Error("丰饶之间扫荡记录保存失败");
  }
  private static function plentyConfirmButton(reward:Object,kind:int):Object {
   // The window belongs to the dungeon plugin's own ApplicationDomain.
   var definition:Class=reward.constructor as Class;
   if(!definition||!("dupType" in definition)||int(definition["dupType"])!=kind)return null;
   var ui:Object=reward.content;
   var button:Object=ui&&("returnBtn" in ui)?ui.returnBtn:null;
   return button&&String(button.label).indexOf("完成扫荡")==0?button:null;
  }
  private static function openPlentyList():void {
   owner=find(PANELS.plenty);
   if(owner&&owner.isShow)owner.close();
   owner=null;
   command(OPEN.plenty,cls("dungeon.def.SpecialDungeonTabDef")["FOISON"]);
   lastAction="重新读取丰饶之间今日剩余次数";
   go("plenty_ready");
  }
  private static var plentyGroup:uint=0;
  private static var plentyPrev:int=-1;
  private static var plentyReward:Object=null;
  private static var plentyLowerPage:Boolean=false;
  private static function plentyShowLower(cards:Array):Boolean {
   var changed:Boolean=false,visited:Array=[];
   for each(var card:DisplayObject in cards){
    for(var p:DisplayObject=card.parent;p;p=p.parent){
     if(type(p)!=P+"ui.components.layouts.HorizontalScrollLayout")continue;
     if(visited.indexOf(p)<0){
      visited.push(p);Object(p).scrollTo(0);changed=true;
     }
     break;
    }
   }
   return changed;
  }
  private static function plentyItems(root:DisplayObjectContainer,out:Array):void {
   if(!root||!root.visible)return;
   if(type(root)==P+"dungeon.view.specialDungeon.render.DailySpecialDungeonItem"){out.push(root);return;}
   for(var i:int=0;i<root.numChildren;i++)plentyItems(root.getChildAt(i) as DisplayObjectContainer,out);
  }
  private static function plentyStep():void {
   var kind:int=int(cls("dungeon.def.DungeonTypeDef")["FOISON"]);
   if(plentyGameDay()!=plentyDay){stop("丰饶之间已跨过每日刷新时间，待重新读取今日次数");return;}
   var reward:Object=find(PLENTY_REWARD);
   if(reward){
    var confirm:Object=plentyConfirmButton(reward,kind);
    if(!confirm){blocked="unrelated_plenty_reward";return;}
    if(reward!==plentyReward&&click(confirm,"确认丰饶扫荡奖励，等待读取剩余次数"))plentyReward=reward;
    return;
   }
   if(phase=="plenty_resume_reward"){openPlentyList();return;}
   owner=find(PANELS.plenty);if(!owner||!exposed(owner))return;
   var cards:Array=[];plentyItems(owner.content as DisplayObjectContainer,cards);
   var best:Object=null,bestIndex:int=-1,open:Boolean=false,left:Boolean=false,cooling:Boolean=false;
   var updated:Boolean=false,seen:Boolean=false;
   for each(var card:Object in cards){
    var d:Object=card.data;if(!d||int(d.type)!=kind)continue;
    seen=true;if(!d.unlocked)continue;
    if(int(d.passUpperCount)<=0){blocked="waiting_plenty_quota";return;}
    open=true;
    if(plentyPrev>=0&&uint(d.id)==plentyGroup){
     readInfo={dungeonId:plentyGroup,usedBefore:plentyPrev,used:int(d.passCount),remaining:int(d.passUpperCount)-int(d.passCount)};
     if(int(d.passCount)>plentyPrev)updated=true;
    }
    if(d.passCount>=d.passUpperCount)continue;
    left=true;if(d.cdtime>0){cooling=true;continue;}
    var ui:Object=card.numChildren?card.getChildAt(0):null;
    var btn:Object=ui&&("radius_btn" in ui)?ui.radius_btn:null;
    if(!btn||!btn.visible||!btn.enabled||!exposed(btn))continue;
    var index:int=int(card.parent.dataIndex);
    if(!best||index>bestIndex){best=card;bestIndex=index;}
   }
   if(!seen){blocked="waiting_plenty_list";return;}
   if(plentyPrev>=0){
    if(!updated){blocked="waiting_plenty_sweep_receipt";return;}
    recordPlentyPending(null);
    lastAction="已核实上次扫荡扣次，剩余 "+readInfo.remaining+" 次";
    plentyPrev=-1;plentyReward=null;rounds++;go("plenty_ready");return;
   }
   if(!open){complete("丰饶之间当前没有开放的试炼，已跳过");return;}
   if(!left){complete("丰饶之间今日开放试炼的扫荡次数已用完");return;}
   var strength:Number=Number(cls("base.ApplicationData")["singleton"].selfInfo.strength);
   if(!isFinite(strength)){blocked="waiting_plenty_strength";return;}
   if(!best&&!plentyLowerPage&&plentyShowLower(cards)){
    plentyLowerPage=true;lastAction="检查丰饶之间低难度扫荡按钮";return;
   }
   if(strength<10||!best&&cooling){
    var reason:String=strength<10?"体力不足10点":"试炼冷却中";
    readInfo.retryAfterMarket=true;readInfo.retryReason=reason;complete("丰饶之间"+reason);return;
   }
   if(!best){complete("丰饶之间当前没有可用的扫荡按钮，已跳过");return;}
   var button:Object=best.getChildAt(0).radius_btn;
   plentyGroup=uint(best.data.id);plentyPrev=int(best.data.passCount);
   readInfo={dungeonId:plentyGroup,usedBefore:plentyPrev,remaining:int(best.data.passUpperCount)-plentyPrev};
   recordPlentyPending({day:plentyDay,id:plentyGroup,used:plentyPrev});
   go("plenty_wait");
   if(!click(button,"扫荡丰饶之间，等待奖励和次数回执")){
    // click() returned before dispatch. A thrown handler keeps its pending record.
    recordPlentyPending(null);plentyPrev=-1;
   }
  }
  private static function opening():void {
   if(task=="home"){homeStep();return;}
   if(task=="wanted"){wantedStep();return;}
   if(task=="team"&&!teamAvailable())return;
   var p:Object=find(PANELS[task]);if(!p)return;owner=p;if(!exposed(p))return;go("ready");
  }
  private static function teamAvailable():Boolean {
   // Same authoritative activity model and predicate as ViewExecuter.openTeamDungeonPanel.
   // Empty data means not loaded yet, not a closed activity. Never guess from the PC clock.
   var hub:Object=model("activityHub");
   if(!hub||!hub.itemDatas||!hub.itemDatas.length){blocked="waiting_team_availability";return false;}
   var id:int=int(cls("hud.data.ActivityHubIdDef")["TEAM_DUNGEON"]);
   var available:Boolean=Boolean(hub.isDoingByActivityId(id));readInfo.open=available;
   if(available)return true;
   exhausted=true;lastAction="游戏报告组队副本当前时段未开放，跳过";
   complete("组队副本当前时段未开放，已跳过，继续后续任务");return false;
  }
  private static function openTeam():void {
   if(!teamAvailable())return;
   if(!owner||!owner.isShow)command(OPEN.team);
   lastAction="打开team的原生流程";go("opening");
  }
  private static function survival():void {
   var p:Object=find(PANELS.survival);if(p)owner=p;
   if(!owner||!owner.isShow){blocked="waiting_survival_panel";return;}
   var a:Array=read(owner),m:Object=a[0],info:Object=m.expeditionInfo;
   if(!info)return;readInfo={score:info.score,maxScore:info.maxScore,resets:info.remainResetCount,battles:battles};
   if(phase=="settlement"){
    if(!battleWon){stop("生存战斗失败；未继续消耗次数");return;}
    if(info.score<=beforeScore){blocked="waiting_survival_score_update";return;}go("ready");
   }
   if(phase=="claim_wait"){
    // showPopAward is a reward-only popup; never confirm an arbitrary dialog.
    var w:Object=find(P+"crew.module.bag.gift.CommGiftView");
    if(w){rewardSeen=true;if(rewardOwner!==w&&click(w.content.close_btn,"确认生存奖励"))rewardOwner=w;return;}
    if(a[4]()){blocked="waiting_reward_state";return;}
    // updateBoxInfo changes the claim flags before the Crew module's reward
    // window has necessarily loaded. _datas is the actual reward list from
    // that reply; a nonempty list must have its popup acknowledged first.
    var received:Array=read(m)[0] as Array;
    readInfo.rewardSeen=rewardSeen;readInfo.rewardItems=received?received.length:-1;
    if(!received){blocked="waiting_survival_reward_data";return;}
    if(received.length>0&&!rewardSeen){blocked="waiting_survival_reward_popup";return;}
    go("reset");
   }
   if(phase=="reset_wait"){if(info.remainResetCount>=before){blocked="waiting_reset_reply";return;}resets++;go("ready");}
   if(!exposed(owner))return;
   if(phase=="ready"){
    if(info.maxScore<=0){blocked="waiting_score_limit";return;}
    if(info.score<info.maxScore){
     var best:Object;for each(var icon:Object in a[1])if(icon&&icon.data&&icon.isOpen()&&icon.data.remainCount>0&&(!best||icon.data.score>best.data.score))best=icon;
     if(best){beforeScore=info.score;stageId=best.data.stageId;armBattle();lastAction="生存挑战关卡 "+stageId;a[2](best.name);return;}
    }
    if(a[4]()){rewardSeen=false;rewardOwner=null;go("claim_wait");lastAction="一键领取生存奖励";a[3](null,true);return;}
    go("reset");
   }
   if(phase=="reset"){
    if(info.remainResetCount>0&&resets<1){
     // The original reset button checks unfinished stages and pending rewards.
     if(a[5]()){stop("生存仍有未完成关卡或奖励，未重置；请查看状态报告");return;}
     before=info.remainResetCount;go("reset_wait");if(!click(owner.content.bottomMC.resetBtn,"免费重置生存演习"))go("reset");
    }else complete("生存演习完成：已按积分上限战斗、领取可领奖励并处理一次免费重置");
   }
  }
  private static function team():void {
   var p:Object,a:Array,m:Object;
   if(phase=="team_recheck"){
    if(!teamQuotaReceipt&&new Date().time-entered<8000){blocked="waiting_team_fresh_attempts";return;}
    m=teamQuotaReceipt;
    readInfo={before:before,beforeWeek:teamBeforeWeek,beforeFriendship:teamBeforeFriendship,
     remaining:m?m.daily:-1,weekly:m?m.weekly:-1,friendship:m?m.friendship:-1,rechecks:teamRechecks};
    if(m&&(m.daily<before||m.weekly<teamBeforeWeek||m.friendship<teamBeforeFriendship||m.daily==0||m.weekly==0)){
     p=find(PANELS.team);if(p)owner=p;
     complete("组队副本完成 1 次并领取奖励，剩余今日 "+m.daily+" 次／本周 "+m.weekly+" 次／友情 "+m.friendship+" 次");return;
    }
    resetTeamQuota();
    if(teamRechecks>=3){stop("组队奖励已处理，但服务器剩余次数未确认减少，保留待检查");return;}
    teamRecheckAt=new Date().time+1500;go("team_recheck_wait");return;
   }
   if(phase=="team_recheck_wait"){if(new Date().time>=teamRecheckAt)teamRecheck();return;}
   if(phase=="settlement"){
    p=find(P+"dungeon.view.reward.TeamNewDungeonRewardPanel");
    if(p){rewardSeen=true;if(rewardOwner!==p&&click(read(p)[0].backBtn,"领取组队翻牌奖励并返回"))rewardOwner=p;return;}
    if(!rewardSeen&&battleWon){blocked="waiting_team_rewards";return;}
    if(!battleWon){stop("组队副本战斗失败，未重复挑战");return;}
    teamRecheck();return;
   }
   if(!teamAvailable())return;
   if(!owner||!owner.isShow||!exposed(owner))return;a=read(owner);m=a[1];
   readInfo={remaining:m.todayRemains,weekly:m.weekRemains,friendship:m.remainsByFrand};
   if(m.todayRemains<=0||m.weekRemains<=0){exhausted=true;complete("组队副本奖励次数已用完，未购买次数");return;}
   var renderer:Object=descendants(a[0] as DisplayObjectContainer,P+"dungeon.view.teamNewDungeon.TeamNewDungeonItemRenderer");
   if(!renderer){blocked="waiting_first_dungeon";return;}var r:Array=read(renderer);if(!r[1])return;
   before=m.todayRemains;teamBeforeWeek=m.weekRemains;teamBeforeFriendship=m.remainsByFrand;
   teamRechecks=0;if(!exposed(r[0].picBtn))return;armBattle();click(r[0].picBtn,"进入首个组队副本");
  }
  private static function strong():void {
   var p:Object,a:Array;
   if(phase=="settlement"){
    p=find(P+"befallDungeon.view.window.BefallDungeonAwardPanel");if(p){rewardSeen=true;if(rewardOwner!==p&&click(read(p)[0],"领取强者降临奖励"))rewardOwner=p;return;}
    p=find(P+"befallDungeon.view.window.BefallDungeonScorePanel");if(p){if(click(read(p)[0].content_mc.ok_btn,"关闭强者评分"))rewardSeen=true;return;}
    if(!battleWon){stop("强者降临战斗失败，未重复挑战");return;}
    if(!rewardSeen){blocked="waiting_strong_reward";return;}
    p=find(PANELS.strong);if(p)owner=p;complete("强者降临完成 1 次并领取奖励");return;
   }
   if(!owner||!owner.isShow||!exposed(owner))return;a=read(owner);if(!a[1])return;
   if(!("remainCount" in a[1])||!(a[1].remainCount is uint)){blocked="waiting_strong_quota";return;}
   readInfo={remaining:a[1].remainCount,difficulty:owner.btnIndex};
   if(a[1].remainCount<=0){exhausted=true;complete("强者降临普通奖励次数已用完");return;}
   if(owner.btnIndex<0||!a[1].levels[owner.btnIndex]){blocked="waiting_difficulty";return;}
   var need:Number=Number(a[1].levels[owner.btnIndex].strength),available:Number=Number(cls("base.ApplicationData")["singleton"].selfInfo.strength);
   readInfo.strength=available;readInfo.requiredStrength=need;
   if(!isFinite(need)||!isFinite(available)||need<0||available<0){blocked="waiting_strong_strength";return;}
   if(available<need){exhausted=true;complete("强者降临体力不足（当前 "+available+"，需要 "+need+"），已跳过，继续后续任务");return;}
   if(!exposed(a[0].startBtn))return;armBattle();click(a[0].startBtn,"按当前难度挑战强者降临");
  }
  private static function spacetime():void {
   // This nonmodal notification can survive closing the main challenge panel.
   // Use only its original OK button, never a generic confirmation dialog.
   var notice:Object=find(P+"universeFuzion.rankbattle.view.BestRankView");
   if(notice){if(rewardOwner!==notice&&click(notice.content.okBt,"确认时空间新排名奖励")){rewardOwner=notice;spacetimeSettledAt=new Date().time;}return;}
   var p:Object=find(PANELS.spacetime);if(!p){blocked="waiting_spacetime_panel";return;}owner=p;
   var main:Array=read(p),page:Object=main[0];
   if(main[1]!=1||type(page)!=P+"universeFuzion.rankbattle.view.RankbattlePanelView"){blocked="waiting_spacetime_challenge_page";return;}
   var a:Array=read(page),m:Object=a[0];if(!m)return;
   readInfo={seasonState:m.state,remaining:m.playerInfo?m.playerInfo.leftTimes:null};
   if(phase=="settlement"){
    if(!m.playerInfo||m.playerInfo.leftTimes>=before){blocked="waiting_spacetime_attempt_update";return;}
    // Rank notifications are dispatched separately from the attempt update.
    // Keep the settlement window alive for their UI event instead of exiting
    // in the same tick that the server updates the remaining attempt count.
    if(!spacetimeSettledAt)spacetimeSettledAt=new Date().time;
    if(new Date().time-spacetimeSettledAt<800){blocked="waiting_spacetime_result_notifications";return;}
    complete("时空间挑战完成 1 次（"+(battleWon?"胜利":"失败")+"），已确认剩余次数更新");return;
   }
   var opened:int=int(cls("serverProto.universeFuzionPre.ProtoUniverseState")["PROTO_UNI_FUZ_STATE_PRE_OPEND"]);
   var closed:int=int(cls("serverProto.universeFuzionPre.ProtoUniverseState")["PROTO_UNI_FUZ_STATE_PRE_CLOSED"]);
   if(m.state==closed||(m.state==opened&&m.time<=0)){exhausted=true;complete("时空间挑战赛当前未开放，已跳过");return;}
   if(m.state!=opened||!m.playerInfo||m.rivalPlayers==null){blocked="waiting_spacetime_data";return;}
   if(m.playerInfo.leftTimes<=0){exhausted=true;complete("时空间可用挑战次数已用完，未购买次数");return;}
   if(!exposed(owner))return;
   var players:Object=read(a[1])[0],best:Object,bestPower:Number=Number.POSITIVE_INFINITY;
   var expectedViews:int=0,syncedViews:int=0;
   for each(var rival:Object in m.rivalPlayers)if(rival&&Number(rival.rank)>0)expectedViews++;
   for each(var player:Object in players){
    var r:Array=read(player),d:Object=r[1],index:int=int(r[2]);
    if(!d||d!==m.rivalPlayers[index]||Number(d.rank)<=0||!r[0]||!r[0].visible)continue;
    syncedViews++;
    var button:Object=r[0].challengeBt;if(!button||!button.visible||("enabled" in button&&!button.enabled)||!button.mouseEnabled)continue;
    var power:Number=Number(d.combatPower);if(!isFinite(power)||power<0)continue;
    if(!best||power<bestPower){best=r;bestPower=power;}
   }
   if(!best){if(syncedViews<expectedViews){blocked="waiting_spacetime_data";return;}exhausted=true;complete("时空间当前没有可挑战对手，已跳过");return;}
   readInfo.opponentRank=best[1].rank;readInfo.opponentPower=bestPower;
   if(!exposed(best[0].challengeBt))return;before=m.playerInfo.leftTimes;armBattle();click(best[0].challengeBt,"挑战当前列表中战力最低的时空间对手");
  }
  private static function rank():void {
   var p:Object,a:Array,m:Object;
   if(phase=="settlement"){
    p=find(P+"rankbattle.view.BestRankView");if(p){if(exposed(p)){p.close();lastAction="关闭排位纪录提示";}return;}
    p=find(PANELS.rank);if(!p)return;owner=p;a=read(read(p)[0]);m=a[0];
    if(!m.playerInfo||m.playerInfo.leftTimes>=before){blocked="waiting_rank_attempt_update";return;}
    complete("排位战完成 1 次（"+(battleWon?"胜利":"失败")+"），未购买次数");return;
   }
   if(!owner||!owner.isShow||!exposed(owner))return;a=read(read(owner)[0]);m=a[0];if(!m.playerInfo)return;
   readInfo={remaining:m.playerInfo.leftTimes};if(m.playerInfo.leftTimes<=0){exhausted=true;complete("排位次数已用完，未购买次数");return;}
   if(!a[1]||!a[1].length)return;var r:Array=read(a[1][0]);if(!r[1])return;
   before=m.playerInfo.leftTimes;if(!exposed(r[0].challengeBt))return;armBattle();click(r[0].challengeBt,"挑战首个排位对手");
  }
  private static function quizReady(a:Array):Boolean {
   var v:Object=a[0].questionArea;
   return v.visible&&v.timeOutAnimation.currentLabel=="end"&&v.rightAnimation.currentLabel=="end"&&v.wrongAnimation.currentLabel=="end";
  }
  private static function quiz():void {
   if(!owner||!owner.isShow||!exposed(owner))return;var a:Array=read(owner),info:Object=a[1];if(!info)return;
   readInfo={remaining:info.remainderQuestion,correct:info.rightQuestion};
   if(info.hasHasOpenRewardBox){
    quizSnapshot=null;if(info.hasOpenRewardBox){complete("忍者测验奖励已领取，已退出测验");return;}
    if(phase!="quiz_reward_wait"&&click(a[0].rewardArea.rewardButton,"领取忍者测验奖励"))go("quiz_reward_wait");return;
   }
   if(info===quizSent){blocked="waiting_quiz_reply_or_animation";return;}
   if(!quizReady(a)){blocked="waiting_quiz_animation";return;}
   if(phase!="quiz_answer"||quizSnapshot!==info){quizSnapshot=info;go("quiz_answer");}
   readInfo.question=String(info.question);readInfo.options=info.answerList;readInfo.questionToken=String(info.remainderQuestion)+":"+info.question;
  }
  private static function answer(index:int):void {
   if(!running||task!="quiz"||phase!="quiz_answer"||!owner||!owner.isShow)return;
   var a:Array=read(owner);if(a[1]!==quizSnapshot||!quizReady(a)||!exposed(owner)){quizSnapshot=null;go("ready");return;}
   if(index<0||index>=a[1].answerList.length)throw new Error("invalid_answer_index");
   a[2].selectedIndex=index;quizSent=a[1];go("quiz_answer_wait");click(a[0].questionArea.commitButton,"提交测验选项 "+(index+1));
  }
  private static function wantedStep():void {
   var e:Object=executer("aiLogic"),current:Object=e?read(e)[0]:null,m:Object=model("task");
   if(!m){blocked="waiting_task_model";return;}
   var t:Object=cls("task.defs.TaskTypeDef"),s:Object=cls("task.defs.TaskStateDef"),entries:Array=m.getTaskInfosByType(t.WANTED);
   var available:int=0,received:int=0,claimable:int=0,finished:int=0,unknown:int=0,states:Array=[];
   for each(var entry:Object in entries){
    if(!entry||!("state" in entry)){unknown++;continue;}states.push(entry.state);
    if(entry.state===s.RECEIVE_ABLE)available++;
    else if(entry.state===s.RECEIVED)received++;
    else if(entry.state===s.COMMIT_ABLE)claimable++;
    else if(entry.state===s.COMMITED)finished++;else unknown++;
   }
   var quota:Number=Number(m.wantedRemainderNum);
   readInfo={remaining:quota,available:available,received:received,claimable:claimable,finished:finished,unknown:unknown,taskStates:states,autoRunning:Boolean(current),autoType:current?current.type:"",startSent:wantedStartSent,tailResumed:wantedTailResumeSent};
   if(current){if(current.type!="wanted"){stop("正在运行其他游戏内自动任务，未替换它");return;}if(aiOwned&&aiOwned!==current){stop("自动通缉实例发生变化");return;}aiOwned=current;wantedIdleAt=0;wantedIdleSignature="";if(phase!="wanted_running")go("wanted_running");return;}
   if(!isFinite(quota)||quota<0||!entries){blocked="waiting_task_model";return;}
   if(unknown){stop("通缉条目状态尚未确认，未标记完成");return;}
   if(confirmKnown(["你现在为单人状态，继续进行通缉任务将无法获得双倍经验奖励，是否继续本操作？"],[WANTED_DIALOG,WANTED_CONFIRM,WANTED_REWARD]))return;
   if(blocked)return;
   // Quota means remaining accepts, not unfinished fights. Its last decrement
   // and the accepted task update may arrive separately. Wait for a stable
   // snapshot before either finishing or resuming the stopped built-in AI.
   if(aiOwned&&quota==0){
    var signature:String=quota+":"+states.join(",");
    if(!wantedIdleAt||signature!=wantedIdleSignature){wantedIdleAt=new Date().time;wantedIdleSignature=signature;}
    if(new Date().time-wantedIdleAt<1200){blocked="waiting_wanted_final_sync";return;}
   }
   // The game keeps RECEIVE_ABLE entries after the daily quota reaches zero.
   // They are templates for another day, not unfinished accepted tasks.
   if(quota==0&&received==0&&claimable==0){
    if(battle&&battle.isFighting){blocked="waiting_wanted_battle_end";return;}
    if(wantedCleanup())return;
    exhausted=true;stop("今日通缉任务已完成并退出，继续下一项",true);return;
   }
   if(aiOwned&&quota==0&&received+claimable>0&&!wantedTailResumeSent){
    if(battle&&battle.isFighting){blocked="waiting_wanted_battle_end";return;}
    wantedTailResumeSent=true;aiOwned=null;wantedIdleAt=0;confirmOwner=null;
    go("opening");lastAction="继续已接取的最后一单通缉（不再接取新任务）";
    command("ai.commands.StartAICommand","wanted");return;
   }
   if(aiOwned){stop("游戏自动通缉已停止，但任务尚未全部完成；未标记成功");return;}
   if(!wantedStartSent){wantedStartSent=true;lastAction="启动游戏自动通缉";command("ai.commands.StartAICommand","wanted");return;}
   blocked="waiting_wanted_start";
  }
  private static function wantedCleanup():Boolean {
   var a:Array=boxes();for(var i:int=a.length-1;i>=0;i--){var p:Object=a[i];if(!p.isShow)continue;
    var kind:String=type(p);if([WANTED_DIALOG,WANTED_CONFIRM,WANTED_REWARD].indexOf(kind)<0)continue;
    if(!exposed(p))return true;
    if(kind==WANTED_REWARD){
     if(rewardOwner!==p&&("AI__clickBtn" in p)){rewardOwner=p;lastAction="确认通缉奖励";p["AI__clickBtn"]();}
    }else {lastAction="退出已完成的通缉任务界面";p.close();}
    return true;
   }return false;
  }
  // Reuse the commands issued by the original Home UI. Never construct packets
  // or rewrite model flags. Greeting has no completion event, so query the
  // authoritative ninja list afterwards. The original wish command never finishes
  // on rejection, so its exact protocol is observed in error-reporting mode below.
  private static function releaseHomeCommand():void {
   if(homeCommand&&homeEvent)homeCommand.removeEventListener(homeEvent,onHomeCommand);
   homeCommand=null;homeReady=false;
   homeWishSequence++;
   if(homeWishCallback){cls("base.ProtocalUtil")["instance"].removeMessage(homeWishProtocol,homeWishCallback);homeWishCallback=null;}
   homeWishReply=null;
  }
  private static function onHomeCommand(e:Event):void {
   if(running&&task=="home"&&e.currentTarget===homeCommand){homeReady=true;homeCommand.removeEventListener(homeEvent,onHomeCommand);}
  }
  private static function requestHome(name:String,next:String,properties:Object=null):void {
   releaseHomeCommand();var c:Class=cls(name);homeCommand=new c();
   if(properties)for(var k:String in properties)homeCommand[k]=properties[k];
   homeEvent=String(cls("com.tencent.morefun.framework.base.CommandEvent")["FINISH"]);
   homeCommand.addEventListener(homeEvent,onHomeCommand);go(next);lastAction=name.substr(name.lastIndexOf(".")+1);homeCommand["call"]();
  }
  include "HomeCommission.asinc"
  include "SkillBooks.asinc"
  include "AwakeMaterials.asinc"
  include "NinjaCollection.asinc"
  private static const SPRING_VIEW:String=P+"home.view.springbath.SpringBathView";
  private static function springReadyResult():Object {
   var u:Object=cls("base.ApplicationData")["singleton"].selfInfo;
   var strength:Number=u?Number(u.strength):NaN,cap:Number=u?Number(u.maxStrength):NaN;
   if(!isFinite(strength)||strength<0||!isFinite(cap)||cap<=0)throw new Error("未取得当前体力，未进入温泉");
   var panel:Object=find(SPRING_VIEW),home:Object=panel?model(String(cls("def.ModelDef")["HOME"])):null;
   var bathing:Boolean=panel&&home&&home.bathData&&home.bathData.isBathing;
   var reason:String=bathing?"已在泡温泉":strength>=150?"当前体力已达到150":strength>=cap?"当前体力已满":Number(u.level)<40?"温泉尚未开放，已跳过":"";
   if(!reason){var party:Object=partyModel();if(party&&party.isJoined)reason="组队中，已跳过入浴";}
   return reason?{version:1,code:"ok",task:"spring",done:true,running:false,phase:"done",info:{strength:strength,bathing:bathing},message:"日常收尾："+reason+"（当前体力 "+strength+"）"}:null;
  }
  private static function springStep():void {
   var panel:Object=find(SPRING_VIEW);
   if(!panel){
    if(phase=="spring_home"&&homeScene()&&homeNinjas()!=null){
     go("spring_panel");lastAction="打开温泉并读取剩余恢复时间";command("home.cmd.OpenSpringBathCommand");
    }
    return;
   }
   if(!panel.AI__getInfoCommandIsFinish()){blocked="waiting_spring_info";return;}
   var home:Object=model(String(cls("def.ModelDef")["HOME"])),bath:Object=home?home.bathData:null;
   if(!bath){blocked="waiting_spring_info";return;}
   var u:Object=cls("base.ApplicationData")["singleton"].selfInfo;
   readInfo={strength:u.strength,remainingSeconds:bath.restSec,bathing:bath.isBathing};
   if(bath.isBathing){managedSpring=true;stop("已确认入浴，当前体力 "+u.strength+"，剩余恢复时间 "+bath.restSec+" 秒",true);return;}
   if(phase=="spring_confirm"){blocked="waiting_spring_start_reply";return;}
   if(!exposed(panel)){blocked="waiting_spring_panel";return;}
   owner=panel;
   if(!isFinite(Number(u.strength))||u.strength<0||!(u.maxStrength>0)){stop("未取得当前体力，未发起入浴",false);return;}
   if(bath.restSec<=0){managedSpring=true;complete("温泉今日恢复时间已用完");return;}
   if(u.strength>=150||u.strength>=u.maxStrength){complete("当前体力 "+u.strength+"，无需入浴");return;}
   go("spring_confirm");lastAction="开始泡温泉，等待游戏确认";
   if(!panel.AI__clickTakeBathButton())complete("当前无法入浴，已跳过");
  }
  private static function homeNinjas():Array {
   var m:Object=model(String(cls("def.ModelDef")["HOME"]));return m&&m.ninjaData?m.ninjaData.ninjaList as Array:null;
  }
  private static function homeEligible(list:Array):int {
   var count:int=0;for each(var ninja:Object in list)if(ninja.refreshFlag&&!ninja.chatFlag&&ninja.level>=8)count++;return count;
  }
  private static function homeScene():Boolean {
   var app:Object=cls("base.ApplicationData")["singleton"],g:Object=app.globelInfo;
   if(!g||g.sceneId!=g.sceneToId)return false;
   var cfg:Object=cls("world.SceneConfig")["getSceneInfo"](g.sceneId);
   return cfg&&cfg.type==cls("world.data.SceneType")["HOME_SCENE"];
  }
  private static function homeQueryTree():void {requestHome(P+"home.command.QueryWishTreeRspProtoCommand","home_tree_query");}
  private static function requestHomeWish(selected:int):void {
   releaseHomeCommand();homeWishSent=true;
   var c:Class=cls("serverProto.family.ProtoWishTreeWishReq"),req:Object=new c();req.awardIdx=selected;
   homeWishProtocol=int(cls("def.ProtocolCmdDef")["Family_WISH_TREE_WISH"]);var sequence:int=homeWishSequence;
   homeWishCallback=function(value:Object):void {
    // A delayed reply from a stopped run or another request cannot advance us.
    if(running&&task=="home"&&phase=="home_wish_wait"&&sequence==homeWishSequence&&value&&value.clientMessage===req)homeWishReply=value;
   };
   go("home_wish_wait");lastAction="许愿领取点券（本轮最多一次，接收成功和拒绝回报）";
   cls("base.ProtocalUtil")["instance"].sendMessageAndRsp(homeWishProtocol,req,cls("serverProto.family.ProtoWishTreeWishRsp"),homeWishCallback,null,false,2);
  }
  private static function homeWishSkip(reason:String,uncertain:Boolean=false):void {
   readInfo.wishSkipped=true;readInfo.wishUnconfirmed=uncertain;readInfo.wishResult=reason;
   stop("日常家园：问好检查已结束；"+reason+"；不重复许愿，继续后续日常",true);
  }
  private static function homeStep():void {
   var now:Number=new Date().time;
   if(now-homeStarted>120000){stop("家园等待游戏回报超时，未重复发送问好、浇水或领取");return;}
   readInfo={greeted:homeGreetings,greetingSent:homeGreetingSent,watered:homeWaterSent,wishes:homeWishes,wishAttempted:homeWishSent,coupons:homeCoupons,reward:"点券"};
   // Greeting can produce several bond-level notices, sometimes after its
   // server reply. Close the original notice, never its Go To Tasks button.
   var homeBoxes:Array=boxes();
   for(var hi:int=homeBoxes.length-1;hi>=0;hi--){var box:Object=homeBoxes[hi];if(!box.isShow)continue;
    if(type(box)==P+"home.view.upgrade.NinjiaFriendShipUpgradeDlg"){
     if(exposed(box)){lastAction="关闭问好后的羁绊升级／新委托提示";box.close();}return;
    }
    if(box.modal){blocked="home_modal:"+type(box);return;}
   }
   if(phase=="opening"){
    if(!homeScene()){blocked="waiting_home_scene";return;}
    try{cls(P+"home.command.QueryWishTreeRspProtoCommand");}catch(notLoaded:ReferenceError){blocked="waiting_home_module";return;}
    requestHome("home.cmd.RequestHomeNinjaListCommand","home_ninja_query");return;
   }
   if(!homeScene()){stop("已离开家园，停止后续家园操作");return;}
   if(phase=="home_greeting_wait"){
    if(now<homePollAt){blocked="waiting_greeting_reply";return;}
    requestHome("home.cmd.RequestHomeNinjaListCommand","home_ninja_query");return;
   }
   if(phase=="home_wish_wait"){
    if(!homeWishReply){
     if(now-entered>=10000){homeWishSkip("许愿回报超时，本轮领取结果未确认",true);return;}
     blocked="waiting_wish_success_or_rejection";return;
    }
    var reply:Object=homeWishReply,rsp:Object=reply.serverMessage,ret:Object=rsp?rsp.ret:null;
    if(!("error" in reply)||reply.error!=0||!ret||ret.code!=0){
     readInfo.wishErrorCode=ret?ret.code:reply.error;
     var reason:String=String(ret&&ret.msg?ret.msg:reply.errorStr||"缺少成功回报").substr(0,140);
     homeWishSkip("许愿已跳过："+reason,!ret||ret.code==0);return;
    }
    var awardItem:Object=rsp.awardItem;
    if(!awardItem||awardItem.itemId!=homeCouponId||awardItem.itemNum<=0){homeWishSkip("许愿回报未确认点券奖励",true);return;}
    homeCoupons+=int(awardItem.itemNum);homeWishes++;homeQueryTree();return;
   }
   if(!homeReady){blocked="waiting_original_command_reply";return;}
   var cmd:Object=homeCommand;
   if("status" in cmd&&cmd.status!=0){stop("家园原有操作返回错误："+lastAction+" status="+cmd.status);return;}
   if(phase=="home_ninja_query"){
    var list:Array=homeNinjas();if(!list){stop("家园忍者列表未返回，未发送问好");return;}
    var eligible:int=homeEligible(list);readInfo.eligible=eligible;
    if(eligible>0){
     if(!homeGreetingSent){homeGreetings=eligible;homeGreetingSent=true;lastAction="一键问好（羁绊等级至少 8 级的未问好忍者）";command(P+"home.command.GreetingCommand");}
     homePollAt=now+1500;releaseHomeCommand();go("home_greeting_wait");return;
    }
    homeQueryTree();return;
   }
   if(phase=="home_water_wait"){
    if(!cmd.result){stop("浇水缺少成功回报，未重复发送");return;}
    homeQueryTree();return;
   }
   if(phase!="home_tree_query")return;
   var info:Object=cmd.result;if(!info||!info.wishTreeState){stop("许愿树数据不完整，未浇水或领取");return;}
   readInfo.canWish=info.canWish;readInfo.canWater=info.wishTreeState.canWater;readInfo.treeLevel=info.wishTreeState.treeLevel;
   if(info.canWish==1){
    // canWish describes tree maturity, not a reliable daily attempt counter.
    // Even after watering, never submit another wish in the same run.
    if(homeWishSent){homeWishSkip("本轮已领取点券，许愿树仍显示成熟，已跳过重复领取");return;}
    var awards:Array,award:Object,item:Object;for each(award in info.wishAwards)if(award.treeLevel==info.wishTreeState.treeLevel){awards=award.wishItems;break;}
    var selected:int=-1;
    if(awards)for(var i:int=0;i<awards.length;i++){
     item=cls("bag.conf.BagItemConf")["findDataById"](awards[i].itemId);
     if(item&&String(item.name).replace(/\s/g,"")=="点券"){if(selected!=-1){stop("点券奖励出现多个候选，未代选");return;}selected=i;}
    }
    if(selected<0){stop("许愿树已成熟，但未提供点券奖励；保留给你选择");return;}
    homeCouponId=int(awards[selected].itemId);
    requestHomeWish(selected);return;
   }
   if(info.wishTreeState.canWater==1){
    if(homeWaterSent){stop("浇水后游戏仍显示可浇水，未重复发送");return;}
    homeWaterSent=true;requestHome(P+"home.command.WaterMyWishTreeProtoCommand","home_water_wait");return;
   }
   stop("日常家园完成：一键问好 "+homeGreetings+" 名，"+(homeWaterSent?"已浇水":"今日无需浇水")+"，"+(homeWishes?"领取点券 "+homeCoupons:"许愿树未成熟，无需领取"),true);
  }
  private static function releaseGuildCommand():void {
   if(guildCommand){guildCommand.removeEventListener(guildFinishEvent,onGuildCommand);guildCommand.removeEventListener(guildFailEvent,onGuildCommand);}
   guildCommand=null;guildReady=guildFailed=false;
  }
  private static function onGuildCommand(e:Event):void {
   if(!running||task!="guild"||e.currentTarget!==guildCommand)return;
   guildReady=true;guildFailed=e.type==guildFailEvent;
   guildCommand.removeEventListener(guildFinishEvent,onGuildCommand);guildCommand.removeEventListener(guildFailEvent,onGuildCommand);
  }
  private static function requestGuild(name:String,next:String,properties:Object=null):void {
   releaseGuildCommand();var c:Class=cls(name=="RequestEnterHomeCommand"?"world.command."+name:P+"guild.command."+name);guildCommand=new c();
   if(properties)for(var key:String in properties)guildCommand[key]=properties[key];
   c=cls("com.tencent.morefun.framework.base.CommandEvent");guildFinishEvent=String(c["FINISH"]);guildFailEvent=String(c["FAILD"]);
   guildCommand.addEventListener(guildFinishEvent,onGuildCommand);guildCommand.addEventListener(guildFailEvent,onGuildCommand);
   go(next);lastAction=name;guildCommand["call"]();
  }
  private static function guildScene():Boolean {
   var g:Object=cls("base.ApplicationData")["singleton"].globelInfo;
   return g&&g.sceneId==g.sceneToId&&cls("world.SceneConfig")["isGuild"](g.sceneId);
  }
  private static function guildWheelQuery():void {requestGuild("GetLuckyWheelProtoCommand","guild_wheel_query");}
  private static function guildDone(wheel:String):void {
   stop("日常组织已结束："+guildDonationNote+"；"+wheel+"（本次转盘 "+guildSpins+" 次并领取奖励）",true);
  }
  private static function guildStep():void {
   readInfo={alwaysDonate:guildAlwaysDonate,donationToday:guildDonationToday,donationSent:guildDonationSent,donationAmount:guildDonationAmount,donationNote:guildDonationNote,
    spins:guildSpins,remaining:guildRemaining,spinLimit:guildSpinLimit};
   if(new Date().time-guildStarted>180000){stop("组织日常等待超时，未重复发送结果不确定的操作");return;}
   if(!cls("guild.GuildUtils")["hasGuild"]()){stop("未加入组织，已跳过组织日常",true);return;}
   for each(var box:Object in boxes())if(box.isShow&&box.modal){blocked="guild_modal:"+type(box);return;}
   if(phase=="guild_route"){
    var g:Object=cls("base.ApplicationData")["singleton"].globelInfo;
    if(!g||g.sceneId!=g.sceneToId){blocked="waiting_scene_transition";return;}
    if(homeScene()){
     requestGuild("RequestEnterHomeCommand","guild_leave_home",{type:cls("serverProto.zone.FamilySceneOperateType")["FAMILY_SCENE_OPERATE_TYPE_LEAVE"]});return;
    }
    if(!guildScene())command("task.commands.HrefEventCommand","gotoGuild");go("opening");return;
   }
   if(phase=="guild_leave_home"){
    if(!guildReady){blocked="waiting_leave_home_reply";return;}
    if(guildFailed){stop("离开家园失败，未继续进入组织");return;}
    command("home.cmd.LeaveHomeCommand");releaseGuildCommand();go("guild_leave_home_scene");return;
   }
   if(phase=="guild_leave_home_scene"){
    g=cls("base.ApplicationData")["singleton"].globelInfo;
    if(!g||g.sceneId!=g.sceneToId||homeScene()){blocked="waiting_leave_home_scene";return;}
    command("task.commands.HrefEventCommand","gotoGuild");go("opening");return;
   }
   if(phase=="opening"){
    if(!guildScene()){blocked="waiting_guild_scene";return;}
    try{cls(P+"guild.command.RequestGuildDonationInfoCommand");}catch(notLoaded:ReferenceError){blocked="waiting_guild_module";return;}
    if(guildAlwaysDonate)requestGuild("RequestGuildDonationInfoCommand","guild_donation_query");else guildWheelQuery();return;
   }
   if(!guildScene()){stop("已离开组织场景，停止后续操作");return;}
   if(!guildReady){blocked="waiting_original_command_reply";return;}
   if(guildFailed){stop("组织原有操作返回失败："+lastAction+"，未重复发送");return;}
   var cmd:Object=guildCommand;
   if(phase=="guild_donation_wait"){requestGuild("RequestGuildDonationInfoCommand","guild_donation_verify");return;}
   if(phase=="guild_donation_query"||phase=="guild_donation_verify"){
    var donated:Number=Number(cmd.moneyContributed)*3000,limit:Number=Number(cmd.maxMoneyContribute)*3000;
    if(!isFinite(donated)||!isFinite(limit)||donated<0||limit<0){stop("组织捐献额度返回异常，未捐献");return;}
    guildDonationToday=donated;
    if(phase=="guild_donation_verify"){
     if(donated<guildDonationBefore+guildDonationAmount){stop("捐献后的今日累计金额未确认，未重复捐献");return;}
     guildDonationNote="本轮已确认捐献 "+guildDonationAmount+" 铜币（今日累计 "+donated+"/"+limit+"）";guildWheelQuery();return;
    }
    guildDonationChecked=true;
    var balance:Number=Number(cls("base.ApplicationData")["singleton"].selfInfo.money);
    if(!isFinite(balance)||balance<0||donated>limit){stop("组织捐献余额或额度异常");return;}
    var affordable:Number=Math.floor(Math.min(limit-donated,balance)/3000)*3000;
    if(affordable>int.MAX_VALUE){stop("组织捐献金额超出支持范围");return;}
    var amount:int=int(affordable);
    if(donated==limit)guildDonationNote="已到游戏捐献上限（今日 "+donated+" 铜币）";
    else if(amount<=0)guildDonationNote="铜币余额不足一个捐献单位，本次未捐";
    else{
     if(guildDonationSent){stop("已发送过捐献，未重复发送");return;}
     guildDonationBefore=donated;guildDonationAmount=amount;guildDonationSent=true;
     requestGuild("RequestDonateGuildCommand","guild_donation_wait",{moneyNum:amount,yuanBaoNum:0});return;
    }
    guildWheelQuery();return;
   }
   var info:Object=cmd.result;
   if(!info||("ret" in info&&info.ret&&info.ret.code!=0)){stop("组织转盘缺少成功回报，未重复操作");return;}
   if(phase=="guild_spin_wait"){
    if(info.type!=0||info.awardIdx<0||info.awardIdx>=guildAwardCount){stop("转盘启动回报异常，未开始下一次");return;}
    requestGuild("LuckyWheelLotteryProtoCommand","guild_reward_wait",{type:1});return;
   }
   if(phase=="guild_reward_wait"){
    if(info.type!=1){stop("转盘领奖回报未确认，未开始下一次");return;}
    guildSpins++;requestGuild("GetLuckyWheelProtoCommand","guild_spin_verify");return;
   }
   if(phase!="guild_wheel_query"&&phase!="guild_spin_verify")return;
   var remaining:int=int(info.remainRollCount),total:int=int(info.totalRollCount),cost:int=int(info.rollCost),contribution:Number=Number(info.currentContri);
   if(remaining<0||total<0||remaining>total||cost<0||!isFinite(contribution)||contribution<0||(info.freeFlag!=0&&info.freeFlag!=1)){stop("组织转盘次数或费用异常，未转动");return;}
   guildRemaining=remaining;guildSpinLimit=total;readInfo.remaining=remaining;readInfo.free=info.freeFlag;readInfo.cost=cost;readInfo.contribution=contribution;
   if(phase=="guild_spin_verify"&&remaining>=guildBeforeSpin){stop("领奖后剩余次数未减少，未重复转动");return;}
   if(guildFirstRemaining<0)guildFirstRemaining=remaining;
   if(remaining==0){guildDone("今日转盘次数已用尽");return;}
   if(guildSpins>=guildFirstRemaining){stop("转盘次数发生变化，已停止以避免超过本轮额度");return;}
   if(info.freeFlag==0&&contribution<cost){
    if(!guildDonationChecked){
     lastAction="转盘贡献不足，查询今日可捐额度";
     requestGuild("RequestGuildDonationInfoCommand","guild_donation_query");return;
    }
    readInfo.guildPending=true;guildDone("组织贡献不足，剩余 "+remaining+" 次未转");return;
   }
   if(!info.awardList||!info.awardList.length){stop("转盘奖励列表未就绪，未转动");return;}
   guildAwardCount=info.awardList.length;guildBeforeSpin=remaining;
   requestGuild("LuckyWheelLotteryProtoCommand","guild_spin_wait",{type:0});
  }
  private static function releaseOnlineCommand():void {
   if(onlineCommand){onlineCommand.removeEventListener("finish",onOnlineCommand);onlineCommand.removeEventListener("faild",onOnlineCommand);}
   onlineCommand=null;onlineData=null;onlineReady=onlineFailed=false;
  }
  private static function onOnlineCommand(e:Event):void {
   if(!running||task!="online"||e.currentTarget!==onlineCommand)return;
   onlineReady=true;onlineFailed=e.type=="faild";
   // NewOnlineGiftCommand clears .data after the event returns.
   onlineData=onlineCommand.data;
   onlineCommand.removeEventListener("finish",onOnlineCommand);onlineCommand.removeEventListener("faild",onOnlineCommand);
  }
  private static function requestOnline(kind:int,next:String,index:int=-1):void {
   releaseOnlineCommand();var c:Class=cls(P+"welfare.commands.NewOnlineGiftCommand");onlineCommand=new c(kind);
   if(index>=0)onlineCommand.index=index;
   onlineCommand.addEventListener("finish",onOnlineCommand);onlineCommand.addEventListener("faild",onOnlineCommand);
   go(next);lastAction=kind==0?"查询每日在线礼包":"领取在线礼包 "+(index+1);onlineCommand.call();
  }
  private static function onlineStep():void {
   readInfo={claimed:onlineClaimed,index:onlineIndex};
   var w:Object=find(P+"crew.module.bag.gift.CommGiftView");
   if(w){if(rewardOwner!==w&&click(w.content.close_btn,"确认在线礼包奖励"))rewardOwner=w;return;}
   var p:Object=find(PANELS.online);if(p)owner=p;
   if(!owner||!owner.isShow){blocked="waiting_online_panel";return;}
   if(!exposed(owner))return;
   if(phase=="opening"){
    try{cls(P+"welfare.commands.NewOnlineGiftCommand");}catch(notLoaded:ReferenceError){blocked="waiting_online_module";return;}
    requestOnline(0,"online_query");return;
   }
   if(!onlineReady){blocked="waiting_online_reply";return;}
   if(onlineFailed){stop("在线礼包操作失败，未重复领取");return;}
   if(phase=="online_claim"){onlineClaimed++;requestOnline(0,"online_verify");return;}
   if(phase!="online_query"&&phase!="online_verify")return;
   if(!onlineData||!onlineData.gift||onlineData.gift.length>3){stop("每日在线礼包状态不完整，未领取");return;}
   var gifts:Object=onlineData.gift,ready:int=-1,pending:int=0,received:int=0;
   if(phase=="online_verify"&&(!gifts[onlineIndex]||gifts[onlineIndex].giftStats!=2)){stop("在线礼包领取后的状态未确认，未重复发送");return;}
   for(var i:int=0;i<gifts.length;i++){
    var gift:Object=gifts[i];
    if(!gift||(gift.giftStats!=0&&gift.giftStats!=1&&gift.giftStats!=2)){stop("在线礼包领取状态未知，未操作");return;}
    if(gift.giftStats==0)pending++;
    if(gift.giftStats==2)received++;
    if(gift.giftStats==1&&ready<0)ready=i;
   }
   readInfo.received=received;readInfo.pending=pending;readInfo.reported=gifts.length;
   if(received==3){complete("每日在线礼包三档均已确认领取");return;}
   if(ready<0){
    readInfo.retryAfterMarket=true;
    readInfo.retryReason="每日在线礼包已确认领取 "+received+"/3 档，本次没有可领档位";
    complete(readInfo.retryReason);return;
   }
   if(onlineSeen[ready]){stop("在线礼包状态重复，未再次领取");return;}
   onlineSeen[ready]=true;onlineIndex=ready;requestOnline(1,"online_claim",ready);
  }
  private static function releaseSignin():void {
   signinSequence++;
   if(signinCallback){cls("base.ProtocalUtil")["instance"].removeMessage(signinProtocol,signinCallback);signinCallback=null;}
   signinReply=null;
  }
  private static function signinInfo():void {
   readInfo={signed:signinConfirmed,todayStatus:signinToday,signAttempted:signinSent,claimed:signinClaimed,notes:signinNotes.concat()};
  }
  private static function signinSkip(reason:String):void {
   signinInfo();readInfo.skipped=true;readInfo.result=reason;
   stop("每日签到本轮跳过："+reason+"；继续后续日常",true);
  }
  private static function requestSignin(next:String,boxId:Number=-1):void {
   releaseSignin();
   var isSign:Boolean=next=="signin_do",isClaim:Boolean=next=="signin_claim";
   var c:Class=cls(isClaim?"serverProto.activity.ProtoSignInAwardReq":"serverProto.inc.EmptyMessage"),req:Object=new c();
   if(isClaim)req.boxId=boxId;
   signinProtocol=int(cls("def.ProtocolCmdDef")[isSign?"SIGNIN_SIGN_IN":isClaim?"SIGNIN_GET_REWARD":"SIGNIN_GET_INFO"]);
   var sequence:int=signinSequence;
   signinCallback=function(value:Object):void {
    if(running&&task=="signin"&&phase==next&&sequence==signinSequence&&value&&value.clientMessage===req)signinReply=value;
   };
   go(next);lastAction=isSign?"免费签到今日":isClaim?"领取累计签到奖励 "+boxId:"查询游戏签到状态";
   cls("base.ProtocalUtil")["instance"].sendMessageAndRsp(signinProtocol,req,cls("serverProto.activity."+(isSign?"ProtoSignInDoRsp":isClaim?"ProtoSignInAwardRsp":"ProtoSignInQueryRsp")),signinCallback,null,false,2);
  }
  private static function signinStep():void {
   signinInfo();
   if(phase=="opening"){requestSignin("signin_query");return;}
   if(!signinReply){
    if(new Date().time-entered>=10000){signinSkip("游戏回报超时，结果未确认，未重复发送");return;}
    blocked="waiting_signin_reply";return;
   }
   var reply:Object=signinReply,rsp:Object=reply.serverMessage,ret:Object=rsp?rsp.ret:null;
   var ok:Boolean=("error" in reply)&&reply.error==0&&ret&&ret.code==0;
   var reason:String=String(ret&&ret.msg?ret.msg:reply.errorStr||"缺少成功回报").substr(0,120);
   if(phase=="signin_do"){
    signinAccepted=ok;if(!ok)signinNotes.push("签到返回："+reason);
    requestSignin("signin_verify");return;
   }
   if(phase=="signin_claim"){
    signinClaimAccepted=ok;if(!ok)signinNotes.push("奖励 "+signinClaimId+" 返回："+reason);
    requestSignin("signin_verify");return;
   }
   if(!ok){signinSkip("签到查询失败："+reason);return;}
   var data:Object=rsp.signInData;
   if(!data||!(data.monthSignStatus is Array)||!(data.packageBoxes is Array)||!(Number(data.curTime)>0)||data.packageBoxes.length>64){signinSkip("签到数据不完整");return;}
   // Use the Chinese server day, independent of the PC timezone.
   var time:Number=Number(data.curTime),day:int=int((time+28800)/86400),date:Date=new Date((time+28800)*1000),index:int=date.dateUTC-1;
   if(index<0||index>30||data.monthSignStatus.length<=index||data.monthSignStatus.length>31){signinSkip("签到日历不完整");return;}
   var status:Number=Number(data.monthSignStatus[index]);
   if(!isFinite(status)||status!=int(status)||status<0||status>6){signinSkip("今日签到状态未知");return;}
   if(signinDay>=0&&signinDay!=day){signinSkip("游戏日期已变化，下轮重新检查");return;}
   signinDay=day;signinToday=int(status);
   var ids:Object={},ready:Object=null,claimedBox:Object=null;
   for each(var box:Object in data.packageBoxes){
    if(!box||!("boxId" in box)||!("awardStatus" in box)){signinSkip("累计签到奖励数据缺失");return;}
    var id:Number=Number(box.boxId),state:Number=Number(box.awardStatus);
    if(!isFinite(id)||id<0||id>4294967295||id!=Math.floor(id)||ids[String(id)]||!isFinite(state)||state!=int(state)||state<0||state>2){signinSkip("累计签到奖励状态异常");return;}
    ids[String(id)]=true;
    if(id==signinClaimId)claimedBox=box;
    if(state==1&&!signinSeen[String(id)]&&!ready)ready=box;
   }
   if(signinSent&&signinToday==3){signinSkip("签到后今日状态仍未确认，未重发签到");return;}
   if(signinSent&&signinToday==4&&signinAccepted)signinConfirmed=true;
   if(signinClaimId>=0){
    if(claimedBox&&claimedBox.awardStatus==2){if(signinClaimAccepted)signinClaimed++;}
    else signinNotes.push("奖励 "+signinClaimId+" 领取后状态未确认，未重复领取");
    signinClaimId=-1;
   }
   if(signinToday==3&&!signinSent){signinSent=true;requestSignin("signin_do");return;}
   if(ready){
    signinClaimId=Number(ready.boxId);signinSeen[String(signinClaimId)]=true;signinClaimAccepted=false;
    requestSignin("signin_claim",signinClaimId);return;
   }
   signinInfo();
   var summary:String=signinConfirmed?"今日免费签到成功":signinToday==4?"今日已签到":"今日暂不可免费签到";
   stop("每日签到："+summary+"，本轮领取累计奖励 "+signinClaimed+" 档"+(signinNotes.length?"；"+signinNotes.join("；"):"，其余奖励未达标或已领取"),true);
  }
  private static function sealedLimit(taskCheck:Boolean=true):Boolean {
   var chat:Object=model("chat");if(!chat||!(chat.chatItemArr is Array)){if(taskCheck)throw new Error("缺少系统聊天记录，未发起封印忍者挑战");return false;}
   // Beijing 05:00 reset is 21:00 UTC on the preceding calendar day.
   var today:int=int((new Date().time+10800000)/86400000);
   for each(var entry:Object in chat.chatItemArr){
    if(entry.chatChannelType!=1||!(entry.receiveTime is Date)||int((entry.receiveTime.time+10800000)/86400000)!=today)continue;
    var text:String=String(entry.chatContext).replace(/<[^>]*>/g,"").replace(/\s/g,"");
    if(text.indexOf("每日最多只可获得两次封印忍者奖励")>=0){if(taskCheck)readInfo.dailyLimit=true;return true;}
   }return false;
  }
  private static function sealedStep():void {
   readInfo={npc:sealedId,scene:sealedScene,dailyLimit:false,checkedMaps:sealedChecks,targetScene:sealedTarget,targetName:sealedTargetName,priorityTarget:sealedPriorityTarget};
   if(sealedLimit()){exhausted=true;stop("系统提示今日封印忍者奖励已达上限，已跳过",true);return;}
   if(phase=="settlement"){
    if(!battleWon){stop("封印忍者战斗未获胜，本次不重复挑战");return;}
    complete("封印忍者已完成 1 场");return;
   }
   if(phase=="sealed_ready")return;
   if(new Date().time-sealedSearchAt>360000){deferSealedSearch("封印忍者巡查已达 6 分钟");return;}
   var app:Object=cls("base.ApplicationData")["singleton"],g:Object=app.globelInfo;
   if(!g||g.sceneId!=g.sceneToId){blocked="waiting_scene_transition";return;}
   var npcs:Object=model("npc.NpcModel");if(!npcs||!npcs.npcs){blocked="waiting_sealed_npcs";return;}
   for each(var box:Object in boxes())if(box.isShow&&box.modal){blocked="sealed_modal:"+type(box);return;}
   for each(var npc:Object in npcs.npcs){
    if(!npc||("isDestroyed" in npc&&npc.isDestroyed))continue;
    var cfg:Object=npc.getCfg();
    if(cfg&&cfg.name=="被封印的忍者"&&("battleNpcType" in cfg)&&cfg.battleNpcType==5){
     if(sealedSkipped[g.sceneId+":"+cfg.id]||("isFighting" in npc&&npc.isFighting))continue;
     if(sealedRouting){command("player.commands.StopSelfMoveCommand");sealedRouting=false;}
     releaseSealedCommand();
     sealedNpc=npc;sealedId=cfg.id;sealedScene=g.sceneId;sealedLastScene=sealedScene;
     readInfo.npc=sealedId;readInfo.scene=sealedScene;readInfo.server=int(app.selfInfo.svrId);
     go("sealed_ready");lastAction="实时 NPC 列表找到封印忍者 "+sealedId+"（地图 "+sealedScene+"）";return;
    }
   }
   if(phase=="sealed_route"){
    if(g.sceneId==sealedTarget){sealedRouting=false;releaseSealedCommand();go("opening");}
    else if(sealedFailed||new Date().time-sealedRouteAt>45000){command("player.commands.StopSelfMoveCommand");sealedRouting=false;sealedVisited[sealedTarget]=true;releaseSealedCommand();go("opening");}
    else {blocked="waiting_sealed_route";return;}
   }
   if(phase=="sealed_query"){
    if(!sealedReady){blocked="waiting_sealed_locations";return;}
    if(sealedFailed){deferSealedSearch("NPC 位置查询失败，未盲目挑战");return;}
    sealedVisited[g.sceneId]=true;sealedChecks++;releaseSealedCommand();go("opening");
   }
   if(!sealedVisited[g.sceneId]){requestSealed(P+"npc.commands.RequestNpcLocation","sealed_query");return;}
   if(!sealedMaps){
    sealedMaps=[];
    var level:int=int(app.selfInfo.level),maps:Array=cls("world.SceneConfig")["getTeamMapsByMinLevel"](level);
    for each(var sc:Object in maps)if(sc.type==cls("world.data.SceneType")["WORLD_SCENE"]&&sc.id>10&&sc.worldMapId==sc.id&&SEALED_SPAWN_MAPS[String(sc.id)]===String(sc.name))sealedMaps.push(sc);
   }
   var best:Object=null,bestScore:Number=1e9;
   for each(sc in sealedMaps){
    if(sealedVisited[sc.id]||sc.id==g.sceneId)continue;
    var pc:Class=cls("world.command.FindCrossScenePathCommand"),path:Object=new pc(int(g.sceneId),int(sc.id));path["call"]();
    if(!path.scenePath||!path.scenePath.length){sealedVisited[sc.id]=true;continue;}
    var score:Number=path.scenePath.length+(sc.id==sealedLastScene?-0.5:0);
    if(score<bestScore){bestScore=score;best=sc;}
   }
   if(!best){deferSealedSearch("五个刷新地点已查或当前不可达，未找到剩余封印忍者");return;}
   sealedTarget=int(best.id);sealedTargetName=String(best.name);sealedPriorityTarget=true;
   readInfo.targetScene=sealedTarget;readInfo.targetName=sealedTargetName;readInfo.priorityTarget=sealedPriorityTarget;
   var route:Class=cls("player.commands.CrossSceneGotoNpcCommand");
   sealedRouting=true;sealedRouteAt=new Date().time;requestSealed("","sealed_route",new route(sealedTarget,0));
   lastAction="巡查刷新地点："+best.name+"（已查 "+sealedChecks+" 张地图）";
  }
  private static function deferSealedSearch(reason:String):void {
   readInfo.searchPending=true;stop(reason+"；待下次定时黑市购买后重试，继续其他日常",true);
  }
  private static function releaseSealedCommand():void {
   if(sealedCommand){sealedCommand.removeEventListener(sealedFinishEvent,onSealedCommand);sealedCommand.removeEventListener(sealedFailEvent,onSealedCommand);}
   sealedCommand=null;sealedReady=sealedFailed=false;
  }
  private static function onSealedCommand(e:Event):void {
   if(!running||task!="sealed"||e.currentTarget!==sealedCommand)return;
   sealedReady=true;sealedFailed=e.type==sealedFailEvent;
  }
  private static function requestSealed(name:String,next:String,cmd:Object=null):void {
   releaseSealedCommand();
if(!cmd){var c:Class=cls(name);cmd=new c();}sealedCommand=cmd;
   sealedFinishEvent=String(cls("com.tencent.morefun.framework.base.CommandEvent")["FINISH"]);sealedFailEvent=String(cls("com.tencent.morefun.framework.base.CommandEvent")["FAILD"]);
   cmd.addEventListener(sealedFinishEvent,onSealedCommand);cmd.addEventListener(sealedFailEvent,onSealedCommand);go(next);cmd["call"]();
  }
  private static function skipSealedTarget(reason:String):void {
   sealedRejectedTarget=sealedScene+":"+sealedId;
   sealedSkipped[sealedRejectedTarget]=true;sealedRejections++;
   expectedBattle=false;sealedActionSent=false;
   var moving:Boolean=sealedMoveSent;sealedMoveSent=false;
   sealedNpc=null;sealedId=sealedScene=0;
   go("sealed_search_next");lastAction=reason+"，跳过 "+sealedRejectedTarget+"，继续巡查";
   if(moving)command("player.commands.StopSelfMoveCommand");
  }
  private static function sealedFight():void {
   if(!running||task!="sealed"||phase!="sealed_ready")throw new Error("封印忍者未就绪，未重复发起");
   if(sealedLimit()){exhausted=true;stop("系统提示今日封印忍者奖励已达上限，未继续挑战",true);return;}
   var g:Object=cls("base.ApplicationData")["singleton"].globelInfo,npcs:Object=model("npc.NpcModel");
   if(!g||g.sceneId!=sealedScene||g.sceneToId!=sealedScene||!npcs||npcs.getNpc(sealedId)!==sealedNpc||
      ("isDestroyed" in sealedNpc&&sealedNpc.isDestroyed)||("isFighting" in sealedNpc&&sealedNpc.isFighting)){
    skipSealedTarget("目标已离开或正在战斗");return;
   }
   for each(var box:Object in boxes())if(box.isShow&&box.modal){stop("有其他弹窗，未发起封印忍者挑战");return;}
   armBattle();sealedMoveSent=true;lastAction="自动寻路并挑战封印忍者 "+sealedId;
   sealedActionSent=true; // Set before dispatch: thrown/uncertain sends must never be refunded.
   command("player.commands.SelfMoveToNpcCommand",sealedId);
  }
  public static function invoke(op:String):Object {
   // Snapshot stays read-only. Configuration must share the normal abandoned-run
   // expiry path, otherwise a stopped helper leaves this entry permanently locked.
   if(op=="worship_roster"||op=="worship_field_roster")return worshipConfiguration(op);
   try{
    // A cancelled helper can no longer send step/stop after its context changes.
    // Expire that abandoned session on read/begin too, instead of locking every later task.
    if(running&&task!="arena_first"&&new Date().time-(lastStep>0?lastStep:entered)>10000)stop("通道中断超过 10 秒，旧任务已停止，可重新开始");
    if(op=="stop_arena_rank"){if(running&&task=="arena_rank")stop("已暂停冲六道，未继续匹配");return state("ok");}
    if(op=="arena_roster"||op.indexOf("arena_team_")==0)return arenaConfiguration(op);
    if(op=="cat_bet_on"||op=="cat_bet_off"){
     if(running)return state("already_running");
     catBetEnabled=op=="cat_bet_on";return {version:1,code:"ok",betEnabled:catBetEnabled};
    }
    if(op.indexOf("worship_team_")==0||op.indexOf("worship_field_team_")==0)return worshipConfiguration(op);
    if(supports(op)){
     if(running)return state("already_running");
     if(isWorship(op.substr(6))){setWorshipMode(op=="begin_worship_field");worshipTeams=worshipPresets[op.substr(6)];}
     if(isWorship(op.substr(6))&&!worshipTeams.length)return {version:1,code:"missing_team",message:"请先保存并选择斗祭队伍"};
     if((op=="begin_arena"||op=="begin_arena_rank")&&arenaPreset.length!=4)return {version:1,code:"missing_team",message:"请先保存并选择竞技场队伍"};
     var name:String=op.substr(6),preview:Boolean=name=="world_boss_page"||name=="cat_quiz_page"||name=="jinchuuriki_page"||name=="rebel_page";
     if(name=="guild_full")name="guild";
     if(name.indexOf("party_follow_")==0){partyFollowKind=int(name.substr(-1));name="party_follow";}
     if(name=="party_follow"){
      var followParty:Object=partyModel();
      if(!followParty||!followParty.isJoined)return {code:"party_not_ready",running:false,message:"入队场景尚未同步"};
      if(followParty.isCaptain||followParty.members.length<2)return {code:"invalid_party_follower",running:false,message:"当前不是已组队的队员，未启动跟随"};
      for each(var followMember:Object in followParty.members)if(followMember.state!=1)return {code:"party_not_ready",running:false,message:"等待队伍成员跟随状态同步"};
     }
     if(preview)name=name.substr(0,name.length-5);
     if(name=="awake_materials"&&awakeStrength()<60){
      return {version:1,code:"ok",task:name,done:true,running:false,phase:"done",message:"体力低于60，跳过觉醒材料"};
     }
     if(name=="spring"){var springResult:Object=springReadyResult();if(springResult)return springResult;}
     var existing:Object=name=="spring"?find(SPRING_VIEW):name=="escort"?find(ESCORT_PANEL):name=="sage_field"?find(P+"pvpBattlefield.view.mainView.MainView"):name=="sage_arena"?find(P+"pvpBattlefieldArena.view.mainView.MainView"):name=="guild_war"?(find(WAR_LOCAL)||find(WAR_CROSS)||find(WAR_MIX)):name=="jinchuuriki"?find(JIN_PANEL):name=="rebel"?find(REBEL_PANEL):isArena(name)?find(ARENA):name=="world_boss"?find(WB_ENTRY):name=="cat_quiz"?(catMainPanel()||find(CAT_REWARD)||find(CAT_ENTRY)):name=="wanted"?find(WANTED_DIALOG):isWorship(name)?(find(WORSHIP_MAIN)||find(WORSHIP_APPLY)||find(WORSHIP_CHOOSE)):name in PANELS?find(PANELS[name]):null;
     if(name=="guild_war"){
      var present:Object=warPresence(true);if(present)return {version:1,code:"ok",task:name,phase:"done",running:false,done:true,info:present,message:present.message};
     }
     battle=model("battleStart");if(!battle)throw new Error("missing_battle_model");if(battle.isFighting)return {version:1,code:"already_in_battle",task:name,done:false,running:false,message:"当前仍在战斗，本项尚未启动"};
     var keep:Array=existing?[existing]:[];
     if(name=="plenty"){
      var priorReward:Object=find(PLENTY_REWARD);
      if(priorReward){
       if(!plentyConfirmButton(priorReward,int(cls("dungeon.def.DungeonTypeDef")["FOISON"])))return blockedStart(name,priorReward);
       keep.push(priorReward);
      }
     }
     if(name=="world_boss"&&find(WB_REWARD))keep.push(find(WB_REWARD));
     if(name=="cat_quiz")for each(var catBox:Object in boxes())if(type(catBox)==CAT_MAIN||type(catBox)==CAT_REWARD)keep.push(catBox);
     if(isWorship(name))for each(var box:Object in boxes())if(type(box)==WORSHIP_APPLY||type(box)==WORSHIP_CHOOSE||type(box)==WORSHIP_MAIN)keep.push(box);
     // Passive followers check their own state, preserving coordinated entry prompts.
     if(name!="party_follow"&&name!="guild_beast_check"){
      var cleanup:Object=cleanStart(name,keep);if(cleanup)return cleanup;
     }
     var aiBusy:Object=automationBusy(name);if(aiBusy)return aiBusy;
     active=true;task=name;running=true;done=exhausted=false;owner=existing;message=lastAction=blocked="";quizSnapshot=quizSent=aiOwned=rewardOwner=confirmOwner=null;rounds=battles=resets=0;readInfo={};lastStep=0;
     expectedBattle=false;wantedStartSent=wantedTailResumeSent=false;wantedIdleAt=spacetimeSettledAt=0;wantedIdleSignature="";battle.addEventListener("update",onBattle);go("opening");
     battleStarted=battleFinished=battleEnded=fightScene=readySent=destroySent=quickSent=false;
     taskPartyId=taskPartyMembers="";
     if(name=="party_follow"||name=="team"||name=="strong"||name=="jinchuuriki"||name=="rebel"||name=="guild_beast"){
      var initialParty:Object=partyModel();if(initialParty&&initialParty.isJoined){taskPartyId=String(initialParty.id);taskPartyMembers=partyMembers(initialParty);}
     }
     if(task=="commission"){
      commissionPeers={};commissionFriends=null;commissionSent={};commissionRewardReplies=0;commissionCount=0;
      go("commission_home");lastAction="前往家园受命所";
      if(!homeScene())command("task.commands.HrefEventCommand","gotoHome");
      return state("ok");
     }
     if(task=="skill_books"){skillList();return state("ok");}
     if(task=="awake_materials"){
      awakeStart();return state("ok");
     }
     if(task=="spring"){
      go("spring_home");lastAction="前往家园温泉";
      if(!existing&&!homeScene())command("task.commands.HrefEventCommand","gotoHome");
      return state("ok");
     }
     if(task=="plenty"){
      plentyReward=null;plentyLowerPage=false;loadPlentyReceipt();
      if(Number(cls("base.ApplicationData")["singleton"].selfInfo.level)<55){stop("未达到55级扫荡条件，已跳过",true);return state("ok");}
      if(priorReward){go("plenty_resume_reward");lastAction="核对上次丰饶扫荡的奖励窗口";}
      else openPlentyList();
      return state("ok");
     }
     if(task=="party_follow"){groupRelease();readInfo={following:true,kind:partyFollowKind,battles:0,fighting:false};lastAction="已入队，等待队长开战";go("party_wait");return state("ok");}
     if(task=="weekend_dharma"){releaseDharma();weekendNotes={};weekendSent={};weekendVisited={};weekendID=0;puzzleClaims={};puzzleLaunches={};weekAwardKind="";diceChecked=false;weekendQuery();return state("ok");}
     if(task=="escort"){escortBegin();return state("ok");}
     if(task=="sage_field"||task=="sage_arena"){sageBegin();return state("ok");}
     if(task=="guild_war"||task=="guild_beast"||task=="guild_beast_check"){guildEventBegin();return state("ok");}
     if(task=="jinchuuriki"||task=="rebel"){
      groupRelease();groupPreview=preview;groupInitial=-1;jinCountRetries=0;groupTarget=0;groupScenes=[];groupVisited={};groupStarting=false;groupWait=0;groupNpcPrompt="";
      if(!preview&&!groupOpen())return state("ok");
      if(task=="jinchuuriki"||preview)command(task=="jinchuuriki"?"saveTheJinchuurikiCommand.OpenSaveTheJinchuurikiCommand":"rebel.command.OpenRebelNinjaEnterPanelCommand");
      return state("ok");
     }
     if(isTimed(task)){timedBegin(preview);return state("ok");}
     if(isArena(task)){
      arenaRelease();arenaPending=null;arenaClaims=arenaDowngrades=arenaMoves=0;arenaMatching=false;
      arenaFirst=task=="arena_first"?new ArenaRotation(cls("base.ApplicationData")["singleton"].selfInfo):null;
      if(!existing)command(OPEN.arena);return state("ok");
     }
     if(isWorship(task)){
      releaseWorshipCommand();worshipPreferred=[];worshipLocations={};worshipPending=null;worshipUi=null;worshipMatching=worshipEnding=worshipEndSeen=false;worshipRevived=0;worshipFallback=false;worshipRebuilding=false;
      worshipIndex=int(worshipStarts[task]);while(!worshipTeams[worshipIndex].length)worshipIndex++;
      worshipActiveTeam=worshipTeams[worshipIndex].concat();
      for each(var teamPreset:Array in worshipTeams)for each(var preset:Object in teamPreset){
       if(worshipPreferred.indexOf(uint(preset.sequence))<0){worshipPreferred.push(uint(preset.sequence));worshipLocations[String(preset.sequence)]=int(preset.location);}
      }
      if(!existing)command(worshipField?"worship.command.OpenWorshipApplyCommand":"worship2.command.OpenWorship2ApplyCommand");
     }else if(task=="home"){
      releaseHomeCommand();homeStarted=new Date().time;homePollAt=0;homeGreetingSent=homeWaterSent=homeWishSent=false;homeGreetings=homeWishes=homeCouponId=homeCoupons=0;
      command("task.commands.HrefEventCommand","gotoHome");
     }else if(task=="guild"){
      guildAlwaysDonate=op=="begin_guild_full";guildDonationChecked=false;
      releaseGuildCommand();guildStarted=new Date().time;guildDonationSent=false;guildDonationBefore=guildDonationToday=0;guildDonationAmount=guildSpins=guildBeforeSpin=guildSpinLimit=guildAwardCount=0;guildDonationNote=guildAlwaysDonate?"准备按今日额度捐献":"按转盘需要捐献，本轮尚未捐献";guildFirstRemaining=guildRemaining=-1;
      go("guild_route");
     }else if(task=="signin"){
      releaseSignin();signinSent=signinAccepted=signinConfirmed=signinClaimAccepted=false;signinToday=signinDay=-1;signinClaimId=-1;signinClaimed=0;signinSeen={};signinNotes=[];
      lastAction="准备免费签到和累计奖励检查";return state("ok");
     }else if(task=="online"){
      releaseOnlineCommand();onlineClaimed=0;onlineIndex=-1;onlineSeen={};if(!existing)command(OPEN.online,0);
     }else if(task=="sealed"){
      sealedNpc=null;sealedId=sealedScene=0;sealedMoveSent=sealedActionSent=false;
      sealedSkipped={};sealedRejections=0;sealedRejectedTarget="";
      releaseSealedCommand();
sealedVisited={};sealedMaps=null;sealedTarget=sealedChecks=0;sealedTargetName="";sealedPriorityTarget=false;sealedRouting=false;sealedSearchAt=new Date().time;
     }else if(task=="team"){
      go("team_availability");openTeam();return state("ok");
     }else if(task=="spacetime"){
      command(OPEN.spacetime);
     }else if(task!="wanted"&&!existing)command(OPEN[task]);
     lastAction=task=="wanted"?"检查今日通缉次数和条目状态":"打开"+task+"的原生流程";
    }else if(op=="escort_depart"){
     if(running&&task=="escort"&&phase=="escort_natural_wait"){escortTripRefreshes=0;escortQuery();}
     else escortDepart();
    }
    else if(op=="rebel_next_wave"){if(running&&task=="rebel"&&phase=="rebel_wave_wait"){groupVisited={};groupQuery();}}
    else if(op=="stop"){if(running)stop("已停止，未发送后续操作");}
    else if(op=="sealed_fight")sealedFight();
    else if(op=="sealed_skip"){
     if(!running||task!="sealed"||phase!="sealed_ready"||sealedActionSent)throw new Error("当前没有可跳过的待挑战封印忍者");
     skipSealedTarget("本轮已安排挑战该目标");
    }
    else if(op.indexOf("answer_")==0){if(task=="cat_quiz")catAnswer(int(op.substr(7)));else answer(int(op.substr(7)));}
    else if(op=="step"&&running){
     if(!partyStillReady())return state("ok");
     var now:Number=new Date().time;
     if(task!="arena_first"&&lastStep&&now-lastStep>10000)stop("通道中断超过 10 秒，已停止");
     else if(phase!="week_chase_map"&&now-entered>(phase=="world_boss_entry"||phase=="week_puzzle_play"||phase=="rebel_wave_wait"||phase=="escort_natural_wait"||phase=="escort_delay"||phase=="sage_entry"||phase=="sage_wait"||phase=="sage_field_wait"||phase=="war_wait"||phase=="war_enter"?10800000:phase=="battle"||phase=="wanted_running"?600000:phase=="arena_matching"?180000:phase=="party_wait"||phase=="world_boss_preheat"||phase=="world_boss_revive"||phase=="world_boss_wait"||phase=="cat_signup_wait"?3600000:phase=="cat_wait"||phase=="cat_answer_wait"?180000:60000))stop("等待游戏状态超时："+phase+" "+blocked);
     else if(now-lastStep>=150){lastStep=now;blocked="";
      if(task=="commission")commissionStep();else if(task=="skill_books")skillStep();else if(task=="awake_materials")awakeStep();else if(task=="spring")springStep();else if(task=="plenty")plentyStep();else if(task=="weekend_dharma")dharmaStep();else if(task=="escort")escortStep();else if(task=="sage_field"||task=="sage_arena")sageStep();else if(task=="guild_war")warStep();else if(task=="guild_beast"||task=="guild_beast_check")beastStep();else if(task=="party_follow")partyFollowStep();else if(task=="jinchuuriki"||task=="rebel")groupActivityStep();else if(isArena(task))arenaStep();else if(task=="world_boss")worldBossStep();else if(task=="cat_quiz")catStep();else if(isWorship(task))worshipStep();else if(phase=="team_availability")openTeam();else if(task=="signin")signinStep();else if(task=="online")onlineStep();else if(task=="guild")guildStep();else if(task=="home")homeStep();else if(task=="sealed"&&phase!="battle")sealedStep();else if(phase=="opening")opening();else if(phase=="battle")battleStep();else if(task=="survival")survival();else if(task=="team")team();else if(task=="strong")strong();else if(task=="rank")rank();else if(task=="spacetime")spacetime();else if(task=="quiz")quiz();else wantedStep();
     }
    }
    return state("ok");
   }catch(error:*){stop(String(error).substr(0,260));return state("bridge_error");}
  }
  private static function state(code:String):Object {
   var s:Object={version:1,code:code,task:task,phase:phase,running:running,done:done,exhausted:exhausted,message:message,lastAction:lastAction,blockedBy:blocked,info:readInfo,battles:battles,sealedActionSent:task=="sealed"&&sealedActionSent};
   if(task=="sealed"){s.sealedRejections=sealedRejections;s.sealedRejectedTarget=sealedRejectedTarget;}
   return s;
  }
  private static var ninjaProps:NinjaPropsAuto;
  public static function attachNinjaProps(view:Object):void {
   if(ninjaProps&&ninjaProps.view===view)return;
   try{
    if(ninjaProps)ninjaProps.detach();
    ninjaProps=new NinjaPropsAuto(view,exposed);
   }catch(error:*){ninjaProps=null;}
  }
  public static function detachNinjaProps(view:Object):void {
   if(ninjaProps&&ninjaProps.view===view){ninjaProps.detach();ninjaProps=null;}
  }
 }
 include "ArenaRotation.as"
 include "NinjaPropsAuto.as"
}
