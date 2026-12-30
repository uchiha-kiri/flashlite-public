package {
 import flash.display.Sprite;
 import flash.external.ExternalInterface;
 import flash.text.TextField;
 import flashlite.aid.NinjaAidLabels;
 import flashlite.replay.ReplayCapture;
 import base.ApplicationData;

 public class ReplayFeaturesProbe extends Sprite {
  public function ReplayFeaturesProbe() {
   var card:Sprite = new Sprite();
   addChild(card);
   NinjaAidLabels.readConfig([{id:10010101,level:1},{id:10010301,level:3}]);
   NinjaAidLabels.render(card,{ninjaId:1,unlockFlag:true,propInfo:{lvl:2,nodeList:[
    {lightenFlag:true},{lightenFlag:false},{lightenFlag:true}]}});
   var label:TextField = card.getChildByName("__flAidProgress") as TextField;
   var painted:String = label ? label.text : "label missing";
   var ok:Boolean = label && painted.replace(/\r/g,"\n") == "等级 2/3\n节点 2/3" && !label.mouseEnabled;
   NinjaAidLabels.render(card,{ninjaId:1,unlockFlag:false});
   ok = ok && label.text == "";
   var battle:Object = ApplicationData.singleton.getModel(1);
   ReplayCapture.install();
   battle.send("start");
   battle.send("end"); // Abort should leave the sequence untouched.
   battle.send("start");
   battle.send("fight_over");
   battle.send("end");
   battle.send("start");
   battle.send("fight_over");
   battle.send("end");
   ExternalInterface.addCallback("flashliteAidProbe",function():* {return ok ? true : painted;});
  }
 }
}
package def {public class ModelDef {public static const BATTLE:int=1;}}
package battle.def {
 public class BattleKeyDef {
  public static const START:String="start", END:String="end", FIGHT_OVER:String="fight_over";
 }
}
package com.tencent.morefun.naruto.model.event {
 import flash.events.Event;
 public class ModelEvent extends Event {
  public static const UPDATE:String="update";
  public var key:String;
  public function ModelEvent(key:String) {super(UPDATE);this.key=key;}
 }
}
package base {
 import flash.events.EventDispatcher;
 import flash.utils.ByteArray;
 import com.tencent.morefun.naruto.model.event.ModelEvent;
 public class ApplicationData extends EventDispatcher {
  public static const singleton:ApplicationData=new ApplicationData();
  private var id:int;
  public function getModel(type:int):Object {return this;}
  public function send(key:String):void {dispatchEvent(new ModelEvent(key));}
  public function getSharedBattleData():ByteArray {
   ++id;
   var payload:ByteArray=new ByteArray();
   var state:uint=id;
   for(var i:int=0;i<100000;i++) {
    state ^= state << 13;
    state ^= state >>> 17;
    state ^= state << 5;
    payload.writeByte(state);
   }
   payload.compress();
   var record:ByteArray=new ByteArray();
   record.writeUTFBytes("Noruto");
   record.writeUTF("NarutoBeta11.40Build301");
   record.writeDouble(payload.length);
   record.writeBytes(payload);
   return record;
  }
 }
}
