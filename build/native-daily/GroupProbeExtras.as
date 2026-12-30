package fixture {
 import flash.events.*;import base.ApplicationData;
 public class GroupFixture {
  public static var team:Object,stats:Object,invitation:Function,formation:int=0,done:Boolean=false;
  public static var pendingFormation:int=-1,formationReads:int=0;
  public static var studySlots:Array;
  public static function reset():void {
   team={isJoined:false,id:'',isCaptain:false,members:[]};stats={create:0,invite:0,accept:0,leave:0,formation:0,starts:0,edits:0};formation=0;done=false;
   studySlots=[{location:0,sequence:10,ninjaId:10000101},{location:4,sequence:21,ninjaId:11011821},{location:8,sequence:31,ninjaId:11014511}];
   pendingFormation=-1;formationReads=0;if(State.mode.indexOf('group_formation_')==0)formation=2;
   if(State.mode.indexOf('group_')!=0)return;
   ConnectionFixture.socket=new GroupSocket();
   ApplicationData.singleton.selfInfo={uin:100,role:1,svrId:310,name:'队长',level:100,vip:3};
   Tasks.hub={itemDatas:[{}],isDoingByActivityId:function(id:int):Boolean{return State.mode!='group_closed';}};
   if(State.mode.indexOf('group_jin')==0)join();
   if(State.mode=='group_follower'){join();team.isCaptain=false;}
   if(State.mode=='group_rebel')SealedFixture.model.npcs=[new GroupOtherNpc(),new GroupRebelNpc()];
  }
  public static function member(u:int):Object{return {uin:u,roleId:1,svrId:310,isCaptain:u==100,state:1};}
  public static function join():void {team.isJoined=true;team.id='123456789012345';team.isCaptain=true;team.members=[member(100),member(101)];}
  public static function notify(ui:Boolean=false):void {if(invitation!=null)invitation({serverMessage:{teamId:'123456789012345',captain:{uin:101,roleId:1,svrId:310},captainName:'指定队长'}});if(ui)new GroupInvite();}
  public static function changed():void {team.id='999';}
  public static function finish(cmd:EventDispatcher):void{State.later(function():void{cmd.dispatchEvent(new Event('finish'));});}
  public static function studyPackage():Array {
   return [{sequence:10,id:10000101},{sequence:21,id:11011821},{sequence:31,id:11014511},{sequence:41,id:11002261},{sequence:51,id:11006051}];
  }
  public static function studyFormation():Object {return {formationIndex:formation,arranges:studySlots.concat(),formationName:[]};}
  public static function studyEdit(op:int,seq:uint,slot:uint):Boolean {
   stats.edits++;
   if(State.mode=='group_study_stale')return true;
   for(var i:int=0;i<studySlots.length;i++)if(studySlots[i].location==slot){
    if(op!=1||studySlots[i].sequence!=seq)return false;
    studySlots.splice(i,1);return true;
   }
   if(op==0)for each(var candidate:Object in studyPackage())if(candidate.sequence==seq){studySlots.push({location:slot,sequence:seq,ninjaId:candidate.id});return true;}
   return false;
  }
  public static function rebelResponse(req:Object):Object{if(State.mode.indexOf("world_")==0)return WorldFixture.rebel(req);return {error:0,clientMessage:req,serverMessage:{protoRebelNinjaInfo:{hasRemainTime:true,remainTime:State.mode=='group_rebel'&&!done?60:0,sceneInfoList:[]}}};}
 }
}
package fixture {public class GroupOtherCfg {public var id:int=778;}}
package fixture {public class GroupOtherNpc {public function getCfg():Object{return new GroupOtherCfg();}}}
package fixture {public class GroupRebelNpc {private var isFighting:Boolean=false;public var isDestroyed:Boolean=false;public function getCfg():Object{return {id:777,battleNpcType:7};}}}
package fixture {import flash.text.TextField;import flash.events.*;import com.tencent.morefun.naruto.plugin.team.cmd.RequestRespondInviteMemberCommand;
 public class GroupInvite extends Box {
  public var subName:String='RespondInviteMemberTextBox';private var accepted:Boolean=false;
  public function GroupInvite(){
   name='TextBox';var tf:TextField=new TextField();tf.text='指定队长邀请加入队伍';content.addChild(tf);
   visible=false;
   State.later(function():void{
    var b:Object=State.button(content,function(e:Event):void{accepted=true;new RequestRespondInviteMemberCommand('123456789012345',true).call();close();});
    b.name='yesBtn';b.label='是';
   });
  }
  override public function close():void{if(!accepted)throw new Error('closing invitation rejects the invite');super.close();}
 }
}
package team.cmd {import fixture.*;import flash.events.*;public class RequestCreateTeamCommand extends EventDispatcher {
 public function RequestCreateTeamCommand(n:String,t:int,g:int){}
 public function call():void{GroupFixture.stats.create++;GroupFixture.team={isJoined:true,id:'123456789012345',isCaptain:true,members:[GroupFixture.member(100)]};GroupFixture.finish(this);}
}}
package team.cmd {import fixture.*;import flash.events.*;public class RequestInviteMemberCommand extends EventDispatcher {
 public function RequestInviteMemberCommand(u:uint,r:uint,s:uint){if(u!=101||r!=1||s!=310)throw new Error('wrong invite');}
 public function call():void{GroupFixture.stats.invite++;GroupFixture.finish(this);}
}}
package team.cmd {import fixture.*;import flash.events.*;public class RequestExitTeamCommand extends EventDispatcher {
 public function call():void{GroupFixture.stats.leave++;GroupFixture.team.isJoined=false;GroupFixture.team.members=[];GroupFixture.finish(this);}
}}
package com.tencent.morefun.naruto.plugin.team.cmd {import fixture.*;import flash.events.*;public class RequestRespondInviteMemberCommand extends EventDispatcher {
 public function RequestRespondInviteMemberCommand(id:String,accept:Boolean){if(id!='123456789012345'||!accept)throw new Error('incorrect invite response');}
 public function call():void{GroupFixture.stats.accept++;GroupFixture.join();GroupFixture.team.isCaptain=false;GroupFixture.finish(this);}
}}
package ninja.command {import fixture.*;import flash.events.*;public class RequestFormationCommand extends EventDispatcher {
 public var formation:Object;
 public function RequestFormationCommand(kind:uint){if(kind!=0)throw new Error('wrong formation kind');}
 public function call():void{if(GroupFixture.pendingFormation>=0&&++GroupFixture.formationReads>=3){GroupFixture.formation=GroupFixture.pendingFormation;GroupFixture.pendingFormation=-1;}formation=GroupFixture.studyFormation();GroupFixture.finish(this);}
}}
package ninja.command {import fixture.*;import flash.events.*;public class RequestSwitchFormationCommand extends EventDispatcher {
 public var reqIndex:int,reqType:int;
 public function call():void{if(reqType!=0)throw new Error('wrong formation type');GroupFixture.stats.formation++;
  if(State.mode=='group_formation_lag'){GroupFixture.pendingFormation=reqIndex;GroupFixture.formationReads=0;}
  else if(State.mode=='group_formation_foreign')GroupFixture.formation=1;
  else if(State.mode!='group_formation_stuck'&&(State.mode!='group_formation_retry'||GroupFixture.stats.formation>1))GroupFixture.formation=reqIndex;
  GroupFixture.finish(this);
 }
}}
package player.def {public class VipLevelDef {public static const HIGH_LEVEL_VIP:int=3;}}
package saveTheJinchuurikiCommand {import com.tencent.morefun.naruto.plugin.activity.saveTheJinchuuriki.SaveTheJinchuurikiView;public class OpenSaveTheJinchuurikiCommand {public function call():void{new SaveTheJinchuurikiView();}}}
package com.tencent.morefun.naruto.plugin.activity.saveTheJinchuuriki {public class SaveTheJinchuurikiView extends fixture.Box {}}
package com.tencent.morefun.naruto.plugin.activity.saveTheJinchuuriki {import fixture.*;import flash.events.*;public class GetSaveTheJinchuurikiInfoCommand extends EventDispatcher {
 public var saveTheJinchuurikiInfo:Object;
 public function call():void{saveTheJinchuurikiInfo={hasTotalTimes:State.mode!="group_jin_missing",totalTimes:1,hasChallengeTimes:GroupFixture.done,challengeTimes:GroupFixture.done?1:0,hasIsInFight:false,isInFight:false,errCode:0};GroupFixture.finish(this);}
}}
package battle.command {import fixture.*;import flash.events.*;public class RequestPveFightStartCommand extends EventDispatcher {
 private var practice:Boolean;
 public function RequestPveFightStartCommand(kind:int,a:int,b:int=0){
  practice=kind==23&&a==90050002;
  if(!practice&&kind!=37)throw new Error('wrong battle');
 }
 public function call():void{
  GroupFixture.stats.starts++;
  Tasks.begin(practice?'kakashi_study':'jinchuuriki',function():void{GroupFixture.done=true;});
  if(practice){
   State.later(function():void{
    Tasks.battle.type=23;Tasks.battle.id=State.mode=='group_study_wrong'?90050004:90050002;
    Tasks.battle.isFighting=true;Tasks.battle.update('start');
    dispatchEvent(new Event('finish'));
   });
  }
 }
}}
package com.tencent.morefun.naruto.plugin.battle.data {
 import fixture.*;
 public class UIData {
  public static const singleton:UIData=new UIData();
  public function get self():Object {
   var units:Array=[];
   for each(var row:Object in GroupFixture.studySlots)units.push({pos:row.location,id:State.mode=='group_study_wrong_roster'&&row.location==4?11011821:row.ninjaId,isPetNinja:false});
   return {ninjas:units};
  }
 }
}
package rebel.command {import com.tencent.morefun.naruto.plugin.activity.rebelninja.RebelNinjaEnterPanel;public class OpenRebelNinjaEnterPanelCommand {public function call():void{new RebelNinjaEnterPanel();}}}
package com.tencent.morefun.naruto.plugin.activity.rebelninja {public class RebelNinjaEnterPanel extends fixture.Box {}}
package serverProto.rebelNinja {public dynamic class ProtoGetRebelNinjaInfoRequest {}}
package serverProto.rebelNinja {public dynamic class ProtoGetRebelNinjaInfoResponse {}}

package fixture {public class GroupServerPlugin {public function get socketConnecter():Object{return ConnectionFixture.socket;}}}
package fixture {public class GroupSocket {public var connected:Boolean=true;public function addProtocolListener(id:int,fn:Function):void{GroupFixture.invitation=fn;}}}
