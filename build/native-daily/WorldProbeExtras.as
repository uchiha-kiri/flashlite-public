package fixture {import base.ApplicationData;import flash.events.*;public class WorldFixture {
 public static var chaseNPC:Object;
 public static var stats:Object,sage:Object,wave:Boolean=false;
 public static function reset():void{
  stats={queries:0,refresh:0,accept:0,claim:0,route:0,entries:0,powers:0,chase:0,target:0,direct:0,
         permits:0,permitUses:0,freeUses:0,ssRequests:0,permitReadsAfter:0,bagQueries:0,bagReplies:0};wave=false;
  if(State.mode.indexOf('world_')!=0)return;
  ApplicationData.singleton.selfInfo={guild:{guildId:'42'},battlePower:1000,uin:100,role:1,svrId:310};
  ApplicationData.singleton.globelInfo={sceneId:2015005,sceneToId:2015005};
  Tasks.hub={itemDatas:[{}],isDoingByActivityId:function(id:int):Boolean{return State.mode!='world_escort_closed';}};
  Tasks.taskModel={escortFreeAcceptTotalNum:2,escortRefreshNum:State.mode=='world_escort_refresh'?1:0,escortFreeAcceptRemainderNum:State.mode=='world_escort_paid'?0:1,escortRemainderNum:1,entries:[],getTaskInfosByType:function(n:int):Array{return Tasks.taskModel.entries;}};
  Tasks.taskModel.entries=[item(1,5,'其他SS'),item(2,4,'S'),item(3,5,'短册街SS')];
  if(State.mode=='world_escort_resume')Tasks.taskModel.entries[0].state=2;
  if(State.mode=='world_escort_refresh')Tasks.taskModel.entries=[item(2,4,'S')];
  if(State.mode=='world_escort_paid')Tasks.taskModel.entries=[item(1,5,'SS')];
  if(State.mode=='world_escort_no_ss'){Tasks.taskModel.escortFreeAcceptRemainderNum=0;Tasks.taskModel.entries=[item(1,5,'SS')];Tasks.taskModel.entries[0].cfg.receiveDeductYuanbao=0;}
  if(State.mode=='world_escort_priced_s'){Tasks.taskModel.entries=[item(1,4,'S')];Tasks.taskModel.entries[0].cfg.receiveDeductYuanbao=10;}
  if(State.mode=='world_escort_bad_fee'){Tasks.taskModel.entries=[item(1,5,'SS')];delete Tasks.taskModel.entries[0].cfg.receiveDeductYuanbao;}
  if(State.mode=='world_escort_reserve'){Tasks.taskModel.escortRemainderNum=2;Tasks.taskModel.escortFreeAcceptRemainderNum=2;Tasks.taskModel.entries=[item(2,4,'S')];}
  if(State.mode=='world_escort_keep_ss'){Tasks.taskModel.escortRefreshNum=4;Tasks.taskModel.entries=[item(1,5,'其他SS'),item(2,4,'S')];}
  if(State.mode.indexOf('world_escort_permit_')==0)setupPermits();
  if(State.mode=='world_chase'){
   Tasks.taskModel.getPraticeRemainderNum=function():int{return 3-stats.claim;};
   Tasks.taskModel.entries=[{id:35001,state:1,conditions:[{state:0}],cfg:{conditions:[{type:20,data:'openui,48,800049',args:'2015001;32001005'}]}}];
   chaseNPC={getNpcByListId:function(id:int):Object{if(id!=32001005)return null;return {visible:true,isInViewPoint:stats.near===true,getCfg:function():Object{return {id:1697,listId:id,name:'伪化鸣人',confirmbox:0,prewarConfirmation:''};},contacted:function():void{if(!stats.near||stats.contacts)throw new Error('invalid NPC contact');stats.contacts=1;Tasks.begin('practice',function():void{Tasks.taskModel.entries[0].state=3;});}};}};
  }
  var own:Array=[];for(var i:int=0;i<5;i++)own.push(player(200+i,0));own.push(player(100,0));
  if(State.mode=='world_sage_top')own.reverse();
  sage={m_selfInfo:{camp:0,playerId:key(100),quitFlag:0,outFlag:0,rebirthCdTime:State.mode=='world_sage_dead'?10:0,protectCd:0},m_campPlayerLists:[own,[player(1,1),player(2,1),player(3,1)],[]],campLiveNumArr:[6,3,0],catch_overNotify:null};
  sage.m_campPlayerLists[1][0].isDead=true;
  sage.getBattleFieldPlayerInfo=function(u:uint,r:uint,s:uint):Object{
   for each(var list:Array in WorldFixture.sage.m_campPlayerLists)for each(var p:Object in list)
    if(p.playerid.uin==u&&p.playerid.roleId==r&&p.playerid.svrId==s)return p;
   return null;
  };
  if(State.mode.indexOf('world_sage')==0)ApplicationData.singleton.globelInfo={sceneId:901,sceneToId:901};
  if(State.mode=='world_arena'||State.mode=='world_target_busy')ApplicationData.singleton.globelInfo={sceneId:902,sceneToId:902};
  if(State.mode=='world_rebel_reject')SealedFixture.model.npcs=[new WorldRejectRebelNpc(),new WorldRebelNpc()];
  if(State.mode=='world_rebel_busy')SealedFixture.model.npcs=[new WorldBusyRebelNpc(),new WorldRebelNpc()];
  if(State.mode=='world_rebel_direct'||State.mode=='world_rebel_route')SealedFixture.model.npcs=[new WorldRebelNpc()];
 }
 public static function key(id:int):Object{return {uin:id,roleId:1,svrId:310};}
 public static function player(id:int,camp:int):Object{return {playerid:key(id),camp:camp,playerName:'player'+id,isOutPvpScene:false,isEnter:true,isFighting:false,isDead:false,rebirthTime:0,winStreakTime:0};}
 public static function item(id:int,hard:int,name:String):Object{return {id:id,state:1,cfg:{id:id,hard:hard,name:name,receiveDeductYuanbao:hard==5?10:0,commitNpcSceneId:0,conditions:[{text:name,data:'world_route'}]}};}
 private static function setupPermits():void{
  var m:Object=Tasks.taskModel;
  m.escortTotalNum=3;m.escortFreeAcceptRemainderNum=0;stats.permits=1;
  switch(State.mode){
   case 'world_escort_permit_chain':m.escortRemainderNum=3;m.escortFreeAcceptRemainderNum=1;break;
   case 'world_escort_permit_stale':m.escortRemainderNum=2;break;
   case 'world_escort_permit_none':stats.permits=0;break;
   case 'world_escort_permit_empty_reply':stats.permits=0;break;
   case 'world_escort_permit_none_s':stats.permits=0;m.escortRefreshNum=3;m.entries=[item(2,4,'S')];break;
   case 'world_escort_permit_wait':m.entries=[item(2,4,'S')];break;
   case 'world_escort_permit_refresh':m.entries=[item(2,4,'S')];m.escortRefreshNum=1;break;
   case 'world_escort_permit_zero_price':m.entries=[item(1,5,'SS')];m.entries[0].cfg.receiveDeductYuanbao=0;break;
   case 'world_escort_permit_bad_price':m.entries=[item(1,5,'SS')];delete m.entries[0].cfg.receiveDeductYuanbao;break;
   case 'world_escort_permit_missing_free':delete m.escortFreeAcceptRemainderNum;break;
   case 'world_escort_permit_missing_total':delete m.escortFreeAcceptTotalNum;break;
   case 'world_escort_permit_bad_free':m.escortFreeAcceptRemainderNum=-1;break;
   case 'world_escort_permit_excess_free':m.escortFreeAcceptRemainderNum=3;break;
   case 'world_escort_permit_missing_quota':delete m.escortRemainderNum;break;
   case 'world_escort_permit_exhausted':m.escortRemainderNum=0;break;
  }
 }
 public static function permitCount():*{
  if(!stats)return 0;
  if(stats.permitUses>0)stats.permitReadsAfter++;
  switch(State.mode){
   case 'world_escort_permit_missing':return undefined;
   case 'world_escort_permit_negative':return -1;
   case 'world_escort_permit_fraction':return 1.5;
   case 'world_escort_permit_nan':return NaN;
   case 'world_escort_permit_empty_reply':return stats.bagReplies>0?0:1;
   case 'world_escort_permit_stale':return 1; // Inventory notification hasn't arrived.
  }
  return stats.permits;
 }
 public static function claim(id:int,cmd:Object):void{
  var m:Object=Tasks.taskModel;stats.claim++;
  if(m.entries[0].id!=id||m.entries[0].state!=3)throw new Error('premature reward');
  if((State.mode=='world_escort_permit_chain'||State.mode=='world_escort_permit_stale')&&m.escortRemainderNum>1){
   m.escortRemainderNum--;
   m.entries=[item(1,5,'其他SS'),item(2,4,'S'),item(4,5,'火之寺SS')];
  }else{m.entries=[];m.escortRemainderNum=0;}
  GroupFixture.finish(cmd);
 }
 public static function route():void {
  stats.route++;
  if(State.mode.indexOf('world_escort_robbed_')==0&&stats.route==1){
   Tasks.kind='escort_robbery';Tasks.battle.isWin=false;
   Tasks.finish=function():void {
    if(State.mode=='world_escort_robbed_claim')Tasks.taskModel.entries[0].state=task.defs.TaskStateDef.COMMIT_ABLE;
    if(State.mode=='world_escort_robbed_unknown')Tasks.taskModel.entries=[];
   };
   Tasks.battle.start();return;
  }
  Tasks.taskModel.entries[0].state=3;
 }
 public static function rebel(req:Object):Object{stats.queries++;return {error:0,clientMessage:req,serverMessage:{protoRebelNinjaInfo:{hasRemainTime:true,remainTime:GroupFixture.done?0:600,hasNextRefreshRemainTime:true,nextRefreshRemainTime:175,sceneInfoList:[{hasNpcNum:State.mode!='world_rebel_unknown',npcNum:State.mode=='world_rebel_direct'||State.mode=='world_rebel_route'||State.mode=='world_rebel_busy'||State.mode=='world_rebel_reject'?1:0,mapId:2015005,playerNum:1}]}}};}
}}
package fixture {public class WorldRebelNpc {public var isDestroyed:Boolean=false,isFighting:Boolean=false;public function get isInViewPoint():Boolean{return State.mode!='world_rebel_route';}public function getCfg():Object{return {id:777,battleNpcType:7};}public function contacted():void{WorldFixture.stats.direct++;Tasks.begin('rebel',function():void{GroupFixture.done=true;});}}}
package bag.def {public class ItemTabs {public static const ALL:int=0;}}
package bag.command {import fixture.*;import flash.events.*;
 public class GetBagTabDataCommand extends EventDispatcher {
  public function GetBagTabDataCommand(tab:int,force:Boolean=false){
   if(tab!=bag.def.ItemTabs.ALL||!force)throw new Error('expected forced inventory refresh');
  }
  public function call():void{
   var me:GetBagTabDataCommand=this,s:Object=WorldFixture.stats;s.bagQueries++;
   if(State.mode=='world_escort_permit_fail'){
    State.later(function():void{me.dispatchEvent(new Event('faild'));});return;
   }
   State.later(function():void{s.bagReplies++;});
   GroupFixture.finish(this);
  }
 }
}
package task.commands {import fixture.*;import flash.events.*;
 public class RequestRefreshTaskCommand extends EventDispatcher {public function RequestRefreshTaskCommand(k:int,p:int=0){if(p!=0)throw new Error('paid refresh');}public function call():void{if(Tasks.taskModel.escortRefreshNum<=0)throw new Error('no free refresh');WorldFixture.stats.refresh++;Tasks.taskModel.escortRefreshNum--;Tasks.taskModel.entries=[WorldFixture.item(3,5,'火之寺SS')];GroupFixture.finish(this);}}
 public class RequestReceiveTaskCommand extends EventDispatcher {
  private var id:int;
  public function RequestReceiveTaskCommand(n:int,p:int=0){id=n;if(p!=0)throw new Error('protection badge');}
  public function call():void{
   var m:Object=Tasks.taskModel,s:Object=WorldFixture.stats,selected:Object;
   for each(var t:Object in m.entries)if(t.id==id)selected=t;
   if(!selected)throw new Error('unknown order');
   var cfg:Object=selected.cfg;
   if(cfg.hard==5){
    s.ssRequests++;
    if(m.escortFreeAcceptRemainderNum>0){m.escortFreeAcceptRemainderNum--;s.freeUses++;}
    else{
     if(m.escortFreeAcceptRemainderNum!==0||!(cfg.receiveDeductYuanbao>0)||s.permits<=0)throw new Error('paid acceptance');
     s.permits--;s.permitUses++;
    }
   }else if(cfg.receiveDeductYuanbao>0)throw new Error('paid acceptance');
   s.accept++;s.target=id;selected.state=2;m.entries=[selected];GroupFixture.finish(this);
  }
 }
}
package com.tencent.morefun.naruto.plugin.pvpBattlefield {public class PvpBattlefieldPlugin {}}
package com.tencent.morefun.naruto.plugin.pvpBattlefield.view.fightResultView {import fixture.*;public class FightResultPanel extends Box {
 public function FightResultPanel(){super();}
 override public function close():void{super.close();WorldFixture.stats.exits=int(WorldFixture.stats.exits)+1;}
}}
package com.tencent.morefun.naruto.plugin.pvpBattlefieldArena {public class PvpBattlefieldArenaPlugin {}}
package com.tencent.morefun.naruto.plugin.pvpBattlefield.view.mainView {import fixture.*;import flash.events.*;public class MainView extends Box {private var m_cmd:Object,m_btnEnter:Object,m_ui:Object={};public function MainView(){m_cmd={result:{status:fixture.State.mode=='world_entry_closed'?0:2,playerState:1}};m_btnEnter=State.button(content,function(e:Event):void{WorldFixture.stats.entries++;base.ApplicationData.singleton.globelInfo={sceneId:901,sceneToId:901};close();});}}}
package com.tencent.morefun.naruto.plugin.pvpBattlefieldArena.view.mainView {
 import fixture.*;import flash.events.*;
 public class MainView extends Box {
  private var m_cmd:Object,m_btnEnter:Object,m_ui:Object={};
  public function MainView(){
   var signup:Boolean=State.mode=='world_hidden_signup'||State.mode=='world_signed_signup';
   m_cmd={result:{status:signup?1:2,playerState:State.mode=='world_hidden_signup'?0:1,autoPoll:false}};
   if(State.mode=='world_stale_auto'&&!WorldFixture.stats.staleSeen){
    WorldFixture.stats.staleSeen=true;m_cmd.result={status:1,playerState:1,autoPoll:true,now:{toNumber:function():Number{return 100;}},nextOpenTime:{toNumber:function():Number{return 100;}}};
   }
   WorldFixture.stats.signups=WorldFixture.stats.autoEnter=0;
   m_ui.checkBox_auto=State.button(content,function(e:Event):void{
    if(m_cmd.result.playerState!=1)throw new Error('auto before signup');
    WorldFixture.stats.autoEnter++;
    State.later(function():void{m_ui.checkBox_auto.selected=true;m_cmd.result.autoPoll=true;m_cmd.result.status=2;m_btnEnter.enabled=true;});
   });
   m_btnEnter=State.button(content,function(e:Event):void{
    if(m_cmd.result.status==1){
     m_btnEnter.enabled=false;WorldFixture.stats.signups++;
     State.later(function():void{m_cmd.result.playerState=1;});return;
    }
    WorldFixture.stats.entries++;if(State.mode=='world_lost_entry'&&WorldFixture.stats.entries==1){close();return;}base.ApplicationData.singleton.globelInfo={sceneId:902,sceneToId:902};close();
   });
   m_btnEnter.enabled=m_cmd.result.playerState==0||m_cmd.result.status==2;
   if(signup)content.visible=false;
  }
 }
}
package pvpBattlefield.command {public class OpenPvpBattlefieldEntranceViewCmd {public function call():void{new com.tencent.morefun.naruto.plugin.pvpBattlefield.view.mainView.MainView();}}}
package pvpBattlefieldArena.command {public class OpenPvpBattlefieldArenaEntranceViewCmd {public function call():void{new com.tencent.morefun.naruto.plugin.pvpBattlefieldArena.view.mainView.MainView();}}}
package com.tencent.morefun.naruto.plugin.pvpBattlefield.command {import fixture.*;import flash.events.*;public class ProtoGetBattleRoyaleFieldInfoCmd extends EventDispatcher {public function call():void{WorldFixture.stats.queries++;GroupFixture.finish(this);}}}
package com.tencent.morefun.naruto.plugin.pvpBattlefieldArena.command {import fixture.*;import flash.events.*;public class ProtoGetBattleRoyaleFieldInfoCmd extends EventDispatcher {public function call():void{WorldFixture.stats.queries++;GroupFixture.finish(this);}}}
package user.command {import fixture.*;import flash.events.*;public class GetOtherUserInfoCommand extends EventDispatcher {public var data:Object;private var id:int;public function GetOtherUserInfoCommand(u:int,r:int,s:int){id=u;}public function call():void{WorldFixture.stats.powers++;data={battlePower:State.mode=='world_sage_unknown'?0:id==2?500:1500};GroupFixture.finish(this);}}}
package player.commands {import fixture.*;public class SelfMoveToPlayerCommand {
 private var id:int;public function SelfMoveToPlayerCommand(u:int,r:int,s:int){id=u;}
 public function call():void{
  WorldFixture.stats.chase++;WorldFixture.stats.target=id;
  if(State.mode=='world_target_busy'&&WorldFixture.stats.chase==1){
   WorldFixture.stats.firstTarget=id;
   for each(var p:Object in WorldFixture.sage.m_campPlayerLists[1])if(p.playerid.uin==id)p.isFighting=true;
   return;
  }
  var scene:int=base.ApplicationData.singleton.globelInfo.sceneId;
  if(scene==901||scene==902)State.later(function():void{Tasks.begin(scene==902?'sage_arena':'sage_field',function():void{});});
 }
}}

package fixture {public class WorldBusyRebelNpc {public var isDestroyed:Boolean=false;public function __flDailyRead():Array{return [true,false,false,true,null];}public function getCfg():Object{return {id:778,battleNpcType:7};}public function contacted():void{throw new Error('must skip fighting NPC');}}}

package fixture {public class WorldRejectRebelNpc {public var isDestroyed:Boolean=false,isInViewPoint:Boolean=true;public function getCfg():Object{return {id:779,battleNpcType:7};}public function contacted():void{Tasks.battle.dispatchEvent(new BattleEvent("fail"));}}}
