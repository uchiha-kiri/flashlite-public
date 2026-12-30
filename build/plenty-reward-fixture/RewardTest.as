package {
import flash.filesystem.*;import flash.display.*;import flash.events.*;import flash.net.*;import flash.system.*;import flash.desktop.NativeApplication;
public class RewardTest extends Sprite {
 private static const P:String="",PANELS:Object={plenty:"panel"},OPEN:Object={plenty:"open"};
 private static var child:Object,modal:Object,owner:Object,panel:Object={content:new Sprite()},card:Object,button:Object={enabled:true,visible:true};
 private static var lastAction:String,blocked:String,phase:String,readInfo:Object={},rounds:int=0,clicks:int=0,confirms:int=0;
 private static var used:Object={id:12,type:7,unlocked:true,passUpperCount:2,passCount:0,cdtime:0};
 private var loader:Loader=new Loader();
 public function RewardTest(){
   loader.contentLoaderInfo.addEventListener(Event.COMPLETE,run);
   loader.load(new URLRequest("RewardChild.swf"),new LoaderContext(false,new ApplicationDomain(ApplicationDomain.currentDomain)));
 }
 private function run(e:Event):void{try{
  child=loader.content;card={data:used,parent:{dataIndex:3},numChildren:1,getChildAt:function(i:int):Object{return {radius_btn:button};}};
  check(!ApplicationDomain.currentDomain.hasDefinition("RewardChild"),"fixture domain isolated");
  loadPlentyReceipt();recordPlentyPending(null);loadPlentyReceipt();plentyStep();check(clicks==1&&plentyPrev==0,"first click");
  loadPlentyReceipt();plentyStep();check(clicks==1&&blocked=="waiting_plenty_sweep_receipt","restart with unchanged quota");
  modal=child;Object(child.constructor).dupType=99;plentyStep();check(confirms==0,"foreign reward");
  Object(child.constructor).dupType=7;plentyStep();check(confirms==1,"confirm actual child-domain dialog");
  used.passCount=1;plentyStep();check(clicks==1&&plentyPrev==-1&&readInfo.remaining==1,"first deduction verified");
  plentyStep();check(clicks==2&&plentyPrev==1,"only remaining attempt sent");
  loadPlentyReceipt();used.passCount=2;plentyStep();plentyStep();check(clicks==2&&phase=="done","full after restart");
  var out:FileStream=new FileStream();out.open(new File(File.applicationDirectory.nativePath).resolvePath("passed.txt"),FileMode.WRITE);out.writeUTFBytes("PASS: child-domain reward, preserved attempt on restart, verified quota, no duplicate");out.close();
  NativeApplication.nativeApplication.exit(0);
 }catch(ex:*){var errOut:FileStream=new FileStream();errOut.open(new File(File.applicationDirectory.nativePath).resolvePath("failed.txt"),FileMode.WRITE);errOut.writeUTFBytes(String(ex));errOut.close();NativeApplication.nativeApplication.exit(1);}}
 private static function check(v:Boolean,s:String):void{if(!v)throw new Error(s);}
 private static function cls(s:String):Object{return s=="dungeon.def.DungeonTypeDef"?{FOISON:7}:{singleton:{selfInfo:{uin:10,svrId:2,role:1,level:80,strength:80}}};}
 private static function find(s:String):Object{return s==PLENTY_REWARD?modal:panel;}
 private static function exposed(o:Object):Boolean{return true;}
 private static function command(s:String,v:Object):void{}
 private static function click(o:Object,s:String):Boolean{if(o===button)clicks++;else{confirms++;modal=null;}return true;}
 private static function go(s:String):void{phase=s;}private static function complete(s:String):void{phase="done";}private static function stop(s:String):void{throw new Error(s);}
  private static const PLENTY_REWARD:String=P+"dungeon.view.reward.SimpleDungeonRewardsWindow";
  private static var plentyReceipt:SharedObject;
  private static var plentyDay:int;
  private static function plentyGameDay():int {
   // The dungeon UI advertises the daily reset at 05:00 Beijing time.
   return int((new Date().time+3*3600000)/86400000);
  }
  private static function loadPlentyReceipt():void {
   var u:Object=cls("base.ApplicationData")["singleton"].selfInfo;
   if(!u||!u.uin||!u.svrId)throw new Error("丰饶之间未取得角色身份，等待补查");
   plentyReceipt=SharedObject.getLocal("FlashLitePlentyV1_"+uint(u.uin)+"_"+uint(u.svrId)+"_"+uint(u.role));
   var previous:Object=plentyReceipt.data.pending;
   plentyDay=plentyGameDay();
   plentyPrev=-1;plentyGroup=0;
   if(previous&&previous.day==plentyDay){plentyGroup=uint(previous.id);plentyPrev=int(previous.used);}
  }
  private static function recordPlentyPending(pending:Object):void {
   plentyReceipt.data.pending=pending;
   if(plentyReceipt.flush()!="flushed")throw new Error("丰饶之间扫荡记录保存失败");
  }
  private static function plentyConfirmButton(reward:Object,kind:int):Object {
   // The window belongs to the dungeon plugin's own ApplicationDomain.
   var definition:Class=reward.constructor as Class;
   if(!definition||!("dupType" in definition)||int(definition["dupType"])!=kind)return null;
   var ui:Object=reward.content;
   var button:Object=ui&&("returnBtn" in ui)?ui.returnBtn:null;
   return button&&String(button.label).indexOf("完成扫荡")==0?button:null;
  }
  private static function openPlentyList():void {
   owner=find(PANELS.plenty);
   if(owner&&owner.isShow)owner.close();
   owner=null;
   command(OPEN.plenty,cls("dungeon.def.SpecialDungeonTabDef")["FOISON"]);
   lastAction="重新读取丰饶之间今日剩余次数";
   go("plenty_ready");
  }
  private static var plentyGroup:uint=0;
  private static var plentyPrev:int=-1;
  private static var plentyReward:Object=null;
  private static var plentyLowerPage:Boolean=false;
  private static function plentyShowLower(a:Array):Boolean{return false;}
  private static function plentyItems(root:DisplayObjectContainer,a:Array):void{a.push(card);}
  private static function plentyStep():void {
   var kind:int=int(cls("dungeon.def.DungeonTypeDef")["FOISON"]);
   if(plentyGameDay()!=plentyDay){stop("丰饶之间已跨过每日刷新时间，待重新读取今日次数");return;}
   var reward:Object=find(PLENTY_REWARD);
   if(reward){
    var confirm:Object=plentyConfirmButton(reward,kind);
    if(!confirm){blocked="unrelated_plenty_reward";return;}
    if(reward!==plentyReward&&click(confirm,"确认丰饶扫荡奖励，等待读取剩余次数"))plentyReward=reward;
    return;
   }
   if(phase=="plenty_resume_reward"){openPlentyList();return;}
   owner=find(PANELS.plenty);if(!owner||!exposed(owner))return;
   var cards:Array=[];plentyItems(owner.content as DisplayObjectContainer,cards);
   var best:Object=null,bestIndex:int=-1,open:Boolean=false,left:Boolean=false,cooling:Boolean=false;
   var updated:Boolean=false,seen:Boolean=false;
   for each(var card:Object in cards){
    var d:Object=card.data;if(!d||int(d.type)!=kind)continue;
    seen=true;if(!d.unlocked)continue;
    if(int(d.passUpperCount)<=0){blocked="waiting_plenty_quota";return;}
    open=true;
    if(plentyPrev>=0&&uint(d.id)==plentyGroup){
     readInfo={dungeonId:plentyGroup,usedBefore:plentyPrev,used:int(d.passCount),remaining:int(d.passUpperCount)-int(d.passCount)};
     if(int(d.passCount)>plentyPrev)updated=true;
    }
    if(d.passCount>=d.passUpperCount)continue;
    left=true;if(d.cdtime>0){cooling=true;continue;}
    var ui:Object=card.numChildren?card.getChildAt(0):null;
    var btn:Object=ui&&("radius_btn" in ui)?ui.radius_btn:null;
    if(!btn||!btn.visible||!btn.enabled||!exposed(btn))continue;
    var index:int=int(card.parent.dataIndex);
    if(!best||index>bestIndex){best=card;bestIndex=index;}
   }
   if(!seen){blocked="waiting_plenty_list";return;}
   if(plentyPrev>=0){
    if(!updated){blocked="waiting_plenty_sweep_receipt";return;}
    recordPlentyPending(null);
    lastAction="已核实上次扫荡扣次，剩余 "+readInfo.remaining+" 次";
    plentyPrev=-1;plentyReward=null;rounds++;go("plenty_ready");return;
   }
   if(!open){complete("丰饶之间当前没有开放的试炼，已跳过");return;}
   if(!left){complete("丰饶之间今日开放试炼的扫荡次数已用完");return;}
   var strength:Number=Number(cls("base.ApplicationData")["singleton"].selfInfo.strength);
   if(!isFinite(strength)){blocked="waiting_plenty_strength";return;}
   if(!best&&!plentyLowerPage&&plentyShowLower(cards)){
    plentyLowerPage=true;lastAction="检查丰饶之间低难度扫荡按钮";return;
   }
   if(strength<10||!best&&cooling){
    var reason:String=strength<10?"体力不足10点":"试炼冷却中";
    readInfo.retryAfterMarket=true;readInfo.retryReason=reason;complete("丰饶之间"+reason);return;
   }
   if(!best){complete("丰饶之间当前没有可用的扫荡按钮，已跳过");return;}
   var button:Object=best.getChildAt(0).radius_btn;
   plentyGroup=uint(best.data.id);plentyPrev=int(best.data.passCount);
   readInfo={dungeonId:plentyGroup,usedBefore:plentyPrev,remaining:int(best.data.passUpperCount)-plentyPrev};
   recordPlentyPending({day:plentyDay,id:plentyGroup,used:plentyPrev});
   go("plenty_wait");
   if(!click(button,"扫荡丰饶之间，等待奖励和次数回执")){
    // click() returned before dispatch. A thrown handler keeps its pending record.
    recordPlentyPending(null);plentyPrev=-1;
   }
  }
}}
