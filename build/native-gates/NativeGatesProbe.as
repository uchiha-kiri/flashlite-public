package com.tencent.morefun.naruto.plugin.ui.box {
 public class BoxManager {public static var showingList:Array=[];}
}
package com.tencent.morefun.naruto.plugin.ui.tips {
 public class TipsManager {
  public static var singleton:TipsManager=new TipsManager();
  public function binding(button:Object,text:String):void {button.tipText=text;}
 }
}
package com.tencent.morefun.naruto.plugin.ui.layer {
 import flash.display.DisplayObjectContainer;
 public class LayerManager {
  public static var singleton:LayerManager=new LayerManager();
  public var layers:Object={};
  public function findLayerByName(name:String):DisplayObjectContainer{return layers[name];}
 }
}
package com.tencent.morefun.naruto.plugin.exui.loading {
 import flash.display.DisplayObject;
 public class NarutoLoading {public static var currentLoadingView:DisplayObject;}
}
package fixture {
 public class PulseFault {public static var remaining:int=0;}
}
package fixture {
 public class ShowTextBoxCommand {
  public static var shown:int=0;
  public var text:String,flags:uint,modal:Boolean,data:Object,closedFun:Function;
  public function ShowTextBoxCommand(t:String,f:uint,m:Boolean,d:Object,c:Function){text=t;flags=f;modal=m;data=d;closedFun=c;}
  public function call():void{shown++;}
 }
}
package fixture {
 import flash.display.Sprite;
 import flash.display.MovieClip;
 import flash.events.MouseEvent;
 public class PracticePanel extends Sprite {
  private var ui:MovieClip=new MovieClip(),model:Object={npcHash:{},chakraInPracticePackageHash:{}};
  private var isShow:Boolean=false,practiceSending:Boolean=false,selling:Boolean=false;
  private var practiceInfoList:Array=[];
  public var summons:int=0,merges:int=0,clicked:int=0;
  private var originalButton:MovieClip,originalAutoCalls:int=0;
  private var wrongMergeDialog:Boolean=false;
  private var overlay:Sprite;
  private var testLayer:Sprite;
  private var loadingView:Sprite;
  public function PracticePanel(){
   addChild(ui);ui.graphics.beginFill(0x202020);ui.graphics.drawRect(0,0,300,200);ui.graphics.endFill();
   ui.sellNone=button(10,10);ui.sellNone.selected=false;ui.addChild(ui.sellNone);
   originalButton=button(65,160);originalButton.name='practice_btn_auto';
   originalButton.addChild(new Sprite());originalButton.tipText='自动进行查克拉修炼';
   ui.practice_btn_auto=originalButton;ui.addChild(originalButton);
   ui.practice_btn_auto.addEventListener(MouseEvent.CLICK,onPractice);
   ui.quick_merge_btn=button(240,160);ui.quick_merge_btn.enabled=true;ui.addChild(ui.quick_merge_btn);
   ui.quick_merge_btn.addEventListener(MouseEvent.CLICK,onQuickMerge);
   for(var i:int=1;i<=5;i++){
    model.npcHash[i]={state:i==3?1:0};var npc:MovieClip=new MovieClip();npc.name='practice_btn_'+i;npc.x=10+(i-1)*50;npc.y=80;
    npc.graphics.beginFill(0x0099ff);npc.graphics.drawRect(0,0,35,30);npc.graphics.endFill();
    npc.hitMc=button(0,0);npc.hitMc.alpha=0;npc.addChild(npc.hitMc);ui['practice_btn_'+i]=npc;ui.addChild(npc);
    npc.hitMc.addEventListener(MouseEvent.CLICK,onPractice);
   }
   fill(2);modalState(false);
  }
  private function button(x:int,y:int):MovieClip{var b:MovieClip=new MovieClip();b.x=x;b.y=y;b.graphics.beginFill(0x00cc66);b.graphics.drawRect(0,0,35,25);b.graphics.endFill();return b;}
  private function onPractice(e:MouseEvent):void{
   if(e.currentTarget===ui.practice_btn_auto){originalAutoCalls++;return;}
   if(!practiceSending&&!selling){summons++;practiceSending=true;clicked=int(e.currentTarget.parent.name.split('_').pop());}
  }
  private function onQuickMerge(e:MouseEvent):void{
   if(practiceSending||selling)return;
   new ShowTextBoxCommand(wrongMergeDialog?'确定购买其他物品？':'水Lv.1 将吞噬所有的查克拉，获得 410 点经验',3,true,e.currentTarget,onConfirm).call();
  }
  private function onConfirm(flag:int,data:flash.display.DisplayObject):void{if(flag==1){merges++;selling=true;}}
  public function showAt(container:Sprite):void{container.addChild(this);isShow=true;}
  public function destroy():void{isShow=false;if(parent)parent.removeChild(this);}
  private function onPracticeRsp(p:Object):void{practiceSending=false;if(!p.error){var n:int=0;for each(var s:Object in model.chakraInPracticePackageHash)n++;fill(n+1);}}
  private function onSellOrMergeRsp(p:Object):void{selling=false;if(!p.error)fill(1);}
  public function fill(n:int):void{model.chakraInPracticePackageHash={};for(var i:int=0;i<n;i++)model.chakraInPracticePackageHash[i]={hasItemInfo:true};}
  private function modalState(other:Boolean):void{
   com.tencent.morefun.naruto.plugin.ui.box.BoxManager.showingList=[{isShow:true,modal:true,content:this}];
   if(other)com.tencent.morefun.naruto.plugin.ui.box.BoxManager.showingList.push({isShow:true,modal:true,content:new Sprite()});
  }
  public function step(kind:String,value:int=0):Object{
   if(kind=='summon_reply')onPracticeRsp({error:value,errorStr:value?'fixture failure':''});
   if(kind=='merge_reply')onSellOrMergeRsp({error:value,errorStr:value?'fixture failure':''});
   if(kind=='fill')fill(value);
   if(kind=='wrong_merge_dialog')wrongMergeDialog=Boolean(value);
   if(kind=='manual_merge')ui.quick_merge_btn.dispatchEvent(new MouseEvent(MouseEvent.CLICK,true));
   if(kind=='cover'||kind=='focus_shield'){
    overlay=new Sprite();overlay.graphics.beginFill(0x333333);overlay.graphics.drawRect(0,0,320,220);overlay.graphics.endFill();parent.addChild(overlay);
    if(kind=='cover')modalState(true);
   }
   if(kind=='layer_state'){
    var layers:Object=com.tencent.morefun.naruto.plugin.ui.layer.LayerManager.singleton.layers;
    if(testLayer&&testLayer.parent)testLayer.parent.removeChild(testLayer);
    com.tencent.morefun.naruto.plugin.ui.layer.LayerManager.singleton.layers={};testLayer=null;
    if(value>0){
     testLayer=new Sprite();testLayer.name=['','TextBox','UponTextBox','fullLoading','system_error','GameTip'][value];
     testLayer.addChild(new Sprite());parent.addChild(testLayer);
     com.tencent.morefun.naruto.plugin.ui.layer.LayerManager.singleton.layers[testLayer.name]=testLayer;
    }
   }
   if(kind=='layer_hidden'&&testLayer)testLayer.visible=!Boolean(value);
   if(kind=='loading_state'){
    if(loadingView&&loadingView.parent)loadingView.parent.removeChild(loadingView);
    if(value>0){loadingView=new Sprite();parent.addChild(loadingView);}
    com.tencent.morefun.naruto.plugin.exui.loading.NarutoLoading.currentLoadingView=loadingView;
   }
   if(kind=='tooltip'){
    overlay=new Sprite();overlay.mouseEnabled=false;overlay.mouseChildren=false;
    var tip:Sprite=new Sprite();tip.graphics.beginFill(0x333333);tip.graphics.drawRect(0,0,320,220);tip.graphics.endFill();overlay.addChild(tip);parent.addChild(overlay);
   }
   if(kind=='blur')stage.dispatchEvent(new flash.events.Event(flash.events.Event.DEACTIVATE));
   if(kind=='pulse_error')fixture.PulseFault.remaining=value;
   if(kind=='modal_state')modalState(Boolean(value));
   if(kind=='uncover'){if(overlay){overlay.parent.removeChild(overlay);overlay=null;}modalState(false);}
   if(kind=='close')destroy();
   if(kind=='toggle_auto')originalButton.dispatchEvent(new MouseEvent(MouseEvent.CLICK,true));
   if(kind=='click_child')originalButton.getChildAt(0).dispatchEvent(new MouseEvent(MouseEvent.CLICK,true));
   if(kind=='auto_hidden')originalButton.visible=!Boolean(value);
   if(kind=='key_stop')stage.dispatchEvent(new flash.events.KeyboardEvent(flash.events.KeyboardEvent.KEY_DOWN,true,false,0,119));
   var nativeButton:Boolean=originalButton===ui.practice_btn_auto&&originalButton.parent===ui&&originalButton.visible&&originalButton.x===65&&originalButton.y===160&&originalButton.width===35&&originalButton.height===25;
   return {summons:summons,merges:merges,clicked:clicked,dialogs:ShowTextBoxCommand.shown,pulseFaults:fixture.PulseFault.remaining,pending:practiceSending?'summon':selling?'merge':'',nativeButton:nativeButton,overlay:numChildren!=1||ui.numChildren!=8||originalButton.numChildren!=1,originalAutoCalls:originalAutoCalls,tipText:originalButton.tipText};
  }
 }
}
package {
 import flash.display.Sprite;
 import flash.events.Event;
 import flash.external.ExternalInterface;
 import fixture.PracticePanel;
 public class NativeGatesProbe extends Sprite {
  private var panel:PracticePanel;
  public function NativeGatesProbe(){if(stage)start();else addEventListener(Event.ADDED_TO_STAGE,start);}
  private function start(e:Event=null):void{panel=new PracticePanel();panel.showAt(this);ExternalInterface.addCallback('fixtureStep',panel.step);}
 }
}
