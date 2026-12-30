package fixture {
 import flash.events.*;
 import com.tencent.morefun.naruto.plugin.worship2.view.main.MainView;
 import com.tencent.morefun.naruto.plugin.worship2.view.apply.ApplyView;
 import com.tencent.morefun.naruto.plugin.ui.box.BoxManager;
 import com.tencent.morefun.naruto.plugin.crew.module.bag.gift.CommGiftView;
 public class WorshipFixture {
  public static var model:Object,stats:Object,medicine:int,late:Function,field:Boolean=false,discount:Boolean=false;
  public static function reset():void {
   field=State.mode.indexOf('worship_field_')==0;if(field)State.mode=State.mode.replace('worship_field_','worship_');discount=State.mode=='worship_discount';
   stats={matches:0,cancels:0,revives:0,arranges:[],signups:0,ended:0,queries:0};medicine=80;late=null;
   var ninjas:Array=[];for(var i:int=0;i<(State.mode=="worship_three"?14:10);i++)ninjas.push({sequence:i,level:100-i,detail:{life:100},cfg:{name:'忍者'+i,ninjaSeries:i,occupyWidth:1,occupyHeight:1},expeditionHasFight:false,isPackage:false});
   model={isSignIn:State.mode!='worship_signup',isWorshipTime:State.mode!='worship_closed',isFightTime:true,isCanEnter:true,chooseNinjaNum:10,reviveTimes:0,maxRevive:2,
    rewardInfo:{isComplete:State.mode=='worship_done',winBattle4:{current:0,total:5},finishedBattle:{current:0,total:3},killedNinja:{current:0,total:4}},
    packageNinjas:ninjas,formationNinjas:ninjas,formation:{arranges:[{sequence:0,location:0},{sequence:1,location:3},{sequence:2,location:6},{sequence:3,location:1}]},
    teamModel:{isJoined:State.mode=='worship_team'},taskModel:{isEscorting:false},enableFightNinjaNum:10,hasMajorNinja:true,
    chooseNinjaInfo:{carry_ninja_list:ninjas.slice(0,4),reserve_ninja_list:ninjas,max_ninja_count:10},
    checkNinjaSeries:function(n:Object):Boolean{for each(var c:Object in model.chooseNinjaInfo.carry_ninja_list)if(c.sequence==n.sequence)return true;return false;},
    addCarryNinja:function(n:Object):void{model.chooseNinjaInfo.carry_ninja_list.push(n);}};
   if(State.mode=='worship_discount'||State.mode=='worship_revive'||State.mode=='worship_poor'||State.mode=='worship_revive_rejected'||State.mode=='worship_revive_stale')ninjas[1].detail.life=0;
   if(State.mode=='worship_poor')medicine=39;
   if(State.mode=='worship_missing')model.packageNinjas=ninjas.slice(0,3);
   if(State.mode=='worship_large')ninjas[1].cfg.occupyHeight=3;
   if(State.mode.indexOf('worship_fallback_')==0){
    model.reviveTimes=model.maxRevive;medicine=0;var alive:int=int(State.mode.substr(17));
    for each(var f:Object in ninjas)f.detail.life=(f.sequence==0||f.sequence>=4&&f.sequence<alive+3)?100:0;
    if(State.mode=='worship_fallback_deadmain'){for each(f in ninjas)f.detail.life=f.sequence>=4&&f.sequence<=7?100:0;}
    model.enableFightNinjaNum=0;for each(f in ninjas)if(f.detail.life>0)model.enableFightNinjaNum++;
   }
   if(State.mode=='worship_exhausted'){for each(var n:Object in ninjas)n.detail.life=0;model.enableFightNinjaNum=0;}
   if(State.mode=='worship_three'){model.maxRevive=9;medicine=500;model.enableFightNinjaNum=14;stats.lineups=[];stats.reviveHistory=[];}
  }
  public static function show(view:String):void {var c:Class=flash.utils.getDefinitionByName('com.tencent.morefun.naruto.plugin.'+(field?'worship':'worship2')+'.view.'+view) as Class;new c();}
  public static function open():void {if(State.mode=='worship_signup'||State.mode=='worship_closed')show('apply.ApplyView');else show('main.MainView');}
  public static function finish():void {
   if(State.mode=='worship_three'){
    var fought:Array=[];
    for each(var a:Object in model.formation.arranges){
     fought.push(a.sequence);model.packageNinjas[a.sequence].detail.life=0;
    }
    stats.lineups.push(fought);stats.reviveHistory.push(model.reviveTimes);
    model.enableFightNinjaNum=0;
    for each(var n:Object in model.packageNinjas)if(n.detail.life>0)model.enableFightNinjaNum++;
    if(stats.lineups.length<6){show('main.MainView');return;}
   }
   model.rewardInfo.isComplete=true;model.rewardInfo.winBattle4.current=5;model.rewardInfo.finishedBattle.current=3;model.rewardInfo.killedNinja.current=4;
   show('main.MainView');
  }
  public static function refresh():void {stats.queries++;model.formation={arranges:model.formation.arranges.concat()};}
  public static function end(panel:Object):void {
   var text:String=model.enableFightNinjaNum==0?'本次斗祭竞技场中你的忍者已全部战败，无法继续战斗。':'恭喜你完成了本次斗祭竞技场。';
   if(field)text=model.enableFightNinjaNum==0?'本次斗祭战场中你的忍者已全部战败，无法继续战斗。已经达成的奖励会在战场结束后以邮件形式发送至邮箱，期待下次斗祭战场中你的活跃。':'恭喜你完成了本次斗祭战场，所有已达成的挑战奖励会在战场结束时以邮件形式发送至邮箱，期待下次斗祭战场中你的活跃。';
   new WorshipNotice(text,function():void{stats.ended++;panel.close();if(!field)new CommGiftView();});
  }
 }
 public class WorshipNotice extends Box {
  public function WorshipNotice(text:String,fn:Function){var t:flash.text.TextField=new flash.text.TextField();t.text=text;content.addChild(t);var b:flash.display.MovieClip=State.button(content,function(e:Event):void{close();fn();});b.label='确定';}
 }
 public class WorshipCommand extends EventDispatcher {public var errorCode:int=0,ecode:int=0;public function reply(failed:Boolean=false):void {dispatchEvent(new Event(failed?'faild':'finish'));}}
 public class WorshipPK extends WorshipCommand {public var m_returnStatus:int=0;}
}
package com.tencent.morefun.naruto.plugin.worship2 {public class Worship2Plugin {}}
package com.tencent.morefun.naruto.plugin.worship2.view.main {
 import fixture.*;import flash.display.*;import flash.events.*;
 public class MainView extends Box {
  private var m_model:Object=WorshipFixture.model,m_pkBtn:MovieClip,m_timerCancleBTN:MovieClip,m_pkcommand:Object,m_inited:Boolean=true;
  public function MainView(){
   m_pkBtn=State.button(this,match);m_timerCancleBTN=State.button(this,cancel);m_timerCancleBTN.visible=false;
   if(m_model.rewardInfo.isComplete||m_model.enableFightNinjaNum==0)State.later(function():void{WorshipFixture.end(thisPanel);});
   var thisPanel:Object=this;
  }
  public function setupFormation():void {State.later(function():void{WorshipFixture.refresh();});}
  private function match(e:Event):void {
   var arr:Array=m_model.formation.arranges;WorshipFixture.stats.lineup=arr.concat();
   if(arr.length!=Math.min(4,m_model.enableFightNinjaNum))throw new Error('remaining living ninja not fully deployed');
   for each(var a:Object in arr)for each(var n:Object in m_model.packageNinjas)if(a.sequence==n.sequence&&n.detail.life<=0)throw new Error('dead ninja deployed');
   WorshipFixture.stats.matches++;m_pkcommand={m_returnStatus:State.mode=='worship_match_failed'?0:1};
   if(State.mode=='worship_match_failed')return;
   if(State.mode=='worship_pending'){
    m_pkcommand=new WorshipPK();m_pkBtn.mouseEnabled=false;m_timerCancleBTN.enabled=false;
    State.later(function():void{m_pkcommand.m_returnStatus=1;m_pkBtn.visible=false;m_timerCancleBTN.visible=true;m_timerCancleBTN.enabled=true;m_pkcommand.reply();});return;
   }
   m_pkBtn.visible=false;m_timerCancleBTN.visible=true;
   if(State.mode=='worship_wait')return;
   Tasks.begin('worship',WorshipFixture.finish);
  }
  private function cancel(e:Event):void {WorshipFixture.stats.cancels++;m_pkcommand.m_returnStatus=0;m_pkBtn.visible=true;m_timerCancleBTN.visible=false;}
 }
}
package com.tencent.morefun.naruto.plugin.worship2.view.apply {
 import fixture.*;import flash.display.*;import flash.events.*;import com.tencent.morefun.naruto.plugin.worship2.view.choose.ChooseView;
 public class ApplyView extends Box {private var m_mode:Object=WorshipFixture.model,entranceBt:MovieClip;
  public function ApplyView(){entranceBt=State.button(this,function(e:Event):void{new ChooseView();close();});}
 }
}
package com.tencent.morefun.naruto.plugin.worship2.view.choose {
 import fixture.*;import flash.display.*;import flash.events.*;import com.tencent.morefun.naruto.plugin.worship2.view.main.MainView;
 public class ChooseView extends Box {private var _model:Object=WorshipFixture.model,m_okbottom:MovieClip;
  public function ChooseView(){m_okbottom=State.button(this,function(e:Event):void{if(_model.chooseNinjaInfo.carry_ninja_list.length!=10)throw new Error('invalid signup');WorshipFixture.stats.signups++;_model.isSignIn=true;close();new MainView();});}
 }
}
package worship2.command {import fixture.*;public class OpenWorship2ApplyCommand {public function call():void{WorshipFixture.open();}}}
package com.tencent.morefun.naruto.plugin.worship2.command {
 import fixture.*;
 public class UpdateWorshipFormationInfoCommand extends WorshipCommand {public function call():void{var me:UpdateWorshipFormationInfoCommand=this;State.later(function():void{WorshipFixture.refresh();me.reply();});}}
 public class ReLeftCommand extends WorshipCommand {
  public var ninja:Object;
  public function call():void{var me:ReLeftCommand=this;WorshipFixture.stats.revives++;
   State.later(function():void{if(State.mode=='worship_revive_rejected'){me.reply(true);return;}
    if(State.mode!='worship_revive_stale'){ninja.detail.life=100;WorshipFixture.model.reviveTimes++;WorshipFixture.medicine-=WorshipFixture.field&&!WorshipFixture.discount?50:40;}me.reply();});
  }
 }
}
package ninja.command {
 import fixture.*;
 public class OperateFormationCommand extends WorshipCommand {
  private var op:int,seq:uint,slot:uint,ft:uint;
  public var respondNeedRefreshNinjaPackage:Boolean;
  public function OperateFormationCommand(o:uint,s:uint,l:uint,f:uint){op=o;seq=s;slot=l;ft=f;if(f!=0&&f!=4&&f!=(WorshipFixture.field?22:23))throw new Error('wrong formation type');}
  public function call():void{var me:OperateFormationCommand=this;if(ft==0){State.later(function():void{me.reply(!GroupFixture.studyEdit(op,seq,slot));});return;}if(ft==4){ArenaFixture.arrange(op,seq,slot,this);return;}WorshipFixture.stats.arranges.push([op,seq,slot]);
   var fn:Function=function():void{
    if(State.mode=='worship_arrange_rejected'){me.reply(true);return;}
    if(State.mode!='worship_arrange_stale'){
     var list:Array=[];for each(var a:Object in WorshipFixture.model.formation.arranges)if(a.sequence!=seq)list.push(a);
     if(op==0)list.push({sequence:seq,location:slot});WorshipFixture.model.formation={arranges:list};
    }me.reply();
   };
   if(State.mode=='worship_late'){WorshipFixture.late=fn;return;}State.later(fn);
  }
 }
}
package serverProto.formation {public class FormationType {public static const FORMATION_TYPE_MINECRAFT_1:int=20,FORMATION_TYPE_MINECRAFT_2:int=21,FORMATION_TYPE_MINECRAFT_3:int=22,FORMATION_TYPE_MINECRAFT_4:int=23;public static const SINGLE_ARENA_INFERIOR:int=4;public static const FORMATION_TYPE_WARWORSHIP2:int=23;public static const FORMATION_TYPE_WARWORSHIP:int=22;}}
