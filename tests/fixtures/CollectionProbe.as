package {
 import flash.display.*;
 import flash.events.*;
 import flash.net.SharedObject;
 import flash.external.ExternalInterface;
 import flash.geom.Point;
 import flash.text.*;
 import flash.utils.Timer;
 public class CollectionProbe extends Sprite {
  private static const P:String="";
  private static var running:Boolean=false,partyCmd:Object,partyPhase:String,task:String,owner:Object,done:Boolean,blocked:String,lastStep:Number;
  private static function plentyGameDay():int{return 100;}
  public static var who:Object={uin:771111,svrId:310,role:0,strength:69,maxStrength:240};
  private static var host:Sprite,grid:Object,raid:Object,parts:Array,sweepClicks:int=0;
  private static var phase:String,lastAction:String,message:String,groupReady:Boolean,groupFailed:Boolean;
  private static var entered:Number,groupCmd:Object,readInfo:Object={},normal:Array=[],elite:Array=[];
  public static var sent:Array=[],ninja:Object;
  private static var checks:Array=[];
  private static function cls(name:String):Class{return MockReply;}
  private static function facade():Object{return null;}
  private static function model(name:String):Object{return {isFighting:false,getInnerModel:function(k:int):Object{return {dungeons:k==1?normal:elite};}};}
  private static function find(name:String):Object{return name==AWAKE_RAID?raid:host;}
  private static function descendants(d:DisplayObjectContainer,s:String):Object{return s.indexOf("NinjaListSection")>0?{visible:true,stage:true,ninjaGrid:grid}:null;}
  private static function type(o:Object):String{return o.name=="card"?FL_STORAGE+"StorageNinjaItemRender":"";}
  private static function read(o:Object):Array{return parts;}
  private static function exposed(o:Object):Boolean{return true;}
  private static function go(next:String):void{phase=next;entered=new Date().time;}
  private static function stop(msg:String,ok:Boolean=false):void{running=false;message=msg;phase=ok?"done":"error";}
  private static function groupRequest(cmd:Object,next:String):void{groupCmd=cmd;groupReady=false;go(next);}
  private static function click(o:Object,msg:String):Boolean{sweepClicks++;return true;}
  include "NinjaCollection.asinc"
  include "AwakeMaterials.asinc"
  private static function ok(v:Boolean,msg:String):void{if(!v)throw Error(msg);checks.push(msg);}
  private static function button(name:String):void{
   var p:Sprite=(flPanel&&name!="open")?flPanel:flBar;
   var b:Sprite=p.getChildByName("flNC_"+name) as Sprite;
   if(!b)throw Error("button "+name+" missing");
   b.dispatchEvent(new MouseEvent("click",true));
  }
  public function CollectionProbe(){
   try{
    host=new Sprite();addChild(host);
    var card:MockCard=new MockCard();card.name="card";card.data={id:123};host.addChild(card);
    var orig:Array=[{ninjaInfo:{id:123}},{ninjaInfo:{id:132}}];grid={dataProvider:orig};
    flCollectionTick();ok(flBar&&flBar.stage!=null,"bar attaches");
    button("open");ok(flPanel&&flPanel.stage!=null,"opens");
    flTitle.text="测试";button("new");ok(flPrefs.groups.length==2,"create");
    card.dispatchEvent(new MouseEvent("click",true,false,0,0,null,false,false,true));ok(flGroup().ids[123]===true,"shift+click");
    button("filter");ok(grid.dataProvider.length==1&&grid.dataProvider[0]===orig[0],"native filter");
    button("filter");ok(grid.dataProvider===orig,"restore grid");
    card.dispatchEvent(new MouseEvent("rightClick",true));ok(!flGroup().ids[123],"right click");
    card.dispatchEvent(new MouseEvent("rightClick",true));
    button("stat3");button("stat0");flReserve.text="60";button("save");
    ok(flPrefs.reserve==60&&flPrefs.order.join(",")=="忍术,生命","save priority and reserve");
    who.svrId=315;flCollectionTick();ok(!flPanel&&flPrefs.groups.length==1&&flPrefs.reserve==0,"account isolation");
    who.svrId=310;flCollectionTick();button("open");
    ok(flGroup().ids[123]&&flPrefs.reserve==60,"reload");
    var names:Object={123:["生命","先攻"],132:["忍术","抗性"]};flAttributes=names;
    ok(flRank(132,flPrefs.order,names)<flRank(123,flPrefs.order,names),"priority");
    ok(flPracticeStats(123,["先攻","生命"],names).join(",")=="0","initiative not trainable");
    ok(!flCanSweep(69,10,60)&&flCanSweep(70,10,60)&&!flCanSweep(59,10,0)&&flCanSweep(60,10,0),"strict floor and threshold");
    var first:Object={id:123,sequence:11,level:12,hasNinja:true,levelUpgrade:1,awaken:{max_awake_level:4,need_level:10,itemInfoList:[{itemId:99,hasNum:0,needNum:2}]}};
    ninja={id:132,sequence:12,level:12,hasNinja:true,levelUpgrade:1,awaken:{max_awake_level:4,need_level:10,itemInfoList:[{itemId:83,hasNum:0,needNum:1}]}};
    normal=[{id:1,bestEvaluate:3,cfg:{costHp:5,wipeOutNeedTime:1,gifts:[99]}},{id:2,bestEvaluate:3,cfg:{costHp:10,wipeOutNeedTime:1,gifts:[83]}}];
    awakeStart();awakeIndex();ok(!awakeDrops[83]&&awakeDrops[99],"preserve strict stamina floor");
    who.strength=79;awakeIndex();awakeChoose([first,ninja]);ok(awakeRouteNinja==132,"priority over cheaper route");
    first.awaken.itemInfoList[0].hasNum=2;ninja.awaken.itemInfoList[0].hasNum=1;
    awakeChoose([first,ninja]);ok(awakeNinja==132,"upgrade priority over sequence");
    button("sweep");awakeStart();awakeIndex();ok(!flAny(awakeDrops),"sweep toggle");
    sent=[];button("train");ok(!sent.length,"manual confirmation");
    button("train");ok(flBatch&&sent.length==1,"one request");
    sent[0].allNinjaInfo=[ninja];finish();ok(flBatch.phase=="detail","filtered details");
    ninja.propertyStrengthenInfoList={ninjaAttack:{level:1,maxLevel:40,currentBuff:1,nextBuff:2,needNinjaLevel:8,needItemNum:2}};
    sent[1].ninjaInfos=[ninja];sent[1].xiuxingNum=3;finish();
    ok(flBatch.phase=="train"&&sent[2].ninjaSeq==12&&sent[2].type==4&&sent[2].oneKey==1,"correct property");
    finish();sent[3].ninjaInfos=[ninja];sent[3].xiuxingNum=1;finish();
    ok(!flBatch&&sent.length==4&&flMsg.text.indexOf("未确认")>=0,"no repeated train after stale reply");
    sent=[];button("awaken");button("awaken");sent[0].allNinjaInfo=[ninja];finish();finish();
    ok(flBatch.phase=="upgrade"&&sent.length==3,"existing materials");
    sent[2].ninja={sequence:12,id:132,levelUpgrade:2};finish();
    sent[3].allNinjaInfo=[ninja];finish();finish();
    ok(!flBatch&&sent.length==5,"no repeated awaken after stale roster");
    var illusion:Array=[{id:1,unlocked:true,passCount:2,passUpperCount:2},{id:2,unlocked:true,passCount:2,passUpperCount:2},{id:3,unlocked:false}];
    var books:Array=[{id:4501,passCount:0,passUpperCount:3},{id:4502,passCount:3,passUpperCount:3},{id:4504,passCount:3,passUpperCount:3}];
    ok(flQuotaDone(illusion,false)&&flQuotaDone(books,true),"verified priority tasks");
    ok(!flQuotaDone([illusion[0],illusion[0],illusion[2]],false)&&!flQuotaDone([books[1]],true),"reject incomplete evidence");
    sent=[];button("spend");button("awaken");button("awaken");
    ok(collectionBusy()&&collectionStatus("party_11:1").code=="prepare_busy"&&collectionStatus("begin_market").code=="already_running","mutual exclusion");
    illusion[0].passCount=1;sent[0].dungeons={8:illusion};finish();
    ok(!flBatch&&sent.length==1&&!flSpend,"illusion protects stamina");
    sent=[];button("spend");button("awaken");button("awaken");illusion[0].passCount=2;sent[0].dungeons={8:illusion};finish();
    books[2].passCount=2;sent[1].dungeons={3:books};finish();ok(!flBatch&&sent.length==2&&!flSpend,"books protect stamina");
    sent=[];button("spend");button("awaken");button("awaken");sent[0].dungeons={8:illusion};finish();
    books[2].passCount=3;sent[1].dungeons={3:books};finish();
    ok(flBatch&&flBatch.phase=="materials"&&running&&awakeCanSweep&&awakeReserve==60&&phase=="awake_roster","quota-checked manual sweep");
    ninja.awaken.itemInfoList[0].hasNum=0;
    function transfer():void{
     groupCmd.allNinjaInfo=[ninja];groupReady=true;flBatchStep();
    }
    transfer();transfer();transfer();transfer();transfer();transfer();
    ok(phase=="awake_panel"&&awakeRaid.id==2,"manual path chooses eligible route");
    raid={close:function():void{raid=null;}};
    parts=[{wipeoutTips:{visible:true},wipeoutBtn:{}},{model:{data:{extra:{id:2}}},state:0},1];
    flBatchStep();ok(phase=="awake_sweep"&&sweepClicks==1,"one sweep submitted");
    parts[1].state=2;flBatchStep();ok(phase=="awake_sweep"&&sweepClicks==1,"await strength confirmation");
    who.strength=69;flBatchStep();ok(awakeRuns==1&&phase=="awake_roster","confirmed debit");
    transfer();transfer();transfer();transfer();transfer();transfer();
    ok(!collectionBusy()&&!running&&sweepClicks==1,"no second sweep below reserve");
    sent=[];button("train");button("train");
    collectionStatus("stop");ok(!running&&!collectionBusy()&&!flSpend,"manual stop releases reservation");
    sent=[];button("train");button("train");who.uin=11;flCollectionTick();ok(!flBatch&&sent.length==1,"identity change cancels");
    host=null;flCollectionTick();ok(!flBar&&!flPanel,"cleanup");
    ExternalInterface.call("statsResult",true,checks.join(" / "));
   }catch(err:*){ExternalInterface.call("statsResult",false,checks.join(" / ")+" ERROR "+String(err));}
  }
  private static function finish():void{
   if(!flBatch)throw Error("batch stopped "+flMsg.text);
   flBatch.cmd.dispatchEvent(new Event("finish"));flBatchStep();
  }
 }
}
import flash.display.Sprite;
import flash.events.EventDispatcher;
dynamic class MockCard extends Sprite {}
dynamic class MockReply extends EventDispatcher {
 public static const PROTO_STRENGTHEN_PROPERTY_TYPE_NINJA_ATTACK:int=4;
 public static const NORMAL:int=1,ELITE:int=3,COMPLETE:int=2,RUNNING:int=1,DUNGEON:int=1;
 public static function get singleton():Object{return {selfInfo:CollectionProbe.who};}
 public static function collectionAllowed():Boolean{return true;}
 public function MockReply(...args){}
 public function call():void{CollectionProbe.sent.push(this);}
}
