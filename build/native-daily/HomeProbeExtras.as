package fixture {
 import base.ApplicationData;
 public class HomeFixture {
  public static var model:Object,tree:Object,stats:Object;
  public static function reset():void {
   var greeted:Boolean=State.mode!='home_normal'&&State.mode!='home_greeting_delayed'&&State.mode!='home_notices'&&State.mode!='home_unknown_notice';
   model={ninjaData:{ninjaList:[{refreshFlag:true,chatFlag:greeted,level:8},{refreshFlag:true,chatFlag:greeted,level:12},{refreshFlag:true,chatFlag:false,level:7},{refreshFlag:false,chatFlag:false,level:20}]}};
   tree={canWish:State.mode=='home_mature'||State.mode=='home_no_coupon'||State.mode=='home_stale_wish'||State.mode.indexOf('home_wish_')==0?1:0,
    wishTreeState:{canWater:State.mode=='home_done'?0:1,treeLevel:3},
    wishAwards:[{treeLevel:3,wishItems:[{itemId:1,itemNum:1000},{itemId:State.mode=='home_no_coupon'?3:2,itemNum:10}]}]};
   stats={greetings:0,waters:0,wishes:0,coupons:0,queries:0,leaves:0,cleanups:0,guildEntries:0,notices:0,order:[]};
   ApplicationData.singleton.globelInfo={sceneId:1,sceneToId:1};
   if(State.mode=='home_wish_limit')tree.wishTreeState.canWater=0;
  }
  public static function query():Object {
   stats.queries++;
   return {canWish:tree.canWish,wishTreeState:{canWater:tree.wishTreeState.canWater,treeLevel:3},wishAwards:tree.wishAwards};
  }
  public static function wish(req:Object):Object {
   if(req.awardIdx!=1||tree.wishAwards[0].wishItems[req.awardIdx].itemId!=2)throw new Error('wrong wish reward');
   stats.wishes++;stats.order.push('coupon');
   if(State.mode=='home_wish_limit'||State.mode=='home_wish_error')return {error:51,errorStr:State.mode=='home_wish_limit'?'今天已经许愿过了':'操作暂不可用',serverMessage:{ret:{code:51,msg:State.mode=='home_wish_limit'?'今天已经许愿过了':'操作暂不可用'}},clientMessage:req};
   if(State.mode=='home_wish_bad_reply')return {error:0,serverMessage:{ret:{code:0}},clientMessage:req};
   stats.coupons+=10;if(State.mode!='home_stale_wish')tree.canWish=0;
   return {error:0,serverMessage:{ret:{code:0},awardItem:{itemId:2,itemNum:10}},clientMessage:req};
  }
 }
}
package def {public class ModelDef {public static const ACTIVITY_HUB:String='activityHub';public static const HOME:String='home';public static const GUILD_TECH:String='guildTech';}}
package world.data {public class SceneType {public static const HOME_SCENE:int=8,WORLD_SCENE:int=1;}}
package world {import fixture.*;public class SceneConfig {public static function isKnowledge(id:int):Boolean{return id==27000501;}public static function getSceneInfo(id:int):Object{return {type:id==2015099?8:1};}public static function isWorldBoss(id:int):Boolean{return id==1602001;}public static function isRumorScene(id:int):Boolean{return false;}public static function isPvpBattleField(id:int):Boolean{return id==901;}public static function isPvpBattleFieldArena(id:int):Boolean{return id==902;}public static function isMultiPlayerDungeon(id:int):Boolean{return id==903;}public static function isGuildBeastDungeon(id:int):Boolean{return id==900;}public static function isGuild(id:int):Boolean{return id==2015005;}public static function getTeamMapsByMinLevel(level:int):Array{if(State.mode.indexOf('sealed_priority')==0)return SealedFixture.priorityMaps();return State.mode.indexOf('sealed_world')==0||State.mode=='sealed_route_error'?[{id:20,worldMapId:20,type:1,name:'近图'},{id:30,worldMapId:30,type:1,name:'远图'}]:[];}}}
package com.tencent.morefun.framework.base {public class CommandEvent {public static const FINISH:String='finish';public static const FAILD:String='faild';}}
package task.commands {import fixture.*;import base.ApplicationData;public class HrefEventCommand {
 private var href:String;public function HrefEventCommand(s:String){href=s;}
 public function call():void{if(href=='world_route'){WorldFixture.route();return;}if(href=='gotoGuild,26900601')href='gotoGuild';if(href!='gotoHome'&&href!='gotoGuild')throw new Error('unexpected href');if(href=='gotoGuild'){if(ApplicationData.singleton.globelInfo.sceneId==2015099)throw new Error('cannot enter guild from home');HomeFixture.stats.guildEntries++;HomeFixture.stats.order.push('guild');}var dest:int=href=='gotoHome'?2015099:2015005;State.later(function():void{ApplicationData.singleton.globelInfo={sceneId:dest,sceneToId:dest};});}
}}
package serverProto.zone {public class FamilySceneOperateType {public static const FAMILY_SCENE_OPERATE_TYPE_LEAVE:int=2;}}
package world.command {import flash.events.*;import fixture.*;import base.ApplicationData;public class RequestEnterHomeCommand extends EventDispatcher {
 public var type:int=1;
 public function call():void{if(type!=2)throw new Error('wrong home exit');HomeFixture.stats.leaves++;HomeFixture.stats.order.push('leave');State.later(function():void{if(State.mode=='guild_home_exit_error'){dispatchEvent(new Event('faild'));return;}ApplicationData.singleton.globelInfo={sceneId:2015099,sceneToId:1};dispatchEvent(new Event('finish'));State.later(function():void{ApplicationData.singleton.globelInfo={sceneId:1,sceneToId:1};});});}
}}
package home.cmd {import fixture.*;public class LeaveHomeCommand {public function call():void{HomeFixture.stats.cleanups++;HomeFixture.stats.order.push('cleanup');}}}
package home.cmd {import flash.events.*;import fixture.*;public class RequestHomeNinjaListCommand extends EventDispatcher {
 public function call():void{State.later(function():void{dispatchEvent(new Event('finish'));});}
}}
package bag.conf {public class BagItemConf {public static function findDataById(id:int):Object{return {name:id==2?'点券':id==1?'铜币':'其他奖励'};}}}
package com.tencent.morefun.naruto.plugin.home.command {import fixture.*;import com.tencent.morefun.naruto.plugin.home.view.upgrade.NinjiaFriendShipUpgradeDlg;public class GreetingCommand {
 public function call():void{HomeFixture.stats.greetings++;HomeFixture.stats.order.push('greeting');if(State.mode=='home_greeting_delayed')return;State.later(function():void{for each(var n:Object in HomeFixture.model.ninjaData.ninjaList)if(n.refreshFlag&&n.level>=8)n.chatFlag=true;if(State.mode=='home_notices'){new NinjiaFriendShipUpgradeDlg();new NinjiaFriendShipUpgradeDlg();}if(State.mode=='home_unknown_notice')new Box();});}
}}
package com.tencent.morefun.naruto.plugin.home.view.upgrade {import fixture.*;public class NinjiaFriendShipUpgradeDlg extends Box {override public function close():void{HomeFixture.stats.notices++;super.close();}}}
package com.tencent.morefun.naruto.plugin.home.command {import flash.events.*;import fixture.*;public class QueryWishTreeRspProtoCommand extends EventDispatcher {
 public var status:int=-1,result:Object;
 public function call():void{State.later(function():void{status=0;result=HomeFixture.query();dispatchEvent(new Event('finish'));});}
}}
package com.tencent.morefun.naruto.plugin.home.command {import flash.events.*;import fixture.*;public class WaterMyWishTreeProtoCommand extends EventDispatcher {
 public var status:int=-1,result:Object;
 public function call():void{HomeFixture.stats.waters++;HomeFixture.stats.order.push('water');State.later(function():void{
  if(State.mode=='home_water_error'){status=51;dispatchEvent(new Event('finish'));return;}
  status=0;HomeFixture.tree.wishTreeState.canWater=0;
  if(State.mode=='home_water_mature'||State.mode=='home_wish_after_water')HomeFixture.tree.canWish=1;
  result={ret:{code:0},canWish:HomeFixture.tree.canWish};dispatchEvent(new Event('finish'));
 });}
}}
package com.tencent.morefun.naruto.plugin.home.command {import flash.events.*;import fixture.*;public class WishTreeWishProtoCommand extends EventDispatcher {
 public var status:int=-1,award_idx:int,noticeWord:String='',award_item:Object;
 public function call():void{
  if(award_idx!=1||HomeFixture.tree.wishAwards[0].wishItems[award_idx].itemId!=2)throw new Error('wrong reward selected');
  HomeFixture.stats.wishes++;HomeFixture.stats.order.push('coupon');
  if(State.mode=='home_wish_limit')return; // Original HomeNetExec never finishes rejected wishes.
  State.later(function():void{status=0;award_item={itemId:2,itemNum:10};HomeFixture.stats.coupons+=10;if(State.mode!='home_stale_wish')HomeFixture.tree.canWish=0;dispatchEvent(new Event('finish'));});
 }
}}
package serverProto.family {public class ProtoWishTreeWishReq {public var awardIdx:int;}}
package serverProto.family {public class ProtoWishTreeWishRsp {}}
