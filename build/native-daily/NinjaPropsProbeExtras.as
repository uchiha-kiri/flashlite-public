package fixture {
 import flash.display.MovieClip;
 import flash.events.MouseEvent;
 import flash.utils.getDefinitionByName;
 public class NinjaPropsFixture {
  private static var view:Object;
  public static function invoke(action:String):Object{
   if(action=="open"||action=="open_old"||action=="open_empty"){
    var variant:String=action=="open_old"?"ninjaPropsTraining.NinjaPropsTrainingView":"ninjaPropsTraining2.NinjaPropsTrainingView2";
    var c:Class=getDefinitionByName("com.tencent.morefun.naruto.plugin.operatingActivity.activitys."+variant) as Class;
    view=new c();view.open(action=="open_empty"?0:3);
   }else if(action=="click"){
    var button:Object=view.content.getChildByName("FlashLiteNinjaPropsAuto");
    if(!button)return false;
    button.dispatchEvent(new MouseEvent(MouseEvent.CLICK,true));return true;
   }else if(action=="ack")view.acknowledge();
   else if(action=="sweet")view.content.progress.thumb.x=80;
   else if(action=="outside")view.content.progress.thumb.x=15;
   else if(action=="practice")view.practice();
   else if(action=="close")view.close();
   return view.receipt();
  }
 }
}
package com.tencent.morefun.naruto.plugin.operatingActivity.activitys.ninjaPropsTraining2 {
 import fixture.*;
 import flash.display.MovieClip;
 import flash.events.MouseEvent;

 public class NinjaPropsTrainingView2 extends Box {
  private var _ui:MovieClip,_rsp:Object,_startBtn:MovieClip,_thumb:MovieClip;
  private var _gamying:Boolean=false,_training:Boolean=false,_pauseThumb:Boolean=false,_lockTarget:Boolean=false;
  private var attempts:int=0,misses:int=0,tips:int=0;
  public function open(count:int):void{
   _ui=content;_rsp={remainCount:count};
   _ui.progress=new MovieClip();_ui.addChild(_ui.progress);
   _ui.progress.perfect=new MovieClip();_ui.progress.addChild(_ui.progress.perfect);
   _ui.progress.perfect.graphics.beginFill(0x8a4711);
   _ui.progress.perfect.graphics.drawRect(70,0,20,12);
   _ui.progress.perfect.graphics.endFill();
   _thumb=State.button(_ui.progress);_thumb.y=6;_thumb.x=15;_ui.progress.thumb=_thumb;
   _ui.gameTips=State.button(_ui,function(e:MouseEvent):void{_ui.gameTips.visible=false;_pauseThumb=false;tips++;});
   _ui.gameTips.visible=false;
   _startBtn=State.button(_ui,function(e:MouseEvent):void{_gamying=true;_pauseThumb=true;_ui.gameTips.visible=true;});
   _ui.holemousecontent=State.button(_ui,onShot);
   refresh();
  }
  private function refresh():void {}
  private function destroy():void {}
  private function onShot(e:MouseEvent):void{
   if(_lockTarget||!_gamying||_training||_pauseThumb){misses++;return;}
   if(!_ui.progress.perfect.getBounds(_ui.progress).contains(_thumb.x,_thumb.y))misses++;
   attempts++;_lockTarget=true;_pauseThumb=true;
  }
  public function acknowledge():void{
   _lockTarget=false;_pauseThumb=false;
   _rsp.remainCount--;_gamying=_rsp.remainCount>0;
   refresh();
  }
  public function practice():void{_training=true;_gamying=true;}
  public function receipt():Object{return {attempts:attempts,misses:misses,tips:tips,remain:_rsp.remainCount,attached:!!_ui.getChildByName("FlashLiteNinjaPropsAuto")};}
  override public function close():void{destroy();super.close();}
 }
}
package com.tencent.morefun.naruto.plugin.operatingActivity.activitys.ninjaPropsTraining {
 import fixture.Box;
 import flash.display.MovieClip;
 public class NinjaPropsTrainingView extends Box {
  private var _ui:MovieClip,_rsp:Object,_startBtn:MovieClip,_thumb:MovieClip;
  private var _gamying:Boolean,_training:Boolean,_pauseThumb:Boolean,_lockTarget:Boolean;
  private function refresh():void {}
  private function destroy():void {}
 }
}
