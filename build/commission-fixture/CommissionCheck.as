package {
 import flash.display.Sprite;
 import flash.desktop.NativeApplication;
 public class CommissionCheck extends Sprite {
  static const P:String="";
  static var entered:Number=0;
  static var groupCmd:Object,readInfo:Object={},groupReady:Boolean,groupFailed:Boolean;
  static var task:String="commission",running:Boolean=true,phase:String="commission_review",lastAction:String;
  static var note:String,ok:Boolean,sideEffects:int=0,buttonClicks:int=0,panel:Object,parts:Array;
  static function cls(n:String):Class{return FixtureClass;}
  static function model(n:String):Object{return null;}
  static function find(n:String):Object{return panel;}
  static function read(o:Object):Array{return parts;}
  static function exposed(o:Object):Boolean{return true;}
  static function click(o:Object,n:String):Boolean{buttonClicks++;return true;}
  static function groupRequest(o:Object,n:String):void{sideEffects++;groupCmd=o;groupReady=groupFailed=false;go(n);}
  static function homeNinjas():Array{return [];}
  static function homeScene():Boolean{return true;}
  static function go(n:String):void{phase=n;entered=new Date().time;}
  static function stop(s:String,b:Boolean=false):void{note=s;ok=b;}
  static function state(s:String):Object{return {};}
  static function expect(b:Boolean,s:String):void{if(!b)throw new Error(s);}
  include "../native-daily/HomeCommission.asinc"
  include "../native-daily/AwakeMaterials.asinc"
  public function CommissionCheck(){
   try{check();trace("OK");NativeApplication.nativeApplication.exit(0);}
   catch(e:Error){trace(e);NativeApplication.nativeApplication.exit(1);}
  }
  static function check():void{
   var mine:Object={name:"local",level:20,playerKey:{uin:90,svrId:3}},other:Object={name:"friend",level:90,playerKey:{uin:95,svrId:3}};
   commissionPeers={};commissionInfo={dispatchFriendInfoList:[]};commissionFriends=[other,mine];
   commissionInput("1:90:2:3");expect(commissionFriend()===mine,"opened friend first");
   commissionInfo.dispatchFriendInfoList=[{status:1,friendKey:mine.playerKey}];expect(commissionFriend()===other,"busy friend skipped");
   var u:Object=FixtureClass.singleton.selfInfo;
   u.strength=59;awakeStart();expect(ok&&sideEffects==0,"59 stops before request");
   u.strength=60;awakeStart();expect(phase=="awake_roster","60 permits check");
   var d:Object={id:3,type:1,cfg:{costHp:10},bestEvaluate:3,unlocked:true,passCount:2,passUpperCount:2};
   expect(!awakeRouteAvailable(d,true,60)&&awakeRouteAvailable(d,false,60),"elite daily quota");
   var n:Object={sequence:42,id:2,hasNinja:true,level:80,levelUpgrade:2,awaken:{need_level:60,max_awake_level:5,itemInfoList:[{itemId:1,needNum:3,hasNum:3}]}};
   awakeChoose([n]);expect(phase=="awake_upgrade","upgrade before spending");
   groupReady=true;groupCmd={errorCode:17};awakeStep();
   expect(phase=="awake_roster"&&awakeSkipped[42]&&readInfo.errorCode==17,"rejection stored");
   awakeChoose([n]);expect(ok&&awakeSkipCount==1,"no resubmission after rejection");
   awakeStart();awakeChoose([n]);entered-=13000;awakeStep();
   expect(phase=="awake_verify","timeout triggers a read, no repeat upgrade");
   groupReady=true;groupCmd={allNinjaInfo:[n]};awakeStep();
   expect(awakeSkipped[42]&&awakeUpgrades==0,"unchanged tier excluded");
   awakeStart();awakeChoose([n]);groupReady=true;groupCmd={ninja:null,errorCode:0};awakeStep();
   groupReady=true;n.levelUpgrade=3;groupCmd={allNinjaInfo:[n]};awakeStep();
   expect(awakeUpgrades==1&&readInfo.tierAfter==3,"late upgrade confirmed once");
   awakeStart();awakeChoose([n]);groupReady=true;groupFailed=true;groupCmd={};awakeStep();
   entered-=13000;awakeStep();expect(ok&&note.indexOf("无法复核")>=0,"unavailable reread hands off");
   awakeRaid=d;phase="awake_panel";panel={close:function():void{}};
   var delegate:Object={model:{data:{extra:{id:3}}},state:0};
   parts=[{wipeoutBtn:{},wipeoutTips:{visible:true}},delegate,5];awakeStep();awakeStep();
   expect(phase=="awake_sweep"&&buttonClicks==1,"submit exactly one sweep at 60");
   delegate.state=2;awakeStep();expect(awakeRuns==0,"wait for stamina receipt");
   u.strength=50;awakeStep();expect(ok&&awakeRuns==1&&note.indexOf("低于60")>=0,"stop after confirmed sweep at 50");
  }
 }
}
dynamic class FixtureClass {
 public static var singleton:Object={selfInfo:{strength:60,maxStrength:250}};
 public static const RUNNING:int=1, COMPLETE:int=2, ELITE:int=2;
 public function FixtureClass(... args){}
}
