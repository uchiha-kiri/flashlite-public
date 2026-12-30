package {
 import flash.display.Sprite;
 import flash.external.ExternalInterface;
 public class TreasureProbe extends Sprite {
  private static const P:String="fixture.";
  private static var current:Object={type:"treasure"}, stops:int=0, cancels:int=0;
  private static function type(ai:Object):String{return ai?P+"ai.ais.TreasureAI":"";}
  private static function read(e:Object):Array{return [current];}
  private static function cls(name:String):Class{return QueryFixture;}
  private static function command(name:String,arg:Object):void{
   if(name=="RSModel.command.AutoTreasureCommand"&&arg===false){cancels++;QueryFixture.active=false;}
   if(name==P+"ai.commands.StopAICommand"&&arg=="treasure"){stops++;current=null;}
  }
  // INSERT_CHECK
  public function TreasureProbe(){
   ExternalInterface.addCallback("treasureProbe",function(mode:String):Boolean{
    var r:Object;
    if(mode=="initial"){
     QueryFixture.reply=false;
     if(checkTreasure({},current,false).code!="activity_occupied")return false;
     QueryFixture.reply=true;QueryFixture.active=true;
     if(checkTreasure({},current,false).code!="activity_occupied")return false;
     QueryFixture.active=false;
     return checkTreasure({},current,false).code=="prepare_pending"&&stops==0&&cancels==0;
    }
    if(mode=="refresh"){
     r=checkTreasure({},current,false);
     return r.treasureStopping&&stops==1&&cancels==0&&!checkTreasure({},current,false);
    }
    current={type:"treasure"};QueryFixture.active=true;
    r=checkTreasure({},current,true);
    return r.treasureStopping&&stops==2&&cancels==1&&!checkTreasure({},current,true);
   });
  }
 }
}
package {
 import flash.events.Event;
 import flash.events.EventDispatcher;
 public class QueryFixture extends EventDispatcher {
  public static const FINISH:String="finish";
  public static var active:Boolean,reply:Boolean;
  public var isAutoTreasure:Boolean;
  public function call():void{if(reply){isAutoTreasure=active;dispatchEvent(new Event(FINISH));}}
 }
}
