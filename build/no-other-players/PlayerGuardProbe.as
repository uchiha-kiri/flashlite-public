package base {
 public class ApplicationData {
  public static var singleton:ApplicationData=new ApplicationData();
  public var selfuin:uint=1,selfRole:uint=1,selfSrv:uint=1;
  public var globelInfo:Object={sceneId:1,sceneToId:0};
 }
}
package world {
 public class SceneConfig {
  public static function isSceneType(id:int,type:int):Boolean{return id==type;}
 }
}
package fixture {
 import flash.display.Sprite;
 public class Actor extends Sprite {
  public var loads:int=0;
  public var data:Object;
  public function Actor(d:Object){data=d;}
  public function getData():Object{return data;}
  public function initUI():void{loads++;}
  public function effect():void{loads++;}
 }
}
package {
 import flash.display.Sprite;
 import flash.external.ExternalInterface;
 import flash.net.URLLoader;
 import flash.net.URLLoaderDataFormat;
 import flash.net.URLRequest;
 import flash.events.Event;
 import flash.events.IOErrorEvent;
 import flash.utils.ByteArray;
 import base.ApplicationData;
 import fixture.Actor;
 public class PlayerGuardProbe extends Sprite {
  public function PlayerGuardProbe(){ExternalInterface.addCallback("runGuardChecks",run);ExternalInterface.addCallback("probeBytes",probeBytes);}
  private function key(u:uint,r:uint,s:uint):Object {
   return {uin:u,role:r,svrId:s,equeal:function(a:uint,b:uint,c:uint):Boolean{return u==a&&r==b&&s==c;}};
  }
  public function run(patched:Boolean):Object {
   var rows:Array=[],spec:Array=[
    ["self",1,0,1,1,1,false],["other",1,0,2,1,1,true],
    ["same_uin_different_role",1,0,1,2,1,true],["same_uin_different_server",1,0,1,1,2,true],
    ["owned_follower_or_npc_key",1,0,0,0,0,false],["indoor",3,0,2,1,1,true],
    ["pvp_unchanged",7,0,2,1,1,false],["dungeon_unchanged",2,0,2,1,1,false],
    ["scene_transition_to_indoor",7,3,2,1,1,true],["scene_transition_to_pvp",1,7,2,1,1,false],
    ["scene_zero",0,0,2,1,1,false],["null_data",1,0,-1,1,1,false]
   ];
   for each(var t:Array in spec){
    ApplicationData.singleton.globelInfo={sceneId:t[1],sceneToId:t[2]};
    var a:Actor=new Actor(t[3]<0?null:key(t[3],t[4],t[5]));
    var expected:Boolean=patched&&t[6];
    a.initUI();a.effect();a.initUI();a.effect();
    rows.push({id:t[0],loads:a.loads,visible:a.visible,passed:a.loads==(expected?0:4)&&a.visible==!expected&&a.mouseEnabled==!expected&&a.mouseChildren==!expected});
   }
   var ok:Boolean=true;for each(var row:Object in rows)if(!row.passed)ok=false;
   return {passed:ok,rows:rows};
  }
  public function probeBytes(url:String,id:String):void {
   var l:URLLoader=new URLLoader();l.dataFormat=URLLoaderDataFormat.BINARY;
   l.addEventListener(Event.COMPLETE,function(e:Event):void{var b:ByteArray=l.data;var sum:uint=0;b.position=0;while(b.bytesAvailable)sum=sum*33+b.readUnsignedByte();ExternalInterface.call("probeResult",id,{bytes:b.length,checksum:sum});});
   l.addEventListener(IOErrorEvent.IO_ERROR,function(e:Event):void{ExternalInterface.call("probeResult",id,{error:String(e)});});
   l.load(new URLRequest(url));
  }
 }
}
