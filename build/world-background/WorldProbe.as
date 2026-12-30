package {
    import flash.display.Sprite;
    import flash.display.Loader;
    import flash.display.Bitmap;
    import flash.events.Event;
    import flash.events.IOErrorEvent;
    import flash.events.SecurityErrorEvent;
    import flash.external.ExternalInterface;
    import flash.net.URLRequest;
    import flash.net.URLLoader;
    import flash.net.URLLoaderDataFormat;
    import flash.net.registerClassAlias;
    import flash.utils.ByteArray;
    import flash.utils.Dictionary;
    public class WorldProbe extends Sprite {
        public function WorldProbe(){
            registerClassAlias("MapBgImgInfo_Class_Alias",BGRecord);
            ExternalInterface.addCallback("probeLoad",probeLoad);
            ExternalInterface.addCallback("probeBytes",probeBytes);
        }
        public function probeLoad(url:String,id:String):void {
            var loader:Loader=new Loader();
            loader.contentLoaderInfo.addEventListener(Event.COMPLETE,function(e:Event):void {
                var b:Bitmap=loader.content as Bitmap;
                if(b)ExternalInterface.call("worldProbeResult",id,{width:b.bitmapData.width,height:b.bitmapData.height,color:b.bitmapData.getPixel(100,100)});
                else ExternalInterface.call("worldProbeResult",id,{error:"not_bitmap"});
                loader.unloadAndStop(true);
            });
            var fail:Function=function(e:Event):void{ExternalInterface.call("worldProbeResult",id,{error:e.toString()});};
            loader.contentLoaderInfo.addEventListener(IOErrorEvent.IO_ERROR,fail);
            loader.contentLoaderInfo.addEventListener(SecurityErrorEvent.SECURITY_ERROR,fail);
            loader.load(new URLRequest(url));
        }
        public function probeBytes(url:String,id:String,dictionary:Boolean):void {
            var loader:URLLoader=new URLLoader();loader.dataFormat=URLLoaderDataFormat.BINARY;
            loader.addEventListener(Event.COMPLETE,function(e:Event):void {
                try {
                    var bytes:ByteArray=loader.data as ByteArray;var sum:uint=0;
                    for(var i:int=0;i<bytes.length;i++)sum=uint(sum*33+bytes[i]);
                    var result:Object={bytes:bytes.length,checksum:sum};
                    if(dictionary){
                        bytes.position=0;var object:Object=bytes.readObject();var count:int=0;
                        for(var key:Object in object)count++;
                        result.dictionary=object is Dictionary;result.entries=count;result.remaining=bytes.bytesAvailable;
                    }
                    ExternalInterface.call("worldProbeResult",id,result);
                }catch(error:Error){ExternalInterface.call("worldProbeResult",id,{error:error.toString()});}
            });
            var fail:Function=function(e:Event):void{ExternalInterface.call("worldProbeResult",id,{error:e.toString()});};
            loader.addEventListener(IOErrorEvent.IO_ERROR,fail);loader.addEventListener(SecurityErrorEvent.SECURITY_ERROR,fail);
            loader.load(new URLRequest(url));
        }
    }
    internal class BGRecord {
        public var imgX:int;
        public var imgY:int;
        public var url:String;
    }
}
