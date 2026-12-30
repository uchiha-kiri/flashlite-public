package {
 import flash.display.Sprite;
 import flash.desktop.NativeApplication;
 public class EntryCheck extends Sprite {
  private static const P:String="com.tencent.morefun.naruto.plugin.";
  private static var chosen:Fight;
  private static function model(name:String):Object{return chosen;}
  private static function cls(name:String):Class{
   if(name==P+"battle.data.BattleTypeGroup"||name==P+"battle.data.BattleData"||name=="battle.def.RequestFightStartTypeDef")return FakeBattle;
   throw new Error(name);
  }
  include "../native-daily/BattleEntry.asinc"
  private static function check(ok:Boolean,label:String):void{if(!ok)throw new Error(label);}
  public function EntryCheck(){
   try {
    bindBattleEntry();
    var first:Fight=chosen=new Fight();
    bindBattleEntry();bindBattleEntry();
    first.update("beforeScene");
    check(first.calls==0,"unrelated model event");
    first.update();check(FakeBattle.auto&&first.calls==1,"mode ready before game reads it");
    first.update();check(first.calls==1,"already automatic");
    FakeBattle.auto=false;bindBattleEntry();first.update("nextRound");
    check(!FakeBattle.auto,"manual change during battle");
    first.update();check(first.calls==2&&FakeBattle.auto,"next battle resets to automatic");
    var second:Fight=chosen=new Fight();bindBattleEntry();
    FakeBattle.auto=false;first.update();check(!FakeBattle.auto,"old model detached");
    second.isFighting=false;second.update();second.isFighting=true;
    second.isWatch=true;second.update();second.isWatch=false;
    for each(var flag:String in ["isWatch","isReplay","isSharedReplaying"]){
     FakeBattle.singleton[flag]=true;second.update();FakeBattle.singleton[flag]=false;
    }
    FakeBattle.singleton.fightType=FakeBattle.FIRST_GUID_FIGHT;second.update();
    FakeBattle.singleton.fightType=1;FakeBattle.enabled=false;second.update();
    check(second.calls==0,"watch, replay, tutorial, locked mode and no battle");
    FakeBattle.enabled=true;second.update();check(second.calls==1&&FakeBattle.auto,"replacement model participates");
    chosen=null;bindBattleEntry();FakeBattle.auto=false;second.update();check(!FakeBattle.auto,"unbind on logout");
    trace("PASS battle entry");NativeApplication.nativeApplication.exit(0);
   }catch(error:Error){trace(error.getStackTrace());NativeApplication.nativeApplication.exit(1);}
  }
 }
}
import flash.events.Event;
import flash.events.EventDispatcher;
class Update extends Event {
 public var key:String;
 public function Update(name:String){super("update");key=name;}
}
class Fight extends EventDispatcher {
 public var isFighting:Boolean=true,isWatch:Boolean=false,calls:int=0;
 public function update(key:String="showFightScene"):void{dispatchEvent(new Update(key));}
 public function autoFight():void{calls++;FakeBattle.auto=true;}
}
class FakeBattle {
 public static const FIRST_GUID_FIGHT:int=99;
 public static var singleton:Object={isWatch:false,isReplay:false,isSharedReplaying:false,fightType:1};
 public static var enabled:Boolean=true,auto:Boolean=false;
 public static function isEnableAutoType(kind:int):Boolean{return enabled;}
 public static function getAutoStatus(kind:int):Boolean{return auto;}
}
