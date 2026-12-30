package {
 import flash.display.Sprite;
 import flash.desktop.NativeApplication;
 public class RouteCheck extends Sprite {
  private static const P:String="";
  public static var user:Object={strength:90,maxStrength:250}, panel:Object, parts:Array;
  private static var phase:String,lastAction:String,message:String,groupReady:Boolean,groupFailed:Boolean;
  private static var entered:Number,groupCmd:Object,readInfo:Object={},normal:Array=[],elite:Array=[],clicks:int=0;
  private static function cls(name:String):Class{return RouteMock;}
  private static function model(name:String):Object{return {getInnerModel:function(k:int):Object{return {dungeons:k==1?normal:elite};}};}
  private static function find(name:String):Object{return panel;}
  private static function read(o:Object):Array{return parts;}
  private static function exposed(o:Object):Boolean{return true;}
  private static function go(next:String):void{phase=next;}
  private static function stop(msg:String,ok:Boolean=false):void{message=msg;phase=ok?"done":"error";}
  private static function groupRequest(cmd:Object,next:String):void{go(next);}
  private static function click(o:Object,msg:String):Boolean{clicks++;return true;}
  include "../native-daily/AwakeMaterials.asinc"
  private static function check(ok:Boolean,msg:String):void{if(!ok)throw new Error(msg);}
  private static function route(id:int,gift:int,type:int):Object{return {id:id,type:type,unlocked:type==3,bestEvaluate:3,passUpperCount:3,passCount:0,cfg:{gifts:[gift],wipeOutNeedTime:1,costHp:10,name:"fixture"}};}
  private static function ninja(id:int,gift:int,level:int):Object{return {id:id,sequence:id,hasNinja:true,level:level,levelUpgrade:1,awaken:{need_level:10,max_awake_level:22,itemInfoList:[{itemId:gift,needNum:6,hasNum:0}]}};}
  public function RouteCheck(){
   try {
    var seq:Array=[ninja(1,100,10),ninja(2,200,10),ninja(3,300,1)];
    normal=[route(11,200,1),route(12,200,1),route(13,300,1)];elite=[route(14,100,3)];elite[0].passCount=3;
    awakeStart(); awakeIndex();awakeChoose(seq);
    check(awakeRaid.id==11&&awakeRouteNinja==2,"later ninja on a cleared normal route");
    var del:Object={model:{data:{extra:{id:11}}},state:0};
    panel={close:function():void{}};parts=[{wipeoutTips:{visible:true},wipeoutBtn:{}},del,0];
    awakeStep();check(phase=="awake_roster"&&clicks==0,"empty route continues");
    while(user.strength>=60){
     awakeIndex();awakeChoose(seq);
     check(awakeRaid.id==12,"second source for same material");
     del.model.data.extra.id=12;del.state=0;parts[2]=1;
     awakeStep();check(phase=="awake_sweep","submitted single sweep");
     awakeStep();check(phase=="awake_sweep","wait for settlement");
     del.state=2;user.strength-=10;awakeStep();
    }
    check(user.strength==50&&clicks==4&&phase=="done"&&awakeRuns==4,"continue through exactly 60");
    user.strength=90;awakeStart();awakeIndex();awakeChoose([seq[0],seq[2]]);
    check(awakeRaid.id==13&&awakeRouteNinja==3,"stock materials even below awakening level");
    awakeChoose([seq[0]]);check(phase=="done"&&clicks==4,"no unrelated sweep");
    trace("PASS: later ninjas, alternate routes, 90 to 50, lower-level material and exhaustion");
    NativeApplication.nativeApplication.exit(0);
   }catch(err:Error){trace(err.getStackTrace());NativeApplication.nativeApplication.exit(1);}
  }
 }
}
dynamic class RouteMock {
 public static const NORMAL:int=1,ELITE:int=3,COMPLETE:int=2,RUNNING:int=1,DUNGEON:int=1;
 public static function get singleton():Object{return {selfInfo:RouteCheck.user};}
 public function RouteMock(...args){} public function call():void{}
}
