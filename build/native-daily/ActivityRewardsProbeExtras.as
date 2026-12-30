package fixture {
 public class ActivityRewardsFixture {
  public static function hubTest(complete:Boolean):void {
   Tasks.hub.itemDatas=[{type:4,id:14,finish:true}];
   for each(var id:int in [1,3,4,6,7,8,9,13,15,16,17,18,19,20,21]){
    Tasks.hub.itemDatas.push({type:2,id:id,allTime:5,remainderTime:complete?0:3,status:3,finish:complete});
   }
   Tasks.taskModel.entries=[];
   for(id=55090;id<=55098;id++)Tasks.taskModel.entries.push({id:id,state:2,cfg:{conditions:[{num:2}]},conditions:[{data:[complete?2:0]}]});
  }
  public static function query():void {
   if(!Tasks.hub.dailyItemStore){
    Tasks.hub.activePoint=State.mode=='active_partial'?40:100;
    var items:Array=[];
    for(var i:int=1;i<=5;i++)items.push({hasId:true,id:i,hasNeedPoint:true,needPoint:i*20,hasExchangeCount:State.mode!='active_missing',exchangeCount:State.mode=='active_done'?1:0});
    Tasks.hub.dailyItemStore={items:items};State.counts.activityClaims=0;
   }
   if(State.mode=='active_changed')Tasks.hub.activePoint=100;
  }
  public static function claim(req:Object,fn:Function):void {
   var item:Object=Tasks.hub.dailyItemStore.items[req.id-1];
   if(!item||item.id!=req.id||item.exchangeCount||item.needPoint>Tasks.hub.activePoint)throw new Error('ineligible active reward');
   State.counts.activityClaims++;
   if(State.mode=='active_silent')return;
   if(State.mode!='active_unconfirmed'&&State.mode!='active_error')item.exchangeCount++;
   State.later(function():void{fn({clientMessage:req,error:State.mode=='active_error'?9:0,serverMessage:{hasRetInfo:true,retInfo:{code:0}}});});
  }
 }
}
package hud.command {import fixture.*;import flash.events.*;public class RequestActivityHubItemDataCommand extends EventDispatcher {
 public function call():void{State.later(function():void{ActivityRewardsFixture.query();dispatchEvent(new Event(State.mode=='active_query_fail'?'faild':'finish'));});}
}}
package hud.utils {import fixture.State;public class HudUtils {public static function isHudOpened(id:int):Boolean{return State.mode!='active_locked';}}}
package serverProto.hud {public class ProtoHudType {public static const PROTO_HUD_TYPE_ACTIVITY_DASHBORD:int=77;}}
package hud.data {public class ActivityHubConfig {
 public static var instance:ActivityHubConfig=new ActivityHubConfig();
 public function getCfg(id:int):Object{
  var aids:Array=[0,2101,0,1801,1801,0,1901,601,1401,401,402,403,404,201,1501,2501,101,2601,2801,3001,1501,2901];
  return {aid:aids[id]};
 }
}}
package serverProto.activityHub {public dynamic class ProtoExchangeStoreReq {}}
package serverProto.activityHub {public dynamic class ProtoExchangeStoreRsp {}}
