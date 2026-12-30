package {
 import flash.display.Sprite;
 import flash.desktop.NativeApplication;
 import flash.events.Event;
 public class QuotaCheck extends Sprite {
  private static var partyPhase:String,partyAt:Number,running:Boolean,partyCmd:Object;
  private static const OPEN:Object={team:"open"}, PANELS:Object={team:"panel"};
  private static var current:QModel,hub:Object,opens:int,opened:Boolean;
  private static function find(k:String):Object {
   return opened?{close:function():void{opened=false;}}:null;
  }
  private static function model(k:String):Object{return k=="dungeonTeam"?current:hub;}
  private static function cls(k:String):Class{return QDefs;}
  private static function command(k:String):void{opens++;opened=true;}
  include "../native-daily/TeamQuota.asinc"
  private static function expect(ok:Boolean,msg:String):void{if(!ok)throw new Error(msg);}
  public function QuotaCheck(){
   try{check();trace("team quota OK");NativeApplication.nativeApplication.exit(0);}
   catch(e:Error){trace(e);NativeApplication.nativeApplication.exit(1);}
  }
  private static function check():void {
   var s:Object={fighting:false};
   hub={itemDatas:[1],isDoingByActivityId:function(i:int):Boolean{return true;}};
   expect(queryTeamQuota(true,s).running&&opens==1,"cold starts through game UI");
   expect(queryTeamQuota(false,s).running&&opens==1,"no repeated warmup");
   current=new QModel();current.todayRemains=0;current.weekRemains=0;
   expect(queryTeamQuota(false,s).running&&opens==2,"subscribe and request fresh counters");
   current.dispatchEvent(new QEvent("key_today_remains"));
   expect(queryTeamQuota(false,s).running,"ignore partial update and stale zeros");
   current.todayRemains=2;current.weekRemains=4;current.dispatchEvent(new QEvent("key_infos"));
   var got:Object=queryTeamQuota(false,s);
   expect(got.done&&got.info.daily==2&&got.info.weekly==4&&!opened,"full reply recorded and owned panel closed");
   opened=true;queryTeamQuota(true,s);current.weekRemains=0;current.dispatchEvent(new QEvent("key_infos"));
   got=queryTeamQuota(false,s);expect(got.done&&got.info.weekly==0&&opened,"real zero quota and preserved existing panel");
   queryTeamQuota(true,s);partyAt-=31000;
   var timed:Boolean=false;try{queryTeamQuota(false,s);}catch(expected:Error){timed=true;}
   expect(timed&&!current.hasEventListener("update"),"timeout leaves no listener");
   hub.isDoingByActivityId=function(i:int):Boolean{return false;};
   expect(queryTeamQuota(true,s).info.teamClosed,"closed activity");
  }
 }
}
import flash.events.*;
class QModel extends EventDispatcher {public var todayRemains:int,weekRemains:int;}
class QEvent extends Event {public var key:String; public function QEvent(k:String){super("update");key=k;}}
class QDefs {public static const TEAM_DUNGEON:int=1;}
