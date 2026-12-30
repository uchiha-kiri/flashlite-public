package com.tencent.morefun.naruto.plugin.worship {public class WorshipPlugin {}}
package com.tencent.morefun.naruto.plugin.worship.view.main {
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
package com.tencent.morefun.naruto.plugin.worship.view.apply {
 import fixture.*;import flash.display.*;import flash.events.*;import com.tencent.morefun.naruto.plugin.worship.view.choose.ChooseView;
 public class ApplyView extends Box {private var m_mode:Object=WorshipFixture.model,entranceBt:MovieClip;
  public function ApplyView(){entranceBt=State.button(this,function(e:Event):void{new ChooseView();close();});}
 }
}
package com.tencent.morefun.naruto.plugin.worship.view.choose {
 import fixture.*;import flash.display.*;import flash.events.*;import com.tencent.morefun.naruto.plugin.worship.view.main.MainView;
 public class ChooseView extends Box {private var _model:Object=WorshipFixture.model,m_okbottom:MovieClip;
  public function ChooseView(){m_okbottom=State.button(this,function(e:Event):void{if(_model.chooseNinjaInfo.carry_ninja_list.length!=10)throw new Error('invalid signup');WorshipFixture.stats.signups++;_model.isSignIn=true;close();new MainView();});}
 }
}
package worship.command {import fixture.*;public class OpenWorshipApplyCommand {public function call():void{WorshipFixture.open();}}}
package com.tencent.morefun.naruto.plugin.worship.command {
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

package serverProto.guild {public class ProtoGuildTechEffectId {public static const PROTO_GUILD_TECH_EFFECT_ID_WAR_WORSHIP_REVIVE_COST:int=999;}}
