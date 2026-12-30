package fixture {import flash.events.*;import flash.display.*;import flash.utils.getDefinitionByName;import base.ApplicationData;import com.tencent.morefun.naruto.plugin.operatingActivity.activitys.christmas.ChristmasView;import com.tencent.morefun.naruto.plugin.operatingActivity.activitys.christmas.ChristmasProtoExecuter;
 public class GiftFixture {
  public static var panel:ChristmasView,exec:ChristmasProtoExecuter,stats:Object,data:Object,counts:Object,serial:int=0,late:Function;
  public static function gift():Class{return getDefinitionByName('flashlite.TaskGift') as Class;}
  public static function item(id:int,idx:int,flag:int=0,status:int=0):Object{return {id:id,index:idx,flag:flag,status:status};}
  public static function cfg(id:int):Object{
   if(id>=3000&&id<=3006)return {name:'竞技场任务'+id,href:'openui,27'};
   if(id>=16001&&id<=16003)return {name:'生存任务'+id,href:'openui,26'};
   return {name:id==1000?'喜从天降':id==10000?'重在参与V':id==10001?'副本爱好者':id==10002?'体力很足':'充值',href:id==1000?'0':id>=10000&&id<=10002?'openui,1':'2'};
  }
  public static function reset():void{
   if(panel){panel.destroy();if(panel.parent)panel.parent.removeChild(panel);panel=null;}
   if(State.mode.indexOf('gift_')!=0)return;
   exec=new ChristmasProtoExecuter();serial++;stats={query:0,send:0,'delete':0,draw:0,original:0,friends:0,ids:[],invalid:0,timings:[]};counts={};late=null;
   ApplicationData.singleton.selfInfo={uin:999,role:1,svrId:310};
   data={beginTime:now()/1000-60+serial,endTime:now()/1000+3600+serial,taskInfo:State.mode=='gift_flow'?[item(2000,1,0,1),item(10001,4),item(10002,5,0,1),item(10001,90,1,0)]:[item(1000,2),item(10000,3)],taskCount:2};
   if(State.mode=='gift_extended'){
    data.taskInfo=[];
    for(var id:int=3000;id<=3006;id++)data.taskInfo.push(item(id,id));
    for(id=16001;id<=16003;id++)data.taskInfo.push(item(id,id));
   }
   if(State.mode=='gift_delete_stale'||State.mode=='gift_delete_delayed')data.taskInfo=[item(1000,2),item(2000,4)];
   if(State.mode=='gift_draw_stale')data.taskInfo=[];
   panel=new ChristmasView();State.root.addChild(panel);
  }
  public static function now():Number{return new Date().time;}
  public static function click():Boolean{var v:Object=panel.host();var b:Sprite=v.getChildByName('FlashLiteTaskGift') as Sprite;if(!b)return false;b.dispatchEvent(new MouseEvent(MouseEvent.CLICK,true));return true;}
  public static function request(kind:String,cmd:Object):void{
   stats[kind]++;var p:Object={error:0,errorStr:'',clientData:cmd,serverMessage:data};
   var timing:Object={kind:kind,issued:now(),ack:0};stats.timings.push(timing);
   if(kind=='query'&&State.mode=='gift_delete_delayed'&&stats.query==3)data.taskInfo=data.taskInfo.filter(function(t:Object,...rest):Boolean{return t.index!=4;});
   if(kind=='send'){
    var t:Object;for each(var v:Object in data.taskInfo)if(v.index==cmd.index)t=v;
    if(!t||!gift()['allowed'](t))throw new Error('wrong gift');stats.ids.push(t.id);
    var k:String=String(cmd.name.uin),n:int=counts[k]||0;
    if(State.mode=='gift_uncertain'){late=function():void{counts[k]=n+1;exec.deliver(kind,p);};return;}
    if(State.mode=='gift_background'&&k=='1'){p.error=1;p.errorStr='对方任务已经满了';}
    else if(State.mode=='gift_repeat'&&t.id==1000){p.error=1;p.errorStr='对方已经拥有同一任务';}
    else if(n>=(State.mode=='gift_ten'?10:State.mode=='gift_extended'?5:2)){p.error=1;p.errorStr='对方今日接收任务已达上限';}
    else counts[k]=n+1;
   }
   if(kind=='delete'){
    if(cmd.index==90)throw new Error('deleting friend gift');
    if(State.mode!='gift_delete_stale'&&State.mode!='gift_delete_delayed'){var keep:Array=[];for each(v in data.taskInfo)if(v.index!=cmd.index)keep.push(v);data.taskInfo=keep;}
   }
   if(kind=='draw'&&State.mode!='gift_draw_stale'){data.taskInfo.push(item(1000,2));data.taskInfo.push(item(10000,3));}
   State.later(function():void{timing.ack=now();exec.deliver(kind,p);});
  }
 }
}
package com.tencent.morefun.naruto.plugin.operatingActivity {public class OperatingActivityPlugin {}}
package com.tencent.morefun.naruto.plugin.operatingActivity.activitys.christmas {import flash.display.*;import fixture.*;public class ChristmasView extends Sprite {
 private var view:MovieClip;private var _index:int=0;
 public function ChristmasView(){initUI();}
 public function initUI():void{view=new MovieClip();addChild(view);}
 public function host():Object{return view;}
 public function destroy():void{if(view&&view.parent)view.parent.removeChild(view);view=null;}
}}
package com.tencent.morefun.naruto.plugin.operatingActivity.activitys.christmas {import fixture.*;public class ChristmasProtoExecuter {
 public function deliver(kind:String,p:Object):void{if(kind=='query')onQueryRet(p);if(kind=='send')onSendTaskRet(p);if(kind=='delete')deleteTaskRet(p);if(kind=='draw')onGetTaskRet(p);}
 private function onQueryRet(p:Object):void{GiftFixture.stats.original++;}
 private function onSendTaskRet(p:Object):void{GiftFixture.stats.original++;}
 private function deleteTaskRet(p:Object):void{GiftFixture.stats.original++;}
 private function onGetTaskRet(p:Object):void{GiftFixture.stats.original++;}
}}
package com.tencent.morefun.naruto.plugin.operatingActivity.activitys.christmas.command {import flash.events.*;import fixture.*;
 public class ChristmasQueryCommand {public function call():void{GiftFixture.request('query',this);}}
 public class ZengSongTaskCommand extends EventDispatcher {public var name:Object,index:int;public function ZengSongTaskCommand(p:Object,n:int){name=p;index=n;}public function call():void{GiftFixture.request('send',this);}}
 public class DelteTaskCommand extends EventDispatcher {public var index:int;public function DelteTaskCommand(n:int){index=n;}public function call():void{GiftFixture.request('delete',this);}}
}
package operatingActivity.command {import fixture.*;import flash.events.*;public class GetChristCardCommand extends EventDispatcher {public function call():void{GiftFixture.request('draw',this);}}}
package com.tencent.morefun.naruto.plugin.operatingActivity.activitys.redPackage.command {import fixture.*;import flash.events.*;public class FriendListsProtoCommand extends EventDispatcher {
 public var result:Array;
 public function call():void{GiftFixture.stats.friends++;result=[{name:'好友A',playerKey:{uin:1,roleId:1,svrId:310}},{name:'好友B',playerKey:{uin:2,roleId:1,svrId:310}},{name:'好友A重复',playerKey:{uin:1,roleId:1,svrId:310}}];GroupFixture.finish(this);}
}}
package com.tencent.morefun.naruto.util {public class GameTip {public static function show(s:String):void{}}}

package serverProto.activity {public dynamic class ProtoWeekActQueryRsp {}}
package com.tencent.morefun.naruto.plugin.operatingActivity.activitys.zhouMoFuLi {
 public class ZhouMoFuLiView {private var _cellUIArr:Array;private function onCellClick(cell:Object):void{}}
}
package com.tencent.morefun.naruto.plugin.operatingActivity.activitys.daMoTiaoZhan {
 public class DaMoTiaoZhanView {private var _curPage:Object;}
}
package com.tencent.morefun.naruto.plugin.operatingActivity.activitys.daMoTiaoZhan.pageView {
 public class DaMoPage {private var game:Object,_openUIRsp:Object;}
}
package com.tencent.morefun.naruto.plugin.operatingActivity.activitys.daMoTiaoZhan.pageView.daMo {
 import flash.geom.Point;
 public class DaMoGame {private var view:Object,_progress:Object,_cylinders:Array,_isGameOver:Boolean,_fristMC:Object,_hitCount:int;protected function onHammerHit(p:Point):void{}}
}

package serverProto.activity {
 public dynamic class ProtoWeekActAwardReq {}
 public dynamic class ProtoDiceQueryRsp {}
 public dynamic class ProtoDicePutDiceRsp {}
 public dynamic class ProtoDiceAwardRsp {}
}
