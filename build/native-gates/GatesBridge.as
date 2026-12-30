package flashlite {
 import flash.display.DisplayObject;
 import flash.display.DisplayObjectContainer;
 import flash.events.Event;
 import flash.events.MouseEvent;
 import flash.events.KeyboardEvent;
 import flash.events.TimerEvent;
 import flash.external.ExternalInterface;
 import flash.system.Security;
 import flash.utils.Timer;
 import flash.utils.getDefinitionByName;
 import flash.utils.getQualifiedClassName;
 public class GatesBridge {
  private static var panel:Object, ui:Object, model:Object, readFlags:Function;
  private static var replies:int=0, errorCode:int=0, errorText:String="", epoch:int=0;
  private static var lastSerial:String="",lastResult:Object;
  private static var phase:String="init";
  private static var autoTimer:Timer,autoRunning:Boolean=false,autoCount:int=0,autoBatch:int=0;
  private static var waiting:String="",waitingReply:int=0,waitingAt:Number=0,nextAt:Number=0,lastTick:Number=0,blockedAt:Number=0,externalUntil:Number=0;
  private static var autoMessage:String="",keyStage:Object;
  private static var mergeOwner:Object,mergeConfirmations:int=0,hostPulses:int=0;
  private static var actionState:String="idle",blockedBy:String="";
  public static function init():void {
   // The page is on game.huoying.qq.com but this module comes from res.huoying.qq.com.
   // allowScriptAccess alone does not grant inbound cross-sandbox callbacks.
   if(ExternalInterface.available)try{
    Security.allowDomain("game.huoying.qq.com");
    ExternalInterface.addCallback("__flashliteGatesV1",invoke);
   }catch(e:Error){}
  }
  public static function attach(p:Object,u:Object,m:Object,flags:Function):void {
   if(panel!==p){unmount();panel=p;ui=u;model=m;readFlags=flags;panel.addEventListener(Event.REMOVED_FROM_STAGE,panelRemoved);}
   else{stopAutomatic("");ui=u;model=m;readFlags=flags;}
   epoch++;errorCode=0;errorText="";init();
  }
  public static function detach(p:Object):void {
   if(panel===p){unmount();panel=null;ui=null;model=null;readFlags=null;epoch++;}
  }
  public static function response(error:int,message:String):void {
   replies++;errorCode=error;errorText=error?String(message).substr(0,200):"";
  }
  public static function status():Object {
   var r:Object={version:1,open:false,busy:false,epoch:epoch,replies:replies,error:errorCode,errorText:errorText,occupied:0,npcs:[],autoSell:false,autoRunning:autoRunning,autoCount:autoCount,autoBatch:autoBatch,autoMessage:autoMessage,mergeConfirmations:mergeConfirmations,hostPulses:hostPulses,actionState:actionState,blockedBy:blockedBy,waiting:waiting};
   if(!panel||!ui||!model||!readFlags)return r;
   phase="read_flags";var flags:Array=readFlags();
   phase="panel_visibility";r.open=Boolean(flags[0])&&Boolean(panel.stage)&&Boolean(panel.visible);
   r.busy=Boolean(flags[1])||Boolean(flags[2])||int(flags[3])>0;
   r.sending=Boolean(flags[1]);r.selling=Boolean(flags[2]);r.queued=int(flags[3]);
   phase="auto_sell_state";r.autoSell=Boolean(ui.sellNone.selected);
   phase="npc_state";
   for(var i:int=1;i<=5;i++){var npc:Object=model.npcHash[i];if(npc&&int(npc.state)==1)r.npcs.push(i);}
   phase="inventory_state";for each(var slot:Object in model.chakraInPracticePackageHash)if(slot.hasItemInfo)r.occupied++;
   return r;
  }
  // Native automation is not an OS click. Focus shields, effects and ordinary
  // Sprites are not evidence of a modal; consult the game's UI state instead.
  private static function modalAbovePanel():Boolean {
   var manager:Class;
   try{manager=getDefinitionByName("com.tencent.morefun.naruto.plugin.ui.box.BoxManager") as Class;}catch(e:ReferenceError){blockedBy="missing_BoxManager";return true;}
   var boxes:Array=manager["showingList"] as Array;
   if(!boxes){blockedBy="missing_modal_state";return true;}
   for(var i:int=boxes.length-1;i>=0;i--){
    var box:Object=boxes[i];if(!box.isShow)continue;
    var container:DisplayObjectContainer=box as DisplayObjectContainer;
    var content:DisplayObjectContainer=box.content as DisplayObjectContainer;
    if((container&&container.contains(panel as DisplayObject))||(content&&content.contains(panel as DisplayObject)))return false;
    if(box.modal){blockedBy="modal:"+getQualifiedClassName(box);return true;}
   }
   return false;
  }
  private static function loadingActive():Boolean {
   var manager:Class;
   try{manager=getDefinitionByName("com.tencent.morefun.naruto.plugin.exui.loading.NarutoLoading") as Class;}catch(e:ReferenceError){return false;}
   // currentLoadingView is a read-only getter; unlike the other loading getters
   // it does not instantiate UI. The view may remain referenced after removal.
   var view:DisplayObject=manager["currentLoadingView"] as DisplayObject;
   if(view&&view.stage&&view.visible&&view.alpha>0){blockedBy="loading:"+getQualifiedClassName(view);return true;}
   return false;
  }
  private static function exposed(button:DisplayObject):Boolean {
   blockedBy="";
   if(!button||!button.stage||!button.visible){blockedBy="button_unavailable";return false;}
   // Transparent hit areas are normal in this game's animated NPC buttons.
   var p:DisplayObject=button.parent;
   while(p){if(!p.visible||p.alpha<=0){blockedBy="panel_hidden";return false;}p=p.parent;}
   // The game's system_error layer also contains a plain Sprite on focus loss.
   // Its name/children are NOT an error flag. Actual SysBox errors use BoxManager.
   return !modalAbovePanel()&&!loadingActive();
  }
  public static function invoke(serial:String,operation:String):Object {
   if(serial==lastSerial&&lastResult)return lastResult;
   var result:Object;
   phase="invoke_"+operation;
   if(operation=="summon"||operation=="merge"||operation=="auto_sell")externalUntil=new Date().time+1500;
   // Do not call status() again on failure: that could throw a second time and
   // hide the actual reason behind Flash's generic external-interface error.
   try{result=perform(operation);}catch(e:*){result={code:"bridge_error",phase:phase,detail:String(e).substr(0,200)};}
   lastSerial=serial;lastResult=result;return result;
  }
  private static function perform(operation:String,internal:Boolean=false):Object {
   if(operation=="stop"){stopAutomatic("已停止自动八门");return {version:1,code:"stopped"};}
   if(operation=="pulse"){if(autoRunning){hostPulses++;autoTick(null);}var pulse:Object=status();pulse.code="ok";return pulse;}
   var r:Object=status();r.code="ok";
   if(operation=="read")return r;
   if(autoRunning&&!internal){r.code="in_game_auto_running";return r;}
   if(operation=="open"){
    if(!r.open){var command:Class=getDefinitionByName("huntlife.command.OpenHuntLifeMainPanelCommand") as Class;new command().call();}
    r.code="opening";return r;
   }
   if(!r.open){r.code="panel_closed";return r;}
   if(r.busy){r.code="busy";return r;}
   if(operation=="auto_sell"){
    if(!r.autoSell){if(!exposed(ui.sellNone)){r.code="covered";return r;}ui.sellNone.selected=true;ui.sellNone.dispatchEvent(new Event(Event.CHANGE));}
    r=status();r.code=r.autoSell?"ok":"busy";return r;
   }
   var button:DisplayObject;
   if(operation=="summon"){
    if(!r.autoSell){r.code="auto_sell_off";return r;}
    if(r.occupied>=20){r.code="full";return r;}
    if(r.npcs.length!=1){r.code="npc_not_ready";return r;}
    button=ui["practice_btn_"+r.npcs[0]].hitMc;
   }else if(operation=="merge"){
    if(r.occupied<=1){r.code="nothing_to_merge";return r;}
    button=ui.quick_merge_btn;
    if(!ui.quick_merge_btn.enabled){r.code="busy";return r;}
   }else{r.code="unknown_operation";return r;}
   if(!exposed(button)){r.code="covered";return r;}
   try{if(operation=="merge")mergeOwner=panel;button.dispatchEvent(new MouseEvent(MouseEvent.CLICK,true));}
   finally{mergeOwner=null;}
   var after:Object=status();after.code=(after.busy||after.replies>r.replies)?"sent":"not_sent";
   // Unknown prompts still remain for manual review; never retry an ambiguous action.
   if(operation=="merge"&&after.code=="not_sent")after.code="merge_confirmation_or_noop";
   return after;
  }
  public static function handleMergeDialog(command:Object,owner:Object):void {
   var text:String=String(command.text);
   if(mergeOwner===owner&&owner===panel&&command.data===ui.quick_merge_btn&&uint(command.flags)==3&&command.modal===true&&
      command.closedFun is Function&&text.indexOf("将吞噬所有的查克拉")>=0&&text.indexOf("点经验")>=0){
    // BoxFlagDef.OK = 1. Invoke the game's original confirmation callback once.
    command.closedFun(1,command.data);mergeConfirmations++;return;
   }
   command.call();
  }
  private static function notifyRunning():void {
   try{if(ExternalInterface.available)ExternalInterface.call("console.log","FLASHLITE_AUTO_GATES_STATE "+(autoRunning?"1":"0"));}catch(e:*){}
  }
  private static function tip(message:String):void {
   if(!message)return;
   try{var cls:Class=getDefinitionByName("com.tencent.morefun.naruto.util.GameTip") as Class;cls["show"](message);}catch(e:*){}
   try{if(ExternalInterface.available)ExternalInterface.call("console.log","FLASHLITE_AUTO_GATES "+message);}catch(e:*){}
  }
  private static function updateAutoTip():void {
   // Keep the original button, skin, layout and hover states entirely native.
   try{
    var cls:Class=getDefinitionByName("com.tencent.morefun.naruto.plugin.ui.tips.TipsManager") as Class;
    cls["singleton"].binding(ui.practice_btn_auto,autoRunning?"自动八门进行中，再次点击或按 F8 停止":"自动进行查克拉修炼");
   }catch(e:*){}
  }
  private static function unmount():void {
   stopAutomatic("");
   if(panel)panel.removeEventListener(Event.REMOVED_FROM_STAGE,panelRemoved);
  }
  private static function panelRemoved(e:Event):void{if(e.target===panel)stopAutomatic("");}
  private static function keyPressed(e:KeyboardEvent):void{if(e.keyCode==119)stopAutomatic("F8 已停止自动八门");}
  // Called by the native practice_btn_auto branch in PracticePanel.onPractice.
  public static function toggleAutomatic(owner:Object):void {
   if(!panel||owner!==panel)return;
   if(autoRunning){stopAutomatic("已停止自动八门");return;}
   try{
    var r:Object=status();if(!r.open){tip("请先打开八门面板");return;}
    if(!exposed(ui.practice_btn_auto))return;
    if(new Date().time<externalUntil||r.busy){tip("请先停止日常助手，并等待当前八门操作结束");return;}
    autoRunning=true;autoCount=autoBatch=0;waiting="";blockedAt=0;lastTick=0;nextAt=0;autoMessage="";actionState="starting";blockedBy="";
    keyStage=panel.stage;if(keyStage)keyStage.addEventListener(KeyboardEvent.KEY_DOWN,keyPressed,false,0,true);
    if(!autoTimer){autoTimer=new Timer(50);autoTimer.addEventListener(TimerEvent.TIMER,autoTick);}
    autoTimer.start();updateAutoTip();notifyRunning();tip("自动八门已开始：消耗铜币，每19次合成；F8或再次点击按钮停止");
   }catch(err:*){stopAutomatic("自动八门启动失败："+String(err));}
  }
  private static function stopAutomatic(message:String):void {
   var was:Boolean=autoRunning;autoRunning=false;if(autoTimer)autoTimer.stop();
   if(keyStage){keyStage.removeEventListener(KeyboardEvent.KEY_DOWN,keyPressed);keyStage=null;}
   waiting="";blockedAt=0;actionState="stopped";if(message)autoMessage=message;if(was){updateAutoTip();notifyRunning();if(message)tip(message);}
  }
  private static function transient(code:String,now:Number):void {
   actionState=code;
   if(!blockedAt)blockedAt=now;
   if(now-blockedAt>35000)stopAutomatic("自动八门已停止：面板持续忙碌或被遮挡（"+code+"）");
  }
  private static function autoTick(e:TimerEvent):void {
   if(!autoRunning)return;
   // Date uses real wall time; Flash animation speed must not multiply spending.
   var now:Number=new Date().time;if(now-lastTick<45)return;lastTick=now;
   try{
    var r:Object=status();if(!r.open){stopAutomatic("");return;}
    if(waiting){
     actionState="waiting_"+waiting;
     if(r.replies>waitingReply&&r.error){stopAutomatic("自动八门已停止："+(r.errorText||r.error));return;}
     if(r.replies>waitingReply&&!r.busy){
      if(waiting=="summon"){autoCount++;autoBatch++;}else autoBatch=0;
      waiting="";blockedAt=0;
     }else{if(now-waitingAt>35000)stopAutomatic("自动八门已停止：操作返回超时，未重复发送");return;}
    }
    if(now<nextAt){actionState="interval";return;}
    if(r.busy){transient("busy",now);return;}
    if(!r.autoSell){r=perform("auto_sell",true);if(!r.autoSell){transient(r.code,now);return;}}
    var op:String=(autoBatch>=19||r.occupied>=20)?"merge":"summon",before:int=r.replies;
    var result:Object=perform(op,true);
    if(result.code=="sent"){
     actionState="sent_"+op;
     waiting=op;waitingReply=before;waitingAt=now;nextAt=now+200;blockedAt=0;
    }else if(op=="merge"&&result.code=="nothing_to_merge"){autoBatch=0;nextAt=now+200;blockedAt=0;}
    else if(result.code=="busy"||result.code=="covered"||result.code=="npc_not_ready"){transient(result.code,now);}
    else stopAutomatic("自动八门已停止，请检查弹窗："+result.code);
   }catch(err:*){stopAutomatic("自动八门接口异常（"+phase+"）："+String(err));}
  }
 }
}
