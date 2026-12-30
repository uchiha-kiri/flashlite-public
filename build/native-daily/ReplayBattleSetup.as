package flashlite.replay {
 import flash.external.ExternalInterface;
 import flash.utils.getDefinitionByName;

 public final class ReplayBattleSetup {
  private static var hasRendered:Boolean;
  private static var frameCount:uint;
  private static var frameStarted:Boolean;
  private static var tickStarted:Boolean;
  private static var phases:Object = {};

  public static function framePhase(name:String):void {
   if (hasRendered || phases[name]) return;
   phases[name] = true;
   checkpoint(name);
  }

  public static function debugFrame(index:int):void {
   if (index >= 0) framePhase("recordFrame" + index);
  }

  public static function preparePlayer(notice:Object):void {
   if (!notice || notice.baojuInfo) return;
   var type:Class = getDefinitionByName("com.tencent.morefun.naruto.plugin.motion.data.BaojuInfo") as Class;
   notice.baojuInfo = new type();
  }

  public static function renderStart():void {
   if (!frameStarted) checkpoint("renderStart");
   frameStarted = true;
  }

  public static function tickStart():void {
   if (!tickStarted) checkpoint("tickStart");
   tickStarted = true;
  }

  public static function rendered():void {
   if (frameCount == 144) return;
   ++frameCount;
   if (frameCount == 1) {
    hasRendered = true;
    if (ExternalInterface.available) ExternalInterface.call("flashliteReplayRendered");
   } else if (frameCount == 144 && ExternalInterface.available) {
    ExternalInterface.call("flashliteReplayConfirmed");
   }
  }

  public static function initialize():void {
   try {
    var app:Object = getDefinitionByName("base.ApplicationData")["singleton"];
    var plugin:Object = app.getPluginInfo(getDefinitionByName("def.PluginDef")["BATTLE"]);
    var config:Class = getDefinitionByName("user.data.NinjaLargeMmeConfig") as Class;
    config["largeMmeBin"] = plugin.resObject["flashlite.replay.largeMme"];
   } catch (error:Error) {
    report(error);
    throw error;
   }
  }

  public static function report(error:Error):void {
   if (ExternalInterface.available)
    ExternalInterface.call("flashliteReplayError", error ? error.getStackTrace() || error.toString() : "战斗组件不可用");
  }

  public static function showReplayControls():void {
   checkpoint("showReplayControls");
   try {
    var model:Class = getDefinitionByName("com.tencent.morefun.naruto.plugin.battle.replayer.ReplayModel") as Class;
    model["getInstance"]().state = model["STATE_PLAYING"];
    getDefinitionByName("com.tencent.morefun.naruto.plugin.ui.util.TimerProvider")["active"]();
    var type:Class = getDefinitionByName("com.tencent.morefun.naruto.plugin.battle.replayer.command.ShowReplayerCmd") as Class;
    var controls:Object = new type();
    controls.call();
   } catch (error:Error) {
    report(error);
   }
  }

  public static function checkpoint(name:String):void {
   if (ExternalInterface.available) ExternalInterface.call("flashliteReplayCheckpoint", name);
  }

  public static function prepareStart(command:Object):void {
   if (command && command.uiData && !command.uiData.customInfo && command.custom)
    command.uiData.customInfo = command.custom;
  }
 }
}
