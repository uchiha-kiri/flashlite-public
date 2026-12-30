package {
    import flash.display.*;
    import flash.events.*;
    import flash.system.*;
    import flash.net.*;
    import flash.utils.ByteArray;
    public class AirFixtureEntry extends Sprite {
        private var fetch:URLLoader;
        private var module:Loader;
        private var missingEffect:Loader;
        public function AirFixtureEntry(){
            fetch=new URLLoader();fetch.dataFormat=URLLoaderDataFormat.BINARY;
            fetch.addEventListener(Event.COMPLETE,complete);
            fetch.load(new URLRequest("https://res.huoying.qq.com/NarutoBeta1.0Build1/flash/hud/HudPlugin.swf"));
        }
        private function complete(event:Event):void{
            module=new Loader();addChild(module);
            module.contentLoaderInfo.addEventListener(Event.COMPLETE,moduleReady);
            module.loadBytes(fetch.data as ByteArray,new LoaderContext(false,ApplicationDomain.currentDomain));
        }
        private function moduleReady(event:Event):void{
            if(stage.frameRate!=24)throw new Error("entry frame rate not inherited");
            stage.frameRate=19;
            if(loaderInfo.parameters.zone_id!="1")return;
            var domain:ApplicationDomain=module.contentLoaderInfo.applicationDomain;
            var facade:Class=domain.getDefinition("com.tencent.morefun.framework.apf.core.facade.Facade") as Class;
            var battle:Object=facade["getInstance"]().model.retrieveModel("battleStart");
            battle.isFighting=true;
            missingEffect=new Loader();
            missingEffect.load(new URLRequest("app:/missing-fixture-effect.swf?private=fixture"));
        }
    }
}
