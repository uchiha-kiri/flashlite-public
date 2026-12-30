package fixture {
 public class SealedFixture {
  public static var npc:SealedNpc,chat:Object,model:Object,moves:int,stops:int,queries:int,routes:Array;
  public static function reset():void {
   moves=stops=queries=0;routes=[];npc=new SealedNpc();chat={chatItemArr:[]};
   if(State.mode=='sealed_limit'||State.mode=='sealed_old_limit'||State.mode=='sealed_spoof')chat.chatItemArr.push({chatChannelType:State.mode=='sealed_spoof'?3:1,receiveTime:new Date(new Date().time-(State.mode=='sealed_old_limit'?86400000:0)),chatContext:'<font>每日最多只可获得两次封印忍者奖励哦^^!</font>'});
   model={npcs:State.mode=='sealed_none'||State.mode.indexOf('sealed_world')==0||State.mode.indexOf('sealed_priority')==0||State.mode=='sealed_route_error'?[]:[npc],getNpc:function(id:int):Object{for each(var n:Object in model.npcs)if(n.getCfg().id==id)return n;return null;}};
   if(State.mode=="sealed_contested")model.npcs.push(new SealedNpc(556));
  }
  public static function priorityMaps():Array {
   return [{id:20,worldMapId:20,type:1,name:'最近普通地图'},
    {id:901,worldMapId:901,type:1,name:'木叶训练场'},
    {id:902,worldMapId:902,type:8,name:'死亡森林'},
    {id:1004001,worldMapId:1004001,type:1,name:'木叶训练场'},
    {id:2012001,worldMapId:2012001,type:1,name:State.mode=='sealed_priority_misnamed'?'未知地图':'死亡森林'},
    {id:2011001,worldMapId:2011001,type:1,name:'热沙荒野'},
    {id:2013001,worldMapId:2013001,type:1,name:'五封结界'},
    {id:2008001,worldMapId:2008001,type:1,name:'风之国沙漠'}];
  }
 }
}
package fixture {public class SealedNpc {private var id:int;public function SealedNpc(n:int=555){id=n;}public var isDestroyed:Boolean=false;public function get isFighting():Boolean{return State.mode=='sealed_busy';}public function getCfg():Object{return {id:id,name:'被封印的忍者',battleNpcType:5};}}}
package player.commands {import fixture.*;public class SelfMoveToNpcCommand extends flash.events.EventDispatcher {private var id:int,radius:int;public function SelfMoveToNpcCommand(n:int,r:int=100,useList:Boolean=false,autoClick:Boolean=true){id=n;radius=r;if(State.mode=="world_chase"&&(id!=1697||autoClick||useList))throw new Error("wrong chase movement");}public function call():void{if(State.mode=="world_chase"){var me:SelfMoveToNpcCommand=this;State.later(function():void{WorldFixture.stats.near=true;me.dispatchEvent(new flash.events.Event("finish"));});return;}if(id==991){Tasks.begin('guild_beast',function():void{GuildEventsFixture.completed=true;});return;}if(id==777){GroupFixture.stats.starts++;Tasks.begin('rebel',function():void{GroupFixture.done=true;});return;}if(id>=27000601&&id<=27000604){TimedFixture.move(id,radius);return;}if(State.mode=="sealed_contested"&&id==555){SealedFixture.moves++;State.later(function():void{Tasks.battle.dispatchEvent(new BattleEvent("fail"));});return;}if(id!=555&&id!=556)throw new Error('wrong npc');SealedFixture.moves++;new SealedConfirm(function():void{Tasks.begin('sealed',function():void{});});}}}
package player.commands {import fixture.SealedFixture;public class StopSelfMoveCommand {public function call():void{SealedFixture.stops++;}}}
package fixture {import flash.text.TextField;import flash.events.*;public class SealedConfirm extends Box {public function SealedConfirm(fn:Function){super();var tf:TextField=new TextField();tf.text='曾被封印的他们十分强大，为了自身安全起见，建议组队！';content.addChild(tf);var b:Object=State.button(content,function(e:Event):void{close();fn();});b.label='确定';}}}
package world.command {import fixture.State;public class FindCrossScenePathCommand {public var scenePath:Array;private var target:int;public function FindCrossScenePathCommand(from:int,to:int){target=to;}public function call():void{
 if(State.mode.indexOf('sealed_priority')==0){
  if(State.mode=='sealed_priority_unreachable'&&target==2012001){scenePath=[];return;}
  var distances:Object={20:1,901:1,902:1,1004001:3,2012001:2,2011001:4,2013001:5,2008001:6};scenePath=new Array(int(distances[target]));return;
 }
 scenePath=target==20?[20]:[20,30];}}}
package player.commands {import fixture.*;import flash.events.*;import base.ApplicationData;public class CrossSceneGotoNpcCommand extends EventDispatcher {private var dest:int,npc:int;public function CrossSceneGotoNpcCommand(s:int,n:int,shorten:int=100,autoClick:Boolean=true,useListId:Boolean=false){npc=n;if(n!=0&&!(State.mode=='world_chase'&&s==2015001&&n==1697&&!useListId))throw new Error('unexpected npc');dest=s;}public function call():void{SealedFixture.routes.push(dest);State.later(function():void{if(State.mode=='sealed_route_error'&&dest==20){dispatchEvent(new Event('faild'));return;}ApplicationData.singleton.globelInfo={sceneId:dest,sceneToId:dest};dispatchEvent(new Event('finish'));if(State.mode=='world_chase'&&npc)throw new Error('cross-map movement must not initiate combat');});}}}
package com.tencent.morefun.naruto.plugin.npc.commands {import fixture.*;import flash.events.*;import base.ApplicationData;public class RequestNpcLocation extends EventDispatcher {public function call():void{SealedFixture.queries++;State.later(function():void{var s:int=ApplicationData.singleton.globelInfo.sceneId;if(s>1&&(State.mode.indexOf('sealed_world')==0||State.mode=='sealed_route_error'))SealedFixture.model.npcs=[SealedFixture.npc];
 if(State.mode.indexOf('sealed_priority')==0&&State.mode!='sealed_priority_none'&&s==(State.mode=='sealed_priority_found'?2011001:20))SealedFixture.model.npcs=[SealedFixture.npc];
 dispatchEvent(new Event('finish'));});}}}
