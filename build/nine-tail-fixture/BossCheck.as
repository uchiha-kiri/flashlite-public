package {
 import flash.display.Sprite;
 import flash.desktop.NativeApplication;
 import flash.events.MouseEvent;
 public class BossCheck extends Sprite {
  static var m:Object={state:2,isFinish:false,todayLeftTimes:0,status:{},revivalTime:0,waitForSpecialBattle:false}, view:Object={showing:true};
  static var g:Object={sceneId:11,sceneToId:11},readInfo:Object,battle:Object;
  static var timedPreview:Boolean,timedSeen:Boolean,worldBossOwned:Boolean,expectedBattle:Boolean;
  static var bossEnterAttempts:int,battles:int,entered:Number=0,timedActionAt:Number=0,phase:String="",blocked:String,lastAction:String;
  static const WB_ENTRY:String="page",WB_REWARD:String="reward";
  static var commands:Array=[],note:String="",success:Boolean=false;
  static function cls(s:String):Class{return BossCheck;}
  public static function get singleton():Object{return {globelInfo:g};}
  public static function isWorldBoss(id:int):Boolean{return id==22;}
  static function command(s:String):void{commands.push(s);}
  static function stop(s:String,ok:Boolean=false):void{note=s;success=ok;}
  static function go(s:String):void{phase=s;entered=new Date().time;}
  static function timedPhase(s:String):void{if(phase!=s)go(s);}
  static function timedModel():Object{return m;}
  static function worldBossMap():Object{return view;}
  static function find(s:String):Object{return null;}
  static function read(o:Object):Array{return [];}
  static function boxes():Array{return [];}
  static function exposed(o:Object):Boolean{return false;}
  static function executer(o:String):Object{return null;}
  static function type(o:Object):String{return "";}
  static function click(o:Object,txt:String):Boolean{return false;}
  static function armBattle():void{} static function battleStep():void{}
  include "Production.asinc"
  static function check(ok:Boolean,label:String):void{if(!ok)throw new Error(label);}
  public function BossCheck(){
   try{
    worldBossStep();check(commands.length==1&&commands[0]=="worldBoss.command.GoIntoWorldBossMapCommand"&&!readInfo.enteredMap&&!timedSeen,"UI alone is not entry");
    worldBossStep();check(commands.length==1,"single request in retry interval");
    timedActionAt-=16000;worldBossStep();check(commands.length==2,"retry after missed entry");
    g.sceneToId=22;timedActionAt-=16000;worldBossStep();check(bossOccupied()&&!readInfo.enteredMap&&commands.length==2,"protect pending transition without double request");
    g.sceneId=22;worldBossStep();check(readInfo.enteredMap&&timedSeen&&commands.length==2&&!success,"remain inside with zero attempts");
    m.isFinish=true;worldBossStep();entered-=9000;worldBossStep();check(success&&commands[2]=="worldBoss.command.GetOutWorldBossMapCommand","only leave after game end");
    g.sceneId=g.sceneToId=11;check(!bossOccupied(),"ordinary map released");
    NativeApplication.nativeApplication.exit(0);
   }catch(e:Error){trace(e.getStackTrace());NativeApplication.nativeApplication.exit(1);}
  }
 }
}
