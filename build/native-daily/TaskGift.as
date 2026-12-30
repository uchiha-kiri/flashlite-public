package flashlite {
 import flash.display.*;
 import flash.events.*;
 import flash.external.ExternalInterface;
 import flash.net.SharedObject;
 import flash.text.*;
 import flash.utils.*;
 public class TaskGift {
  private static const P:String="com.tencent.morefun.naruto.plugin.operatingActivity.activitys.christmas.";
  private static const REQUEST_INTERVAL_MS:int=300;
  private static const CHECK_INTERVAL_MS:int=600,MAX_MUTATION_CHECKS:int=3;
  private static var owner:Object,button:Sprite,label:TextField,timer:Timer;
  private static var running:Boolean=false,phase:String="idle",message:String="",data:Object,cmd:Object,friends:Array=[],cursor:int=0;
  private static var sent:int=0,deleted:int=0,skipped:int=0,draws:int=0,unchanged:int=0,taskCursor:int=0;
  private static var pendingTask:Object,pendingFriend:Object,before:String="",nextAt:Number=0,deadline:Number=0;
  private static var mutationChecks:int=0,checkingAtStart:Boolean=false;
  private static var receipt:SharedObject,scope:String="",day:String="",rejected:Object={},history:Array=[];
  private static function cls(s:String):Class{return getDefinitionByName(s) as Class;}
  private static function now():Number{return new Date().time;}
  private static function today():String{var d:Date=new Date(now()+8*3600000);return d.getUTCFullYear()+"-"+(d.getUTCMonth()+1)+"-"+d.getUTCDate();}
  private static function playerKey(p:Object):String{return p?String(p.uin)+":"+String(p.roleId)+":"+String(p.svrId):"";}
  private static function log(s:String):void{message=s;history.push(s);if(history.length>80)history.shift();try{ExternalInterface.call("console.log","FLASHLITE_TASK_GIFT "+s);}catch(e:*){}}
  public static function state():Object{return {running:running,phase:phase,message:message,friends:friends.length,current:cursor,sent:sent,deleted:deleted,skipped:skipped,draws:draws,history:history.concat()};}
  public static function install():void{
   if(timer)return;
   timer=new Timer(300);timer.addEventListener(TimerEvent.TIMER,tick);timer.start();
   try{if(ExternalInterface.available){ExternalInterface.addCallback("__flashliteTaskGiftStateV1",state);ExternalInterface.addCallback("__flashliteTaskGiftPulseV1",hostPulse);}}catch(e:*){}
  }
  private static function notifyRunning():void{
   try{if(ExternalInterface.available)ExternalInterface.call("console.log","FLASHLITE_TASK_GIFT_STATE "+(running?"1":"0"));}catch(e:*){}
  }
  private static function hostPulse(stopRequested:Boolean=false):Boolean{
   if(stopRequested)stop();else step();
   return running;
  }
  public static function attach(view:Object):void{if(owner!==view){stop("页面更换，停止送任务");removeButton();owner=view;}install();}
  public static function detach(view:Object):void{if(owner===view){stop("活动页面关闭，停止送任务");removeButton();owner=null;}}
  private static function removeButton():void{if(button){button.removeEventListener(MouseEvent.CLICK,onClick);if(button.parent)button.parent.removeChild(button);}button=null;label=null;}
  private static function clearCommand():void{if(cmd){cmd.removeEventListener("finish",onFriends);cmd.removeEventListener("faild",onFriends);}cmd=null;}
  public static function stop(reason:String="已停止送任务"):void{
   if(running){
    running=false;notifyRunning();
    log(reason+(phase=="send"||phase=="delete"||phase=="draw"?"；已发请求等待回执，不重发":""));
    try{cls("com.tencent.morefun.naruto.util.GameTip")["show"](message);}catch(e:*){}
   }
   if(phase!="send"&&phase!="delete"&&phase!="draw"){clearCommand();phase="idle";}
  }
  private static function save():void{if(!receipt||receipt.flush()!="flushed")throw new Error("本地赠送记录无法保存，已停止");}
  private static function records():Object{return receipt.data.scopes[scope];}
  private static function record(f:Object):Object{var k:String=playerKey(f.playerKey),r:Object=records();if(!r[k])r[k]={count:0,pending:null};return r[k];}
  private static function openReceipt():void{
   var u:Object=cls("base.ApplicationData")["singleton"].selfInfo;
   day=today();scope=String(u.uin)+":"+String(u.role)+":"+String(u.svrId)+":"+day+":"+data.beginTime+":"+data.endTime;
   if(!receipt)receipt=SharedObject.getLocal("FlashLiteTaskGiftV1");
   if(!receipt.data.scopes)receipt.data.scopes={};
   for(var previous:String in receipt.data.scopes)if(previous.split(":")[3]!=day)delete receipt.data.scopes[previous];
   if(!receipt.data.scopes[scope])receipt.data.scopes[scope]={};
   if(!records().blockedDeletes)records().blockedDeletes={};save();
  }
  private static function cfg(t:Object):Object{return cls("cfgData.CFGDataLibs")["getRowData"](cls("cfgData.CFGDataEnum")["ENUM_ChristmasTaskCFG"],t.id);}
  public static function allowed(t:Object):Boolean{
   if(!t||t.flag!=0||(t.status!=0&&t.status!=1))return false;
   var c:Object=cfg(t);if(!c)return false;
   // Completion on the sender does not imply completion for the recipient.
   return t.id==1000&&c.name=="喜从天降"&&String(c.href)=="0";
  }
  private static function signature(d:Object):String{var a:Array=[];for each(var t:Object in d.taskInfo)a.push(t.id+":"+t.index+":"+t.flag+":"+t.status);a.sort();return a.join("|");}
  private static function owned():Array{var a:Array=[];for each(var t:Object in data.taskInfo)if(t.flag==0&&(t.status==0||t.status==1))a.push(t);return a;}
  private static function cardKey(t:Object):String{return t.id+":"+t.index;}
  private static function deleteBlocked(t:Object):Boolean{return !!records().blockedDeletes[cardKey(t)];}
  private static function eligible(cards:Array):Array{var a:Array=[];for each(var t:Object in cards)if(!deleteBlocked(t)&&allowed(t))a.push(t);a.sort(function(x:Object,y:Object):Number{return x.id==1000?-1:y.id==1000?1:x.id-y.id;});return a;}
  private static function containsCard(card:Object):Boolean{
   for each(var t:Object in data.taskInfo)if(t.flag==0&&t.status!=2&&cardKey(t)==cardKey(card))return true;
   return false;
  }
  private static function pruneBlockedDeletes():void{
   var blocked:Object=records().blockedDeletes,changed:Boolean=false;
   for(var key:String in blocked)if(!containsCard(blocked[key])){delete blocked[key];changed=true;}
   if(changed)save();
  }
  private static function busy():Boolean{return cls("flashlite.DailyBridge")["isBusy"]();}
  private static function onClick(e:MouseEvent):void{
   e.stopImmediatePropagation();if(running){stop();paint();return;}
   try{
    if(busy()){log("其他自动任务正在运行，请先停止后送任务");paint();return;}
    if(cmd){log("上一条操作尚在等待回执，请稍候");return;}
    history=[];sent=deleted=skipped=draws=unchanged=cursor=taskCursor=0;friends=[];rejected={};pendingTask=pendingFriend=null;
    running=true;notifyRunning();log("读取任务卡与好友列表");queryCards("query");
   }catch(error:*){stop(String(error));}paint();
  }
  private static function queryCards(nextPhase:String):void{
   phase=nextPhase;deadline=now()+15000;var c:Class=cls(P+"command.ChristmasQueryCommand");new c().call();
  }
  private static function scheduleCheck():void{phase="verify_wait";nextAt=now()+CHECK_INTERVAL_MS;}
  private static function verifyMutation(reason:String):void{
   clearCommand();checkingAtStart=false;mutationChecks=0;log(reason+"，复查任务卡");scheduleCheck();
  }
  private static function confirmMutation(kind:String):void{
   delete records()._uncertain;save();
   if(kind=="delete"){deleted++;log("已确认删除不合格任务卡");}
   else {draws++;unchanged++;log("领卡成功，重新筛选任务");}
  }
  public static function onQuery(p:Object):void{
   if(!running||(phase!="query"&&phase!="verify"))return;
   try{
    var initial:Boolean=phase=="query";
    if(!p||p.error!=0||!p.serverMessage||!(p.serverMessage.taskInfo is Array))throw new Error("任务状态查询失败");
    data=p.serverMessage;
    if(initial){openReceipt();checkingAtStart=true;mutationChecks=0;}
    pruneBlockedDeletes();
    var last:Object=records()._uncertain;
    if(last){
     if(last.kind=="delete"&&!containsCard(last)||last.kind=="draw"&&last.before!=signature(data))confirmMutation(last.kind);
     else if(mutationChecks<MAX_MUTATION_CHECKS){scheduleCheck();return;}
     else if(last.kind=="delete"){
      records().blockedDeletes[cardKey(last)]={id:last.id,index:last.index};
      delete records()._uncertain;save();log("复查后原卡仍在，跳过该卡并继续，未重复扣费");
     }else throw new Error("领卡结果多次复查仍未确认，未重复领卡");
    }
    if(!checkingAtStart){phase="ready";return;}
    var c:Class=cls("com.tencent.morefun.naruto.plugin.operatingActivity.activitys.redPackage.command.FriendListsProtoCommand");
    cmd=new c();phase="friends";deadline=now()+15000;cmd.addEventListener("finish",onFriends);cmd.addEventListener("faild",onFriends);cmd.call();
   }catch(error:*){stop(String(error));}
  }
  private static function onFriends(e:Event):void{
   if(!running||phase!="friends"||e.currentTarget!==cmd)return;
   try{
    if(e.type!="finish"||!(cmd.result is Array))throw new Error("好友列表读取失败");
    var seen:Object={},u:Object=cls("base.ApplicationData")["singleton"].selfInfo,self:String=u.uin+":"+u.role+":"+u.svrId;
    for each(var f:Object in cmd.result){var k:String=playerKey(f.playerKey);if(f.playerKey&&k!=self&&!seen[k]){friends.push({playerKey:f.playerKey,name:String(f.name)});seen[k]=true;}}
    clearCommand();phase="ready";nextAt=now();log("开始逐个赠送，共 "+friends.length+" 位好友；服务器确认后再送下一张");
   }catch(error:*){stop(String(error));}
  }
  private static function issue(kind:String,t:Object=null):void{
   var c:Class;pendingTask=t;phase=kind;deadline=now()+15000;
   if(kind=="send"){
    pendingFriend=friends[cursor];var r:Object=record(pendingFriend);r.pending={id:t.id,index:t.index};save();
    c=cls(P+"command.ZengSongTaskCommand");cmd=new c(pendingFriend.playerKey,t.index);log("赠送 → "+pendingFriend.name+"："+cfg(t).name+"（本助手今日已成功 "+r.count+"/10）");
   }else{
    before=signature(data);records()._uncertain={kind:kind,id:t?t.id:0,index:t?t.index:0,before:before};save();
    c=cls(kind=="delete"?P+"command.DelteTaskCommand":"operatingActivity.command.GetChristCardCommand");cmd=kind=="delete"?new c(t.index):new c();
    log(kind=="delete"?"删除不合格任务卡："+cfg(t).name+"（按游戏规则扣铜币）":"调用任务商人原生领卡命令");
   }
   // Send, delete and draw return a complete task list. Keep them in order,
   // and count the server's response time toward the interval before the next one.
   nextAt=now()+REQUEST_INTERVAL_MS;
   cmd.call();
  }
  public static function onSend(p:Object):void{reply("send",p);}
  public static function onDelete(p:Object):void{reply("delete",p);}
  public static function onDraw(p:Object):void{reply("draw",p);}
  private static function reply(kind:String,p:Object):void{
   if(phase!=kind||!cmd||!p||p.clientData!==cmd)return;
   var resume:Boolean=running;
   try{
    var error:String=p.errorStr?String(p.errorStr):"游戏错误码 "+p.error;
    if(p.error!=0){
     if(kind=="send"){
      record(pendingFriend).pending=null;save();
      if(/赠送次数.*(上限|不足|用完)|赠送.*达到.*上限/.test(error))throw new Error("本账号赠送次数受限："+error);
      if(/上限|已满|已经满|已收满|最多|十个|10个|不能再接|无法再接/.test(error)){log(pendingFriend.name+" 接收受限，换下一位："+error);cursor++;skipped++;}
      else if(/已.*(赠送|接受|接收)|重复|同.*任务|已经拥有/.test(error)){rejected[playerKey(pendingFriend.playerKey)+":"+pendingTask.id]=true;log(pendingFriend.name+" 此任务被拒绝，换另一类："+error);}
      else throw new Error("赠送被拒绝，停止检查："+error);
     }else{delete records()._uncertain;save();throw new Error((kind=="draw"?"当前无法领卡":"删除失败")+"："+error);}
    }else{
     if(!p.serverMessage||!(p.serverMessage.taskInfo is Array)){
      if(resume&&kind!="send"){verifyMutation("回执缺少任务列表");return;}
      throw new Error("回执缺少任务列表，结果不明，未重发");
     }
     data=p.serverMessage;
     pruneBlockedDeletes();
     if(kind=="send"){var r:Object=record(pendingFriend);r.count++;r.pending=null;sent++;unchanged=0;taskCursor++;save();log("赠送成功 → "+pendingFriend.name+"，今日本助手确认 "+r.count+"/10");}
     if(kind=="delete"||kind=="draw"){
      if(kind=="delete"?containsCard(pendingTask):before==signature(data)){
       var reason:String=kind=="delete"?"删除回执仍含原任务":"领卡后列表未变化";
       if(resume){verifyMutation(reason);return;}
       throw new Error(reason+"，下次继续前复查");
      }
      confirmMutation(kind);
     }
    }
    clearCommand();phase=resume?"ready":"idle";
   }catch(e:*){clearCommand();phase="idle";if(!running)log(String(e));else stop(String(e));}
  }
  private static function advance():void{
   if(today()!=day)throw new Error("已跨天，请重新点击送任务");
   while(cursor<friends.length){var r:Object=record(friends[cursor]);if(r.count>=10||r.pending){log(friends[cursor].name+(r.pending?" 上次赠送结果待确认，跳过":" 今日本助手已成功送满10张"));cursor++;continue;}break;}
   if(cursor>=friends.length){stop("本轮结束：成功赠送 "+sent+" 张，删除 "+deleted+" 张；已检查全部好友");return;}
   if(unchanged>=50)throw new Error("连续50次领卡未推进赠送，停止并保留现场");
   var cards:Array=owned(),good:Array=eligible(cards);
   for each(var t:Object in cards)if(!deleteBlocked(t)&&!allowed(t)){if(!cfg(t))throw new Error("未知任务类型，保留原卡并停止");issue("delete",t);return;}
   if(!good.length){issue("draw");return;}
   var key:String=playerKey(friends[cursor].playerKey);
   for(var i:int=0;i<good.length;i++){t=good[(taskCursor+i)%good.length];if(!rejected[key+":"+t.id]){issue("send",t);return;}}
   log(friends[cursor].name+" 已拒绝全部可送类型，换下一位");cursor++;skipped++;
  }
  private static function paint():void{
   if(!owner)return;var a:Array=owner.__flDailyRead();var host:DisplayObjectContainer=a[0] as DisplayObjectContainer;
   if(!host)return;
   if(button&&(!label||label.parent!==button||button.parent!==host))removeButton();
   if(!button){button=new Sprite();button.name="FlashLiteTaskGift";button.buttonMode=true;button.mouseChildren=false;label=new TextField();label.defaultTextFormat=new TextFormat("Microsoft YaHei",12,0xffffff,true,null,null,null,null,"center");label.width=170;label.height=27;label.y=3;label.selectable=false;button.addChild(label);button.addEventListener(MouseEvent.CLICK,onClick);host.addChild(button);}
   button.visible=int(a[1])==0;button.x=472;button.y=124;button.graphics.clear();button.graphics.beginFill(running?0xa44d38:0x176e88,.98);button.graphics.drawRoundRect(0,0,170,29,7);button.graphics.endFill();
   label.text=running?"停止送任务 "+(cursor+1)+"/"+friends.length:sent?"送任务 · 已送 "+sent:"送任务";
  }
  private static function tick(e:TimerEvent):void{
   try{paint();}catch(error:*){stop(String(error));}
   step();
  }
  private static function step():void{
   try{
    if(!running){if(cmd&&now()>deadline+30000){clearCommand();phase="idle";}return;}
    if(!owner||!owner.stage){stop("活动页面已离开，停止送任务");return;}
    if(busy()){stop("其他自动任务开始，停止送任务");return;}
    if(phase=="verify_wait"){
     if(now()>=nextAt){mutationChecks++;queryCards("verify");}return;
    }
    if(phase!="ready"&&now()>deadline){
     if(phase=="delete"||phase=="draw"){verifyMutation("等待 "+phase+" 回执超时");return;}
     if(phase=="verify"&&mutationChecks<MAX_MUTATION_CHECKS){scheduleCheck();return;}
     stop("等待 "+phase+" 回执超时；结果不明，未重发");return;
    }
    if(phase=="ready"&&now()>=nextAt)advance();
   }catch(error:*){stop(String(error));}
  }
 }
}
