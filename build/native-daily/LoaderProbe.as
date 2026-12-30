package {
 import flash.display.*;import flash.events.*;import flash.external.ExternalInterface;import flash.net.URLRequest;import flash.system.*;import flash.utils.*;
 public class LoaderProbe extends Sprite {
  private var loader:Loader=new Loader();
  public function LoaderProbe(){
   Security.allowDomain('game.huoying.qq.com');ExternalInterface.addCallback('loaderStatus',function():String{return 'alive';});
   loader.uncaughtErrorEvents.addEventListener('uncaughtError',report);loader.contentLoaderInfo.uncaughtErrorEvents.addEventListener('uncaughtError',report);
   loader.contentLoaderInfo.addEventListener(IOErrorEvent.IO_ERROR,report);loader.contentLoaderInfo.addEventListener(SecurityErrorEvent.SECURITY_ERROR,report);
   loader.contentLoaderInfo.addEventListener(Event.INIT,function(e:Event):void {ExternalInterface.call('fixtureError','INIT:'+getQualifiedClassName(loader.content));});
   loader.contentLoaderInfo.addEventListener(Event.COMPLETE,function(e:Event):void {ExternalInterface.call('fixtureError','COMPLETE:'+getQualifiedClassName(loader.content));for each(var n:String in ['fixture.State','fixture.Tasks','flashlite.GameTasks','flashlite.DailyBridge','DailyProbe']){try{var c:Object=loader.contentLoaderInfo.applicationDomain.getDefinition(n);ExternalInterface.call('fixtureError',n+':'+c);}catch(err:*){ExternalInterface.call('fixtureError',n+':'+err);}}});
   addChild(loader);loader.load(new URLRequest(loaderInfo.url.replace('/fixture.swf','/inner.swf')),new LoaderContext(false,ApplicationDomain.currentDomain));
  }
  private function report(e:Event):void {var error:Object='error' in e?Object(e).error:e;ExternalInterface.call('fixtureError',String(error));e.preventDefault();}
 }
}
