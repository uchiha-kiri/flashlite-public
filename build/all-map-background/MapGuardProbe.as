package fixture {
 import flash.display.Sprite;
 import flash.display.Bitmap;
 import flash.display.BitmapData;
 import flash.geom.Rectangle;
 import flash.utils.Dictionary;
 public class MapControl {
  public var mapData:Object;
  public var loads:int=0;
  private var layers:Vector.<Sprite>;
  public function MapControl(value:Vector.<Sprite>){layers=value;}
  public function setData(bg:Dictionary,mg:Dictionary,fg:Dictionary,data:Object,preview:Bitmap,mask:BitmapData):void{mapData=data;loads++;}
  public function update(view:Rectangle):void{loads++;}
  public function dispose():void{mapData=null;}
 }
}
package {
 import fixture.MapControl;
 import flash.display.Sprite;
 import flash.display.Bitmap;
 import flash.display.BitmapData;
 import flash.events.MouseEvent;
 import flash.external.ExternalInterface;
 import flash.geom.Point;
 import flash.geom.Rectangle;
 import flash.net.URLLoader;
 import flash.net.URLLoaderDataFormat;
 import flash.net.URLRequest;
 import flash.events.Event;
 import flash.events.IOErrorEvent;
 import flash.utils.ByteArray;
 import flash.utils.Dictionary;
 public class MapGuardProbe extends Sprite {
  public function MapGuardProbe(){ExternalInterface.addCallback("runMapChecks",run);ExternalInterface.addCallback("probeBytes",probeBytes);}
  public function run(patched:Boolean):Object {
   var view:Sprite=new Sprite();addChild(view);
   var ground:Sprite=new Sprite();ground.mouseEnabled=ground.mouseChildren=false;view.addChild(ground);
   var npc:Sprite=new Sprite();npc.graphics.beginFill(0xff8800);npc.graphics.drawRect(100,100,20,20);npc.graphics.endFill();view.addChild(npc);
   var layers:Vector.<Sprite>=new Vector.<Sprite>();layers.push(ground);
   var ctl:MapControl=new MapControl(layers),rows:Array=[];
   var down:int=0;view.addEventListener(MouseEvent.MOUSE_DOWN,function(e:MouseEvent):void{down++;});
   for each(var dimensions:Array in [[160,160],[240,180],[80,60]]) {
    var data:Object={mapPixelWidth:dimensions[0],mapPixelHeight:dimensions[1]};
    ctl.setData(new Dictionary(),new Dictionary(),new Dictionary(),data,new Bitmap(new BitmapData(1,1)),new BitmapData(1,1));
    ctl.update(new Rectangle(0,0,60,60));
    var bitmap:BitmapData=new BitmapData(260,200,false,0xffffff);bitmap.draw(view);
    var groundHit:Boolean=view.hitTestPoint(20,20,true);
    view.dispatchEvent(new MouseEvent(MouseEvent.MOUSE_DOWN,true,false,20,20));
    rows.push({width:dimensions[0],geometry:ctl.mapData===data,loads:ctl.loads,
     groundBlack:bitmap.getPixel(20,20)==0,groundHit:groundHit,npcVisible:bitmap.getPixel(110,110)==0xff8800,
     outsideClear:bitmap.getPixel(250,190)==0xffffff,
     passed:ctl.mapData===data&&ctl.loads==(patched?0:rows.length*2+2)&&groundHit==patched&&
      bitmap.getPixel(20,20)==(patched?0:0xffffff)&&bitmap.getPixel(110,110)==0xff8800&&bitmap.getPixel(250,190)==0xffffff});
    bitmap.dispose();ctl.dispose();
    if(view.hitTestPoint(20,20,true))return {passed:false,error:"old ground survived dispose"};
   }
   var ok:Boolean=down==3;for each(var row:Object in rows)if(!row.passed)ok=false;
   removeChild(view);return {passed:ok,rows:rows,groundEvents:down};
  }
  public function probeBytes(url:String,id:String):void {
   var loader:URLLoader=new URLLoader();loader.dataFormat=URLLoaderDataFormat.BINARY;
   loader.addEventListener(Event.COMPLETE,function(e:Event):void{var b:ByteArray=loader.data;var sum:uint=0;b.position=0;while(b.bytesAvailable)sum=sum*33+b.readUnsignedByte();ExternalInterface.call("probeResult",id,{bytes:b.length,checksum:sum});});
   loader.addEventListener(IOErrorEvent.IO_ERROR,function(e:Event):void{ExternalInterface.call("probeResult",id,{error:String(e)});});
   loader.load(new URLRequest(url));
  }
 }
}
