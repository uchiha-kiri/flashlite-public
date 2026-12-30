package flashlite {
 import flash.events.Event;
 import flash.utils.getDefinitionByName;
 import flash.utils.getQualifiedClassName;
 // Same request types and eligibility rules as the game's CardPackageAI,
 // NarutoStoneAI, BaojuMakeAI and KuangShanAI. Replies only record state:
 // all subsequent actions require another live host step (never a timer).
 public class ResourceTasks {
  private static const P:String="com.tencent.morefun.naruto.plugin.";
  public static var active:Boolean=false;
  public static function get isRunning():Boolean{return running;}
  private static var task:String="",phase:String="idle",message:String="",action:String="",blocked:String="";
  private static var running:Boolean=false,done:Boolean=false;
  private static var at:Number=0,heartbeat:Number=0,generation:int=0,sequence:int=0;
  private static var callback:Function,protocol:int=0,reply:Object,command:Object,commandReady:Boolean=false,commandFailed:Boolean=false;
  private static var finishEvent:String="",failEvent:String="";
  private static var cardTypes:Array,cardType:int,seen:Object,cardId:int=0,draws:int=0,forgeType:int=4;
  private static var mines:Array,mineIndex:int=0,gathers:int=0,digs:int=0,leaveNeeded:Boolean=false,mineNotes:Array;
  private static var info:Object={};
  private static var activeRewardId:int=-1,activeRewardClaims:int=0;
  private static function cls(name:String):Class{return getDefinitionByName(name) as Class;}
  private static function facade():Object{return cls("com.tencent.morefun.framework.apf.core.facade.Facade")["getInstance"]();}
  private static function model(name:String):Object{return facade().model.retrieveModel(name);}
  private static function boxes():Array{return cls(P+"ui.box.BoxManager")["showingList"] as Array;}
  public static function supports(op:String):Boolean {
   return op=="begin_training_record"||op=="begin_activity_rewards"||op=="begin_resource_ninja"||op=="begin_resource_beast"||op=="begin_resource_scroll"||op=="begin_resource_cave"||op=="begin_resource_mine"||/^begin_resource_forge_[1-4]$/.test(op);
  }
  private static function go(next:String,label:String):void {phase=next;at=new Date().time;action=label;blocked="";}
  private static function release():void {
   if(callback){cls("base.ProtocalUtil")["instance"].removeMessage(protocol,callback);callback=null;}
   if(command){command.removeEventListener(finishEvent,onCommand);command.removeEventListener(failEvent,onCommand);command=null;}
   reply=null;
  }
  private static function stop(text:String,success:Boolean=false):void {generation++;release();running=false;done=success;message=text;phase=success?"done":"stopped";action=text;}
  private static function send(id:String,reqName:String,rspName:String,fields:Object,next:String,label:String):void {
   release();var c:Class=cls("serverProto."+(reqName||"inc.EmptyMessage")),req:Object=new c(),k:String;for(k in fields)req[k]=fields[k];
   protocol=int(cls("def.ProtocolCmdDef")[id]);var epoch:int=generation,serial:int=++sequence;
   callback=function(value:Object):void {if(running&&generation==epoch&&sequence==serial&&value&&value.clientMessage===req)reply=value;};
   go(next,label);
   // Error mode 2 exposes rejection to our state machine without a recharge dialog.
   cls("base.ProtocalUtil")["instance"].sendMessageAndRsp(protocol,req,cls("serverProto."+rspName),callback,null,false,2);
  }
  private static function onCommand(e:Event):void {if(running&&e.currentTarget===command){commandReady=true;commandFailed=e.type==failEvent;}}
  private static function call(name:String,next:String,label:String,arg:Object=null,fields:Object=null):void {
   release();var c:Class=cls(name);command=arg===null?new c():new c(arg);for(var k:String in fields)command[k]=fields[k];
   finishEvent=String(cls("com.tencent.morefun.framework.base.CommandEvent")["FINISH"]);failEvent=String(cls("com.tencent.morefun.framework.base.CommandEvent")["FAILD"]);
   commandReady=commandFailed=false;command.addEventListener(finishEvent,onCommand);command.addEventListener(failEvent,onCommand);go(next,label);command["call"]();
  }
  private static function fire(name:String):void {var c:Class=cls(name);var o:Object=new c();o["call"]();}
  private static function payload():Object {
   if(!reply){blocked="waiting_resource_reply";return null;}
   var r:Object=reply;reply=null;
   if(!("error" in r)||r.error!=0||!r.serverMessage){stop("本轮资源操作未确认："+String(r.errorStr||r.error)+"；未重复发送");return null;}
   r=r.serverMessage;if("ret" in r&&(!r.ret||r.ret.code!=0)){stop("游戏拒绝资源操作："+(r.ret?r.ret.code:"缺少状态")+"；未重复发送");return null;}
   return r;
  }
  private static function mall():Object {try{return cls(P+"cardPackage.model.MallModel")["getInstance"]().pkgModel;}catch(e:ReferenceError){return null;}}
  private static function cards():void {send("MALL_CARD_PACKAGE_TAB_GET_PACKAGES_BY_TYPE","cardpack.ProtoGetCardPacketInfoByTypeReq","cardpack.ProtoGetCardPacketInfoByTypeRsp",{type:cardType},"resource_cards","检查宝箱免费次数与冷却");}
  private static function baojuGate():void {
   send("CMD_BAOJU_OPEN_UI","baoju.ProtoBaojuOpenUIRequest","baoju.ProtoBaojuOpenUIResponse",{independenceBaojuType:cls("serverProto.baoju.ProtoIndependenceBaojuType")["PROTO_INDEPENDENCE_BAOJU_TYPE_TUOGUAN"]},"resource_baoju_gate","检查宝具功能解锁状态");
  }
  private static function home():Boolean {
   var g:Object=cls("base.ApplicationData")["singleton"].globelInfo;if(!g||g.sceneId!=g.sceneToId)return false;
   var cfg:Object=cls("world.SceneConfig")["getSceneInfo"](g.sceneId);return cfg&&cfg.type==cls("world.data.SceneType")["HOME_SCENE"];
  }
  private static function mineQuery():void {send("CMD_GET_MINECRAFT_INFO",null,"minecraft.ProtoGetMineCraftInfoRsp",null,"resource_mines","检查四个矿洞的收矿时间");}
  private static function retryLater(reason:String):void {info.retryAfterMarket=true;info.retryReason=reason;}
  private static function trainingQuery():void {
   send("CMD_ZONE_TRAINING_RECORD_MAIN_QUERY","trainingRecord.ProtoTrainingRecordMainQueryReq","trainingRecord.ProtoTrainingRecordMainQueryRsp",{},"training_query","读取忍者修行录任务和等级奖励");
  }
  private static function trainingStep(r:Object):void {
   if(!r.retInfo||r.retInfo.code!=0){stop("游戏未确认修行录操作："+(r.retInfo?r.retInfo.code:"缺少回执"));return;}
   if(phase=="training_claim"){trainingQuery();return;}
   if(!(r.taskList is Array)||!(r.levelAwardList is Array)){stop("修行录奖励列表不完整");return;}
   var ready:Object=null;
   for each(var kind:String in ["task","level"]){
    var items:Array=kind=="task"?r.taskList:r.levelAwardList;
    for each(var item:Object in items){
     if(!item){stop("修行录奖励数据不完整");return;}
     var status:int=kind=="task"?item.taskStatus:item.awardStatus;
     if(status!=1)continue;
     var id:int=kind=="task"?item.taskId:item.level;
     if(id<=0){stop("可领取的修行录奖励缺少编号");return;}
     var key:String=kind+"_"+id;
     if(seen[key]){stop("修行录领取后仍显示可领取："+key+"，未重复领取");return;}
     if(!ready)ready={key:key,kind:kind,id:id};
    }
   }
   if(info.pendingKey){
    if(info.pendingKind=="task")info.taskClaims++;else info.levelClaims++;
    delete info.pendingKey;delete info.pendingKind;
   }
   if(!ready||!r.seasonRestSec){
    stop("忍者修行录："+(!r.seasonRestSec?"本期已结束":"当前可领奖励已处理")+"，本轮领取任务奖励 "+info.taskClaims+" 项，等级奖励 "+info.levelClaims+" 项",true);return;
   }
   seen[ready.key]=true;info.pendingKey=ready.key;info.pendingKind=ready.kind;
   var isTask:Boolean=ready.kind=="task";
   send("CMD_ZONE_TRAINING_RECORD_TASK_AWARD","trainingRecord.ProtoTrainingRecordAwardReq","trainingRecord.ProtoTrainingRecordAwardRsp",
        {taskId:isTask?ready.id:0,awardLevel:isTask?0:ready.id},"training_claim","领取修行录"+(isTask?"任务":"等级")+"奖励 "+ready.id);
  }
  private static function activityQuery():void {
   call("hud.command.RequestActivityHubItemDataCommand",activeRewardId<0?"activity_query":"activity_verify","读取每日活跃度与各档奖励状态");
  }
  private static function activityRewards():void {
   if(!commandReady){blocked="waiting_activity_rewards";return;}
   if(commandFailed){stop("活跃度奖励查询失败，未重复领取");return;}
   var m:Object=model(String(cls("def.ModelDef")["ACTIVITY_HUB"]));
   var items:Array=m&&m.dailyItemStore?m.dailyItemStore.items as Array:null;
   if(!m||!isFinite(Number(m.activePoint))||m.activePoint<0||!items||items.length==0||items.length>32){stop("活跃度奖励数据不完整，未领取");return;}
   var ready:Object=null,verified:Boolean=activeRewardId<0,pending:int=0,claimed:int=0,ids:Object={};
   for each(var item:Object in items){
    if(!item||!item.hasId||!item.hasNeedPoint||!item.hasExchangeCount||item.id<0||item.needPoint<0||item.exchangeCount<0||ids[String(item.id)]){stop("活跃度奖励条目状态异常，未领取");return;}
    ids[String(item.id)]=true;
    if(item.id==activeRewardId&&item.exchangeCount>0)verified=true;
    if(item.exchangeCount>0)claimed++;
    else if(item.needPoint>m.activePoint)pending++;
    else if(!ready)ready=item;
   }
   info.activePoint=m.activePoint;info.total=items.length;info.claimed=claimed;info.pending=pending;info.received=activeRewardClaims;
   if(!verified){stop("活跃度奖励领取后未确认，未重复发送");return;}
   if(activeRewardId>=0){activeRewardClaims++;info.received=activeRewardClaims;activeRewardId=-1;}
   if(ready){
    if(seen[String(ready.id)]){stop("活跃度奖励状态重复，未再次领取");return;}
    activeRewardId=ready.id;seen[String(activeRewardId)]=true;info.rewardId=activeRewardId;
    send("CMD_EXCHANGE_ACTIVE_REWARD","activityHub.ProtoExchangeStoreReq","activityHub.ProtoExchangeStoreRsp",{id:activeRewardId},"activity_claim","领取 "+ready.needPoint+" 活跃度宝箱");return;
   }
   if(pending)retryLater("活跃度 "+m.activePoint+"，还有 "+pending+" 档未达标");
   stop("每日活跃度奖励：活跃度 "+m.activePoint+"，已领取 "+claimed+"/"+items.length+" 档，本轮领取 "+activeRewardClaims+" 档"+(pending?"；剩余待黑市后补查":"；全部领完"),true);
  }
  private static function mineFormation():void {
   release();var c:Class=cls("ninja.command.RequestFormationTroopCommand"),types:Class=cls("serverProto.formation.FormationType");
   command=new c(cls("serverProto.inc.NinjaSourceType")["NINJA_SOURCE_TYPE_MINECRAFT"],c["STORAGE"]|c["PACKAGE"],types["FORMATION_TYPE_MINECRAFT_"+(mineIndex+1)]);
   finishEvent=String(cls("com.tencent.morefun.framework.base.CommandEvent")["FINISH"]);failEvent=String(cls("com.tencent.morefun.framework.base.CommandEvent")["FAILD"]);
   commandReady=commandFailed=false;command.addEventListener(finishEvent,onCommand);command.addEventListener(failEvent,onCommand);
   go("resource_mine_formation","读取第 "+(mineIndex+1)+" 个矿洞的现有布阵");command["call"]();
  }
  private static function skipMine(reason:String):void {
   mineNotes.push("矿洞 "+(mineIndex+1)+"："+reason);info.mineNotes=mineNotes.concat();mineIndex++;mineNext();
  }
  private static function mineNext():void {
   while(mineIndex<mines.length&&mineIndex<4){var m:Object=mines[mineIndex];
    info.mine=mineIndex+1;
    if(m&&m.hasStatus&&m.hasLeftTime&&(m.status==2||m.status==3)&&m.leftTime<=0){
     send("CMD_MINECRAFT_GATHER","minecraft.ProtoGatherMinecfaftReq","minecraft.ProtoGatherMinecraftRsp",{index:mineIndex},"resource_gather","收取第 "+(mineIndex+1)+" 个矿洞");return;
    }
    if(m&&m.hasStatus&&m.status==1){mineFormation();return;}
    if(m&&m.hasStatus&&(m.status==2||m.status==3)&&m.hasLeftTime&&m.leftTime>0)retryLater("矿洞仍在开采，待成熟后收矿续挖");
    mineIndex++;
   }
   var text:String="收矿 "+gathers+" 处，按原配置续挖 "+digs+" 处"+(mineNotes.length?"；"+mineNotes.join("；"):"");
   if(leaveNeeded&&home()){
    message=text;call("world.command.RequestEnterHomeCommand","resource_leave_home","收矿结束，退出家园",null,{type:cls("serverProto.zone.FamilySceneOperateType")["FAMILY_SCENE_OPERATE_TYPE_LEAVE"]});
   }else stop(text,true);
  }
  private static function updateMine(m:Object):void {try{var mm:Object=model("minecraft");if(mm&&mm.inMyMine)mm.setMineDataByIndex(m,mineIndex);}catch(e:*){}}
  private static function step():void {
   var r:Object,cfg:Object,p:Object,k:String;
   if(phase=="resource_load_cards"){
    if(!commandReady){blocked="waiting_resource_module";return;}if(commandFailed){stop("宝箱模块加载失败");return;}
    fire("cardPackage.command.CloseCardPackageCommand");fire("cardPackage.command.CloseMallSystemCommand");release();
    if(!mall()){stop("宝箱免费规则尚未加载，未抽取");return;}
    if(task=="resource_scroll")baojuGate();else cards();return;
   }
   if(phase=="resource_home"){
    if(!home()){blocked="waiting_home_scene";return;}mineQuery();return;
   }
   if(phase=="resource_leave_home"){
    if(!commandReady){blocked="waiting_leave_home_reply";return;}if(commandFailed){stop("收矿已处理，但退出家园失败；未重复收矿");return;}
    fire("home.cmd.LeaveHomeCommand");release();go("resource_home_left","等待返回地图");return;
   }
   if(phase=="resource_home_left"){
    var g:Object=cls("base.ApplicationData")["singleton"].globelInfo;if(!g||g.sceneId!=g.sceneToId||home()){blocked="waiting_leave_home_scene";return;}stop(message,true);return;
   }
   // Don't dispatch follow-up mutations behind a newly opened modal or battle.
   var battle:Object=model("battleStart");if(battle&&battle.isFighting){blocked="resource_battle";return;}
   for each(var box:Object in boxes())if(box.isShow&&box.modal){blocked="resource_modal:"+getQualifiedClassName(box);return;}
   if(phase=="resource_mine_formation"){
    if(!commandReady){blocked="waiting_mine_formation";return;}
    if(commandFailed){skipMine("原阵容读取失败，未开采");return;}
    var formation:Object=command.formation,arranges:Object=formation?formation.arranges:null;
    if(!arranges||arranges.length==0){skipMine("未配置忍者，未擅自上阵");return;}
    if(arranges.length>4){skipMine("阵容数据异常，未开采");return;}
    if(!home()){stop("已离开家园，未发送开采请求");return;}
    info.formationCount=arranges.length;
    send("CMD_MINECRAFT_DIG","minecraft.ProtoStartDigReq","minecraft.ProtoStartDigRsp",{index:mineIndex},"resource_dig","使用现有布阵开采第 "+(mineIndex+1)+" 个矿洞");return;
   }
   if(phase=="activity_query"||phase=="activity_verify"){activityRewards();return;}
   r=payload();if(!r)return;
   if(task=="training_record"){trainingStep(r);return;}
   if(phase=="activity_claim"){
    if(r.hasRetInfo&&(!r.retInfo||r.retInfo.code!=0)){stop("活跃度奖励领取失败，未重复发送");return;}
    activityQuery();return;
   }
   if(phase=="resource_baoju_gate"){
    if(!("isNeedNewGuild" in r)||r.isNeedNewGuild){stop("宝具新手引导未完成，本次跳过",true);return;}
    if(task=="resource_scroll")cards();else send("CMD_BAOJU_OPEN_MAKE_UI",null,"baoju.ProtoBaojuOpenMakeUIResponse",null,"resource_forge_query","检查所选宝具冷却和普通打造材料");return;
   }
   if(phase=="resource_cards"){
    if(!(r.cardPacket is Array)||!mall()){stop("宝箱数据不完整，未抽取");return;}
    for each(p in r.cardPacket){
     cfg=mall().getPackageCfg(p.id);
     if(!cfg||!p.hasFreeTime||!p.hasStatus||p.status!=1||cfg.freeInterval<=0)continue;
     if(cfg.totalFreeCount>0&&(!p.hasFreeCount||p.freeCount<=0))continue;
     if(p.freeTime>0){retryLater("宝箱免费次数尚在冷却");continue;}
     if(p.freeTime!=0||seen[p.id])continue;
     if(draws>=32){stop("本轮已达宝箱检查上限，留待下轮");return;}
     cardId=int(p.id);seen[cardId]=true;info.card=cardId;info.cardName=String(cfg.name);
     send("MALL_CARD_PACKAGE_TAB_QUILT_PACKAGE","cardpack.ProtoQuiltCardPacketReq","cardpack.ProtoQuiltCardPacketRsp",{id:cardId,quiltTimes:1,payFlag:0},"resource_draw","免费抽取："+cfg.name);return;
    }
    if(cardTypes.length){cardType=int(cardTypes.shift());cards();}else stop("宝箱检查完成，本轮免费抽取 "+draws+" 次",true);return;
   }
   if(phase=="resource_draw"){
    if(!r.cardPacket||r.cardPacket.id!=cardId||!(r.itemInfo is Array)||!r.itemInfo.length){stop("抽取回执不完整，未重复抽取");return;}
    draws++;info.draws=draws;cards();return;
   }
   if(phase=="resource_cave_query"||phase=="resource_cave_verify"){
    if(!r.hasRestSec){stop("洞穴免费冷却数据缺失，未探险");return;}info.remainingSeconds=r.restSec;
    if(phase=="resource_cave_verify"){
     if(r.restSec>0)retryLater("神秘洞穴免费探险尚在冷却");
     stop("神秘洞穴免费探险已领取",true);return;
    }
    if(r.restSec>0){retryLater("神秘洞穴免费探险尚在冷却");stop("洞穴免费探险尚在冷却，已跳过",true);return;}
    send("CMD_ZONE_STONE_ACTIVITY_EXPLORER","stone.ProtoStoneActivityExploreReq","stone.ProtoStoneActivityExploreResp",{explorerType:0},"resource_cave_claim","神秘洞穴免费探险一次");return;
   }
   if(phase=="resource_cave_claim"){
    if(!(r.awardItemList is Array)||!r.awardItemList.length){stop("洞穴回执未包含奖励，未重复探险");return;}
    send("CMD_ZONE_STONE_ACTIVITY_GET_STONE_INFO","stone.ProtoStoneActivityInfoQueryReq","stone.ProtoStoneActivityInfoQueryResp",{},"resource_cave_verify","领取后检查免费探险冷却");return;
   }
   if(phase=="resource_forge_query"||phase=="resource_forge_verify"){
    if(!(r.baojuMakeInfoAry is Array)){stop("缺少宝具打造数据");return;}
    for each(p in r.baojuMakeInfoAry)if(p.hasType&&p.type==forgeType){
     if(!p.hasCdTime){stop("打造冷却数据缺失，未打造");return;}info.remainingSeconds=p.cdTime;info.forgeType=forgeType;
     if(phase=="resource_forge_verify"){
      if(p.cdTime>0)retryLater("所选宝具普通打造尚在冷却");
      stop("普通打造完成（现有铜币和生铁）",true);return;
     }
     if(p.cdTime>0){retryLater("所选宝具普通打造尚在冷却");stop("所选宝具打造尚在冷却，已跳过",true);return;}
     var costs:Array=p.baojuMakeDataAry&&p.baojuMakeDataAry.length?p.baojuMakeDataAry[0].needItemInfo:null;
     if(!costs||costs.length!=2){stop("普通打造材料规则变化，未打造");return;}
     var materialSeen:Object={};
     for each(var cost:Object in costs){
      if(!cost||(cost.id!=11000001&&cost.id!=12300020)||cost.num<=0||materialSeen[cost.id]){stop("普通打造消耗不符合铜币和生铁规则，未打造");return;}
      materialSeen[cost.id]=true;
      var available:Number=Number(cls("bag.utils.BagUtils")["model"].getTotalItemNumById(cost.id));
      if(!isFinite(available)||available<cost.num){stop("普通打造材料不足，已跳过",true);return;}
     }
     send("CMD_BAOJU_MAKE","baoju.ProtoBaojuMakeRequest","baoju.ProtoBaojuMakeResponse",{type:forgeType,makeType:1},"resource_forge_make","普通打造："+["","芭蕉扇","七星剑","红葫芦","幌金绳"][forgeType]);return;
    }stop("所选宝具尚不可打造，已跳过",true);return;
   }
   if(phase=="resource_forge_make"){
    if(!r.baojuInfo){stop("打造回执缺少宝具，未重复打造");return;}info.item=r.baojuInfo.id;
    send("CMD_BAOJU_OPEN_MAKE_UI",null,"baoju.ProtoBaojuOpenMakeUIResponse",null,"resource_forge_verify","打造后检查冷却");return;
   }
   if(phase=="resource_mines"){
    if(!(r.infos is Array)||r.infos.length>4){stop("矿洞数据异常，未收取");return;}mines=r.infos;mineIndex=0;mineNext();return;
   }
   if(phase=="resource_gather"){
    if(!r.info||!r.info.hasStatus||r.info.status!=1){stop("收矿后状态未确认，未续挖");return;}gathers++;info.gathers=gathers;updateMine(r.info);
    // ninjaIds is display data, not the actual formation used by StartDig.
    // Query the same formation command as the original game; never auto-fill it.
    mineFormation();return;
   }
   if(phase=="resource_dig"){
    if(!r.info||!r.info.hasStatus||(r.info.status!=2&&r.info.status!=3)){stop("续挖状态未确认，未重复开采");return;}
    digs++;info.digs=digs;updateMine(r.info);if(r.info.hasLeftTime&&r.info.leftTime>0)retryLater("矿洞已续挖，等待下次成熟收矿");mineIndex++;mineNext();return;
   }
   stop("未知资源阶段，已停止");
  }
  public static function invoke(op:String):Object {
   try {
    var now:Number=new Date().time;
    if(running&&now-heartbeat>10000)stop("资源检查通道已中断，未执行后续操作");
    if(supports(op)){
     if(running)return state("already_running");
     var name:String=op.substr(6);if(name.indexOf("resource_forge_")==0){forgeType=int(name.substr(-1));name="resource_forge";}
     var b:Object=model("battleStart");if(!b||b.isFighting)return {version:1,code:"already_in_battle",task:name,message:"游戏正在战斗，留待下轮检查"};
     var busy:Object=GameTasks.automationBusy(name);if(busy)return busy;
     var cleanup:Object=GameTasks.cleanStart(name);if(cleanup)return cleanup;
     active=true;generation++;release();task=name;running=true;done=false;message=blocked="";info={};seen={};draws=gathers=digs=0;heartbeat=now;leaveNeeded=false;mineNotes=[];
     if(task=="training_record"){info.taskClaims=0;info.levelClaims=0;trainingQuery();}
     else if(task=="activity_rewards"){
      activeRewardId=-1;activeRewardClaims=0;
      if(!cls("hud.utils.HudUtils")["isHudOpened"](cls("serverProto.hud.ProtoHudType")["PROTO_HUD_TYPE_ACTIVITY_DASHBORD"]))stop("每日活跃度奖励尚未解锁，跳过",true);
      else activityQuery();
     }else if(task=="resource_ninja"||task=="resource_beast"||task=="resource_scroll"){
      cardTypes=task=="resource_ninja"?[1,3]:task=="resource_beast"?[2]:[5];cardType=int(cardTypes.shift());
      if(!mall())call("cardPackage.command.OpenCardPackageCommand","resource_load_cards","加载游戏宝箱免费规则");
      else if(task=="resource_scroll")baojuGate();else cards();
     }else if(task=="resource_cave")send("CMD_ZONE_STONE_ACTIVITY_GET_STONE_INFO","stone.ProtoStoneActivityInfoQueryReq","stone.ProtoStoneActivityInfoQueryResp",{},"resource_cave_query","检查神秘洞穴免费冷却");
     else if(task=="resource_forge")baojuGate();
     else if(task=="resource_mine"){
      if(home())mineQuery();else {leaveNeeded=true;go("resource_home","前往家园检查矿洞");var c:Class=cls("task.commands.HrefEventCommand");var cmd:Object=new c("gotoHome");cmd["call"]();}
     }
    }else if(op=="stop"){if(running)stop("已停止资源检查，未执行后续操作");}
    else if(op=="step"&&running){heartbeat=now;if(now-at>45000)stop("等待资源状态超时："+action+"；结果不明时不重复操作");else step();}
    return state("ok");
   }catch(e:*){stop(String(e).substr(0,260));return state("bridge_error");}
  }
  private static function state(code:String):Object{return {version:1,code:code,task:task,phase:phase,running:running,done:done,message:message,lastAction:action,blockedBy:blocked,info:info};}
 }
}
