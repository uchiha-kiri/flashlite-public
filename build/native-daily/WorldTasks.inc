  private static var escortId:int=0,escortRefreshBefore:int=0,escortReceived:Boolean=false,escortRouted:Boolean=false,escortClaims:int=0;
  private static var worldWait:Number=0,escortRouteAt:Number=0,escortLastClaim:int=0;
  private static const ESCORT_PANEL:String=P+"task.views.escort.EscortTaskPanel";
  private static function escortQuery(next:String="escort_query"):void{var c:Class=cls("task.commands.RequestTaskListCommand");groupRequest(new c(),next);}
  private static function escortBegin():void {
   escortId=escortClaims=escortLastClaim=0;escortReceived=escortRouted=false;escortRouteAt=0;worldWait=0;
   if(!guildId()||guildId()=="0"){stop("未加入组织，跳过押镖",true);return;}escortQuery();
  }
  private static function escortEntries():Array {var m:Object=model("task");return m.getTaskInfosByType(cls("task.defs.TaskTypeDef")["ESCORT"]) as Array;}
  private static function escortItem(id:int):Object{for each(var t:Object in escortEntries())if(t.id==id)return t;return null;}
  private static function escortPriority(t:Object):int {
   if(!t||!t.cfg)return 0;var cfg:Object=t.cfg,m:Object=model("task");
   if(cfg.receiveDeductYuanbao>0&&m.escortFreeAcceptRemainderNum<=0)return 0;
   if(cfg.hard!=4&&cfg.hard!=5)return 0;
   var text:String=String(cfg.name),scene:Object=cfg.commitNpcSceneId>0?cls("world.SceneConfig")["getSceneInfo"](cfg.commitNpcSceneId):null;
   if(scene)text+=" "+scene.name;for each(var condition:Object in cfg.conditions)text+=" "+condition.text;
   return cfg.hard==5?(text.indexOf("短册街")>=0||text.indexOf("火之寺")>=0?3:2):1;
  }
  private static function escortDepart():void {
   if(!running||task!="escort"||phase!="escort_delay")return;
   var t:Object=escortItem(escortId);if(!t||t.state!=cls("task.defs.TaskStateDef")["RECEIVED"]){escortQuery();return;}
   if(!t.cfg.conditions||!t.cfg.conditions.length||!t.cfg.conditions[0].data)throw new Error("押镖目的地未返回");
   var p:Object=find(ESCORT_PANEL);if(p)p.close();p=find(P+"task.views.escort.EscortTaskSupportPanel");if(p)p.close();
   escortRouted=true;command("task.commands.HrefEventCommand",String(t.cfg.conditions[0].data));worldWait=new Date().time+3000;go("escort_travel");lastAction="组织等待结束，按原任务路线出发";
  }
  private static function escortStep():void {
   var now:Number=new Date().time,m:Object=model("task"),t:Object,c:Class,p:Object,g:Object=cls("base.ApplicationData")["singleton"].globelInfo;
   if(phase=="battle"){battleStep();return;}if(phase=="settlement"){battleEnded=false;escortRouted=false;escortQuery();return;}
   if(phase=="escort_delay"){readInfo={taskId:escortId,awaitDeparture:true,claims:escortClaims};return;}
   if(phase=="escort_travel"){if(now>=worldWait)escortQuery();return;}
   if(phase=="escort_route"){
    if(g&&g.sceneId==g.sceneToId&&cls("world.SceneConfig")["isGuild"](g.sceneId)){p=find(ESCORT_PANEL);if(p){owner=p;p.close();owner=null;}escortQuery();return;}
    blocked="waiting_escort_guild";return;
   }
   if(!groupReady){blocked="waiting_escort_reply";return;}if(groupFailed){stop("押镖操作被游戏拒绝，未重发接取／刷新／领奖");return;}
   if(phase=="escort_accept"){escortReceived=true;escortQuery("escort_accept_check");return;}
   if(phase=="escort_refresh"){escortQuery("escort_refresh_check");return;}
   if(phase=="escort_claim"){escortLastClaim=escortId;escortClaims++;escortQuery("escort_claim_check");return;}
   if(phase=="escort_accept_check"){
    t=escortItem(escortId);if(!t||t.state!=cls("task.defs.TaskStateDef")["RECEIVED"]){stop("押镖接取结果未确认，未再次接取");return;}
    groupRelease();go("escort_delay");lastAction="已确认接取，在组织等待设定时间后出发";readInfo={taskId:escortId,awaitDeparture:true,claims:escortClaims};return;
   }
   if(phase=="escort_refresh_check"&&m.escortRefreshNum>=escortRefreshBefore){stop("免费刷新次数未减少，未重复刷新");return;}
   if(phase=="escort_claim_check"){
    t=escortItem(escortLastClaim);if(t&&(t.state==cls("task.defs.TaskStateDef")["COMMIT_ABLE"]||t.state==cls("task.defs.TaskStateDef")["RECEIVED"])){stop("押镖领奖后任务状态未确认，未重复领取");return;}
    escortId=escortLastClaim=0;escortRouted=escortReceived=false;escortRouteAt=0;
   }
   groupRelease();var entries:Array=escortEntries();if(!entries)throw new Error("押镖任务列表缺失");
   for each(t in entries){
    if(t.state==cls("task.defs.TaskStateDef")["COMMIT_ABLE"]){escortId=t.id;c=cls("task.commands.RequestRewardTaskCommand");groupRequest(new c(t.id),"escort_claim");lastAction="领取服务器已确认可交付的押镖奖励";return;}
    if(t.state==cls("task.defs.TaskStateDef")["RECEIVED"]){
     escortId=t.id;if(!escortRouted){if(cls("world.SceneConfig")["isGuild"](g.sceneId)){go("escort_delay");lastAction="已有押镖任务，组织等待后出发";return;}go("escort_delay");escortDepart();return;}
     worldWait=now+5000;go("escort_travel");lastAction="等待押镖到达与服务器交付条件";readInfo={taskId:escortId,claims:escortClaims};return;
    }
   }
   if(escortReceived){stop("已接取押镖任务消失／失败，请查看游戏提示；未自动重接");return;}
   var hub:Object=model("activityHub");if(!hub||!hub.itemDatas||!hub.itemDatas.length)throw new Error("押镖开放状态未加载");
   if(!hub.isDoingByActivityId(1801)||m.escortRemainderNum<=0){stop("押镖未开放或今日次数已用完，已领取 "+escortClaims+" 次",true);return;}
   if(!g||g.sceneId!=g.sceneToId||!cls("world.SceneConfig")["isGuild"](g.sceneId)){
    if(escortRouteAt){stop("返回组织未确认，停止本轮押镖");return;}
    escortRouteAt=now;command("task.commands.HrefEventCommand","gotoGuild,26900601");go("escort_route");lastAction="前往组织接取押镖";return;
   }
   var best:Object=null,priority:int=0;
   for each(t in entries)if(t.state==cls("task.defs.TaskStateDef")["RECEIVE_ABLE"]){var n:int=escortPriority(t);if(n>priority){priority=n;best=t;}}
   readInfo={remaining:m.escortRemainderNum,freeRefresh:m.escortRefreshNum,freeSS:m.escortFreeAcceptRemainderNum,claims:escortClaims};
   if(priority<3&&m.escortRefreshNum>0){escortRefreshBefore=m.escortRefreshNum;c=cls("task.commands.RequestRefreshTaskCommand");groupRequest(new c(cls("task.defs.TaskTypeDef")["ESCORT"],0),"escort_refresh");lastAction="使用一次免费刷新，优先短册街／火之寺 SS";return;}
   if(!best){stop("当前没有可免费接取的 S／SS 押镖，已跳过；未使用道具或元宝",true);return;}
   escortId=best.id;c=cls("task.commands.RequestReceiveTaskCommand");groupRequest(new c(best.id,0),"escort_accept");lastAction="普通接取押镖："+best.cfg.name;readInfo.taskId=best.id;
  }
  private static var sagePrefix:String="",sageModelId:String="",sageEntry:String="",sageArena:Boolean=false,sageJoined:Boolean=false;
  private static var sagePowers:Object={},sageTried:Object={},sageCandidates:Array=[],sagePowerIndex:int=0,sageTarget:Object,sageEntryToken:String="",sageRank:int=0;
  private static var sageSentAt:Number=0,sageAutoAt:Number=0,sageAutoTries:int=0;
  private static var sageChaseKey:String="",sageChaseName:String="",sageChaseId:Object,sageUnavailableAt:Number=0;
  private static function sageInScene():Boolean{var g:Object=cls("base.ApplicationData")["singleton"].globelInfo;return g&&g.sceneId==g.sceneToId&&cls("world.SceneConfig")[sageArena?"isPvpBattleFieldArena":"isPvpBattleField"](g.sceneId);}
  private static function sageKey(key:Object):String{return key.uin+":"+key.roleId+":"+key.svrId;}
  private static function sageBegin():void{
   sageArena=task=="sage_arena";sagePrefix=P+(sageArena?"pvpBattlefieldArena.":"pvpBattlefield.");sageModelId=sageArena?"pvpBattleFileArenaModel":"pvpBattleFileModel";sageEntry=sagePrefix+"view.mainView.MainView";
   sagePowers={};sageTried={};sageCandidates=[];sageJoined=false;sageTarget=null;sageRank=0;sageEntryToken="";
   sageSentAt=sageAutoAt=0;sageAutoTries=0;
   if(sageInScene()){sageJoined=true;sageQuery();return;}
   command(sageArena?"pvpBattlefieldArena.command.OpenPvpBattlefieldArenaEntranceViewCmd":"pvpBattlefield.command.OpenPvpBattlefieldEntranceViewCmd");go("sage_entry");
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
   var now:Number=new Date().time,m:Object=model(sageModelId),c:Class,p:Object,a:Array,info:Object,u:Object=cls("base.ApplicationData")["singleton"].selfInfo;
   if(phase=="sage_chase"){sageChaseStep(m,now);return;}
   if(phase=="battle"){battleStep();return;}
   if(phase=="settlement"){battleEnded=false;sageWait(2,"本场结算完成，重新读取排名与玩家状态");return;}
   if(phase=="sage_entry"){
    if(sageInScene()){sageJoined=true;groupRelease();sageQuery();return;}
    p=find(sageEntry);if(!p){blocked="waiting_sage_entry";return;}a=read(p);info=a[0]?a[0].result:null;
    if(!info){blocked="waiting_sage_schema";return;}
    var box:Object=a[2]?a[2].checkBox_auto:null;
    var automatic:Boolean=info.autoPoll===true||Boolean(box&&box.selected);
    readInfo={status:info.status,playerState:info.playerState,autoEnter:automatic};
    if(info.status==0||info.status==3){stop("仙界活动当前未开放／本场无法开启",true);return;}
    var token:String=info.status+":"+info.playerState;
    if(info.status==1&&info.playerState==1){
     if(!automatic&&box&&box.visible&&sageAutoTries<2&&now-sageAutoAt>10000){
      sageAutoAt=now;sageAutoTries++;lastAction="已确认报名，勾选战场开启时自动进入";
      box.dispatchEvent(new MouseEvent(MouseEvent.CLICK,true));return;
     }
     lastAction=automatic?"已确认报名和自动进入，等待战场开放":"已确认报名，等待自动进入勾选回执";return;
    }
    if(a[1]&&a[1].enabled&&token!=sageEntryToken){
     // The original panel handler checks the server's state and refreshes the
     // schema on reply. In a background account its ancestors may be hidden.
     sageEntryToken=token;sageSentAt=now;
     lastAction=info.status==1?"已提交仙界报名，等待服务器确认":"已提交仙界入场，等待进入战场";
     a[1].dispatchEvent(new MouseEvent(MouseEvent.CLICK,true));return;
    }
    if(token==sageEntryToken&&now-sageSentAt>30000){stop("仙界报名／入场未收到状态变化，请查看当前活动状态");return;}
    if(info.status==2&&a[1]&&!a[1].enabled&&sageEntryToken!=token){stop("仙界当前不符合入场条件，已跳过",true);return;}
    lastAction=info.status==1?(sageEntryToken==token?"等待仙界报名回执":"等待报名按钮可用"):"等待仙界入场";return;
   }
   if(!sageInScene()){if(m&&m.catch_overNotify){stop("仙界活动已结束",true);return;}stop("已离开仙界战场，停止自动挑战");return;}
   if(m&&m.catch_overNotify){p=find(sagePrefix+"view.fightResultView.FightResultPanel");if(p)p.close();stop("仙界活动已结束，奖励以游戏结算为准",true);return;}
   if(phase=="sage_wait"){if(now>=worldWait)sageQuery();return;}
   if(phase=="sage_query"){
    if(!groupReady){blocked="waiting_sage_reply";return;}if(groupFailed){stop("仙界玩家状态读取失败，停止本轮");return;}
    if(!m||!m.m_selfInfo||!m.m_campPlayerLists)throw new Error("仙界玩家／阵营数据缺失");
    info=m.m_selfInfo;if(info.quitFlag||info.outFlag){stop("本账号已出局，停止仙界挑战",true);return;}
    if(info.rebirthCdTime>0||info.protectCd>0){sageWait(3,"等待免费复活／保护时间结束");return;}
    sageRank=0;var own:Array=m.m_campPlayerLists[info.camp] as Array;
    if(own)for(var i:int=0;i<own.length;i++)if(sageKey(own[i].playerid)==sageKey(info.playerId)){sageRank=i+1;break;}
    readInfo={rank:sageRank,rankScope:"本阵营积分榜",battles:battles};
    if(!sageArena&&sageRank<1){sageWait(5,"等待有效积分名次，暂不挑战");return;}
    if(!sageArena&&sageRank<=5){sageWait(10,"本阵营积分榜前五，暂停新挑战并继续监测排名");return;}
    sageCandidates=[];readInfo.fighting=0;readInfo.reviving=0;
    for each(a in m.m_campPlayerLists)for each(p in a){
     if(!p||p.camp==info.camp||!p.isEnter||p.isOutPvpScene)continue;
     if(p.isFighting)readInfo.fighting++;
     else if(p.isDead||p.rebirthTime>0)readInfo.reviving++;
     else if(sageAllowed(p,m))sageCandidates.push(p);
    }
    groupRelease();sagePowerIndex=0;go("sage_power");
   }
   if(phase=="sage_power"){
    if(!sageArena&&Number(u.battlePower)<=0){sageWait(5,"自身战力未确认，暂不挑战");return;}
    while(!sageArena&&sagePowerIndex<sageCandidates.length){
     p=sageCandidates[sagePowerIndex++];var k:String=sageKey(p.playerid),cached:Object=sagePowers[k];
     if(cached&&now-cached.at<60000)continue;
     sageTarget=p;c=cls("user.command.GetOtherUserInfoCommand");groupRequest(new c(p.playerid.uin,p.playerid.roleId,p.playerid.svrId),"sage_power_reply");return;
    }
    var available:Array=[];
    for each(p in sageCandidates){k=sageKey(p.playerid);cached=sagePowers[k];if(sageAllowed(p,m)&&(!sageTried[k]||sageTried[k]<=now)&&(sageArena||cached&&cached.power>0&&cached.power<=Number(u.battlePower)))available.push({player:p,power:sageArena?0:cached.power,retryAt:k in sageTried?sageTried[k]:0,key:k});}
    if(!available.length){sageWait(5,"没有可挑战目标；已入场对手中 "+readInfo.fighting+" 人战斗中，"+readInfo.reviving+" 人复活中");return;}
    available.sortOn(["power","retryAt"],[Array.NUMERIC,Array.NUMERIC]);info=available[0];p=info.player;
    sageChaseKey=info.key;sageChaseName=p.playerName;sageUnavailableAt=0;sageTried[sageChaseKey]=now+30000;
    sageChaseId={uin:p.playerid.uin,roleId:p.playerid.roleId,svrId:p.playerid.svrId};
    armBattle();go("sage_chase");lastAction="正在追赶 "+sageChaseName+(sageArena?"":"，战力 "+info.power)+"，尚未开战";
    c=cls("player.commands.SelfMoveToPlayerCommand");new c(p.playerid.uin,p.playerid.roleId,p.playerid.svrId).call();return;
   }
   if(phase=="sage_power_reply"){
    if(!groupReady){if(now-entered<8000){blocked="waiting_sage_power";return;}sagePowers[sageKey(sageTarget.playerid)]={at:now,power:0};}
    else sagePowers[sageKey(sageTarget.playerid)]={at:now,power:!groupFailed&&groupCmd.data?Number(groupCmd.data.battlePower):0};
    groupRelease();go("sage_power");return;
   }
  }

