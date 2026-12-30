  // Eligibility is read from the game, never inferred from a weekday alone.
  private static var warKind:String="",warJoined:Boolean=false,beastMM:Boolean=false,beastCheck:Boolean=false;
  private static var guildPollAt:Number=0,beastScene:int=0,beastNpcId:int=0,beastData:Object;
  private static const WAR_LOCAL:String=P+"gvg.view.GVGMainView",WAR_MIX:String=P+"gvg.view.MixGvgMainView",WAR_CROSS:String=P+"crossgvg.view.CrossgvgQualifiersView";
  private static function guildId():String {var u:Object=cls("base.ApplicationData")["singleton"].selfInfo;return u&&u.guild&&u.guild.guildId?u.guild.guildId.toString():"";}
  private static function beastInScene():Boolean {var g:Object=cls("base.ApplicationData")["singleton"].globelInfo;return g&&g.sceneId==g.sceneToId&&cls("world.SceneConfig")["isGuildBeastDungeon"](g.sceneId);}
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
    if(p){owner=p;warJoined=true;warKind=type(p)==WAR_LOCAL?"local":type(p)==WAR_CROSS?"cross":"mix";go("war_wait");return;}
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
    if(!battleStarted&&groupNpcPrompt&&confirmKnown([groupNpcPrompt]))return;
    if(!battleStarted&&now-battleAt>20000){command("player.commands.StopSelfMoveCommand");expectedBattle=false;beastQuery();lastAction="目标未开战，重新查询抓捕状态";return;}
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
    if(beastInScene()){beastScene=int(g.sceneId);beastQuery();return;}
    c=cls("guildBeast.command.RequestEnterGuildBeastDungeonCommand");groupRequest(new c(),"beast_enter");lastAction="队长进入组织已开放的通灵兽副本";return;
   }
   if(phase=="beast_enter"){
    if(groupFailed){stop("游戏拒绝进入通灵兽副本，未重试入场");return;}
    if(!groupReady||!beastInScene()){blocked="waiting_guild_entry";return;}
    beastScene=int(g.sceneId);beastQuery();return;
   }
   if(!beastInScene()||int(g.sceneId)!=beastScene){stop("已离开通灵兽副本，停止自动挑战");return;}
   if(phase=="beast_refresh"){if(now<guildPollAt)return;beastQuery();return;}
   if(phase=="beast_query"){
    if(!groupReply){blocked="waiting_guild_reply";return;}
    if(groupReply.error!=0||!groupReply.serverMessage){stop("通灵兽副本状态读取失败，未继续挑战");return;}
    data=beastMM?groupReply.serverMessage.beastDungeon:groupReply.serverMessage;
    if(!data||!data.hasRemainderSecond||!data.hasGuildBeastCurrentHp||!data.hasGuildBeastMaxHp)throw new Error("通灵兽生命／剩余时间数据缺失");
    beastData=data;readInfo={remaining:data.remainderSecond,hp:data.guildBeastCurrentHp,battles:battles,mm:beastMM};
    if(data.remainderSecond<=0||data.guildBeastMaxHp>0&&data.guildBeastCurrentHp<=0){stop("通灵兽抓捕结束，已停止挑战",true);return;}
    if(beastMM&&data.hasRemainderPrizeTimes&&data.remainderPrizeTimes<=0){stop("通灵兽抓捕奖励次数已用完",true);return;}
    groupRelease();guildPollAt=now+5000;go("beast_scan");
   }
   if(phase=="beast_scan"){
    if(now>=guildPollAt){beastQuery();return;}
    for each(var box:Object in boxes())if(box.isShow&&box.modal){blocked="beast_modal:"+type(box);return;}
    var npcs:Object=model("npc.NpcModel");
    if(npcs&&npcs.npcs)for each(var npc:Object in npcs.npcs){
     if(!npc||("isDestroyed" in npc&&npc.isDestroyed)||("isFighting" in npc&&npc.isFighting))continue;
     var cfg:Object=npc.getCfg();if(!cfg||!("battleNpcType" in cfg)||[1,2,6].indexOf(int(cfg.battleNpcType))<0||groupVisited[cfg.id]>now)continue;
     if(!beastMM&&cfg.battleNpcType!=6)continue;
     groupNpcPrompt=("confirmbox" in cfg&&cfg.confirmbox)?(("prewarConfirmation" in cfg&&cfg.prewarConfirmation)?String(cfg.prewarConfirmation):"你将进入一场有较大难度的战斗，要挑战吗？"):"";
     groupVisited[cfg.id]=now+15000;beastNpcId=cfg.id;armBattle();command("player.commands.SelfMoveToNpcCommand",cfg.id);lastAction="挑战副本内通灵兽目标 "+cfg.id;return;
    }
    lastAction="等待通灵兽副本目标刷新";
   }
  }
