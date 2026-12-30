package {
import flash.display.Sprite;
import flash.desktop.NativeApplication;
import flash.filesystem.*;
public class SpringTest extends Sprite {
 static const P:String="";
 static var u:Object={strength:149,maxStrength:250,level:90},bath:Object={restSec:80,isBathing:false},party:Object={isJoined:false};
 static var panel:Object,ready:Boolean=false,visible:Boolean=true,inHome:Boolean=false,opens:int=0,clicks:int=0,closed:int=0;
 static var phase:String="spring_home",lastAction:String,blocked:String,readInfo:Object,owner:Object,done:Boolean=false;
 static function cls(n:String):Object{return {singleton:{selfInfo:u},HOME:"home"};}
 static function find(n:String):Object{return panel;}
 static function model(n:String):Object{return {bathData:bath};}
 static function partyModel():Object{return party;}
 static function homeNinjas():Array{return [];}
 static function homeScene():Boolean{return inHome;}
 static function command(n:String):void{opens++;}
 static function go(s:String):void{phase=s;}
 static function stop(s:String,ok:Boolean):void{done=ok;}
 static function complete(s:String):void{closed++;done=true;}
 static function exposed(o:Object):Boolean{return visible;}
 static function assertTrue(ok:Boolean,msg:String):void{if(!ok)throw new Error(msg);}
 static function check():void{
  u.strength=150;assertTrue(springReadyResult().done,"threshold");
  u.strength=0;assertTrue(springReadyResult()==null,"zero stamina");
  u.strength=149;assertTrue(springReadyResult()==null,"below threshold");
  party.isJoined=true;assertTrue(springReadyResult().done,"in party");party.isJoined=false;
  springStep();assertTrue(opens==0,"premature open");inHome=true;springStep();springStep();assertTrue(opens==1,"double open");
  panel={AI__getInfoCommandIsFinish:function():Boolean{return ready;},AI__clickTakeBathButton:function():Boolean{clicks++;return true;}};
  springStep();assertTrue(clicks==0,"info");
  ready=true;bath.restSec=0;springStep();assertTrue(done&&clicks==0,"no time");
  done=false;bath.restSec=80;u.strength=150;springStep();assertTrue(done&&clicks==0,"threshold after arriving");
  done=false;u.strength=149;visible=false;springStep();assertTrue(clicks==0,"hidden");visible=true;
  springStep();springStep();assertTrue(clicks==1&&!done,"wait for receipt");
  bath.isBathing=true;springStep();assertTrue(done&&closed==2,"confirmed and left open");
  assertTrue(springReadyResult().info.bathing,"already bathing");
 }
 public function SpringTest(){var out:String="OK";try{check();}catch(e:Error){out=e.toString();}
 trace("SpringFixture="+out);NativeApplication.nativeApplication.exit(out=="OK"?0:1);}
  private static const SPRING_VIEW:String=P+"home.view.springbath.SpringBathView";
  private static function springReadyResult():Object {
   var u:Object=cls("base.ApplicationData")["singleton"].selfInfo;
   var strength:Number=u?Number(u.strength):NaN,cap:Number=u?Number(u.maxStrength):NaN;
   if(!isFinite(strength)||strength<0||!isFinite(cap)||cap<=0)throw new Error("未取得当前体力，未进入温泉");
   var panel:Object=find(SPRING_VIEW),home:Object=panel?model(String(cls("def.ModelDef")["HOME"])):null;
   var bathing:Boolean=panel&&home&&home.bathData&&home.bathData.isBathing;
   var reason:String=bathing?"已在泡温泉":strength>=150?"当前体力已达到150":strength>=cap?"当前体力已满":Number(u.level)<40?"温泉尚未开放，已跳过":"";
   if(!reason){var party:Object=partyModel();if(party&&party.isJoined)reason="组队中，已跳过入浴";}
   return reason?{version:1,code:"ok",task:"spring",done:true,running:false,phase:"done",info:{strength:strength,bathing:bathing},message:"日常收尾："+reason+"（当前体力 "+strength+"）"}:null;
  }
  private static function springStep():void {
   var panel:Object=find(SPRING_VIEW);
   if(!panel){
    if(phase=="spring_home"&&homeScene()&&homeNinjas()!=null){
     go("spring_panel");lastAction="打开温泉并读取剩余恢复时间";command("home.cmd.OpenSpringBathCommand");
    }
    return;
   }
   if(!panel.AI__getInfoCommandIsFinish()){blocked="waiting_spring_info";return;}
   var home:Object=model(String(cls("def.ModelDef")["HOME"])),bath:Object=home?home.bathData:null;
   if(!bath){blocked="waiting_spring_info";return;}
   var u:Object=cls("base.ApplicationData")["singleton"].selfInfo;
   readInfo={strength:u.strength,remainingSeconds:bath.restSec,bathing:bath.isBathing};
   if(bath.isBathing){stop("已确认入浴，当前体力 "+u.strength+"，剩余恢复时间 "+bath.restSec+" 秒",true);return;}
   if(phase=="spring_confirm"){blocked="waiting_spring_start_reply";return;}
   if(!exposed(panel)){blocked="waiting_spring_panel";return;}
   owner=panel;
   if(!isFinite(Number(u.strength))||u.strength<0||!(u.maxStrength>0)){stop("未取得当前体力，未发起入浴",false);return;}
   if(bath.restSec<=0){complete("温泉今日恢复时间已用完");return;}
   if(u.strength>=150||u.strength>=u.maxStrength){complete("当前体力 "+u.strength+"，无需入浴");return;}
   go("spring_confirm");lastAction="开始泡温泉，等待游戏确认";
   if(!panel.AI__clickTakeBathButton())complete("当前无法入浴，已跳过");
  }
}}
