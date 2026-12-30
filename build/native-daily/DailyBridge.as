package flashlite {
 import flash.display.DisplayObject;
 import flash.display.DisplayObjectContainer;
 import flash.events.Event;
 import flash.events.MouseEvent;
 import flash.external.ExternalInterface;
 import flash.system.Security;
 import flash.text.TextField;
 import flash.utils.getDefinitionByName;
 import flash.utils.getQualifiedClassName;
 public class DailyBridge {
  private static const P:String="com.tencent.morefun.naruto.plugin.";
  private static const EXAM:String=P+"exam.view.ExamPanel",TEAM:String=P+"exam.view.TeamExamPanel";
  private static const IDOL:String=P+"idol.view.IdolMainView",SHOP:String=P+"universeFuzion.bet.view.BetShopView";
  private static const WIPE:String=P+"dungeon.view.wipeout.UniversalWipeoutWindow",TEAM_REWARD:String=P+"dungeon.view.wipeout.TeamExamWipeoutWindow";
  private static const REWARD:String=P+"dungeon.view.reward.SimpleDungeonRewardsWindow",RADIUS:String=P+"idol.view.RadiusCheckDialog";
  private static const MARKET:String=P+"rankingstore.view.BlackMarketStorePanel";
  private static const TRAVEL:String=P+"rankingstore.view.XingJiaoStorePanel";
  private static var task:String="",phase:String="idle",message:String="",lastAction:String="",block:String="";
  private static var running:Boolean=false,done:Boolean=false,started:Number=0,phaseAt:Number=0,lastStep:Number=0;
  private static var owner:Object,other:Object,confirmation:Object,potion:Object;
  private static var idx:int=0,perTrial:int=0,sweeps:int=0,skips:int=0,beforeCount:int=0,beforeReset:int=0,potionId:int=0;
  private static var illusionNotes:Array=[],illusionPending:Boolean=false;
  private static var resetSent:Boolean=false,teamAcknowledged:Boolean=false,sweepStarted:Boolean=false;
  private static var lastSerial:String="",lastResult:Object;
  private static var marketSeen:Object={},marketIndex:int=-1,marketItem:int=0,marketPrice:int=0;
  private static var marketBasePrice:int=0,marketDiscount:int=0;
  private static var marketQuantity:int=0,marketCurrency:int=0,marketCopper:Boolean=false,copperBuys:int=0,potionBuys:int=0;
  private static function shopType():int{return task=="traveling"?10:3;}
  private static function shopLabel():String{return task=="traveling"?"行脚商人":"黑市商人";}
  public static function init():void {
   GameTasks.installArenaButton();
   try{if(ExternalInterface.available)ExternalInterface.addCallback("__flashliteArenaFirstV1",GameTasks.firstPulse);}catch(noPulse:*){}
   TaskGift.install();
   try{GamePlus.install();}catch(plusError:*){}
   if(ExternalInterface.available)try{Security.allowDomain("game.huoying.qq.com");ExternalInterface.addCallback("__flashliteDailyV1",invoke);ExternalInterface.addCallback("__flashliteConnectionV1",connection);ExternalInterface.addCallback("__flashliteTaskBoardV1",GameTasks.updateTaskBoard);ExternalInterface.addCallback("__flashliteHubProgressV1",GameTasks.dailyHubProgress);ExternalInterface.addCallback("__flashliteResetProgressV1",GameTasks.resetProgressCache);ExternalInterface.addCallback("__flashliteObserveDailyV1",observeDaily);}catch(e:*){}
  }
  private static function observeDaily(day:int):String {
   if(running||ResourceTasks.isRunning)return "";
   return GameTasks.observeDaily(day);
  }
  // Only the AS button can start a rotation. No corresponding ExternalInterface action.
  public static function startArenaFirst():Object {
   if(isBusy()||TaskGift.state().running)return {code:"already_running",message:"有其他任务在运行，请稍后再试"};
   ResourceTasks.active=false;
   return GameTasks.invoke("begin_arena_first");
  }
  public static function isBusy():Boolean{return GameTasks.collectionBusy()||running||(GameTasks.active&&GameTasks.invoke("read").running)||(ResourceTasks.active&&ResourceTasks.invoke("read").running);}
  public static function collectionAllowed():Boolean{
   return !running&&!TaskGift.state().running&&!(ResourceTasks.active&&ResourceTasks.invoke("read").running)&&connection()<2&&!existingExamSweep();
  }
  public static function connectionBoxSignal(b:Object):int {
   if(!b||!b.isShow)return 0;
   if(b.name=="sys.serverDown"||b.name=="BugReportView")return 3;
   if(type(b)!=P+"ui.box.SysBox")return 0;
   var c:DisplayObjectContainer=b.content as DisplayObjectContainer,body:String="";
   if(!c)return b.name=="sys.relogin"?3:0;
   for(var i:int=0;i<c.numChildren;i++)if(c.getChildAt(i) is TextField)body+=TextField(c.getChildAt(i)).text;
   body=body.replace(/\s/g,"");
   // SocketServer.timeout creates an unnamed SysBox with this exact message.
   // Do not require sys.relogin, and do not rely on socket.connected: it can
   // remain true while the protocol session is no longer usable.
   if(body=="您的数据与服务器数据不能及时同步，通常是因为您的网络状况不佳导致，请重新登录游戏")return 2;
   if(b.name=="sys.relogin")return body=="你已掉线，请重新登录游戏"?2:3;
   return 0;
  }
  // Read only. No task heartbeat, click, socket write or login redirect.
  // NarutoServer.onClose and Startup.LogicExecuter use this exact named SysBox.
  public static function connection():int {
   try {
    var offline:Boolean=false;
    for each(var b:Object in boxes()){
     var signal:int=connectionBoxSignal(b);
     if(signal==3)return 3;
     if(signal==2)offline=true;
    }
    if(offline)return 2;
    var facade:Class=getDefinitionByName("com.tencent.morefun.framework.apf.core.facade.Facade") as Class;
    var server:Object=facade["getInstance"]().retrievePlugin("server.INarutoServer");
    if(server&&server.socketConnecter&&server.socketConnecter.connected===true)return 1;
   }catch(e:*){}
   // Missing modules, a loading screen or a socket transition are not proof of a disconnect.
   return 0;
  }
  private static function type(o:Object):String{return o?getQualifiedClassName(o).replace("::","."):"";}
  private static function boxes():Array {
   var c:Class=getDefinitionByName(P+"ui.box.BoxManager") as Class;
   var list:Array=c["showingList"] as Array;if(!list)throw new Error("missing_modal_state");return list;
  }
  private static function find(name:String):Object {
   var result:Object;for each(var b:Object in boxes())if(b.isShow&&type(b)==name){if(result&&b!==result)throw new Error("ambiguous_panel:"+name);result=b;}return result;
  }
  private static function read(o:Object):Array {
   if(!o||!("__flDailyRead" in o))throw new Error("module_not_patched:"+type(o));return o.__flDailyRead();
  }
  private static function loading():Boolean {
   try{var c:Class=getDefinitionByName(P+"exui.loading.NarutoLoading") as Class;var v:DisplayObject=c["currentLoadingView"] as DisplayObject;return Boolean(v&&v.stage&&v.visible&&v.alpha>0);}catch(e:ReferenceError){return false;}
  }
  // Ordinary display layers (including the focus-loss Sprite) are not modals.
  private static function exposed(o:Object):Boolean {
   block="";if(loading()){block="loading";return false;}
   var d:DisplayObject=o as DisplayObject;if(!d||!d.stage||!d.visible){block="panel_unavailable";return false;}
   for(var p:DisplayObject=d;p;p=p.parent)if(!p.visible||p.alpha<=0){block="panel_hidden";return false;}
   var a:Array=boxes();for(var i:int=a.length-1;i>=0;i--){var b:Object=a[i];if(!b.isShow)continue;var content:DisplayObjectContainer=b.content as DisplayObjectContainer;var container:DisplayObjectContainer=b as DisplayObjectContainer;
    if(b===o||(container&&container.contains(d))||(content&&content.contains(d)))return true;
    if(b.modal){block="modal:"+type(b);return false;}
   }return true;
  }
  private static function go(next:String):void {phase=next;phaseAt=new Date().time;block="";}
  // ExamPanel and TeamExamPanel ignore tab clicks while their 0.5 s tween
  // is active. Visibility alone is insufficient: both panels coexist then.
  private static function examReady(p:Object):Boolean {
   if(!p){block="waiting_exam_panel";return false;}
   var a:Array=read(p),tween:Object=type(p)==EXAM?a[4]:a[2];
   if(tween&&tween.active){block="waiting_exam_transition";return false;}
   if(!exposed(p))return false;
   if(type(p)==EXAM?!a[1]:(!a[1]||!a[1].teamExamInfo)){block="waiting_exam_data";return false;}
   return true;
  }
  private static function log(s:String):void {lastAction=s;try{ExternalInterface.call("console.log","FLASHLITE_NATIVE_DAILY "+task+" "+phase+" "+s);}catch(e:*){}}
  private static function click(o:Object,label:String):Boolean {
   if(!exposed(o))return false;if("enabled" in o&&!o.enabled){block="button_disabled:"+label;return false;}
   log(label);o.dispatchEvent(new MouseEvent(MouseEvent.CLICK,true));return true;
  }
  private static function stop(text:String,success:Boolean=false):void {running=false;done=success;message=text;phase=success?"done":"stopped";owner=other=confirmation=potion=null;log(text);}
  private static function closeDone(text:String):void {if(owner&&exposed(owner)){owner.close();stop(text,true);}}
  private static function openCommand(name:String,arg:Object=null):void {var stage:String="definition";try{var c:Class=getDefinitionByName(name) as Class;stage="construct";var cmd:Object;if(arg===null)cmd=new c();else cmd=new c(arg);stage="call:"+type(cmd);cmd["call"]();}catch(e:*){throw new Error("open_command:"+name+":"+stage+":"+e);}}
  private static function begin(name:String):Object {
   if(running)return state("already_running");
   var expected:String=name=="exam"?EXAM:name=="illusion"?IDOL:name=="market"?MARKET:name=="traveling"?TRAVEL:SHOP;
   var found:Object=find(expected);
   // Stock is authoritative only after a fresh open/query. This also reconciles
   // an interrupted prior run: sold-out offers are skipped, never blindly replayed.
   if((name=="market"||name=="traveling")&&found){found.close();found=null;}
   if(name=="exam"&&!found)found=find(TEAM);
   var keep:Array=found?[found]:[];
   if(name=="exam")for each(var b:Object in boxes()){
    if(type(b)==EXAM||type(b)==TEAM||type(b)==WIPE&&read(b)[1]&&read(b)[1].type==2)keep.push(b);
   }
   var cleanup:Object=GameTasks.cleanStart(name,keep);if(cleanup)return cleanup;
   task=name;owner=found;other=confirmation=potion=null;idx=perTrial=sweeps=skips=0;
   if(name=="illusion"){illusionNotes=[];illusionPending=false;}
   marketSeen={};marketIndex=-1;marketItem=marketPrice=0;
   marketQuantity=marketCurrency=copperBuys=potionBuys=0;marketCopper=false;
   resetSent=teamAcknowledged=sweepStarted=false;message=lastAction=block="";running=true;done=false;started=new Date().time;lastStep=0;go("opening");
   if(!found){
    if(name=="exam")openCommand("exam.cmd.OpenExamPanelCommand");
    else if(name=="illusion")openCommand("idol.command.OpenIdolCommand");
    else if(name=="market")openCommand("rankingStore.cmd.OpenBlackMarketCommand");
    else if(name=="traveling")openCommand("rankingStore.cmd.OpenXingJiaoCommand");
    else openCommand("universeFuzion.command.OpenBetShopCommand",1);
    log("打开任务页面");
   }
   return state("ok");
  }
  public static function invoke(serial:String,operation:String):Object {
   if(serial==lastSerial&&lastResult)return lastResult;
   var r:Object;GameTasks.preflightClosed=[];
   var resumeEscort:int=/^party_14:[1-9][0-9]{0,9}$/.test(operation)&&Number(operation.substr(9))<=2147483647?int(operation.substr(9)):0;
   if(resumeEscort)operation="begin_escort";
   try{
    if(running&&new Date().time-(lastStep>0?lastStep:started)>10000)stop("通道中断超过 10 秒，旧任务已停止，可重新开始");
    if(operation=="stop")TaskGift.stop();
    if(operation=="begin_arena_first"||operation=="begin_arena_first_leader")r={version:1,code:"unknown_operation",message:"请在普通竞技场点击首胜轮换"};
    else if(GameTasks.firstRunning()&&operation!="read"&&operation!="stop")r=GameTasks.firstBusy(operation);
    else if(GameTasks.collectionBusy())r=GameTasks.collectionStatus(operation);
    else if(TaskGift.state().running&&(operation.indexOf("begin_")==0||operation.indexOf("party_")==0))r={version:1,code:"already_running",message:"送任务正在运行，请先停止"};
    else if(operation.indexOf("shop_")==0)r=isBusy()||TaskGift.state().running?{code:"already_running"}:shopAction(operation.substr(5));
    else if(operation=="party_11:5")r=GameTasks.prepareVillage(5);
    else if(/^party_11:[0-9]$/.test(operation))r=isBusy()?{version:1,code:"prepare_busy",message:"等待原任务释放，再返回木叶村"}:GameTasks.prepareVillage(int(operation.substr(9)));
    else if(operation=="party_10")r=isBusy()?{version:1,code:"already_running",message:"账号仍有任务，未清理弹窗"}:GameTasks.cleanGatesStart();
    else if(operation=="party_13")r=isBusy()?{version:1,code:"prepare_busy",message:"等待当前任务释放"}:GameTasks.loginCleanup();
    else if(operation=="party_15")r=isBusy()?{version:1,code:"prepare_busy",message:"等待原任务结算"}:GameTasks.teamReturnStatus();
    else if(operation=="party_12")r=isBusy()?{version:1,code:"finish_busy",message:"任务收尾：等待原任务释放"}:GameTasks.finishCleanup();
    else if(operation.indexOf("party_")==0)r=(running||(ResourceTasks.active&&ResourceTasks.invoke("read").running))?state("already_running"):GameTasks.partyControl(operation);
    else if(operation=="commission_identity")r=GameTasks.commissionIdentity();
    else if(operation.indexOf("commission_input_")==0)r=GameTasks.commissionInput(operation.substr(17));
    else if(operation=="stop_arena_rank")r=GameTasks.invoke(operation);
    else if((operation=="worship_roster"||operation=="worship_field_roster"||operation=="arena_roster"))r=GameTasks.invoke(operation);
    else if((operation.indexOf("arena_team_")==0||operation.indexOf("worship_team_")==0||operation.indexOf("worship_field_team_")==0||operation=="cat_bet_on"||operation=="cat_bet_off"))r=(running||(ResourceTasks.active&&ResourceTasks.invoke("read").running))?state("already_running"):GameTasks.invoke(operation);
    else if(ResourceTasks.supports(operation)){
     if(running||(GameTasks.active&&GameTasks.invoke("read").running))r=state("already_running");
     else {r=ResourceTasks.invoke(operation);if(r.code=="ok")GameTasks.active=false;}
    }
    else if(operation.indexOf("begin_")==0&&ResourceTasks.active&&ResourceTasks.invoke("read").running)r={version:1,code:"already_running",message:"资源检查正在运行"};
    else if(operation=="begin_awake_materials"&&!isBusy()&&existingExamSweep()){
     r={version:1,code:"ok",task:"awake_materials",running:false,done:true,phase:"done",message:"已有忍考扫荡，直接衔接忍考收尾"};
    }
    else if(GameTasks.supports(operation)){ResourceTasks.active=false;r=running?state("already_running"):GameTasks.invoke(operation);
     if(resumeEscort&&r.code=="ok"&&r.task=="escort"&&r.phase=="escort_query"&&r.running)GameTasks.expectEscort(resumeEscort);}
    else if(operation=="begin_exam"||operation=="begin_illusion"||operation=="begin_potion"||operation=="begin_market"||operation=="begin_traveling"){
     if(GameTasks.active&&GameTasks.invoke("read").running)r=state("already_running");
     else{GameTasks.active=false;ResourceTasks.active=false;r=begin(operation.substr(6));}
    }
    else if(ResourceTasks.active)r=ResourceTasks.invoke(operation);
    else if(GameTasks.active)r=GameTasks.invoke(operation);
    else if(operation=="stop"){if(running)stop("已停止；未发送后续操作");r=state("ok");}
    else if(operation=="read")r=state("ok");
    else if(operation=="step"){
     var now:Number=new Date().time;
     if(running){
      if(lastStep&&now-lastStep>10000)stop("通道中断超过 10 秒；请重新开始");
      else if(now-phaseAt>(examSweepState()==1||examSweepState()==2?21600000:45000))stop("等待游戏状态超时："+phase+" "+block);
      else if(now-lastStep>=150){lastStep=now;if(task=="exam")examStep();else if(task=="illusion")illusionStep();else if(task=="market"||task=="traveling")marketStep();else potionStep();}
     }r=state("ok");
    }else r=state("unknown_operation");
   }catch(e:*){var detail:String=String(e).substr(0,250);stop(detail);r=state("bridge_error");}
   if(GameTasks.preflightClosed.length)r.preflightClosed=GameTasks.preflightClosed.concat();
   lastSerial=serial;lastResult=r;return r;
  }
  private static function state(code:String):Object {
   var r:Object={version:1,code:code,task:task,phase:phase,running:running,done:done,message:message,lastAction:lastAction,blockedBy:block,sweeps:sweeps,skipped:skips,trial:idx+1,trialSweeps:perTrial,resetSent:resetSent};
   if(task=="illusion")r.illusionPending=illusionPending;
   if(task=="exam"){
    r.sweepRunning=examRunning();
    if(r.sweepRunning){var wm:Object=read(find(WIPE))[1].model;r.sweepRemainingSeconds=wm.data.remainTime;r.sweepRemainingCount=wm.data.remainCount;}
   }
   if(task=="market"||task=="traveling"){r.item=marketItem;r.price=marketPrice;r.offer=marketIndex;r.currency=marketCurrency;r.copperPurchases=copperBuys;r.potionPurchases=potionBuys;}
   if(owner&&"__flDailyRead" in owner&&owner.isShow){
    var a:Array=read(owner);
    if(type(owner)==EXAM&&a[1]){r.level=a[1].currentLevel;r.maxLevel=a[1].maxLevels;r.resets=a[1].timesLeft;}
    else if(type(owner)==TEAM&&a[1].teamExamInfo)r.teamCanSweep=a[1].teamExamInfo.canRaids;
    else if(type(owner)==IDOL&&a[2]){r.dungeon=a[2].id;r.remaining=Math.max(0,a[2].passUpperCount-a[2].passCount);r.gameBusy=a[3];}
    else if(type(owner)==SHOP){r.points=a[0];r.item=potionId;}
    else if(type(owner)==MARKET||type(owner)==TRAVEL){if(phase=="market_ready")r.catalog=shopRows(type(owner)==MARKET?6:7,owner);r.coupons=coupons();r.item=marketItem;r.price=marketPrice;r.offer=marketIndex;}
   }return r;
  }
  private static function existingExamSweep():Boolean {
   var w:Object=find(WIPE);if(!w)return false;
   var d:Object=read(w)[1];
   return d&&d.type==2&&d.model&&d.model.data&&(d.model.state==1||d.model.state==2);
  }
  private static function examRunning():Boolean {return examSweepState()==1;}
  private static function examSweepState():int {
   if(!running||task!="exam"||(phase!="exam_sweeping"&&phase!="exam_existing_sweep"))return -1;
   var w:Object=find(WIPE);if(!w)return -1;
   var a:Array=read(w);return a[1]&&a[1].type==2&&a[1].model&&a[1].model.data?int(a[1].model.state):-1;
  }
  private static function examStep():void {
   var a:Array,p:Object,w:Object,d:Object;
   // A previous sweep can be restored by the game while the exam opens.
   // A running sweep uses the same button for Cancel: never press it then.
   if(phase=="opening"||phase=="exam_existing_sweep"){
    w=find(WIPE);
    if(w){
     a=read(w);if(!a[1]||a[1].type!=2){stop("当前扫荡不属于忍考，未操作");return;}
     if(!a[1].model||!a[1].model.data||!exposed(w))return;
     var existingState:int=int(a[1].model.state);
     if(existingState==2){if(click(a[0].confirmBtn,"确认已有忍考扫荡完成"))go("exam_existing_finish");return;}
     if(existingState==1){if(phase!="exam_existing_sweep")go("exam_existing_sweep");return;}
     if(existingState==0||existingState==3){w.close();go("exam_existing_finish");return;}
     stop("已有忍考扫荡状态未知，未点击");return;
    }
    if(phase=="exam_existing_sweep"){stop("已有忍考扫荡窗口被关闭，未重新开始");return;}
   }
   if(phase=="exam_existing_finish"){
    if(find(WIPE))return;
    p=find(EXAM);if(!p){openCommand("exam.cmd.OpenExamPanelCommand");go("opening");return;}
    if(examReady(p)){owner=p;go("opening");}return;
   }
   if(phase=="opening"){
    p=find(EXAM);if(!examReady(p)){var teamPanel:Object=find(TEAM);if(examReady(teamPanel)){owner=teamPanel;go("exam_team_open");}return;}
    owner=p;a=read(p);
    if(a[3].teamExamOpenFlag){if(a[5]&&!a[5].enable){block="waiting_exam_switch_enabled";return;}if(click(a[0].background.switchBtn,"切到组队忍考"))go("exam_team_open");}
    else{skips++;go("exam_single");}return;
   }
   if(phase=="exam_team_open"){
    p=find(TEAM);if(!examReady(p))return;owner=p;a=read(p);
    if(a[1].teamExamInfo.canRaids){if(click(a[0].raidButton,"组队忍考扫荡"))go("exam_team_wait");}
    else{skips++;go("exam_team_back");}return;
   }
   if(phase=="exam_team_wait"){
    w=find(TEAM_REWARD);
    if(w){if(click(read(w)[0].confirm,"确认组队忍考奖励"))teamAcknowledged=true;return;}
    if(!owner||!owner.isShow){stop("组队忍考面板已关闭");return;}
    a=read(owner);if(a[1].teamExamInfo&&!a[1].teamExamInfo.canRaids&&teamAcknowledged){sweeps++;go("exam_team_back");}return;
   }
   if(phase=="exam_team_back"){
    if(!owner||!owner.isShow){stop("组队忍考面板已关闭");return;}
    if(!examReady(owner))return;
    if(click(read(owner)[0].background.switchBtn,"切回单人忍考"))go("exam_single_open");return;
   }
   if(phase=="exam_single_open"){p=find(EXAM);if(examReady(p)){owner=p;go("exam_single");}return;}
   if(!owner||!owner.isShow){stop("单人忍考面板已关闭");return;}
   a=read(owner);d=a[1];if(!d)return;
   if(phase=="exam_single"){
    if(!examReady(owner))return;
    if(d.timesLeft>0&&d.currentLevel>1){
     beforeReset=d.timesLeft;resetSent=true;go("exam_reset_wait");
     if(!owner.AI__clickResetButton()){stop("游戏拒绝重置忍考");return;}log("确认免费重置单人忍考");
    }else go("exam_single_ready");return;
   }
   if(phase=="exam_reset_wait"){if(d.timesLeft<beforeReset&&d.currentLevel==1)go("exam_single_ready");return;}
   if(phase=="exam_single_ready"){
    if(!examReady(owner))return;
    if(d.currentLevel>d.maxLevels){closeDone("忍考已完成，当前无可扫荡关卡");return;}
    if(owner.AI__clickRaidButton()){go("exam_wipe_open");log("打开单人忍考扫荡");}else stop("游戏拒绝打开单人扫荡");return;
   }
   if(phase=="exam_wipe_open"||phase=="exam_sweeping"){
    w=find(WIPE);if(!w)return;
    a=read(w);if(!a[1]||a[1].type!=2){stop("扫荡窗口类型不符");return;}
    if(!a[1].model||!a[1].model.data||!exposed(w))return;
    var st:int=int(a[1].model.state);
    if(st==2){if(click(a[0].confirmBtn,"确认单人扫荡完成")){sweeps++;go("exam_finished");}return;}
    if(st==1){if(phase!="exam_sweeping")go("exam_sweeping");return;}
    if(phase=="exam_wipe_open"&&st==0){
     if(click(a[0].confirmBtn,"开始单人扫荡")){sweepStarted=true;go("exam_sweeping");}return;
    }
    if(st==3)stop("游戏已取消单人扫荡");return;
   }
   if(phase=="exam_finished"){if(!find(WIPE))closeDone("忍考扫荡已完成并退出");}
  }
  private static function nextIllusion(reason:String,pending:Boolean=false):void {
   illusionNotes.push("副本"+(idx+1)+"：确认"+perTrial+"次，"+reason);
   if(pending)illusionPending=true;
   if(perTrial==0)skips++;
   idx++;perTrial=0;go("illusion_select");
  }
  private static function illusionStep():void {
   var a:Array,p:Object,w:Object,list:Object,d:Object;
   if(phase=="opening"){
    p=find(IDOL);if(!p)return;owner=p;a=read(p);
    if(a[1]&&a[1].list&&a[1].list.length>=3&&exposed(p))go("illusion_select");return;
   }
   if(!owner||!owner.isShow){stop("无限幻象面板已关闭");return;}
   a=read(owner);list=a[1].list;
   if(phase=="illusion_select"){
    if(idx>=3){closeDone("无限幻象本轮确认扫荡 "+sweeps+" 次；"+illusionNotes.join("；"));return;}
    if(!exposed(owner)||a[3])return;
    d=list[idx];if(!d){block="等待副本数据";return;}
    if(!d.unlocked){nextIllusion("未解锁");return;}
    if(!click(a[0].tabbarMC["bar"+idx],"选择幻象副本 "+(idx+1)))return;
    go("illusion_ready");return;
   }
   if(phase=="illusion_ready"){
    d=a[2];if(!d||!list[idx]||d.id!=list[idx].id){block="等待幻象副本切换";return;}
    if(!exposed(owner)||a[3])return;
    var elapsed:Number=new Date().time-phaseAt;
    if(d.passUpperCount<=0||d.passCount>d.passUpperCount){
     block="等待幻象次数上限";if(elapsed>=4000)nextIllusion("次数未就绪，待检查",true);return;
    }
    if(d.passUpperCount==d.passCount){nextIllusion("剩余0次（"+d.passCount+"/"+d.passUpperCount+"）");return;}
    if(perTrial>=2){nextIllusion("本轮已扫两次");return;}
    if(!d.isRadius||!a[0].battleBar.btn_radius.enabled){
     block="等待幻象扫荡开放";if(elapsed>=4000)nextIllusion("剩余"+(d.passUpperCount-d.passCount)+"次，扫荡不可用，待检查",true);return;
    }
    beforeCount=d.passCount;confirmation=null;
    if(click(a[0].battleBar.btn_radius,"幻象一键扫荡"))go("illusion_reply");return;
   }
   if(phase=="illusion_reply"){
    w=find(RADIUS);
    if(w){
     var c:Array=read(w);
     if(c[1]!==a[4]){stop("幻象确认框不属于本次操作");return;}
     if(confirmation!==w&&click(c[0].btnOK,"确认本次幻象扫荡"))confirmation=w;return;
    }
    w=find(REWARD);
    if(w){
     c=read(w);
     if(!c[1]||c[2]!==true||c[3]!==a[5]){stop("奖励窗口不属于本次幻象扫荡");return;}
     click(c[0].returnBtn,"确认幻象扫荡奖励");return;
    }
    d=a[2];if(d&&d.id==list[idx].id&&d.passCount>beforeCount&&!a[3]&&exposed(owner)){
     perTrial++;sweeps++;go("illusion_ready");
    }return;
   }
  }
  private static function potionName(s:String):Boolean{return s.replace(/\s/g,"").replace("（","(").replace("）",")")=="体力药水(小)";}
  include "ShopActions.asinc"
  private static function marketName(s:String):Boolean {s=s.replace(/\s/g,"").replace("（","(").replace("）",")");return s=="体力药水"||s=="体力药水(小)"||s=="体力药水(大)";}
  private static function marketQuantityAllowed(item:Object):Boolean {return item.num==1||(item.storeType==3&&item.num==2&&potionName(item.name));}
  private static function coupons():int {var c:Class=getDefinitionByName("base.ApplicationData") as Class;return int(c["singleton"].selfInfo.dianquan);}
  private static function copperOffer(item:Object):Boolean {var c:Class=getDefinitionByName("bag.utils.BagUtils") as Class;return item.storeType==shopType()&&item.payingItemId==c["MONEY_ID"];}
  private static function marketSkip(item:Object,reason:String):void {
   marketSeen[String(item.index)]=true;skips++;go("market_ready");
   log("跳过 "+item.name+" ×"+item.num+"（货位 "+item.index+"）："+reason);
  }
  private static function marketWait(item:Object,reason:String):void {
   block="waiting_market_item:"+item.index+":"+item.name+":"+reason;
   log("等待 "+item.name+" ×"+item.num+"（货位 "+item.index+"）："+reason+"；尚未购买");
  }
  private static function marketStep():void {
   var p:Object,a:Array,item:Object;
   if(phase=="opening"){
    p=find(task=="traveling"?TRAVEL:MARKET);if(!p)return;owner=p;a=read(p);
    if(a[1]&&a[1].type==shopType()&&a[1].items&&a[1].items.length&&exposed(p))go("market_ready");return;
   }
   if(!owner||!owner.isShow){stop(shopLabel()+"商店已关闭");return;}
   a=read(owner);if(!a[1]||a[1].type!=shopType()){stop("当前商店类型不符");return;}
   if(phase=="market_ready"){
    if(!exposed(owner))return;
    var target:Object=null;
    for each(item in a[1].items)if((marketName(item.name)||(String(item.id) in configuredMarket?configuredMarket[item.id]:task=="market"&&marketCopperDefault&&copperOffer(item)))&&!marketSeen[String(item.index)]){target=item;break;}
    if(!target){closeDone(shopLabel()+"处理完成：点券商品 "+potionBuys+" 笔"+(task=="market"?"，铜币商品 "+copperBuys+" 笔":"")+"，跳过 "+skips+" 项");return;}
    // Pending goods must stay eligible until sold out or explicitly skipped.
    // Renderers/buttons can be temporarily hidden or disabled during refresh.
    marketIndex=target.index;marketItem=target.id;marketBasePrice=target.price;marketDiscount=int(target.discountPersent);
    marketQuantity=int(target.num);marketCurrency=int(target.payingItemId);marketCopper=copperOffer(target);
    if(target.soldOut){marketSkip(target,"已售罄");return;}
    if(target.storeType!=shopType()||target.onlyGoldLimit||marketQuantity<=0||(!marketCopper&&(marketName(target.name)&&!marketQuantityAllowed(target)||(target.payingItemId!=11300003&&(shopType()!=3||target.payingItemId!=11100002))))){marketSkip(target,"商品数量／币种超出预设");return;}
    if("trusteeship" in target&&int(target.trusteeship)!=0){marketSkip(target,"商品已设置游戏托管");return;}
    if(!a[2]){marketWait(target,"商品列表未就绪");return;}
    var matches:Array=[];for each(p in read(a[2])[0]){var fields:Array=read(p);if(fields[0]&&fields[0].index==target.index&&fields[0].id==target.id)matches.push(p);}
    if(matches.length>1){stop("商品控件不唯一："+target.name);return;}
    if(matches.length==0){marketWait(target,"商品控件未就绪");return;}
    p=matches[0];fields=read(p);
    if(!fields[1]||!fields[1].enabled){marketWait(target,"购买按钮尚未启用");return;}
    if(!exposed(fields[1])){marketWait(target,"购买按钮尚未显示（"+block+"）");return;}
    marketPrice=shopType()==10?int(p.__flDailyPrice()):int(target.price);
    if(marketPrice<=0||(!marketCopper&&marketName(target.name)&&marketPrice>80)){marketSkip(target,"商品价格超出预设："+marketPrice);return;}
    if(marketCopper){var app:Class=getDefinitionByName("base.ApplicationData") as Class;if(app["singleton"].selfInfo.money<marketPrice){marketSkip(target,"铜币不足：需要 "+marketPrice+"，现有 "+app["singleton"].selfInfo.money);return;}}
    else if(coupons()<marketPrice){marketSkip(target,"点券不足：需要 "+marketPrice+"，现有 "+coupons()+"；不补元宝");return;}
    go("market_reply");log("仅用"+(marketCopper?"铜币":"点券")+"购买 "+target.name+" ×"+marketQuantity+"，总价 "+marketPrice);
    // Original onBuy retains second-password checks. Its exact confirmation is
    // wrapped by CouponGuard, which checks the balance again immediately.
    p.__flDailyBuy();return;
   }
   if(phase=="market_reply"){
    for each(item in a[1].items)if(item.index==marketIndex){
     if(item.id!=marketItem||item.price!=marketBasePrice||int(item.discountPersent)!=marketDiscount||item.num!=marketQuantity||item.payingItemId!=marketCurrency){stop("商店商品在操作期间变化，未重复购买");return;}
     if(item.soldOut){marketSeen[String(item.index)]=true;sweeps++;if(marketCopper)copperBuys++;else potionBuys++;go("market_ready");log("已确认售完："+item.name+" ×"+marketQuantity);}
     else block="waiting_market_receipt:"+item.index+":"+item.name+"；已提交，等待售完回执，未重复购买";
     return;
    }
   }
  }
  private static function renderers(container:DisplayObjectContainer,result:Array,depth:int=0):void {
   if(!container||depth>12)return;
   for(var i:int=0;i<container.numChildren;i++){
    var child:DisplayObject=container.getChildAt(i);
    if(type(child)==P+"universeFuzion.bet.view.render.ShopItemRender2")result.push(child);
    else if(child is DisplayObjectContainer)renderers(child as DisplayObjectContainer,result,depth+1);
   }
  }
  private static function potionStep():void {
   var p:Object,a:Array,item:Object;
   if(phase=="opening"){
    p=find(SHOP);if(!p)return;owner=p;a=read(p);
    if(a[3].selectedIndex!=1){stop("兑换页面不是兑换物品页");return;}
    if(a[2]&&a[2].length&&exposed(p))go("potion_ready");return;
   }
   if(!owner||!owner.isShow){stop("时空间兑换页面已关闭");return;}
   a=read(owner);
   if(phase=="potion_ready"){
    if(!exposed(owner))return;
    var matches:Array=[];for each(var info:Object in a[2])if(potionName(info.itemData.name))matches.push(info);
    if(matches.length!=1){stop("未找到唯一的体力药水（小）条目");return;}
    item=matches[0];potionId=item.itemData.id;
    if(item.price!=5000||item.setting){stop("药水价格／兑换类型与预设不符");return;}
    if(item.itemData.num<=0){closeDone("今日体力药水已兑换，无需重复购买");return;}
    if(a[0]<5000){closeDone("跳过时空间药水：押注积分不足 5000，未购买");return;}
    var all:Array=[];renderers(a[1] as DisplayObjectContainer,all);matches=[];
    for each(p in all){var pr:Array=read(p);if(pr[0]&&pr[0].itemData.id==potionId)matches.push(p);}
    if(matches.length>1){stop("药水购买控件不唯一，未购买");return;}
    if(matches.length==0){potionWait("药水购买控件未准备好");return;}
    potion=matches[0];pr=read(potion);
    // Direct original callback needs current data and an enabled control, not
    // the visual skin's alpha/visibility (clipping/animation can hide it).
    // Keep the owning shop's exposure/modal guard above and verify attachment.
    var list:DisplayObjectContainer=a[1] as DisplayObjectContainer;
    var renderer:DisplayObjectContainer=potion as DisplayObjectContainer;
    var button:DisplayObject=pr[2] as DisplayObject;
    if(!list||!renderer||!renderer.stage||!list.contains(renderer)||!button||!renderer.contains(button)||!pr[1]||!(pr[3] is Function)){
     potionWait("药水购买控件尚未挂接到当前商店");return;
    }
    if(pr[0]!==item){potionWait("药水购买控件数据正在刷新");return;}
    pr[1].value=1;pr[1].dispatchEvent(new Event(Event.CHANGE));
    if(!pr[2].enabled){potionWait("药水购买按钮尚未启用");return;}
    if(pr[1].value!=1){potionWait("药水购买数量尚未就绪");return;}
    beforeCount=item.itemData.num;go("potion_reply");log("兑换 1 瓶小药水，5000 押注积分，调用原购买确认");
    // The exact original YES callback; never construct a game/network request.
    pr[3](4);return;
   }
   if(phase=="potion_reply"){
    for each(item in a[2])if(item.itemData.id==potionId&&item.itemData.num<beforeCount){closeDone("已确认兑换 1 瓶体力药水（小）并退出");return;}
   }
  }
  private static function potionWait(reason:String):void {
   block="waiting_potion_control:"+reason;
   if(new Date().time-phaseAt<8000)return;
   // No purchase was submitted in potion_ready: safe to skip and run next daily.
   // potion_reply never returns here and must not resend an uncertain purchase.
   skips++;closeDone("跳过时空间药水："+reason+"超过 8 秒，未提交购买；可稍后重试");
  }
 }
}

include "VisualMotion.as"
include "ReducedEffects.as"
include "ReelDetails.as"
include "GamePlus.as"
