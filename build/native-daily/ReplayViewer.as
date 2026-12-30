package flashlite.replay {
 import flash.display.DisplayObject;
 import flash.events.Event;
 import flash.events.IOErrorEvent;
 import flash.events.SecurityErrorEvent;
 import flash.events.UncaughtErrorEvent;
 import flash.external.ExternalInterface;
 import flash.net.URLLoader;
 import flash.net.URLLoaderDataFormat;
 import flash.net.URLRequest;
 import flash.utils.ByteArray;
 import flash.utils.getDefinitionByName;

 public final class ReplayViewer {
  private static const ORIGIN:String = "https://res.huoying.qq.com";
  private static const MAX:uint = 16 * 1024 * 1024;
  private static var status:String = "waiting";
  private static var lastError:String = "";
  private static var command:Object;

  private static function type(name:String):Class {
   return getDefinitionByName(name) as Class;
  }

  public static function configure(config:XML):void {
   config.autorun = <autorun><plugin interface="sound.INarutoSound"/></autorun>;
   config.register = <register/>;
   config.startup = <startup/>;
  }

  public static function install(view:DisplayObject):void {
   view.loaderInfo.uncaughtErrorEvents.addEventListener(UncaughtErrorEvent.UNCAUGHT_ERROR, onGameError);
   if (ExternalInterface.available) ExternalInterface.addCallback("__flashliteReplayView", request);
  }

  private static function onGameError(event:UncaughtErrorEvent):void {
   if (status == "playing") return;
   var error:Error = event.error as Error;
   lastError = error ? error.getStackTrace() || error.toString() : String(event.error);
   if (status == "waiting") status = "error:回放组件错误 " + lastError;
  }

  private static function request():String {
   if (status == "command") {
    try {
     var manager:Object = type("com.tencent.morefun.framework.apf.core.facade.Facade")["getInstance"]().commandManager;
     var loader:Object = manager.loader;
     if (loader && loader.fails && String(loader.fails).length)
      return status + ":" + String(loader.fails).substr(0, 160);
    } catch (notLoaded:Error) {}
   }
   if (status == "starting") {
    try {
     var facade:Object = type("com.tencent.morefun.framework.apf.core.facade.Facade")["getInstance"]();
     var control:Object = facade.commandManager.retrieveExecuter("battleLogic");
     if (control && control.motionPlayer && control.motionPlayer.rendererIndex > 0) status = "playing";
    } catch (notRendering:Error) {}
    if (status == "starting" && lastError) return "starting:" + lastError;
   }
   if (status != "waiting") return status;
   try {
    var app:Object = type("base.ApplicationData")["singleton"];
    var defs:Class = type("def.PluginDef");
    var sound:Object = app.getPluginInfo(defs["SOUND"]);
    if (!sound || sound.status != 6) return "waiting";
   } catch (notReady:Error) {
    return "waiting";
   }
   try {
    status = "loading";
    var reader:URLLoader = new URLLoader();
    reader.dataFormat = URLLoaderDataFormat.BINARY;
    reader.addEventListener(Event.COMPLETE, play);
    reader.addEventListener(IOErrorEvent.IO_ERROR, loadFailed);
    reader.addEventListener(SecurityErrorEvent.SECURITY_ERROR, loadFailed);
    reader.load(new URLRequest(ORIGIN + "/__flashlite_replay/record.nbr"));
   } catch (error:Error) { status = "error:" + error.message; }
   return status;
  }

  private static function loadFailed(event:Event):void {
   status = "error:无法读取本地录像";
  }

  private static function play(event:Event):void {
   try {
    var app:Object = type("base.ApplicationData")["singleton"];
    var input:ByteArray = event.target.data as ByteArray;
    if (!input || input.length < 20 || input.length > MAX || input.readUTFBytes(6) != "Noruto") throw new Error("录像格式无效");
    var version:String = input.readUTF();
    if (version != app.globelInfo.version && version != "NONE") throw new Error("录像资源版本不匹配");
    if (input.readDouble() != input.bytesAvailable) throw new Error("录像长度无效");
    var payload:ByteArray = new ByteArray();
    input.readBytes(payload);
    payload.uncompress();
    payload.position = 0;
    var info:Object = payload.readObject();
    if (!info || !info.isSharedReplaying) throw new Error("缺少战斗信息");
    payload.position = 0;
    app.selfuin = info.uin;
    app.selfRole = info.role;
    app.selfSrv = info.srv;
    var open:Class = type("battle.command.OpenSharedBattleCommond");
    command = new open();
    command.recordData = payload;
    command.addEventListener("finish", launched);
    command.addEventListener("faild", launchFailed);
    status = "command";
    command.call();
   } catch (error:Error) { status = "error:" + error.message; }
  }

  private static function launched(event:Event):void {
   try {
    var layers:Object = type("com.tencent.morefun.naruto.plugin.ui.layer.LayerManager")["singleton"];
    var definition:Class = type("com.tencent.morefun.naruto.plugin.ui.layer.def.LayerDef");
    var loading:Object = layers.findLayerByName(definition["FULL_LOADING"]);
    if (loading) loading.visible = false;
   } catch (error:Error) {}
   status = "starting";
   command = null;
  }

  private static function launchFailed(event:Event):void {
   status = "error:游戏回放模块没有启动";
   command = null;
  }

 }
}
