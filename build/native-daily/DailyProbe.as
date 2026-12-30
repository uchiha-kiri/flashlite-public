package com.tencent.morefun.naruto.plugin.ui.box {public class BoxManager {public static var showingList:Array=[];public static function hide(box:Object):void{box.close();}}}
package com.tencent.morefun.naruto.plugin.exui.loading {import flash.display.DisplayObject;public class NarutoLoading{public static var currentLoadingView:DisplayObject;}}
package base {import flash.events.EventDispatcher;public class ApplicationData extends EventDispatcher {public static var singleton:ApplicationData=new ApplicationData();public var guildBeastMMDungeonOpenFlag:Boolean=false;public var selfInfo:Object={dianquan:160,yuanbao:500};public var globelInfo:Object={sceneId:1,sceneToId:1};}}
package fixture {
 import flash.display.*;import flash.events.*;import com.tencent.morefun.naruto.plugin.ui.box.BoxManager;
 public class Box extends MovieClip {
  public var isShow:Boolean=true,modal:Boolean=true,content:Object;
  public function Box(){content=new MovieClip();addChild(content);State.root.addChild(this);BoxManager.showingList.push(this);}
  public function close():void{isShow=false;if(parent)parent.removeChild(this);var i:int=BoxManager.showingList.indexOf(this);if(i>=0)BoxManager.showingList.splice(i,1);}
 }
}
package fixture {import com.tencent.morefun.naruto.plugin.exam.view.ExamPanel;import com.tencent.morefun.naruto.plugin.exam.view.TeamExamPanel;
 import flash.display.*;import flash.events.*;import com.tencent.morefun.naruto.plugin.ui.box.BoxManager;
 public class State {
  public static var root:Sprite,exam:Object,team:Object,list:Array,stock:Object,counts:Object,pending:Array=[],mode:String="";
  public static function button(parent:DisplayObjectContainer,fn:Function=null):MovieClip{var b:MovieClip=new MovieClip();b.enabled=true;b.graphics.beginFill(0x5599ff);b.graphics.drawRect(0,0,20,15);b.graphics.endFill();parent.addChild(b);if(fn!=null)b.addEventListener(MouseEvent.CLICK,fn);return b;}
  public static function later(fn:Function):void{pending.push({ticks:2,fn:fn});}
  public static function transition(previous:Box,tween:Object):void{tween.active=true;pending.push({ticks:6,fn:function():void{tween.active=false;if(previous)previous.close();}});}
  public static function advance():void{var old:Array=pending;pending=[];for each(var p:Object in old){if(--p.ticks<=0)p.fn();else pending.push(p);}}
  public static function reset(kind:String=""):void{
   for each(var b:Object in BoxManager.showingList.concat())b.close();pending=[];mode=kind;
   exam={currentLevel:541,maxLevels:540,timesLeft:1};team={teamExamOpenFlag:true,teamExamInfo:{canRaids:true}};
   list=[];for(var i:int=0;i<3;i++)list.push({id:100+i,passUpperCount:2,passCount:0,isRadius:true,unlocked:true});
   stock={itemData:{id:12345,name:"体力药水（小）",num:1},price:5000,setting:null};
   counts={reset:0,team:0,single:0,cancel:0,illusion:0,confirm:0,rewards:0,potion:0,market:0,manualDialogs:0,originalBuy:0,sweepConfirm:0};
   counts.ignoredSwitch=0;counts.earlyAction=0;counts.teamSwitch=0;counts.singleSwitch=0;
   if(mode=='exam_transition_done'){exam.timesLeft=0;team.teamExamInfo.canRaids=false;}
   base.ApplicationData.singleton.selfInfo.dianquan=160;
  }
  public static function switchTeam():void{new TeamExamPanel();}
  public static function switchSingle():void{for each(var b:Object in BoxManager.showingList.concat())b.close();new ExamPanel();}
 }
}
package exam.cmd {import com.tencent.morefun.naruto.plugin.exam.view.ExamPanel;import com.tencent.morefun.naruto.plugin.dungeon.view.wipeout.UniversalWipeoutWindow;import fixture.State;public class OpenExamPanelCommand {public function call():void {new ExamPanel();if(State.mode=='exam_existing_done'||State.mode=='exam_existing_running'){var s:int=State.mode=='exam_existing_done'?2:1;State.mode='';new UniversalWipeoutWindow(s);}}}}
package idol.command {import com.tencent.morefun.naruto.plugin.idol.view.IdolMainView;public class OpenIdolCommand {public function call():void{new IdolMainView();}}}
package universeFuzion.command {import com.tencent.morefun.naruto.plugin.universeFuzion.bet.view.BetShopView;public class OpenBetShopCommand {public function OpenBetShopCommand(n:int){}public function call():void{new BetShopView();}}}
package rankingStore.cmd {import com.tencent.morefun.naruto.plugin.rankingstore.view.BlackMarketStorePanel;public class OpenBlackMarketCommand {public function call():void{new BlackMarketStorePanel();}}}
package com.tencent.morefun.naruto.plugin.exam {public class ExamPlugin{}}
package com.tencent.morefun.naruto.plugin.idol {public class InfiniteIdolPlugin{}}
package com.tencent.morefun.naruto.plugin.universeFuzion {public class UniverseFuzionPlugin{}}
package com.tencent.morefun.naruto.plugin.dungeon {public class DungeonPlugin{}}
package com.tencent.morefun.naruto.plugin.rankingstore {public class RankingStorePlugin{}}
package com.tencent.morefun.naruto.plugin.hud {public class HudPlugin{public function initialize():void{}}}
package com.tencent.morefun.naruto.plugin.exam.view {import com.tencent.morefun.naruto.plugin.dungeon.view.wipeout.UniversalWipeoutWindow;
 import fixture.*;import flash.display.*;import flash.events.*;
 public class ExamPanel extends Box {
  private var _ui:MovieClip=new MovieClip(),_data:Object=State.exam,_functionBar:Object={},_model:Object=State.team,_showTween:Object={active:false},_switchBtn:Object={enable:true};
  public function ExamPanel(previous:Box=null){super();if(previous)State.transition(previous,_showTween);addChild(_ui);_ui.background=new MovieClip();_ui.addChild(_ui.background);_ui.background.switchBtn=State.button(_ui.background,function(e:Event):void{if(_showTween.active){State.counts.ignoredSwitch++;return;}State.counts.teamSwitch++;if(State.mode.indexOf('exam_transition')==0)new TeamExamPanel(thisPanel);else{close();State.switchTeam();}});var thisPanel:Box=this;}
  public function AI__clickResetButton():Boolean{if(_showTween.active)State.counts.earlyAction++;if(_data.timesLeft<=0)return false;State.counts.reset++;State.later(function():void{State.exam.timesLeft--;State.exam.currentLevel=1;});return true;}
  public function AI__clickRaidButton():Boolean {if(_showTween.active)State.counts.earlyAction++;new UniversalWipeoutWindow();return true;}
 }
}
package com.tencent.morefun.naruto.plugin.exam.view {import com.tencent.morefun.naruto.plugin.dungeon.view.wipeout.TeamExamWipeoutWindow;
 import fixture.*;import flash.display.*;import flash.events.*;
 public class TeamExamPanel extends Box {
  private var _ui:MovieClip=new MovieClip(),_model:Object=State.team,_showTween:Object={active:false};
  public function TeamExamPanel(previous:Box=null){super();if(previous)State.transition(previous,_showTween);addChild(_ui);_ui.background=new MovieClip();_ui.addChild(_ui.background);_ui.background.switchBtn=State.button(_ui.background,function(e:Event):void{if(_showTween.active){State.counts.ignoredSwitch++;return;}State.counts.singleSwitch++;if(State.mode.indexOf('exam_transition')==0)new ExamPanel(thisPanel);else{close();State.switchSingle();}});var thisPanel:Box=this;
   _ui.raidButton=State.button(_ui,function(e:Event):void{if(_showTween.active)State.counts.earlyAction++;State.counts.team++;State.later(function():void{State.team.teamExamInfo.canRaids=false;new TeamExamWipeoutWindow();});});}
 }
}
package com.tencent.morefun.naruto.plugin.dungeon.view.wipeout {
 import fixture.*;import flash.display.*;import flash.events.*;
 public class TeamExamWipeoutWindow extends Box {private var _ui:MovieClip=new MovieClip();public function TeamExamWipeoutWindow(){super();addChild(_ui);_ui.confirm=State.button(_ui,function(e:Event):void{State.counts.rewards++;close();});}}
}
package com.tencent.morefun.naruto.plugin.dungeon.view.wipeout {
 import fixture.*;import flash.display.*;import flash.events.*;
 public class UniversalWipeoutWindow extends Box {
  private var _view:MovieClip=new MovieClip(),_delegate:Object={type:2,model:{state:0,data:{}}};
  public function finishSweep():void{_delegate.model.state=2;}
  public function UniversalWipeoutWindow(initial:int=0){super();_delegate.model.state=initial;if(initial==1)State.later(function():void{_delegate.model.state=2;});addChild(_view);_view.confirmBtn=State.button(_view,function(e:Event):void{
   if(_delegate.model.state==2){State.counts.sweepConfirm++;State.exam.currentLevel=541;close();}else if(_delegate.model.state==1)State.counts.cancel++;
   else{State.counts.single++;if(State.mode=='exam_defer'){State.later(function():void{_delegate.model.state=1;});}else{_delegate.model.state=1;State.later(function():void{_delegate.model.state=2;});}}
  });}
 }
}
package com.tencent.morefun.naruto.plugin.idol.view {import com.tencent.morefun.naruto.plugin.dungeon.view.reward.SimpleDungeonRewardsWindow;
 import fixture.*;import flash.display.*;import flash.events.*;
 public class IdolMainView extends Box {
  private var _mainUI:MovieClip=new MovieClip(),_model:Object={list:State.list},_currD:Object=State.list[0],_lockUI:Boolean=false;
  public function IdolMainView(){super();addChild(_mainUI);_mainUI.tabbarMC=new MovieClip();_mainUI.addChild(_mainUI.tabbarMC);
   for(var i:int=0;i<3;i++){var b:MovieClip=State.button(_mainUI.tabbarMC,select);b.index=i;_mainUI.tabbarMC['bar'+i]=b;}
   _mainUI.battleBar=new MovieClip();_mainUI.addChild(_mainUI.battleBar);_mainUI.battleBar.btn_radius=State.button(_mainUI.battleBar,sweep);
  }
  private function select(e:Event):void{_currD=State.list[e.currentTarget.index];}
  private function sweep(e:Event):void{if(_currD.passCount>=2)throw new Error('oversweep');if(_currD.id==100)new RadiusCheckDialog(confirmRadius);else confirmRadius(1);}
  private function confirmRadius(n:int):void{if(n!=1)return;_lockUI=true;State.counts.illusion++;State.later(function():void{_currD.passCount++;_lockUI=false;new SimpleDungeonRewardsWindow(dungeonList);});}
  private function dungeonList():void{State.counts.rewards++;}
 }
}
package com.tencent.morefun.naruto.plugin.idol.view {
 import fixture.*;import flash.display.*;import flash.events.*;
 public class RadiusCheckDialog extends Box {private var _ui:MovieClip=new MovieClip(),_onOk:Function;public function RadiusCheckDialog(fn:Function){super();_onOk=fn;addChild(_ui);_ui.btnOK=State.button(_ui,function(e:Event):void{State.counts.confirm++;_onOk(1);close();});}}
}
package com.tencent.morefun.naruto.plugin.dungeon.view.reward {
 import fixture.*;import flash.display.*;import flash.events.*;
 public class SimpleDungeonRewardsWindow extends Box {private var _view:MovieClip=new MovieClip(),_notRequestQuitDungeon:Boolean=true,_extraData:Object=true,_callback:Function;
  public function SimpleDungeonRewardsWindow(fn:Function){super();_callback=fn;addChild(_view);_view.returnBtn=State.button(_view,function(e:Event):void{_callback();close();});}
 }
}
package com.tencent.morefun.naruto.plugin.universeFuzion.bet.view {import com.tencent.morefun.naruto.plugin.universeFuzion.bet.view.render.ShopItemRender2;
 import fixture.*;import flash.display.*;
 public class BetShopView extends Box {
  private var score:int=10000,itemList2:MovieClip=new MovieClip(),itemListInfo2:Array=[State.stock],tabBar:Object={selectedIndex:1},command:Object={setting:null};
  public function BetShopView(){super();addChild(itemList2);
   if(State.mode=='potion_delayed')State.pending.push({ticks:5,fn:function():void{itemList2.addChild(new ShopItemRender2());}});
   else itemList2.addChild(new ShopItemRender2());
   if(State.mode=='no_points')score=0;
   if(State.mode=='potion_sold')State.stock.itemData.num=0;
   if(State.mode=='potion_hidden_list')itemList2.visible=false;
  }
 }
}
package com.tencent.morefun.naruto.plugin.universeFuzion.bet.view.render {
 import fixture.*;import flash.display.*;
 public class ShopItemRender2 extends MovieClip {private var _data:Object=State.stock,num:MovieClip=new MovieClip(),buyButton:MovieClip;
  public function ShopItemRender2(){super();num.value=1;addChild(num);buyButton=State.button(this);
   if(State.mode=='potion_alpha')buyButton.alpha=0;
   if(State.mode=='potion_disabled'||State.mode=='potion_delayed_enabled')buyButton.enabled=false;
   if(State.mode=='potion_delayed_enabled')State.pending.push({ticks:5,fn:function():void{buyButton.enabled=true;}});
   if(State.mode=='potion_stale')_data={itemData:{id:State.stock.itemData.id,name:State.stock.itemData.name,num:1},price:1,setting:null};
  }
  private function onAskResult(n:int):void{if(n!=4||num.value!=1)throw new Error('wrong purchase');State.counts.potion++;if(State.mode!='potion_no_reply')State.later(function():void{State.stock.itemData.num=0;});}
 }
}
package com.tencent.morefun.naruto.plugin.rankingstore.view {import com.tencent.morefun.naruto.plugin.rankingstore.view.items.StoreItems;
 import fixture.*;import flash.display.*;
 public class BaseStorePanel extends Box {
  protected var _ui:MovieClip=new MovieClip(),_data:Object,_items:Object;
  public function BaseStorePanel(store:int=3){super();addChild(_ui);var item:Object={id:999,index:0,storeType:3,name:'体力药水',num:1,price:80,payingItemId:11100002,onlyGoldLimit:0,soldOut:false};
   if(State.mode=='no_coupons')base.ApplicationData.singleton.selfInfo.dianquan=79;
   if(State.mode=='wrong_item')item.name='雷神之玉';if(State.mode=='expensive')item.price=81;
   item.storeType=store;item.discountPersent=store==10?9:10;if(store==10)item.payingItemId=11300003;
   if(State.mode.indexOf('small_bundle')==0){
    item.name='体力药水（小）';item.num=2;
    if(State.mode=='small_bundle_ascii')item.name=' 体力药水 (小) ';
    if(State.mode=='small_bundle_cheap')item.price=40;
    if(State.mode=='small_bundle_expensive')item.price=81;
    if(State.mode=='small_bundle_poor')base.ApplicationData.singleton.selfInfo.dianquan=79;
    if(State.mode=='small_bundle_sold')item.soldOut=true;
    if(State.mode=='small_bundle_gold')item.onlyGoldLimit=1;
    if(State.mode=='small_bundle_three')item.num=3;
    if(State.mode=='small_bundle_wrong')item.name='雷神之玉';
   }
   if(State.mode.indexOf('copper')==0){item.name='解毒剂';item.num=3;item.payingItemId=11000001;item.price=15000;if(State.mode=='copper_poor')base.ApplicationData.singleton.selfInfo.money=1000;}
   if(State.mode.indexOf('copper_ready_')==0){item.name='烤肉';item.num=5;item.price=100000;
    if(State.mode=='copper_ready_poor')base.ApplicationData.singleton.selfInfo.money=99999;
    if(State.mode=='copper_ready_managed')item.trusteeship=1;
   }
   _data={type:store,items:[item]};_items=new StoreItems(_ui,item);
   if(State.mode.indexOf('copper_ready_')==0){
    for(var k:int=1;k<=3;k++){var other:Object={id:1000+k,index:k,storeType:store,name:k==1?'极光盾封':k==2?'空陈之玉':'天天',num:k==3?5:3,price:k==1?22500:k==2?20000:50000,payingItemId:11000001,onlyGoldLimit:0,soldOut:State.mode=='copper_ready_screenshot',discountPersent:10};_data.items.push(other);_items.add(_ui,other);}
    for(k=4;k<=5;k++){other={id:1000+k,index:k,storeType:store,name:'非药水点券商品',num:3,price:35,payingItemId:11100002,onlyGoldLimit:0,soldOut:false,discountPersent:10};_data.items.push(other);_items.add(_ui,other);}
   }
   if(State.mode=='copper_mixed'){var c:Object={id:1000,index:1,storeType:store,name:'体力药水',num:1,price:80,payingItemId:11100002,onlyGoldLimit:0,soldOut:false,discountPersent:10};_data.items.push(c);_items.add(_ui,c);}
  }
 }
}
package com.tencent.morefun.naruto.plugin.rankingstore.view {public class BlackMarketStorePanel extends BaseStorePanel {public function BlackMarketStorePanel(){super();}}}
package com.tencent.morefun.naruto.plugin.rankingstore.view.items {
 import fixture.*;import flash.display.*;
 public class StoreItems {protected var _items:Array=[];public function StoreItems(parent:MovieClip,data:Object){if(State.mode=='copper_ready_missing')State.pending.push({ticks:6,fn:function():void{add(parent,data);}});else add(parent,data);}public function add(parent:MovieClip,data:Object):void{_items.push(data.storeType==10?new XingJiaoStoreItem(parent,data):new BlackMarketStoreItem(parent,data));}}
}
package fixture {public class ConfirmCommand {public var text:String,flags:uint=3,modal:Boolean=true,closedFun:Function;public function ConfirmCommand(t:String,fn:Function){text=t;closedFun=fn;}public function call():void{State.counts.manualDialogs++;}}}
package com.tencent.morefun.naruto.plugin.rankingstore.view.items {
 import fixture.*;import flash.display.*;import flash.events.*;
 public class StoreItem {
  protected var _data:Object,_buyButton:MovieClip,_ui:MovieClip;private var buyNum:int=0;
  public function StoreItem(parent:MovieClip,data:Object){_data=data;_ui=parent;_buyButton=State.button(parent,onBuy);
   if(data.index==0&&(State.mode=='copper_ready_hidden'||State.mode=='copper_ready_screenshot')){_buyButton.visible=false;State.pending.push({ticks:6,fn:function():void{_buyButton.visible=true;}});}
   if(data.index==0&&(State.mode=='copper_ready_disabled'||State.mode=='copper_ready_blocked')){_buyButton.enabled=false;if(State.mode=='copper_ready_disabled')State.pending.push({ticks:6,fn:function():void{_buyButton.enabled=true;}});}
  }
  protected function onBuy(e:MouseEvent):void{State.counts.originalBuy++;if(State.mode=='password')return;confirmToBuy(_data.price+(_data.payingItemId==11000001?'铜币':'点券')+'购买'+_data.name,_data.num);}
  protected function confirmToBuy(text:String,n:int=-1):void{buyNum=n;var cmd:ConfirmCommand=new ConfirmCommand(text,onConfirmBuying);cmd.call();}
  private function onConfirmBuying(n:int):void{if(n!=1||buyNum!=_data.num)throw new Error('bad confirm');State.counts.market++;if(State.mode=='copper_ready_no_receipt')return;State.later(function():void{_data.soldOut=true;if(_data.payingItemId==11000001)base.ApplicationData.singleton.selfInfo.money-=_data.price;else base.ApplicationData.singleton.selfInfo.dianquan-=_data.storeType==10?Math.floor(_data.price*_data.num*_data.discountPersent/10):_data.price;});}
 }
}
package com.tencent.morefun.naruto.plugin.rankingstore.view.items {import flash.display.*;public class BlackMarketStoreItem extends StoreItem {public function BlackMarketStoreItem(p:MovieClip,d:Object){super(p,d);}}}
package {import com.tencent.morefun.naruto.plugin.exam.view.ExamPanel;import com.tencent.morefun.naruto.plugin.hud.HudPlugin;
 import flash.display.*;import flash.events.*;import flash.external.ExternalInterface;import flash.system.Security;import flash.utils.getDefinitionByName;import fixture.*;
 public class DailyProbe extends Sprite {
  public function DailyProbe(){super();Security.allowDomain('game.huoying.qq.com');ExternalInterface.addCallback('fixture',fixture);ExternalInterface.addCallback('timedDebug',timedDebug);var at:String='State.root';
   loaderInfo.uncaughtErrorEvents.addEventListener(UncaughtErrorEvent.UNCAUGHT_ERROR,function(e:UncaughtErrorEvent):void{ExternalInterface.call('fixtureError',String(e.error));e.preventDefault();});
   try{State.root=this;at='State.reset';State.reset();at='Tasks.reset';Tasks.reset();at='Hud.initialize';new HudPlugin().initialize();
   var shield:Sprite=new Sprite();shield.graphics.beginFill(0);shield.graphics.drawRect(0,0,320,220);shield.graphics.endFill();addChild(shield);
   }catch(err:*){ExternalInterface.call('fixtureError','INIT '+at+': '+String(err));}
  }
  public function timedDebug(name:String):Object {try{var c:Class=getDefinitionByName(name) as Class;return {ok:true,name:name};}catch(e:*){return {ok:false,name:name,error:String(e),stack:e is Error?Error(e).getStackTrace():''};}}
  public function fixture(op:String,arg:String=''):Object {
   if(op=='ninja_props')return NinjaPropsFixture.invoke(arg);
   if(op=='world_sage_result'){
    try{
     WorldFixture.sage.catch_overNotify={};
     var resultClass:Class=getDefinitionByName("com.tencent.morefun.naruto.plugin.pvpBattlefield.view.fightResultView.FightResultPanel") as Class;
     new resultClass();return {ok:true};
    }catch(resultError:*){return {error:String(resultError)};}
   }
   if(op=='boss_ended_no_fight'){TimedFixture.world.isFinish=true;base.ApplicationData.singleton.globelInfo={sceneId:1,sceneToId:1};return true;}
   if(op=='recovery_final'){try{
    State.mode='ge_final';var atFinal:String='self';base.ApplicationData.singleton.selfInfo.uin=100;atFinal='view';
    var finalClass:Class=getDefinitionByName("com.tencent.morefun.naruto.plugin.gvg.view.GVGMainView") as Class;var finalView:Object=new finalClass();atFinal="data";
    GuildEventsFixture.local.battleStatus=4;GuildEventsFixture.local.battleRound=3;
    GuildEventsFixture.local.show_next_time_boo=true;GuildEventsFixture.local.show_next_time={startHour:20,startMin:15};
    GuildEventsFixture.local.battle_field_data=[{battle_result:1,playerArr:[{playerKey:{uin:100}}]}];return true;}catch(finalError:*){return {error:String(finalError),at:atFinal};}
   }
   if(op=='recovery_busy'){Tasks.ai.start();return true;}
   if(op=='ge_next_round'){
    GuildEventsFixture.local.battleStatus=4;GuildEventsFixture.local.battleRound=4;
    GuildEventsFixture.local.show_next_time_boo=true;GuildEventsFixture.local.show_next_time={startHour:20,startMin:15};return true;
   }
   if(op=='ge_round_started'){
    GuildEventsFixture.local.battleStatus=3;GuildEventsFixture.local.battleRound=5;
    GuildEventsFixture.local.show_next_time_boo=false;return true;
   }
   if(op=='hub_data'){ActivityRewardsFixture.hubTest(arg=='done');return true;}
   if(op=='cat_clock'){TimedFixture.main.lobbyTimer(int(arg));return true;}
   if(op=='cat_back_home'){base.ApplicationData.singleton.globelInfo={sceneId:2015001,sceneToId:2015001};return true;}
   if(op=='cat_huds'){var hudCount:int=0;for each(var hud:Object in com.tencent.morefun.naruto.plugin.ui.box.BoxManager.showingList)if(hud.isShow&&flash.utils.getQualifiedClassName(hud).indexOf('KnowledgeTestMainView')>=0)hudCount++;return hudCount;}
   if(op=='board_create'){try{var bc:Class=getDefinitionByName('com.tencent.morefun.naruto.plugin.task.views.TaskTrackPanel') as Class;new bc();return {ok:true};}catch(be:*){return {error:String(be),stack:be is Error?Error(be).getStackTrace():''};}}if(op=='board_narrow')BoardFixture.panel.narrow();if(op=='board_counts'){BoardFixture.normal=int(arg.split(',')[0]);BoardFixture.small=int(arg.split(',')[1]);}if(op=='board_stats')return BoardFixture.stats();if(op=='board_native_refresh')BoardFixture.panel.nativeRefresh();if(op=='board_link')BoardFixture.panel.link(arg);
   if(op=='gift_click')return GiftFixture.click();if(op=='gift_stats')return GiftFixture.stats;if(op=='gift_late'&&GiftFixture.late!=null)GiftFixture.late();if(op=='gift_bad')GiftFixture.data.taskInfo=[GiftFixture.item(2000,1)];if(op=='gift_destroy')GiftFixture.panel.destroy();if(op=='gift_received_preserved'){for each(var gi:Object in GiftFixture.data.taskInfo)if(gi.index==90)return true;return false;}if(op=='world_stats')return WorldFixture.stats;if(op=='ge_stats')return GuildEventsFixture.stats;if(op=='ge_finish')GuildEventsFixture.finishWar();if(op=='group_stats')return GroupFixture.stats;if(op=='group_notify')GroupFixture.notify();if(op=='group_notify_ui')GroupFixture.notify(true);if(op=='group_join')GroupFixture.join();if(op=='group_changed')GroupFixture.changed();if(op=='group_formation')return {index:GroupFixture.formation};if(op=='group_battle')Tasks.begin('jinchuuriki',function():void{});
   if(op=='connection')return ConnectionFixture.configure(arg);
   if(op=='definition'){var at:String='command';try{getDefinitionByName('exam.cmd.OpenExamPanelCommand');at='box';getDefinitionByName('fixture.Box');at='panel';getDefinitionByName('com.tencent.morefun.naruto.plugin.exam.view.ExamPanel');at='new_box';var q:Box=new Box();q.close();at='new_panel';q=new ExamPanel();q.close();return {exists:true};}catch(e:*){return {error:at+':'+String(e)};}}
   if(op=='reset'){State.reset(arg);Tasks.reset();HomeFixture.reset();GuildFixture.reset();OnlineFixture.reset();SealedFixture.reset();}if(op=='home_stats')return HomeFixture.stats;if(op=='guild_stats')return GuildFixture.stats;if(op=='online_stats')return OnlineFixture.stats;if(op=='finish_sweep'){for each(var wb:Object in com.tencent.morefun.naruto.plugin.ui.box.BoxManager.showingList)if('finishSweep' in wb)wb.finishSweep();}if(op=='sealed_stats')return {moves:SealedFixture.moves,stops:SealedFixture.stops,queries:SealedFixture.queries,routes:SealedFixture.routes};if(op=='tasks')return Tasks.stats;if(op=='advance')State.advance();if(op=='modal')new Box();if(op=='announcement'){var popupClass:Class=getDefinitionByName('com.tencent.morefun.naruto.plugin.operatingActivity.core.OAEntryView') as Class;new popupClass();}if(op=='preflight_box')new PreflightBox(arg);if(op=='preflight_stats')return PreflightBox.stats;if(op=='village_scene'){var n:int=int(arg);base.ApplicationData.singleton.globelInfo={sceneId:n,sceneToId:n};}if(op=='village_stats')return VillageFixture.stats;
   if(op=='home_scene')base.ApplicationData.singleton.globelInfo={sceneId:2015099,sceneToId:2015099};
   if(op=='sealed_remove')SealedFixture.model.npcs=[];
   if(op=='reset'){SpacetimeFixture.reset();ResourceFixture.reset();SigninFixture.reset();WorshipFixture.reset();TimedFixture.reset();try{ArenaFixture.reset();}catch(arenaReset:*){return {fixtureError:'reset '+String(arenaReset)};}GroupFixture.reset();GuildEventsFixture.reset();WorldFixture.reset();GiftFixture.reset();if(State.mode.indexOf('guild_')==0)GuildFixture.reset();}if(op=='arena_first_user')base.ApplicationData.singleton.selfInfo={uin:4096,role:0,svrId:310};if(op=='arena_stats')return ArenaFixture.stats;if(op=='arena_button')return ArenaFixture.panel&&ArenaFixture.panel.hasQuickButton();if(op=='arena_button_details')return ArenaFixture.panel?ArenaFixture.panel.quickButtonDetails():{};if(op=='timed_stats')return TimedFixture.stats;if(op=='cat_transition')TimedFixture.main.transition();if(op=='worship_stats')return WorshipFixture.stats;if(op=='worship_medicine')return WorshipFixture.medicine;if(op=='worship_open')WorshipFixture.open();if(op=='worship_late_reply'&&WorshipFixture.late!=null)WorshipFixture.late();if(op=='signin_stats')return SigninFixture.stats;if(op=='signin_late_reply'&&SigninFixture.late!=null)SigninFixture.late();if(op=='resource_stats')return {stats:ResourceFixture.stats,requests:ResourceFixture.requests};
   if(op=='arena_first_open'){
    try{
     base.ApplicationData.singleton.selfInfo={uin:uint(arg),role:0,svrId:310};
     var arenaMain:Class=getDefinitionByName('com.tencent.morefun.naruto.plugin.arena.view.MainView') as Class;
     new arenaMain();return true;
    }catch(arenaOpen:*){return {fixtureError:'open '+String(arenaOpen)};}
   }
   if(op=='arena_first_click')return ArenaFixture.panel&&ArenaFixture.panel.clickFirst();
   if(op=='arena_fit'&&ArenaFixture.panel){ArenaFixture.panel.resizeControls(arg);return true;}
   if(op=='arena_first_details')return ArenaFixture.panel?ArenaFixture.panel.firstButtonDetails():{};
   if(op=='spacetime_stats')return SpacetimeFixture.stats;
   if(op=='team_closed'){Tasks.hub.open=false;Tasks.hub.itemDatas=[{id:16}];}
   if(op=='team_open'){Tasks.hub.open=true;Tasks.hub.itemDatas=[{id:16}];}
   if(op=='team_remaining')return {remaining:Tasks.team.todayRemains};
   if(op=='balance')return {money:base.ApplicationData.singleton.selfInfo.money,coupons:base.ApplicationData.singleton.selfInfo.dianquan};
   if(op=='market_guard'){var marketPanel:Object=com.tencent.morefun.naruto.plugin.ui.box.BoxManager.showingList[0];var offer:Object=marketPanel.__flDailyRead()[1].items[0];var guard:Class=getDefinitionByName('flashlite.CouponGuard') as Class;return {allowed:guard['allowed'](offer,offer.price)};}
   if(op=='close')for each(var b:Object in com.tencent.morefun.naruto.plugin.ui.box.BoxManager.showingList.concat())b.close();
   if(op=='manual_market'){var panel:Object=com.tencent.morefun.naruto.plugin.ui.box.BoxManager.showingList[0];var items:Object=panel.__flDailyRead()[2];items.__flDailyRead()[0][0].__flDailyRead()[1].dispatchEvent(new MouseEvent(MouseEvent.CLICK,true));}
   return State.counts;
  }
 }
}

package rankingStore.cmd {import com.tencent.morefun.naruto.plugin.rankingstore.view.XingJiaoStorePanel;public class OpenXingJiaoCommand{public function call():void{new XingJiaoStorePanel();}}}
package com.tencent.morefun.naruto.plugin.rankingstore.view {public class XingJiaoStorePanel extends BaseStorePanel{public function XingJiaoStorePanel(){super(10);}}}
package com.tencent.morefun.naruto.plugin.rankingstore.view.items {import flash.display.MovieClip;public class XingJiaoStoreItem extends StoreItem {public function XingJiaoStoreItem(p:MovieClip,d:Object){super(p,d);}private function getPrice():int{return Math.floor(_data.price*_data.num*_data.discountPersent/10);}}}

package fixture {import flash.text.TextField;import flash.events.*;
 public class PreflightBox extends Box {
  public static var stats:Object={closed:0,approved:0};private var kind:String;
  public function PreflightBox(k:String){kind=k;var text:TextField=new TextField();text.text=k=="disconnect"?"你已掉线，请重新登录游戏":"消耗500元宝，是否购买？";content.addChild(text);var b:Object=State.button(content,function(e:Event):void{stats.approved++;close();});b.label="确定";}
  override public function close():void{stats.closed++;if(kind=="delayed"){State.later(finish);return;}super.close();if(kind=="layer")new PreflightBox("purchase");}
  private function finish():void{super.close();}
 }
}

package fixture {import base.ApplicationData;import flash.events.*;public class VillageFixture {
 public static var stats:Object={returns:0,guildLeaves:0};
 public static function move(cmd:EventDispatcher,kind:String):void{stats[kind]++;State.later(function():void{ApplicationData.singleton.globelInfo={sceneId:2015002,sceneToId:2015002};cmd.dispatchEvent(new Event("finish"));});}
}}
package player.commands {import fixture.*;import flash.events.*;public class RequestGohomeCommand extends EventDispatcher {public function call():void{VillageFixture.move(this,"returns");}}}
package guide.def {public class GuildSceneRequestTypeDef {public static const LEAVE_GO_HOME:int=3;}}
package guide.command {import fixture.*;import flash.events.*;public class RequestEnterOrQuitGuildBaseCommand extends EventDispatcher {public function RequestEnterOrQuitGuildBaseCommand(k:int){if(k!=3)throw new Error("wrong guild exit");}public function call():void{VillageFixture.move(this,"guildLeaves");}}}

package com.tencent.morefun.naruto.plugin.task {public class TaskPlugin{}}
package fixture {public class BoardFixture {public static var normal:int=3,small:int=4,bagOpens:int=0;public static var panel:Object;public static function stats():Object{return {text:panel.text,refreshes:panel.refreshes,originalClicks:panel.originalClicks,bagOpens:bagOpens,layout:panel.layout};}}}
package com.tencent.morefun.naruto.plugin.task.views {
 import flash.display.*;import flash.events.*;import flash.text.*;import fixture.*;
 public class TaskTrackPanel extends Sprite {
  private var taskTrackPanelUI:Object;public var refreshes:int=0,originalClicks:int=0;
  public function TaskTrackPanel(){
   var ui:MovieClip=new MovieClip();ui.body=new MovieClip();ui.addChild(ui.body);ui.body.txt=new TextField();ui.body.txt.width=250;ui.body.txt.height=150;ui.body.txt.multiline=true;ui.body.addChild(ui.body.txt);addChild(ui);taskTrackPanelUI=ui;
   ui.body.txt.addEventListener(TextEvent.LINK,function(e:TextEvent):void{originalClicks++;});
   BoardFixture.panel=this;State.root.addChild(this);nativeRefresh();
  }
  public function nativeRefresh():void{taskTrackPanelUI.body.txt.htmlText='<p>原有通缉任务</p>';}
  public function get text():String{return taskTrackPanelUI.body.txt.text;}
  public function get layout():Object{var t:TextField=taskTrackPanelUI.body.txt;return {wordWrap:t.wordWrap,multiline:t.multiline,width:t.width,lines:t.numLines,maxScroll:t.maxScrollV};}
  public function narrow():void{taskTrackPanelUI.body.scrollBar=new MovieClip();taskTrackPanelUI.body.scrollBar.x=188;}
  public function link(value:String):void{taskTrackPanelUI.body.txt.dispatchEvent(new TextEvent(TextEvent.LINK,false,false,value));}
  private function textChanged():void{refreshes++;}private function refreshIcons():void{}private function refreshGuide():void{}
 }
}

package crew.cmd {import fixture.BoardFixture;public class OpenCrewCommand {public function OpenCrewCommand(a:int=1,b:uint=1,c:Object=null,d:int=-1){if(a!=1||b!=1||d!=0)throw new Error("wrong bag target");}public function call():void{BoardFixture.bagOpens++;}}}

package com.tencent.morefun.naruto.plugin.operatingActivity.core {import fixture.Box;public class OAEntryView extends Box {public function OAEntryView(){super();modal=false;}}}
