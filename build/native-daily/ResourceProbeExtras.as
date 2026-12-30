package fixture {
 public class ResourceFixture {
  public static var requests:Array=[],used:Object={},stats:Object={},loaded:Boolean=true;
  public static function reset():void{requests=[];used={};stats={draws:0,explores:0,forges:0,gathers:0,digs:0,forgeType:0};loaded=State.mode!='resource_load';}
  public static function cfg(id:int):Object {return {name:'fixture chest '+id,freeInterval:id%100==4?0:3600,totalFreeCount:id%100==3?1:0};}
  public static function packet(id:int):Object{return {id:id,hasFreeTime:State.mode!='resource_missing_free',hasStatus:true,status:1,hasFreeCount:true,freeCount:0,freeTime:used[id]||id%100==2?500:0};}
  public static function mine(status:int,time:int):Object{return {hasStatus:true,hasLeftTime:true,status:status,leftTime:time,ninjaIds:[2,5,9,12]};}
  public static function response(id:int,req:Object):Object {
   var p:Object={ret:{code:0}},kind:String=State.mode;
   if(id==1){p.cardPacket=[packet(req.type*100+1),packet(req.type*100+2),packet(req.type*100+3),packet(req.type*100+4)];}
   if(id==2){if(req.payFlag!==0||req.quiltTimes!==1)throw new Error('unsafe card draw');stats.draws++;used[req.id]=true;p.cardPacket=packet(req.id);p.itemInfo=[{id:1,num:1}];}
   if(id==3){p.hasRestSec=kind!='resource_cave_missing';p.restSec=kind=='resource_cave_wait'||stats.explores>0?500:0;}
   if(id==4){if(req.explorerType!==0)throw new Error('paid exploration');stats.explores++;p.awardItemList=[{id:1}];}
   if(id==5){p.isNeedNewGuild=kind=='resource_locked';}
   if(id==6){p.baojuMakeInfoAry=[];for(var t:int=1;t<=4;t++)p.baojuMakeInfoAry.push({hasType:true,type:t,hasCdTime:true,cdTime:kind=='resource_forge_wait'||stats.forges>0?500:0,baojuMakeDataAry:[{needItemInfo:[{id:11000001,num:1000},{id:kind=='resource_forge_bad_cost'?999:12300020,num:10}]}]});}
   if(id==7){if(req.makeType!==1)throw new Error('premium forge');stats.forges++;stats.forgeType=req.type;p.baojuInfo={id:101};}
   if(id==8){p.infos=kind=='resource_mine_none'?[mine(2,500),mine(0,0),mine(1,0)]:[mine(2,0),mine(3,500),mine(0,0),mine(3,0)];}
   if(id==9){stats.gathers++;p.info=mine(1,0);if(kind=='resource_mine_changed')p.info.ninjaIds=[8];}
   if(id==10){stats.digs++;p.info=mine(2,3600);if(kind=='resource_mine_dig_unknown')p.info=null;}
   return {error:kind=='resource_error'?88:0,errorStr:'fixture rejection',serverMessage:p,clientMessage:req};
  }
 }
}
package ninja.command {
 import flash.events.*;import fixture.*;
 public class RequestFormationTroopCommand extends EventDispatcher {
  public static const STORAGE:int=2,PACKAGE:int=1;
  public var formation:Object,packageNinjas:Array;
  private var study:Boolean;
  public function RequestFormationTroopCommand(source:uint,flags:uint=2,kind:int=-1){
   study=source==1&&flags==1&&kind==0;
   if(!study&&(source!=17||flags!=3||kind<20||kind>23))throw new Error('incorrect formation request');
  }
  public function call():void {
   State.later(function():void{
    if(study){formation=GroupFixture.studyFormation();packageNinjas=GroupFixture.studyPackage();dispatchEvent(new Event('finish'));return;}
    formation={arranges:State.mode=='resource_mine_empty'?[]:[{sequence:2},{sequence:5}]};
    dispatchEvent(new Event(State.mode=='resource_mine_formation_fail'?'faild':'finish'));
   });
  }
 }
}
package serverProto.trainingRecord {public dynamic class ProtoTrainingRecordMainQueryReq {}}
package serverProto.trainingRecord {public dynamic class ProtoTrainingRecordMainQueryRsp {}}
package serverProto.trainingRecord {public dynamic class ProtoTrainingRecordAwardReq {}}
package serverProto.trainingRecord {public dynamic class ProtoTrainingRecordAwardRsp {}}
package serverProto.inc {public class NinjaSourceType {public static const NINJA_SOURCE_TYPE_DEFAULT:int=1,NINJA_SOURCE_TYPE_MINECRAFT:int=17;}}
package base {
 import fixture.*;
 public class ProtocalUtil {
  public static var instance:ProtocalUtil=new ProtocalUtil();
  public function removeMessage(id:int,fn:Function):void{}
  public function sendMessageAndRsp(id:int,req:Object,rsp:Class,fn:Function,extra:Object=null,busy:Boolean=true,error:int=1):void {
   if(id>=98&&id<=103){State.later(function():void{
    var state:Object=WorldFixture.stats, rotated:Boolean=State.mode=="world_weekend_rotation";
    var rsp:Object={ret:{code:0}};
    if(id==98){
     rsp.currTime=100;rsp.beginTime=10;rsp.endTime=1000;
     rsp.weekActInfo=State.mode=="world_chase"?[{id:2,desc:"追击",count:int(state.claim),maxCount:1}]:rotated?[{id:5,desc:"福禄丸",count:int(state.cat),maxCount:1,hasData1:true,data1:1-int(state.cat)},{id:6,desc:"骰子",count:int(state.roll),maxCount:1},{id:3,desc:"真卷轴",count:0,maxCount:1}]:[{id:7,desc:"达摩",count:1,maxCount:1}];
    }else if(id==99){if(req.id!=5||req.data1!=0||int(state.cat)>0)throw new Error("unexpected cat claim");state.cat=1;}
    else if(id==100){rsp.diceInfo={restTimes:1-int(state.roll),blockState:state.dice?2:int(state.roll),blockId:int(state.roll)};}
    else if(id==101){if(state.roll)throw new Error("duplicate roll");state.roll=1;}
    else if(id==102){if(!state.roll||state.dice)throw new Error("invalid dice award");state.dice=1;rsp.itemList=[{id:11100002,num:8}];}
    fn({error:0,serverMessage:rsp});
   });return;}
   if(id==96||id==97){
    State.later(function():void{
     var p:Object={retInfo:{code:0}},mode:String=State.mode,u:Object=ResourceFixture.used;
     if(id==96){
      p.seasonRestSec=mode=="training_ended"?0:3600;
      p.taskList=[{taskId:48,taskStatus:u.task&&mode!="training_stale"?2:1},{taskId:10,taskStatus:0}];
      p.levelAwardList=[{level:7,awardStatus:u.level?2:u.task?1:0}];
     }else{
      ResourceFixture.stats.claims=int(ResourceFixture.stats.claims)+1;
      if(req.taskId===48&&req.awardLevel===0)u.task=true;
      else if(req.taskId===0&&req.awardLevel===7&&u.task)u.level=true;
      else throw new Error("wrong training request");
      if(mode=="training_rejected")p.retInfo.code=9;
     }
     fn({error:0,clientMessage:req,serverMessage:p});
    });return;
   }
   if(id==95){ActivityRewardsFixture.claim(req,fn);return;}
   if(id==91||id==92||id==261122){State.later(function():void{fn(GuildEventsFixture.reply(id,req));});return;}
   if(id==82){State.later(function():void{fn(fixture.GroupFixture.rebelResponse(req));});return;}
   if(id>=12&&id<=14){if(error!=2)throw new Error("signin must observe rejection");SigninFixture.request(id,req,fn);return;}
   if(id==11){if(error!=2)throw new Error('wish errors must be observable');var reply:Object=HomeFixture.wish(req);if(State.mode=='home_wish_silent')return;State.later(function():void{if(State.mode=='home_wish_foreign')reply.clientMessage={};fn(reply);});return;}
   ResourceFixture.requests.push({id:id,type:req.type,index:req.index});
   if(State.mode=='resource_silent')return;
   State.later(function():void{var value:Object=ResourceFixture.response(id,req);if(State.mode=='resource_foreign_reply')value.clientMessage={};fn(value);});
  }
 }
}
package def {public class ProtocolCmdDef {
 public static const CMD_ZONE_TRAINING_RECORD_MAIN_QUERY:int=96,CMD_ZONE_TRAINING_RECORD_TASK_AWARD:int=97;
 public static const CMD_ACTIVITY_WEEK_ACT_QUERY:int=98,CMD_ACTIVITY_WEEK_ACT_AWARD:int=99,CMD_ACTIVITY_DICE_QUERY:int=100,CMD_ACTIVITY_DICE_PUT_DICE:int=101,CMD_ACTIVITY_DICE_AWARD:int=102;
 public static const CMD_EXCHANGE_ACTIVE_REWARD:int=95;
 public static const CMD_ZONE_GUILD_BEAST_CAPTURE_BOOKING:int=91,CMD_ZONE_GUILD_GET_BEAST_DUNGEON_INFO:int=92;
 public static const TEAM_INVITE_MEMBER_NOTIFY:int=81,CMD_GUILD_GET_REBEL_NINJA_INFO:int=82;
  public static const SIGNIN_GET_INFO:int=12,SIGNIN_SIGN_IN:int=13,SIGNIN_GET_REWARD:int=14;
 public static const Family_WISH_TREE_WISH:int=11;
 public static const MALL_CARD_PACKAGE_TAB_GET_PACKAGES_BY_TYPE:int=1,MALL_CARD_PACKAGE_TAB_QUILT_PACKAGE:int=2,CMD_ZONE_STONE_ACTIVITY_GET_STONE_INFO:int=3,CMD_ZONE_STONE_ACTIVITY_EXPLORER:int=4,CMD_BAOJU_OPEN_UI:int=5,CMD_BAOJU_OPEN_MAKE_UI:int=6,CMD_BAOJU_MAKE:int=7,CMD_GET_MINECRAFT_INFO:int=8,CMD_MINECRAFT_GATHER:int=9,CMD_MINECRAFT_DIG:int=10;
}}
package com.tencent.morefun.naruto.plugin.cardPackage.model {import fixture.ResourceFixture;public class MallModel {
 public static function getInstance():Object{return {pkgModel:ResourceFixture.loaded?{getPackageCfg:ResourceFixture.cfg}:null};}
}}
package cardPackage.command {import flash.events.*;import fixture.*;public class OpenCardPackageCommand extends EventDispatcher {
 public function call():void{State.later(function():void{ResourceFixture.loaded=true;dispatchEvent(new Event('finish'));});}
}}
package cardPackage.command {public class CloseCardPackageCommand {public function call():void{}}}
package cardPackage.command {public class CloseMallSystemCommand {public function call():void{}}}
package serverProto.baoju {public class ProtoIndependenceBaojuType {public static const PROTO_INDEPENDENCE_BAOJU_TYPE_TUOGUAN:int=1;}}

package serverProto.inc {public dynamic class EmptyMessage {}}

package serverProto.cardpack {public dynamic class ProtoGetCardPacketInfoByTypeReq {}}

package serverProto.cardpack {public dynamic class ProtoGetCardPacketInfoByTypeRsp {}}

package serverProto.cardpack {public dynamic class ProtoQuiltCardPacketReq {}}

package serverProto.cardpack {public dynamic class ProtoQuiltCardPacketRsp {}}

package serverProto.stone {public dynamic class ProtoStoneActivityInfoQueryReq {}}

package serverProto.stone {public dynamic class ProtoStoneActivityInfoQueryResp {}}

package serverProto.stone {public dynamic class ProtoStoneActivityExploreReq {}}

package serverProto.stone {public dynamic class ProtoStoneActivityExploreResp {}}

package serverProto.baoju {public dynamic class ProtoBaojuOpenUIRequest {}}

package serverProto.baoju {public dynamic class ProtoBaojuOpenUIResponse {}}

package serverProto.baoju {public dynamic class ProtoBaojuOpenMakeUIResponse {}}

package serverProto.baoju {public dynamic class ProtoBaojuMakeRequest {}}

package serverProto.baoju {public dynamic class ProtoBaojuMakeResponse {}}

package serverProto.minecraft {public dynamic class ProtoGetMineCraftInfoRsp {}}

package serverProto.minecraft {public dynamic class ProtoGatherMinecfaftReq {}}

package serverProto.minecraft {public dynamic class ProtoGatherMinecraftRsp {}}

package serverProto.minecraft {public dynamic class ProtoStartDigReq {}}

package serverProto.minecraft {public dynamic class ProtoStartDigRsp {}}
