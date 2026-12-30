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

package fixture {
 import flash.events.*;import flash.display.*;import task.defs.TaskStateDef;
 import com.tencent.morefun.naruto.plugin.ui.box.BoxManager;
 import com.tencent.morefun.naruto.plugin.prewar.executer.PrewarExecuter;
 import com.tencent.morefun.naruto.plugin.ai.executer.AILogicExecuter;
 import com.tencent.morefun.naruto.plugin.crew.module.bag.gift.CommGiftView;
 import com.tencent.morefun.naruto.plugin.expeditionary.newExpedition.view.ExpeditionaryMainView;
 import com.tencent.morefun.naruto.plugin.expeditionary.newExpedition.model.ExpeditionModel;
 import com.tencent.morefun.naruto.plugin.dungeon.view.teamNewDungeon.TeamNewDungeonPanel;
 import com.tencent.morefun.naruto.plugin.dungeon.view.reward.TeamNewDungeonRewardPanel;
 import com.tencent.morefun.naruto.plugin.befallDungeon.view.window.BefallDungeonChallengeWindow;
 import com.tencent.morefun.naruto.plugin.befallDungeon.view.window.BefallDungeonAwardPanel;
 import com.tencent.morefun.naruto.plugin.rankbattle.view.RankbattlePanelView;
 import com.tencent.morefun.naruto.plugin.universeFuzion.MainPanelView;
 public class Tasks {
  public static var battle:Battle,pre:PrewarExecuter,ai:AILogicExecuter;
  public static var survival:Object,team:Object,rank:Object,strong:Object,quiz:Object,stats:Object,taskModel:Object,hub:Object;
  public static var finish:Function,kind:String;
  public static function reset():void {
   if(!battle)battle=new Battle();if(!pre)pre=new PrewarExecuter();if(!ai)ai=new AILogicExecuter();
   battle.reset();pre.reset();ai.reset();finish=null;stats={battles:0,ready:0,auto:0,claims:0,resets:0,answers:0,quizRewards:0,wanted:0,wantedStarts:0,quick:0};
   survival=new ExpeditionModel();survival.expeditionInfo={score:0,maxScore:220,remainResetCount:1,stageInfoAry:stages(),boxDataAry:[],carryNinjaCount:4,hasDeadNinjaCount:0};
   stats.rewardPopups=0;stats.rewardClosed=0;
   if(State.mode.indexOf('survival_')==0){survival.expeditionInfo.score=220;survival.expeditionInfo.remainResetCount=0;}
   team=new TeamQuotaFixture();rank={playerInfo:{leftTimes:5}};strong={remainCount:6,levels:[{strength:10},{strength:20},{strength:30}]};
   base.ApplicationData.singleton.selfInfo.strength=State.mode=='strong_poor'?19:State.mode=='strong_exact'?20:100;
   if(State.mode=='strong_unknown')strong.levels[1]={};
   stats.teamOpens=0;stats.teamEntries=0;
   hub={itemDatas:State.mode=='team_unknown'?[]:[{id:16}],open:State.mode!='team_closed',isDoingByActivityId:function(id:int):Boolean{if(id!=101)throw new Error('wrong activity id');return hub.open;}};
   quiz={question:'鸣人的梦想是什么？',answerList:['火影','厨师','商人','医生'],remainderQuestion:9,rightQuestion:0,hasHasOpenRewardBox:false,hasOpenRewardBox:false};
   if(State.mode=='quiz_last')quiz.remainderQuestion=0;
   if(State.mode=='quiz_claimed'||State.mode=='quiz_reward'){quiz.hasHasOpenRewardBox=true;quiz.hasOpenRewardBox=State.mode=='quiz_claimed';quiz.remainderQuestion=0;}
   taskModel={wantedRemainderNum:2,entries:[{state:TaskStateDef.RECEIVE_ABLE}],getTaskInfosByType:function(n:int):Array{return taskModel.entries;}};
   if(State.mode.indexOf('wanted_')==0){
    taskModel.wantedRemainderNum=0;
    if(State.mode=='wanted_empty')taskModel.entries=[];
    if(State.mode=='wanted_received')taskModel.entries=[{state:TaskStateDef.RECEIVED}];
    if(State.mode=='wanted_claimable')taskModel.entries=[{state:TaskStateDef.COMMIT_ABLE}];
    if(State.mode=='wanted_finished')taskModel.entries=[{state:TaskStateDef.COMMITED}];
    if(State.mode=='wanted_unknown')taskModel.entries=[{state:999}];
    if(State.mode.indexOf('wanted_tail')==0||State.mode=='wanted_partial_stop')taskModel.wantedRemainderNum=1;
   }
  }
  public static function stages():Array {return [{stageId:0,score:80,remainCount:1},{stageId:1,score:60,remainCount:2},{stageId:2,score:40,remainCount:1}];}
  public static function begin(k:String,fn:Function):void {if(battle.isFighting)throw new Error('duplicate battle');kind=k;finish=fn;for each(var b:Object in BoxManager.showingList.concat())b.close();pre.show();}
  public static function settle():void {stats.battles++;finish();if(kind=='survival')new ExpeditionaryMainView();if(kind=='team'){new TeamNewDungeonPanel();new TeamNewDungeonRewardPanel();}if(kind=='strong'){new BefallDungeonChallengeWindow();new BefallDungeonAwardPanel();}if(kind=='rank')new RankbattlePanelView();if(kind=='spacetime')new MainPanelView();}
 }
}
package fixture {
 import flash.events.*;
 import com.tencent.morefun.naruto.plugin.battle.view.BattleView;
 public class Battle extends EventDispatcher {
  public var isFighting:Boolean=false,isWin:Boolean=true,isWatch:Boolean=false,type:int=0,id:int=0;
  public var view:flash.display.Sprite,resultSent:Boolean=false;
  public function update(key:String):void {dispatchEvent(new BattleEvent(key));}
  public function reset():void {isFighting=false;isWin=true;isWatch=false;resultSent=false;if(view&&view.parent)view.parent.removeChild(view);view=null;State.root.removeEventListener(KeyboardEvent.KEY_UP,practiceKey);}
  public function practiceKey(e:KeyboardEvent):void {GroupFixture.stats.skill=e.keyCode;}
  public function result():void {if(!resultSent){resultSent=true;update('showResult');}}
  public function start():void {var at:String='flags';try{isFighting=true;resultSent=false;if(Tasks.kind!='kakashi_study')type=Tasks.kind=='world_boss'?14:Tasks.kind=='escort_robbery'?29:Tasks.kind=='sage_arena'?60:Tasks.kind=='sage_field'?19:Tasks.kind=='practice'?2:Tasks.kind=='guild_beast'?34:Tasks.kind=='rebel'?52:Tasks.kind=='jinchuuriki'?37:Tasks.kind=='rank'?15:Tasks.kind=='spacetime'?32:1;isWatch=State.mode=='quick_watch';if(State.mode=='quick_wrong_type')type=1;if(State.mode=='spacetime_loss')isWin=false;at='construct view';view=new BattleView();at='add view';State.root.addChild(view);if(Tasks.kind=='kakashi_study')State.root.addEventListener(KeyboardEvent.KEY_UP,practiceKey);at='start event';update('start');at='scene event';autoReady=false;update('showFightScene');
   if(Tasks.kind=='arena'){
    if(autoReady)ArenaFixture.stats.readyAtEntry++;
    if(State.mode=='arena_first_short_two')update('showFightScene');
   }
   at='schedule result';State.pending.push({ticks:State.mode=='quick_ignored'?8:4,fn:result});}catch(e:*){flash.external.ExternalInterface.call('fixtureError',at+': '+String(e));throw e;}}
  public var autoReady:Boolean=false;
  public function autoFight():void {
   Tasks.stats.auto++;
   if(State.mode!="arena_first_short_two")autoReady=true;
  }
  public function destroyBttle():void {if(!isFighting||!resultSent)throw new Error('destroy before settlement or duplicate');State.later(function():void{isFighting=false;if(view&&view.parent)view.parent.removeChild(view);view=null;State.root.removeEventListener(KeyboardEvent.KEY_UP,practiceKey);update('end');Tasks.settle();});}
 }
}
package fixture {import flash.events.Event;public class BattleEvent extends Event {public var key:String;public function BattleEvent(s:String){super('update');key=s;}}}
package com.tencent.morefun.framework.apf.core.facade {import fixture.Tasks;import fixture.HomeFixture;import fixture.SealedFixture;import fixture.ConnectionFixture;import fixture.GroupServerPlugin;public class Facade {
 public function retrievePlugin(id:String):Object{return id=="server.INarutoServer"?new GroupServerPlugin():null;}
 private static var inst:Facade=new Facade();public static function getInstance():Facade{return inst;}
 public var model:Object={retrieveModel:function(id:String):Object{return id=='pvpBattleFileModel'||id=='pvpBattleFileArenaModel'?fixture.WorldFixture.sage:id=='crossGvg'?fixture.GuildEventsFixture.cross:id=='mixGvg'?fixture.GuildEventsFixture.mix:id=='team'&&fixture.State.mode.indexOf('group_')==0?fixture.GroupFixture.team:(id=='worship2'&&!fixture.WorshipFixture.field||id=='worship'&&fixture.WorshipFixture.field)?fixture.WorshipFixture.model:id=='guildTech'?{isAlivedPolicyEffect:function(ids:Array):Boolean{return fixture.WorshipFixture.discount;}}:id=='bag'?{getTotalItemNumById:function(id:int):int{return fixture.WorshipFixture.medicine;}}:id=='activityHub'?Tasks.hub:id=='battleStart'?Tasks.battle:id=='task'?Tasks.taskModel:id=='home'?HomeFixture.model:id=='chat'?SealedFixture.chat:id=='npc.NpcModel'?(fixture.State.mode=='world_chase'?fixture.WorldFixture.chaseNPC:fixture.State.mode.indexOf('cat_')==0?fixture.TimedFixture.npcModel:SealedFixture.model):Tasks.team;}};
 public var commandManager:Object={retrieveExecuter:function(id:String):Object{return id=='fixture.quizView'?fixture.TimedFixture.catView:id=='worldBoss.IWorldBoss'?fixture.TimedFixture.view:id=='prewarLogic'?Tasks.pre:id=='aiLogic'?Tasks.ai:null;}};
}}
package expeditionary.command {import com.tencent.morefun.naruto.plugin.expeditionary.newExpedition.view.ExpeditionaryMainView;public class OpenExpeditionaryCommand{public function call():void{new ExpeditionaryMainView();}}}
package hud.data {public class ActivityHubIdDef {public static const TEAM_DUNGEON:int=101;}}
package dungeon.command {import fixture.*;import com.tencent.morefun.naruto.plugin.dungeon.view.teamNewDungeon.TeamNewDungeonPanel;public class OpenTeamDungeonPanelCommand{public function call():void{Tasks.stats.teamOpens++;if(Tasks.hub.open&&State.mode!='team_open_ignored'){var found:Boolean=false;for each(var panel:Object in com.tencent.morefun.naruto.plugin.ui.box.BoxManager.showingList)if(panel is TeamNewDungeonPanel)found=true;if(!found)new TeamNewDungeonPanel();State.later(function():void{Tasks.team.query();});}}}}
package befallDungeon.command {import com.tencent.morefun.naruto.plugin.befallDungeon.view.window.BefallDungeonChallengeWindow;public class OpenBefallDungeonCommand{public function call():void{new BefallDungeonChallengeWindow();}}}
package rankbattle.command {import com.tencent.morefun.naruto.plugin.rankbattle.view.RankbattlePanelView;public class OpenRankbattleCommand{public function call():void{new RankbattlePanelView();}}}
package quiz.command {import com.tencent.morefun.naruto.plugin.quiz.view.QuizPanel;public class OpenQuizPanelCommand{public function call():void{new QuizPanel();}}}
package com.tencent.morefun.naruto.plugin.expeditionary {public class ExpeditionaryPlugin{}}
package com.tencent.morefun.naruto.plugin.prewar {public class PrewarPlugin{}}
package com.tencent.morefun.naruto.plugin.rankbattle {public class RankbattlePlugin{}}
package com.tencent.morefun.naruto.plugin.befallDungeon {public class BefallDungeonPlugin{}}
package com.tencent.morefun.naruto.plugin.quiz {public class QuizPlugin{}}
package com.tencent.morefun.naruto.plugin.ai {public class AIPlugin{}}
package com.tencent.morefun.naruto.plugin.prewar.executer {import com.tencent.morefun.naruto.plugin.prewar.view.PrewarPanel;public class PrewarExecuter {
 private var prewarPanel:PrewarPanel,optioning:Boolean=false;
 public function show():void {prewarPanel=new PrewarPanel(this);optioning=true;}
 public function reset():void {optioning=false;if(prewarPanel&&prewarPanel.parent)prewarPanel.parent.removeChild(prewarPanel);}
}}
package com.tencent.morefun.naruto.plugin.prewar.view {import fixture.*;import flash.display.*;import flash.events.*;public class PrewarPanel extends Sprite {
 private var _readyBtn:MovieClip,_prewarModel:Object={};
 public function PrewarPanel(e:Object){State.root.addChild(this);_readyBtn=State.button(this,function(evt:Event):void{Tasks.stats.ready++;e.reset();Tasks.battle.start();});}
}}
package com.tencent.morefun.naruto.plugin.expeditionary.newExpedition.model {
 public class ExpeditionModel {
  public var expeditionInfo:Object,claimed:int=-1;
  private var _datas:Array;
  public function recordRewards(items:Array):void{_datas=items;}
 }
}
package com.tencent.morefun.naruto.plugin.expeditionary.newExpedition.view {import fixture.*;import flash.display.*;import flash.events.*;import com.tencent.morefun.naruto.plugin.crew.module.bag.gift.CommGiftView;public class ExpeditionaryMainView extends Box {
 private var _model:Object=Tasks.survival,smallIcons:Array=[];
 public function ExpeditionaryMainView(){super();for each(var s:Object in _model.expeditionInfo.stageInfoAry)smallIcons.push({data:s,name:'gk'+s.stageId,isOpen:function():Boolean{return true;}});content.bottomMC=new MovieClip();addChild(content.bottomMC);content.bottomMC.resetBtn=State.button(content.bottomMC,function(e:Event):void{if(checkGKState())throw new Error('bad reset');Tasks.stats.resets++;_model.expeditionInfo.remainResetCount--;_model.expeditionInfo.score=0;_model.claimed=-1;_model.expeditionInfo.stageInfoAry=Tasks.stages();close();new ExpeditionaryMainView();});}
 private function checkStartBattle(n:String):void {var s:Object=_model.expeditionInfo.stageInfoAry[int(n.substr(2))];if(s.remainCount<=0)throw new Error('no attempts');Tasks.begin('survival',function():void{s.remainCount--;_model.expeditionInfo.score+=s.score;});}
 private function requestGetBonus(box:Object,all:Boolean=false):void {
  Tasks.stats.claims++;_model.claimed=_model.expeditionInfo.score;
  _model.recordRewards(State.mode=='survival_empty_rewards'?[]:[{id:1,num:1}]);
  if(State.mode=='survival_empty_rewards'||State.mode=='survival_missing_popup')return;
  if(State.mode=='survival_delayed_popup'){
   State.later(function():void{State.later(function():void{State.later(function():void{new CommGiftView();});});});
  }else new CommGiftView();
 }
 private function checkOneKeyGetBonus():Boolean {return _model.expeditionInfo.score>=220&&_model.claimed!=_model.expeditionInfo.score;}
 private function checkGKState():String {return checkOneKeyGetBonus()?'unclaimed':null;}
}}
package com.tencent.morefun.naruto.plugin.crew.module.bag.gift {import fixture.*;import flash.events.*;public class CommGiftView extends Box {public function CommGiftView(){super();Tasks.stats.rewardPopups++;content.close_btn=State.button(this,function(e:Event):void{Tasks.stats.rewardClosed++;close();});}}}
package com.tencent.morefun.naruto.plugin.dungeon.view.teamNewDungeon {import fixture.*;import flash.display.*;public class TeamNewDungeonPanel extends Box {
 private var list:MovieClip=new MovieClip(),teamDungeonModel:Object=Tasks.team;
 public function TeamNewDungeonPanel(){super();addChild(list);list.addChild(new TeamNewDungeonItemRenderer());}
}}
package com.tencent.morefun.naruto.plugin.dungeon.view.teamNewDungeon {import fixture.*;import flash.display.*;import flash.events.*;public class TeamNewDungeonItemRenderer extends MovieClip {
 private var res:MovieClip=new MovieClip(),mCurrDungeonInfo:Object={dungeonId:1};
 public function TeamNewDungeonItemRenderer(){super();addChild(res);res.picBtn=State.button(res,function(e:Event):void{Tasks.stats.teamEntries++;new EnterConfirmWindow(function():void{Tasks.begin('team',function():void{if(State.mode.indexOf('recovery_team_')!=0)Tasks.team.todayRemains--;});});});}
}}
package com.tencent.morefun.naruto.plugin.dungeon.view.teamNewDungeon {import fixture.*;import flash.display.*;import flash.events.*;public class EnterConfirmWindow extends Box {
 private var _view:MovieClip=new MovieClip();public function EnterConfirmWindow(fn:Function=null){super();addChild(_view);_view.confirmBtn=State.button(_view,function(e:Event):void{close();fn();});}
}}
package com.tencent.morefun.naruto.plugin.dungeon.view.reward {import fixture.*;import flash.display.*;import flash.events.*;public class TeamNewDungeonRewardPanel extends Box {
 private var res:MovieClip=new MovieClip(),selectOver:Boolean=false,selectCardTime:int=30;
 public function TeamNewDungeonRewardPanel(){super();addChild(res);res.backBtn=State.button(res,function(e:Event):void{State.later(function():void{Tasks.stats.claims++;close();});});}
}}
package com.tencent.morefun.naruto.plugin.befallDungeon.view.window {import fixture.*;import flash.display.*;import flash.events.*;public class BefallDungeonChallengeWindow extends Box {
 private var _view:MovieClip=new MovieClip(),_data:Object=Tasks.strong;public var btnIndex:int=1;
 public function BefallDungeonChallengeWindow(){super();addChild(_view);_view.startBtn=State.button(_view,function(e:Event):void{Tasks.begin('strong',function():void{Tasks.strong.remainCount--;base.ApplicationData.singleton.selfInfo.strength-=Tasks.strong.levels[btnIndex].strength;});});}
}}
package com.tencent.morefun.naruto.plugin.befallDungeon.view.window {import fixture.*;import flash.display.*;import flash.events.*;public class BefallDungeonAwardPanel extends Box {
 private var _okBtn:MovieClip;public function BefallDungeonAwardPanel(){super();_okBtn=State.button(this,function(e:Event):void{Tasks.stats.claims++;close();new BefallDungeonScorePanel();});}
}}
package com.tencent.morefun.naruto.plugin.befallDungeon.view.window {import fixture.*;import flash.display.*;import flash.events.*;public class BefallDungeonScorePanel extends Box {
 private var _ui:MovieClip=new MovieClip();public function BefallDungeonScorePanel(){super();addChild(_ui);_ui.content_mc=new MovieClip();_ui.addChild(_ui.content_mc);_ui.content_mc.ok_btn=State.button(_ui.content_mc,function(e:Event):void{close();});}
}}
package com.tencent.morefun.naruto.plugin.rankbattle.view {import fixture.*;public class RankbattlePanelView extends Box {private var _content:ContentView=new ContentView();public function RankbattlePanelView(){super();addChild(_content);}}}
package com.tencent.morefun.naruto.plugin.rankbattle.view {import fixture.*;import flash.display.*;public class ContentView extends MovieClip {private var _model:Object=Tasks.rank,_players:Array;public function ContentView(){super();var p:PlayerView=new PlayerView();addChild(p);_players=[p];}}}
package com.tencent.morefun.naruto.plugin.rankbattle.view {import fixture.*;import flash.display.*;import flash.events.*;public class PlayerView extends MovieClip {
 private var _ui:MovieClip=new MovieClip(),_data:Object={rank:1};public function PlayerView(){super();addChild(_ui);_ui.challengeBt=State.button(_ui,function(e:Event):void{Tasks.begin('rank',function():void{Tasks.rank.playerInfo.leftTimes--;});});}
}}
package com.tencent.morefun.naruto.plugin.quiz.view {import fixture.*;import flash.display.*;import flash.events.*;public class QuizPanel extends Box {
 private var view:MovieClip=new MovieClip(),showingInfo:Object=Tasks.quiz,answerTabBar:Object={selectedIndex:-1},requestAnswerCmd:Object,requestRewardCmd:Object;
 public function QuizPanel(){super();addChild(view);view.questionArea=new MovieClip();view.addChild(view.questionArea);var q:Object=view.questionArea;
  q.timeOutAnimation={currentLabel:'end'};q.rightAnimation={currentLabel:'end'};q.wrongAnimation={currentLabel:'end'};
  q.commitButton=State.button(q,function(e:Event):void{Tasks.stats.answers++;State.later(function():void{if(Tasks.stats.answers>=2||State.mode=='quiz_last'){showingInfo={hasHasOpenRewardBox:true,hasOpenRewardBox:false,remainderQuestion:0,rightQuestion:2};view.questionArea.visible=false;view.rewardArea.visible=true;}else showingInfo={question:'第二题是什么？',answerList:['甲','乙','丙','丁'],remainderQuestion:8,rightQuestion:1,hasHasOpenRewardBox:false};});});
  view.rewardArea=new MovieClip();view.addChild(view.rewardArea);view.rewardArea.visible=false;view.rewardArea.rewardButton=State.button(view.rewardArea,function(e:Event):void{Tasks.stats.quizRewards++;State.later(function():void{showingInfo.hasOpenRewardBox=true;});});
  if(showingInfo.hasHasOpenRewardBox){view.questionArea.visible=false;view.rewardArea.visible=true;}
 }
}}
package ai.commands {import fixture.*;import com.tencent.morefun.naruto.plugin.ai.ais.WantedAI;public class StartAICommand {private var t:String;public function StartAICommand(s:String){t=s;}public function call():void{Tasks.stats.wantedStarts++;new WantedConfirm(function():void{Tasks.ai.start();});}}}
package fixture {import flash.text.TextField;import flash.events.*;public class WantedConfirm extends Box {public function WantedConfirm(fn:Function){super();var tf:TextField=new TextField();tf.text='你现在为单人状态，继续进行通缉任务将无法获得双倍经验奖励，是否继续本操作？';content.addChild(tf);var b:Object=State.button(content,function(e:Event):void{close();fn();});b.label='是';}}}
package com.tencent.morefun.naruto.plugin.ai.ais {public class WantedAI {public var type:String='wanted';}}
package com.tencent.morefun.naruto.plugin.ai.executer {import fixture.*;import com.tencent.morefun.naruto.plugin.ai.ais.WantedAI;public class AILogicExecuter {
 private var currAI:Object;public function reset():void{currAI=null;}public function start():void{
  currAI=new WantedAI();Tasks.stats.wanted++;
  State.later(function():void{
   if(State.mode.indexOf('wanted_tail')==0&&(Tasks.stats.wanted==1||State.mode=='wanted_tail_repeat')){
    Tasks.taskModel.wantedRemainderNum=0;
    Tasks.taskModel.entries=[{state:task.defs.TaskStateDef.RECEIVED}];currAI=null;
    if(State.mode=='wanted_tail_sync'){
     Tasks.taskModel.entries=[{state:task.defs.TaskStateDef.RECEIVE_ABLE}];
     State.later(function():void{Tasks.taskModel.entries=[{state:task.defs.TaskStateDef.RECEIVED}];});
    }
    if(State.mode=='wanted_tail_modal')new Box();
    return;
   }
   if(State.mode=='wanted_partial_stop'){
    Tasks.taskModel.entries=[{state:task.defs.TaskStateDef.RECEIVED}];currAI=null;return;
   }
   Tasks.taskModel.wantedRemainderNum=0;Tasks.taskModel.entries=[{state:task.defs.TaskStateDef.RECEIVE_ABLE}];currAI=null;
   if(State.mode=='wanted_tail_reward')WantedFinishFixture.show();
  });
 }
}}
package fixture {
 import com.tencent.morefun.naruto.plugin.npc.views.WantedNpcDialog;
 import com.tencent.morefun.naruto.plugin.RSModel.modules.popup.system.ItemIconBox;
 public class WantedFinishFixture {public static function show():void{new WantedNpcDialog();new ItemIconBox();}}
}
package com.tencent.morefun.naruto.plugin.npc.views {import fixture.*;public class WantedNpcDialog extends Box {public function WantedNpcDialog(){super();}}}
package com.tencent.morefun.naruto.plugin.RSModel.modules.popup.system {import fixture.*;public class ItemIconBox extends Box {
 public function ItemIconBox(){super();}
 public function AI__clickBtn():void{Tasks.stats.wantedRewardClosed=true;close();}
}}
package com.tencent.morefun.naruto.plugin.ai.commands {import fixture.Tasks;public class StopAICommand {public function StopAICommand(s:String){}public function call():void{Tasks.ai.reset();}}}
package task.defs {public class TaskTypeDef {public static const WANTED:int=10,ESCORT:int=11,PRACTICE:int=7,DAILY:int=6;}}
package task.defs {public class TaskStateDef {public static const RECEIVE_ABLE:int=1,RECEIVED:int=2,COMMIT_ABLE:int=3,COMMITED:int=4,FAILED:int=5;}}

package task.defs {public class TaskConditionStateDef {public static const UNFINISH:int=0;}}

package com.tencent.morefun.naruto.plugin.dungeon.view.wipeout {import fixture.Box;import flash.display.MovieClip;public class DungeonWipeoutWindow extends Box {private var _view:MovieClip=new MovieClip();private var _delegate:Object={};private var _batchCount:int=1;}}

package fixture {
 import flash.events.*;
 public dynamic class TeamQuotaFixture extends EventDispatcher {
  public var todayRemains:int=5,weekRemains:int=20,remainsByFrand:int=14;
  public function query():void {
   if(State.mode=='recovery_team_stale'&&todayRemains!=5-int(Tasks.stats.claims)){
    Tasks.stats.teamQueries=Number(Tasks.stats.teamQueries||0)+1;
    todayRemains=5-int(Tasks.stats.claims);weekRemains=20-int(Tasks.stats.claims);
   }
   if(State.mode=='recovery_team_friendship'&&remainsByFrand!=14-int(Tasks.stats.claims)){
    Tasks.stats.teamQueries=Number(Tasks.stats.teamQueries||0)+1;
    remainsByFrand=14-int(Tasks.stats.claims);
   }
   dispatchEvent(new BattleEvent('key_infos'));
  }
 }
}

package fixture {
 import base.ApplicationData;
 public class HomeFixture {
  public static var model:Object,tree:Object,stats:Object;
  public static function reset():void {
   var greeted:Boolean=State.mode!='home_normal'&&State.mode!='home_greeting_delayed'&&State.mode!='home_notices'&&State.mode!='home_unknown_notice';
   model={ninjaData:{ninjaList:[{refreshFlag:true,chatFlag:greeted,level:8},{refreshFlag:true,chatFlag:greeted,level:12},{refreshFlag:true,chatFlag:false,level:7},{refreshFlag:false,chatFlag:false,level:20}]}};
   tree={canWish:State.mode=='home_mature'||State.mode=='home_no_coupon'||State.mode=='home_stale_wish'||State.mode.indexOf('home_wish_')==0?1:0,
    wishTreeState:{canWater:State.mode=='home_done'?0:1,treeLevel:3},
    wishAwards:[{treeLevel:3,wishItems:[{itemId:1,itemNum:1000},{itemId:State.mode=='home_no_coupon'?3:2,itemNum:10}]}]};
   stats={greetings:0,waters:0,wishes:0,coupons:0,queries:0,leaves:0,cleanups:0,guildEntries:0,notices:0,order:[]};
   ApplicationData.singleton.globelInfo={sceneId:1,sceneToId:1};
   if(State.mode=='home_wish_limit')tree.wishTreeState.canWater=0;
  }
  public static function query():Object {
   stats.queries++;
   return {canWish:tree.canWish,wishTreeState:{canWater:tree.wishTreeState.canWater,treeLevel:3},wishAwards:tree.wishAwards};
  }
  public static function wish(req:Object):Object {
   if(req.awardIdx!=1||tree.wishAwards[0].wishItems[req.awardIdx].itemId!=2)throw new Error('wrong wish reward');
   stats.wishes++;stats.order.push('coupon');
   if(State.mode=='home_wish_limit'||State.mode=='home_wish_error')return {error:51,errorStr:State.mode=='home_wish_limit'?'今天已经许愿过了':'操作暂不可用',serverMessage:{ret:{code:51,msg:State.mode=='home_wish_limit'?'今天已经许愿过了':'操作暂不可用'}},clientMessage:req};
   if(State.mode=='home_wish_bad_reply')return {error:0,serverMessage:{ret:{code:0}},clientMessage:req};
   stats.coupons+=10;if(State.mode!='home_stale_wish')tree.canWish=0;
   return {error:0,serverMessage:{ret:{code:0},awardItem:{itemId:2,itemNum:10}},clientMessage:req};
  }
 }
}
package def {public class ModelDef {public static const ACTIVITY_HUB:String='activityHub';public static const HOME:String='home';public static const GUILD_TECH:String='guildTech';}}
package world.data {public class SceneType {public static const HOME_SCENE:int=8,WORLD_SCENE:int=1;}}
package world {import fixture.*;public class SceneConfig {public static function isKnowledge(id:int):Boolean{return id==27000501;}public static function getSceneInfo(id:int):Object{return {type:id==2015099?8:1};}public static function isWorldBoss(id:int):Boolean{return id==1602001;}public static function isRumorScene(id:int):Boolean{return false;}public static function isPvpBattleField(id:int):Boolean{return id==901;}public static function isPvpBattleFieldArena(id:int):Boolean{return id==902;}public static function isMultiPlayerDungeon(id:int):Boolean{return id==903;}public static function isGuildBeastDungeon(id:int):Boolean{return id==900;}public static function isGuild(id:int):Boolean{return id==2015005;}public static function getTeamMapsByMinLevel(level:int):Array{if(State.mode.indexOf('sealed_priority')==0)return SealedFixture.priorityMaps();return State.mode.indexOf('sealed_world')==0||State.mode=='sealed_route_error'?[{id:20,worldMapId:20,type:1,name:'近图'},{id:30,worldMapId:30,type:1,name:'远图'}]:[];}}}
package com.tencent.morefun.framework.base {public class CommandEvent {public static const FINISH:String='finish';public static const FAILD:String='faild';}}
package task.commands {import fixture.*;import base.ApplicationData;public class HrefEventCommand {
 private var href:String;public function HrefEventCommand(s:String){href=s;}
 public function call():void{if(href=='world_route'){WorldFixture.route();return;}if(href=='gotoGuild,26900601')href='gotoGuild';if(href!='gotoHome'&&href!='gotoGuild')throw new Error('unexpected href');if(href=='gotoGuild'){if(ApplicationData.singleton.globelInfo.sceneId==2015099)throw new Error('cannot enter guild from home');HomeFixture.stats.guildEntries++;HomeFixture.stats.order.push('guild');}var dest:int=href=='gotoHome'?2015099:2015005;State.later(function():void{ApplicationData.singleton.globelInfo={sceneId:dest,sceneToId:dest};});}
}}
package serverProto.zone {public class FamilySceneOperateType {public static const FAMILY_SCENE_OPERATE_TYPE_LEAVE:int=2;}}
package world.command {import flash.events.*;import fixture.*;import base.ApplicationData;public class RequestEnterHomeCommand extends EventDispatcher {
 public var type:int=1;
 public function call():void{if(type!=2)throw new Error('wrong home exit');HomeFixture.stats.leaves++;HomeFixture.stats.order.push('leave');State.later(function():void{if(State.mode=='guild_home_exit_error'){dispatchEvent(new Event('faild'));return;}ApplicationData.singleton.globelInfo={sceneId:2015099,sceneToId:1};dispatchEvent(new Event('finish'));State.later(function():void{ApplicationData.singleton.globelInfo={sceneId:1,sceneToId:1};});});}
}}
package home.cmd {import fixture.*;public class LeaveHomeCommand {public function call():void{HomeFixture.stats.cleanups++;HomeFixture.stats.order.push('cleanup');}}}
package home.cmd {import flash.events.*;import fixture.*;public class RequestHomeNinjaListCommand extends EventDispatcher {
 public function call():void{State.later(function():void{dispatchEvent(new Event('finish'));});}
}}
package bag.conf {public class BagItemConf {public static function findDataById(id:int):Object{return {name:id==2?'点券':id==1?'铜币':'其他奖励'};}}}
package com.tencent.morefun.naruto.plugin.home.command {import fixture.*;import com.tencent.morefun.naruto.plugin.home.view.upgrade.NinjiaFriendShipUpgradeDlg;public class GreetingCommand {
 public function call():void{HomeFixture.stats.greetings++;HomeFixture.stats.order.push('greeting');if(State.mode=='home_greeting_delayed')return;State.later(function():void{for each(var n:Object in HomeFixture.model.ninjaData.ninjaList)if(n.refreshFlag&&n.level>=8)n.chatFlag=true;if(State.mode=='home_notices'){new NinjiaFriendShipUpgradeDlg();new NinjiaFriendShipUpgradeDlg();}if(State.mode=='home_unknown_notice')new Box();});}
}}
package com.tencent.morefun.naruto.plugin.home.view.upgrade {import fixture.*;public class NinjiaFriendShipUpgradeDlg extends Box {override public function close():void{HomeFixture.stats.notices++;super.close();}}}
package com.tencent.morefun.naruto.plugin.home.command {import flash.events.*;import fixture.*;public class QueryWishTreeRspProtoCommand extends EventDispatcher {
 public var status:int=-1,result:Object;
 public function call():void{State.later(function():void{status=0;result=HomeFixture.query();dispatchEvent(new Event('finish'));});}
}}
package com.tencent.morefun.naruto.plugin.home.command {import flash.events.*;import fixture.*;public class WaterMyWishTreeProtoCommand extends EventDispatcher {
 public var status:int=-1,result:Object;
 public function call():void{HomeFixture.stats.waters++;HomeFixture.stats.order.push('water');State.later(function():void{
  if(State.mode=='home_water_error'){status=51;dispatchEvent(new Event('finish'));return;}
  status=0;HomeFixture.tree.wishTreeState.canWater=0;
  if(State.mode=='home_water_mature'||State.mode=='home_wish_after_water')HomeFixture.tree.canWish=1;
  result={ret:{code:0},canWish:HomeFixture.tree.canWish};dispatchEvent(new Event('finish'));
 });}
}}
package com.tencent.morefun.naruto.plugin.home.command {import flash.events.*;import fixture.*;public class WishTreeWishProtoCommand extends EventDispatcher {
 public var status:int=-1,award_idx:int,noticeWord:String='',award_item:Object;
 public function call():void{
  if(award_idx!=1||HomeFixture.tree.wishAwards[0].wishItems[award_idx].itemId!=2)throw new Error('wrong reward selected');
  HomeFixture.stats.wishes++;HomeFixture.stats.order.push('coupon');
  if(State.mode=='home_wish_limit')return; // Original HomeNetExec never finishes rejected wishes.
  State.later(function():void{status=0;award_item={itemId:2,itemNum:10};HomeFixture.stats.coupons+=10;if(State.mode!='home_stale_wish')HomeFixture.tree.canWish=0;dispatchEvent(new Event('finish'));});
 }
}}
package serverProto.family {public class ProtoWishTreeWishReq {public var awardIdx:int;}}
package serverProto.family {public class ProtoWishTreeWishRsp {}}

package fixture {
 import base.ApplicationData;
 public class GuildFixture {
  public static var donated:int,limit:int,remaining:int,total:int,contribution:int,free:int,stats:Object;
  public static function reset():void {
   donated=State.mode=='guild_partial'?200:State.mode=='guild_done'||State.mode=='guild_poor_contribution'?900:0;limit=State.mode=='guild_high_cap'?1200:900;
   remaining=State.mode=='guild_done'?0:State.mode=='guild_normal'||State.mode=='guild_partial'||State.mode=='guild_after_free'?2:1;total=2;free=State.mode=='guild_poor_contribution'?0:1;contribution=500;
   if(State.mode=='guild_poor_contribution'||State.mode=='guild_after_free')contribution=5;
   stats={donations:0,money:0,gold:0,starts:0,claims:0,queries:0,donationQueries:0,order:[]};
   ApplicationData.singleton.selfInfo.money=State.mode=='guild_poor_money'?1000:10000000;
   ApplicationData.singleton.selfInfo.guild=State.mode=='guild_none'?null:{guildName:'fixture'};
  }
 }
}
package guild {import base.ApplicationData;public class GuildUtils {
 public static function hasGuild():Boolean{return Boolean(ApplicationData.singleton.selfInfo.guild&&ApplicationData.singleton.selfInfo.guild.guildName);}
}}
package com.tencent.morefun.naruto.plugin.guild.command {import flash.events.*;import fixture.*;public class RequestGuildDonationInfoCommand extends EventDispatcher {
 public var moneyContributed:int,maxMoneyContribute:int;
 public function call():void {GuildFixture.stats.donationQueries++;State.later(function():void{moneyContributed=GuildFixture.donated;maxMoneyContribute=GuildFixture.limit;dispatchEvent(new Event('finish'));});}
}}
package com.tencent.morefun.naruto.plugin.guild.command {import flash.events.*;import fixture.*;import base.ApplicationData;public class RequestDonateGuildCommand extends EventDispatcher {
 public var moneyNum:int,yuanBaoNum:int;
 public function call():void {
  if(moneyNum<=0||moneyNum%3000||moneyNum>(GuildFixture.limit-GuildFixture.donated)*3000||moneyNum>ApplicationData.singleton.selfInfo.money||yuanBaoNum!=0)throw new Error('invalid donation');
  GuildFixture.stats.donations++;GuildFixture.stats.money+=moneyNum;GuildFixture.stats.gold+=yuanBaoNum;GuildFixture.stats.order.push('donate');
  State.later(function():void{
   if(State.mode=='guild_donation_error'){dispatchEvent(new Event('faild'));return;}
   if(State.mode!='guild_stale_donation'){GuildFixture.donated+=moneyNum/3000;ApplicationData.singleton.selfInfo.money-=moneyNum;GuildFixture.contribution+=moneyNum/3000;}
   dispatchEvent(new Event('finish'));
  });
 }
}}
package com.tencent.morefun.naruto.plugin.guild.command {import flash.events.*;import fixture.*;public class GetLuckyWheelProtoCommand extends EventDispatcher {
 public var result:Object;
 public function call():void {GuildFixture.stats.queries++;State.later(function():void{result={remainRollCount:GuildFixture.remaining,totalRollCount:GuildFixture.total,rollCost:100,currentContri:GuildFixture.contribution,freeFlag:GuildFixture.free,awardList:[{id:99,num:1}]};dispatchEvent(new Event('finish'));});}
}}
package com.tencent.morefun.naruto.plugin.guild.command {import flash.events.*;import fixture.*;public class LuckyWheelLotteryProtoCommand extends EventDispatcher {
 public var type:int=0,result:Object;
 public function call():void {
  if(type==0){
   if(GuildFixture.remaining<=0||GuildFixture.stats.starts!=GuildFixture.stats.claims)throw new Error('invalid/repeated spin');
   if(!GuildFixture.free&&GuildFixture.contribution<100)throw new Error('insufficient contribution');
   GuildFixture.stats.starts++;GuildFixture.stats.order.push('spin');
  }else if(type==1){if(GuildFixture.stats.starts!=GuildFixture.stats.claims+1)throw new Error('duplicate claim');GuildFixture.stats.claims++;GuildFixture.stats.order.push('claim');}
  else throw new Error('wrong operation');
  State.later(function():void{
   if(State.mode=='guild_spin_error'&&type==0){result=null;dispatchEvent(new Event('finish'));return;}
   if(type==1){if(State.mode!='guild_stale_spin')GuildFixture.remaining--;if(!GuildFixture.free)GuildFixture.contribution-=100;GuildFixture.free=0;}
   result={type:type,awardIdx:0};dispatchEvent(new Event('finish'));
  });
 }
}}

package fixture {
 public class OnlineFixture {
  public static var gifts:Array,stats:Object;
  public static function reset():void {
   gifts=[{giftStats:1},{giftStats:1},{giftStats:0}];
   if(State.mode=='online_done')gifts=[{giftStats:2},{giftStats:2},{giftStats:2}];
   if(State.mode=='online_wait')gifts=[{giftStats:0},{giftStats:0},{giftStats:0}];
   if(State.mode=='online_unknown')gifts=[{giftStats:99}];
   stats={queries:0,claims:0,indices:[]};
  }
 }
}
package welfare.commands {import com.tencent.morefun.naruto.plugin.welfare.views.WelfareHallPanel;public class OpenWelfareHallPanelCommand {public function OpenWelfareHallPanelCommand(tab:int=0){}public function call():void{new WelfareHallPanel();}}}
package com.tencent.morefun.naruto.plugin.welfare.views {import fixture.Box;public class WelfareHallPanel extends Box {}}
package com.tencent.morefun.naruto.plugin.welfare.commands {
 import flash.events.*;import fixture.*;
 public class NewOnlineGiftCommand extends EventDispatcher {
  public var type:int,index:int,data:Object;
  public function NewOnlineGiftCommand(kind:int){type=kind;}
  public function call():void {
   if(type==0){OnlineFixture.stats.queries++;State.later(function():void{data={gift:OnlineFixture.gifts,onlineTime:200};dispatchEvent(new Event('finish'));data=null;});}
   else {
    if(!OnlineFixture.gifts[index]||OnlineFixture.gifts[index].giftStats!=1)throw new Error('gift not claimable');
    OnlineFixture.stats.claims++;OnlineFixture.stats.indices.push(index);
    State.later(function():void{if(State.mode=='online_error'){dispatchEvent(new Event('faild'));return;}if(State.mode!='online_stale')OnlineFixture.gifts[index].giftStats=2;dispatchEvent(new Event('finish'));data=null;});
   }
  }
 }
}
package bag.utils {public class BagUtils {public static const MONEY_ID:int=11000001;public static var model:Object={getTotalItemNumById:function(id:int):*{
 if(id==10190196)return fixture.WorldFixture.permitCount();
 if(id==10200009)return fixture.BoardFixture.normal;
 if(id==10200010)return fixture.BoardFixture.small;
 return fixture.State.mode=="resource_forge_poor"?0:10000000;
}};}}

package fixture {
 public class SealedFixture {
  public static var npc:SealedNpc,chat:Object,model:Object,moves:int,stops:int,queries:int,routes:Array;
  public static function reset():void {
   moves=stops=queries=0;routes=[];npc=new SealedNpc();chat={chatItemArr:[]};
   if(State.mode=='sealed_limit'||State.mode=='sealed_old_limit'||State.mode=='sealed_spoof')chat.chatItemArr.push({chatChannelType:State.mode=='sealed_spoof'?3:1,receiveTime:new Date(new Date().time-(State.mode=='sealed_old_limit'?86400000:0)),chatContext:'<font>每日最多只可获得两次封印忍者奖励哦^^!</font>'});
   model={npcs:State.mode=='sealed_none'||State.mode.indexOf('sealed_world')==0||State.mode.indexOf('sealed_priority')==0||State.mode=='sealed_route_error'?[]:[npc],getNpc:function(id:int):Object{for each(var n:Object in model.npcs)if(n.getCfg().id==id)return n;return null;}};
   if(State.mode=="sealed_contested")model.npcs.push(new SealedNpc(556));
  }
  public static function priorityMaps():Array {
   return [{id:20,worldMapId:20,type:1,name:'最近普通地图'},
    {id:901,worldMapId:901,type:1,name:'木叶训练场'},
    {id:902,worldMapId:902,type:8,name:'死亡森林'},
    {id:1004001,worldMapId:1004001,type:1,name:'木叶训练场'},
    {id:2012001,worldMapId:2012001,type:1,name:State.mode=='sealed_priority_misnamed'?'未知地图':'死亡森林'},
    {id:2011001,worldMapId:2011001,type:1,name:'热沙荒野'},
    {id:2013001,worldMapId:2013001,type:1,name:'五封结界'},
    {id:2008001,worldMapId:2008001,type:1,name:'风之国沙漠'}];
  }
 }
}
package fixture {public class SealedNpc {private var id:int;public function SealedNpc(n:int=555){id=n;}public var isDestroyed:Boolean=false;public function get isFighting():Boolean{return State.mode=='sealed_busy';}public function getCfg():Object{return {id:id,name:'被封印的忍者',battleNpcType:5};}}}
package player.commands {import fixture.*;public class SelfMoveToNpcCommand extends flash.events.EventDispatcher {private var id:int,radius:int;public function SelfMoveToNpcCommand(n:int,r:int=100,useList:Boolean=false,autoClick:Boolean=true){id=n;radius=r;if(State.mode=="world_chase"&&(id!=1697||autoClick||useList))throw new Error("wrong chase movement");}public function call():void{if(State.mode=="world_chase"){var me:SelfMoveToNpcCommand=this;State.later(function():void{WorldFixture.stats.near=true;me.dispatchEvent(new flash.events.Event("finish"));});return;}if(id==991){Tasks.begin('guild_beast',function():void{GuildEventsFixture.completed=true;});return;}if(id==777){GroupFixture.stats.starts++;Tasks.begin('rebel',function():void{GroupFixture.done=true;});return;}if(id>=27000601&&id<=27000604){TimedFixture.move(id,radius);return;}if(State.mode=="sealed_contested"&&id==555){SealedFixture.moves++;State.later(function():void{Tasks.battle.dispatchEvent(new BattleEvent("fail"));});return;}if(id!=555&&id!=556)throw new Error('wrong npc');SealedFixture.moves++;new SealedConfirm(function():void{Tasks.begin('sealed',function():void{});});}}}
package player.commands {import fixture.SealedFixture;public class StopSelfMoveCommand {public function call():void{SealedFixture.stops++;}}}
package fixture {import flash.text.TextField;import flash.events.*;public class SealedConfirm extends Box {public function SealedConfirm(fn:Function){super();var tf:TextField=new TextField();tf.text='曾被封印的他们十分强大，为了自身安全起见，建议组队！';content.addChild(tf);var b:Object=State.button(content,function(e:Event):void{close();fn();});b.label='确定';}}}
package world.command {import fixture.State;public class FindCrossScenePathCommand {public var scenePath:Array;private var target:int;public function FindCrossScenePathCommand(from:int,to:int){target=to;}public function call():void{
 if(State.mode.indexOf('sealed_priority')==0){
  if(State.mode=='sealed_priority_unreachable'&&target==2012001){scenePath=[];return;}
  var distances:Object={20:1,901:1,902:1,1004001:3,2012001:2,2011001:4,2013001:5,2008001:6};scenePath=new Array(int(distances[target]));return;
 }
 scenePath=target==20?[20]:[20,30];}}}
package player.commands {import fixture.*;import flash.events.*;import base.ApplicationData;public class CrossSceneGotoNpcCommand extends EventDispatcher {private var dest:int,npc:int;public function CrossSceneGotoNpcCommand(s:int,n:int,shorten:int=100,autoClick:Boolean=true,useListId:Boolean=false){npc=n;if(n!=0&&!(State.mode=='world_chase'&&s==2015001&&n==1697&&!useListId))throw new Error('unexpected npc');dest=s;}public function call():void{SealedFixture.routes.push(dest);State.later(function():void{if(State.mode=='sealed_route_error'&&dest==20){dispatchEvent(new Event('faild'));return;}ApplicationData.singleton.globelInfo={sceneId:dest,sceneToId:dest};dispatchEvent(new Event('finish'));if(State.mode=='world_chase'&&npc)throw new Error('cross-map movement must not initiate combat');});}}}
package com.tencent.morefun.naruto.plugin.npc.commands {import fixture.*;import flash.events.*;import base.ApplicationData;public class RequestNpcLocation extends EventDispatcher {public function call():void{SealedFixture.queries++;State.later(function():void{var s:int=ApplicationData.singleton.globelInfo.sceneId;if(s>1&&(State.mode.indexOf('sealed_world')==0||State.mode=='sealed_route_error'))SealedFixture.model.npcs=[SealedFixture.npc];
 if(State.mode.indexOf('sealed_priority')==0&&State.mode!='sealed_priority_none'&&s==(State.mode=='sealed_priority_found'?2011001:20))SealedFixture.model.npcs=[SealedFixture.npc];
 dispatchEvent(new Event('finish'));});}}}

package com.tencent.morefun.naruto.plugin.ui.layer {import fixture.State;public class LayerManager {public static var singleton:LayerManager=new LayerManager();public function get stage():Object{return State.root;}}}
package serverProto.fight {public class FightStartType {public static const FIGHT_START_TYPE_SAVE_JINCHUURIKI:int=37,FIGHT_START_TYPE_RANK_BATTLE:int=15,FIGHT_START_TYPE_UNI_FUZ_PRE:int=32;}}
package serverProto.universeFuzionPre {public class ProtoUniverseState {public static const PROTO_UNI_FUZ_STATE_PRE_CLOSED:int=1,PROTO_UNI_FUZ_STATE_PRE_OPEND:int=2;}}
package com.tencent.morefun.naruto.plugin.battle.view {import flash.display.Sprite;import ui.battle.BattleViewUI;public class BattleView extends Sprite {public function BattleView(){try{addChild(new BattleViewUI());}catch(e:*){flash.external.ExternalInterface.call('fixtureError','BattleView constructor: '+String(e));throw e;}}}}
package ui.battle {import fixture.*;import flash.display.*;import flash.events.*;public class BattleViewUI extends MovieClip {
 public var giveUpArea:MovieClip=new MovieClip();
 public function BattleViewUI(){try{addChild(giveUpArea);giveUpArea.quickBattle_btn=State.button(giveUpArea,function(e:Event):void{Tasks.stats.quick++;if(State.mode!='quick_ignored')State.later(Tasks.battle.result);});giveUpArea.quickBattle_btn.mouseEnabled=State.mode!='quick_disabled';giveUpArea.visible=State.mode!='quick_hidden';}catch(e:*){flash.external.ExternalInterface.call('fixtureError','BattleViewUI constructor: '+String(e));throw e;}}
}}
package fixture {import com.tencent.morefun.naruto.plugin.universeFuzion.rankbattle.view.BestRankView;public class SpacetimeFixture {
 public static var model:Object,stats:Object;
 public static function reset():void {
  stats={challenges:0,rank:0,closes:0,confirms:0,cancels:0,rankNotices:0,rankNoticeClosed:0};
  model={state:State.mode=='spacetime_closed'?1:2,time:60,playerInfo:{leftTimes:State.mode=='spacetime_empty'?0:3},rivalPlayers:[{rank:10,combatPower:1000},{rank:20,combatPower:500},{rank:30,combatPower:800}]};
  if(State.mode=='spacetime_no_rivals')model.rivalPlayers=[];
  if(State.mode=='spacetime_loading')model.rivalPlayers=null;
 }
 public static function challenge(index:int):void {
  if(State.mode.indexOf('spacetime_confirm')==0){new SpacetimePowerConfirm(function():void{fight(index);});return;}
  fight(index);
 }
 public static function fight(index:int):void {stats.challenges++;stats.rank=model.rivalPlayers[index].rank;Tasks.begin('spacetime',function():void{
  if(State.mode!='spacetime_stale')model.playerInfo.leftTimes--;
  if(State.mode.indexOf('spacetime_new_rank')==0)State.later(function():void{new BestRankView();});
 });}
}}
package fixture {import flash.text.TextField;import flash.events.*;public class SpacetimePowerConfirm extends Box {
 public function SpacetimePowerConfirm(fn:Function){super();var tf:TextField=new TextField();tf.text=State.mode=='spacetime_confirm_unknown'?'确定花费元宝购买挑战次数？':'目前战斗力低于挑战时的战斗力，是否继续？';content.addChild(tf);
  var no:Object=State.button(content,function(e:Event):void{SpacetimeFixture.stats.cancels++;close();});no.label='<font size="14"><b>取消</b></font>';
  var yes:Object=State.button(content,function(e:Event):void{SpacetimeFixture.stats.confirms++;State.pending.push({ticks:4,fn:function():void{close();fn();}});});yes.label='<font size="14" COLOR="#FFFFFF"><b>确定</b></font>';
  if(State.mode=='spacetime_confirm_disabled')yes.enabled=false;
 }
}}
package universeFuzion.command {import fixture.*;import com.tencent.morefun.naruto.plugin.universeFuzion.MainPanelView;public class OpenUFRankbattleCommand {public function call():void {new MainPanelView();}}}
package universeFuzion.command {import fixture.*;import com.tencent.morefun.naruto.plugin.ui.box.BoxManager;import com.tencent.morefun.naruto.plugin.universeFuzion.MainPanelView;public class CloseUFRankbattleCommand {public function call():void {SpacetimeFixture.stats.closes++;for each(var b:Object in BoxManager.showingList.concat())if(b is MainPanelView)b.close();}}}
package com.tencent.morefun.naruto.plugin.universeFuzion.rankbattle.view {import fixture.*;import flash.events.*;public class BestRankView extends Box {
 public function BestRankView(){super();modal=false;SpacetimeFixture.stats.rankNotices++;content.okBt=State.button(content,function(e:Event):void{SpacetimeFixture.stats.rankNoticeClosed++;close();});
  if(State.mode=='spacetime_new_rank_disabled')content.okBt.enabled=false;
 }
}}
package com.tencent.morefun.naruto.plugin.universeFuzion {import fixture.*;import com.tencent.morefun.naruto.plugin.universeFuzion.rankbattle.view.RankbattlePanelView;public class MainPanelView extends Box {private var _page:RankbattlePanelView,_tabIndex:int=1;public function MainPanelView(){super();_page=new RankbattlePanelView(content);}}}
package com.tencent.morefun.naruto.plugin.universeFuzion.rankbattle.view {import fixture.*;import flash.display.*;public class RankbattlePanelView {private var _model:Object=SpacetimeFixture.model,_content:ContentView;public function RankbattlePanelView(p:MovieClip){_content=new ContentView(p);}}}
package com.tencent.morefun.naruto.plugin.universeFuzion.rankbattle.view {import fixture.*;import flash.display.*;public class ContentView {private var _players:Array=[];public function ContentView(p:MovieClip){for(var i:int=0;SpacetimeFixture.model.rivalPlayers&&i<SpacetimeFixture.model.rivalPlayers.length;i++)_players.push(new PlayerView(p,i));}}}
package com.tencent.morefun.naruto.plugin.universeFuzion.rankbattle.view {import fixture.*;import flash.display.*;import flash.events.*;public class PlayerView {
 private var _ui:MovieClip=new MovieClip(),_data:Object,_index:int;
 public function PlayerView(parent:MovieClip,index:int){_index=index;_data=SpacetimeFixture.model.rivalPlayers[index];parent.addChild(_ui);_ui.challengeBt=State.button(_ui,function(e:Event):void{SpacetimeFixture.challenge(_index);});if(State.mode=='spacetime_disabled')_ui.challengeBt.enabled=false;}
}}

package fixture {
 import com.tencent.morefun.naruto.plugin.ui.box.SysBox;
 public class ConnectionFixture {
  public static var socket:Object={connected:true};
  public static function configure(mode:String):Object {
   State.reset();socket={connected:true};
   if(mode=="unknown"){socket=null;return {};}
   if(mode=="closed"){socket={connected:false};return {};}
   if(mode=="online")return {};
   var text:String=mode=="manual"?"当前账号未进行实名认证":mode=="similar"?"提示：你已掉线，请重新登录游戏或联系客服":"你已掉线，请重新登录游戏";
   if(mode.indexOf("sync")==0)text="您的数据与服务器数据不能及时同步，通常是因为您的网络状况不佳导致，请重新登录游戏";
   if(mode=="sync_similar")text="上次出现提示："+text;
   var box:SysBox=new SysBox(text);box.name=mode=="wrong_name"?"ordinary.box":mode=="server_down"?"sys.serverDown":"sys.relogin";
   if(mode.indexOf("sync")==0)box.name="";
   if(mode=="sync_hidden")box.isShow=false;
   if(mode=="sync_mixed"){var manual:SysBox=new SysBox("当前账号未进行实名认证");manual.name="sys.relogin";}
   if(mode=="hidden")box.isShow=false;
   if(mode=="mixed"){var other:SysBox=new SysBox("账号在别处登录，请重新登录");other.name="sys.relogin";}
   return {};
  }
 }
}
package com.tencent.morefun.naruto.plugin.ui.box {
 import fixture.Box;import flash.text.TextField;import flash.display.MovieClip;
 public class SysBox extends Box {
  public function SysBox(text:String){super();var t:TextField=new TextField();t.htmlText=text;content.addChild(t);var button:MovieClip=new MovieClip();var label:TextField=new TextField();label.text="确定";button.addChild(label);content.addChild(button);}
 }
}

package fixture {
 public class ResourceFixture {
  public static var requests:Array=[],used:Object={},stats:Object={},loaded:Boolean=true;
  public static function reset():void{requests=[];used={};stats={draws:0,explores:0,forges:0,gathers:0,digs:0,forgeType:0};loaded=State.mode!='resource_load';}
  public static function cfg(id:int):Object {return {name:'fixture chest '+id,freeInterval:id%100==4?0:3600,totalFreeCount:id%100==3?1:0};}
  public static function packet(id:int):Object{return {id:id,hasFreeTime:State.mode!='resource_missing_free',hasStatus:true,status:1,hasFreeCount:true,freeCount:0,freeTime:used[id]||id%100==2?500:0};}
  public static function mine(status:int,time:int):Object{return {hasStatus:true,hasLeftTime:true,status:status,leftTime:time,ninjaIds:[2,5,9,12]};}
  public static function response(id:int,req:Object):Object {
   var p:Object={ret:{code:0}},kind:String=State.mode;
   if(id==1){p.cardPacket=[packet(req.type*100+1),packet(req.type*100+2),packet(req.type*100+3),packet(req.type*100+4)];}
   if(id==2){if(req.payFlag!==0||req.quiltTimes!==1)throw new Error('unsafe card draw');stats.draws++;used[req.id]=true;p.cardPacket=packet(req.id);p.itemInfo=[{id:1,num:1}];}
   if(id==3){p.hasRestSec=kind!='resource_cave_missing';p.restSec=kind=='resource_cave_wait'||stats.explores>0?500:0;}
   if(id==4){if(req.explorerType!==0)throw new Error('paid exploration');stats.explores++;p.awardItemList=[{id:1}];}
   if(id==5){p.isNeedNewGuild=kind=='resource_locked';}
   if(id==6){p.baojuMakeInfoAry=[];for(var t:int=1;t<=4;t++)p.baojuMakeInfoAry.push({hasType:true,type:t,hasCdTime:true,cdTime:kind=='resource_forge_wait'||stats.forges>0?500:0,baojuMakeDataAry:[{needItemInfo:[{id:11000001,num:1000},{id:kind=='resource_forge_bad_cost'?999:12300020,num:10}]}]});}
   if(id==7){if(req.makeType!==1)throw new Error('premium forge');stats.forges++;stats.forgeType=req.type;p.baojuInfo={id:101};}
   if(id==8){p.infos=kind=='resource_mine_none'?[mine(2,500),mine(0,0),mine(1,0)]:[mine(2,0),mine(3,500),mine(0,0),mine(3,0)];}
   if(id==9){stats.gathers++;p.info=mine(1,0);if(kind=='resource_mine_changed')p.info.ninjaIds=[8];}
   if(id==10){stats.digs++;p.info=mine(2,3600);if(kind=='resource_mine_dig_unknown')p.info=null;}
   return {error:kind=='resource_error'?88:0,errorStr:'fixture rejection',serverMessage:p,clientMessage:req};
  }
 }
}
package ninja.command {
 import flash.events.*;import fixture.*;
 public class RequestFormationTroopCommand extends EventDispatcher {
  public static const STORAGE:int=2,PACKAGE:int=1;
  public var formation:Object,packageNinjas:Array;
  private var study:Boolean;
  public function RequestFormationTroopCommand(source:uint,flags:uint=2,kind:int=-1){
   study=source==1&&flags==1&&kind==0;
   if(!study&&(source!=17||flags!=3||kind<20||kind>23))throw new Error('incorrect formation request');
  }
  public function call():void {
   State.later(function():void{
    if(study){formation=GroupFixture.studyFormation();packageNinjas=GroupFixture.studyPackage();dispatchEvent(new Event('finish'));return;}
    formation={arranges:State.mode=='resource_mine_empty'?[]:[{sequence:2},{sequence:5}]};
    dispatchEvent(new Event(State.mode=='resource_mine_formation_fail'?'faild':'finish'));
   });
  }
 }
}
package serverProto.trainingRecord {public dynamic class ProtoTrainingRecordMainQueryReq {}}
package serverProto.trainingRecord {public dynamic class ProtoTrainingRecordMainQueryRsp {}}
package serverProto.trainingRecord {public dynamic class ProtoTrainingRecordAwardReq {}}
package serverProto.trainingRecord {public dynamic class ProtoTrainingRecordAwardRsp {}}
package serverProto.inc {public class NinjaSourceType {public static const NINJA_SOURCE_TYPE_DEFAULT:int=1,NINJA_SOURCE_TYPE_MINECRAFT:int=17;}}
package base {
 import fixture.*;
 public class ProtocalUtil {
  public static var instance:ProtocalUtil=new ProtocalUtil();
  public function removeMessage(id:int,fn:Function):void{}
  public function sendMessageAndRsp(id:int,req:Object,rsp:Class,fn:Function,extra:Object=null,busy:Boolean=true,error:int=1):void {
   if(id>=98&&id<=103){State.later(function():void{
    var state:Object=WorldFixture.stats, rotated:Boolean=State.mode=="world_weekend_rotation";
    var rsp:Object={ret:{code:0}};
    if(id==98){
     rsp.currTime=100;rsp.beginTime=10;rsp.endTime=1000;
     rsp.weekActInfo=State.mode=="world_chase"?[{id:2,desc:"追击",count:int(state.claim),maxCount:1}]:rotated?[{id:5,desc:"福禄丸",count:int(state.cat),maxCount:1,hasData1:true,data1:1-int(state.cat)},{id:6,desc:"骰子",count:int(state.roll),maxCount:1},{id:3,desc:"真卷轴",count:0,maxCount:1}]:[{id:7,desc:"达摩",count:1,maxCount:1}];
    }else if(id==99){if(req.id!=5||req.data1!=0||int(state.cat)>0)throw new Error("unexpected cat claim");state.cat=1;}
    else if(id==100){rsp.diceInfo={restTimes:1-int(state.roll),blockState:state.dice?2:int(state.roll),blockId:int(state.roll)};}
    else if(id==101){if(state.roll)throw new Error("duplicate roll");state.roll=1;}
    else if(id==102){if(!state.roll||state.dice)throw new Error("invalid dice award");state.dice=1;rsp.itemList=[{id:11100002,num:8}];}
    fn({error:0,serverMessage:rsp});
   });return;}
   if(id==96||id==97){
    State.later(function():void{
     var p:Object={retInfo:{code:0}},mode:String=State.mode,u:Object=ResourceFixture.used;
     if(id==96){
      p.seasonRestSec=mode=="training_ended"?0:3600;
      p.taskList=[{taskId:48,taskStatus:u.task&&mode!="training_stale"?2:1},{taskId:10,taskStatus:0}];
      p.levelAwardList=[{level:7,awardStatus:u.level?2:u.task?1:0}];
     }else{
      ResourceFixture.stats.claims=int(ResourceFixture.stats.claims)+1;
      if(req.taskId===48&&req.awardLevel===0)u.task=true;
      else if(req.taskId===0&&req.awardLevel===7&&u.task)u.level=true;
      else throw new Error("wrong training request");
      if(mode=="training_rejected")p.retInfo.code=9;
     }
     fn({error:0,clientMessage:req,serverMessage:p});
    });return;
   }
   if(id==95){ActivityRewardsFixture.claim(req,fn);return;}
   if(id==91||id==92||id==261122){State.later(function():void{fn(GuildEventsFixture.reply(id,req));});return;}
   if(id==82){State.later(function():void{fn(fixture.GroupFixture.rebelResponse(req));});return;}
   if(id>=12&&id<=14){if(error!=2)throw new Error("signin must observe rejection");SigninFixture.request(id,req,fn);return;}
   if(id==11){if(error!=2)throw new Error('wish errors must be observable');var reply:Object=HomeFixture.wish(req);if(State.mode=='home_wish_silent')return;State.later(function():void{if(State.mode=='home_wish_foreign')reply.clientMessage={};fn(reply);});return;}
   ResourceFixture.requests.push({id:id,type:req.type,index:req.index});
   if(State.mode=='resource_silent')return;
   State.later(function():void{var value:Object=ResourceFixture.response(id,req);if(State.mode=='resource_foreign_reply')value.clientMessage={};fn(value);});
  }
 }
}
package def {public class ProtocolCmdDef {
 public static const CMD_ZONE_TRAINING_RECORD_MAIN_QUERY:int=96,CMD_ZONE_TRAINING_RECORD_TASK_AWARD:int=97;
 public static const CMD_ACTIVITY_WEEK_ACT_QUERY:int=98,CMD_ACTIVITY_WEEK_ACT_AWARD:int=99,CMD_ACTIVITY_DICE_QUERY:int=100,CMD_ACTIVITY_DICE_PUT_DICE:int=101,CMD_ACTIVITY_DICE_AWARD:int=102;
 public static const CMD_EXCHANGE_ACTIVE_REWARD:int=95;
 public static const CMD_ZONE_GUILD_BEAST_CAPTURE_BOOKING:int=91,CMD_ZONE_GUILD_GET_BEAST_DUNGEON_INFO:int=92;
 public static const TEAM_INVITE_MEMBER_NOTIFY:int=81,CMD_GUILD_GET_REBEL_NINJA_INFO:int=82;
  public static const SIGNIN_GET_INFO:int=12,SIGNIN_SIGN_IN:int=13,SIGNIN_GET_REWARD:int=14;
 public static const Family_WISH_TREE_WISH:int=11;
 public static const MALL_CARD_PACKAGE_TAB_GET_PACKAGES_BY_TYPE:int=1,MALL_CARD_PACKAGE_TAB_QUILT_PACKAGE:int=2,CMD_ZONE_STONE_ACTIVITY_GET_STONE_INFO:int=3,CMD_ZONE_STONE_ACTIVITY_EXPLORER:int=4,CMD_BAOJU_OPEN_UI:int=5,CMD_BAOJU_OPEN_MAKE_UI:int=6,CMD_BAOJU_MAKE:int=7,CMD_GET_MINECRAFT_INFO:int=8,CMD_MINECRAFT_GATHER:int=9,CMD_MINECRAFT_DIG:int=10;
}}
package com.tencent.morefun.naruto.plugin.cardPackage.model {import fixture.ResourceFixture;public class MallModel {
 public static function getInstance():Object{return {pkgModel:ResourceFixture.loaded?{getPackageCfg:ResourceFixture.cfg}:null};}
}}
package cardPackage.command {import flash.events.*;import fixture.*;public class OpenCardPackageCommand extends EventDispatcher {
 public function call():void{State.later(function():void{ResourceFixture.loaded=true;dispatchEvent(new Event('finish'));});}
}}
package cardPackage.command {public class CloseCardPackageCommand {public function call():void{}}}
package cardPackage.command {public class CloseMallSystemCommand {public function call():void{}}}
package serverProto.baoju {public class ProtoIndependenceBaojuType {public static const PROTO_INDEPENDENCE_BAOJU_TYPE_TUOGUAN:int=1;}}

package serverProto.inc {public dynamic class EmptyMessage {}}

package serverProto.cardpack {public dynamic class ProtoGetCardPacketInfoByTypeReq {}}

package serverProto.cardpack {public dynamic class ProtoGetCardPacketInfoByTypeRsp {}}

package serverProto.cardpack {public dynamic class ProtoQuiltCardPacketReq {}}

package serverProto.cardpack {public dynamic class ProtoQuiltCardPacketRsp {}}

package serverProto.stone {public dynamic class ProtoStoneActivityInfoQueryReq {}}

package serverProto.stone {public dynamic class ProtoStoneActivityInfoQueryResp {}}

package serverProto.stone {public dynamic class ProtoStoneActivityExploreReq {}}

package serverProto.stone {public dynamic class ProtoStoneActivityExploreResp {}}

package serverProto.baoju {public dynamic class ProtoBaojuOpenUIRequest {}}

package serverProto.baoju {public dynamic class ProtoBaojuOpenUIResponse {}}

package serverProto.baoju {public dynamic class ProtoBaojuOpenMakeUIResponse {}}

package serverProto.baoju {public dynamic class ProtoBaojuMakeRequest {}}

package serverProto.baoju {public dynamic class ProtoBaojuMakeResponse {}}

package serverProto.minecraft {public dynamic class ProtoGetMineCraftInfoRsp {}}

package serverProto.minecraft {public dynamic class ProtoGatherMinecfaftReq {}}

package serverProto.minecraft {public dynamic class ProtoGatherMinecraftRsp {}}

package serverProto.minecraft {public dynamic class ProtoStartDigReq {}}

package serverProto.minecraft {public dynamic class ProtoStartDigRsp {}}

package fixture {
 public class ActivityRewardsFixture {
  public static function hubTest(complete:Boolean):void {
   Tasks.hub.itemDatas=[{type:4,id:14,finish:true}];
   for each(var id:int in [1,3,4,6,7,8,9,13,15,16,17,18,19,20,21]){
    Tasks.hub.itemDatas.push({type:2,id:id,allTime:5,remainderTime:complete?0:3,status:3,finish:complete});
   }
   Tasks.taskModel.entries=[];
   for(id=55090;id<=55098;id++)Tasks.taskModel.entries.push({id:id,state:2,cfg:{conditions:[{num:2}]},conditions:[{data:[complete?2:0]}]});
  }
  public static function query():void {
   if(!Tasks.hub.dailyItemStore){
    Tasks.hub.activePoint=State.mode=='active_partial'?40:100;
    var items:Array=[];
    for(var i:int=1;i<=5;i++)items.push({hasId:true,id:i,hasNeedPoint:true,needPoint:i*20,hasExchangeCount:State.mode!='active_missing',exchangeCount:State.mode=='active_done'?1:0});
    Tasks.hub.dailyItemStore={items:items};State.counts.activityClaims=0;
   }
   if(State.mode=='active_changed')Tasks.hub.activePoint=100;
  }
  public static function claim(req:Object,fn:Function):void {
   var item:Object=Tasks.hub.dailyItemStore.items[req.id-1];
   if(!item||item.id!=req.id||item.exchangeCount||item.needPoint>Tasks.hub.activePoint)throw new Error('ineligible active reward');
   State.counts.activityClaims++;
   if(State.mode=='active_silent')return;
   if(State.mode!='active_unconfirmed'&&State.mode!='active_error')item.exchangeCount++;
   State.later(function():void{fn({clientMessage:req,error:State.mode=='active_error'?9:0,serverMessage:{hasRetInfo:true,retInfo:{code:0}}});});
  }
 }
}
package hud.command {import fixture.*;import flash.events.*;public class RequestActivityHubItemDataCommand extends EventDispatcher {
 public function call():void{State.later(function():void{ActivityRewardsFixture.query();dispatchEvent(new Event(State.mode=='active_query_fail'?'faild':'finish'));});}
}}
package hud.utils {import fixture.State;public class HudUtils {public static function isHudOpened(id:int):Boolean{return State.mode!='active_locked';}}}
package serverProto.hud {public class ProtoHudType {public static const PROTO_HUD_TYPE_ACTIVITY_DASHBORD:int=77;}}
package hud.data {public class ActivityHubConfig {
 public static var instance:ActivityHubConfig=new ActivityHubConfig();
 public function getCfg(id:int):Object{
  var aids:Array=[0,2101,0,1801,1801,0,1901,601,1401,401,402,403,404,201,1501,2501,101,2601,2801,3001,1501,2901];
  return {aid:aids[id]};
 }
}}
package serverProto.activityHub {public dynamic class ProtoExchangeStoreReq {}}
package serverProto.activityHub {public dynamic class ProtoExchangeStoreRsp {}}

package fixture {
 public class SigninFixture {
  public static var stats:Object,today:int,boxes:Array,time:Number,late:Function;
  public static function reset():void {
   stats={queries:0,signs:0,claims:[],requests:[]};today=3;time=1793518200;late=null;
   boxes=[{boxId:7,awardStatus:1},{boxId:9,awardStatus:0},{boxId:11,awardStatus:2}];
   if(State.mode!='signin_normal')today=4;
   if(State.mode=='signin_signed'||State.mode=='signin_utc')boxes[1].awardStatus=1;
   if(State.mode=='signin_done'){boxes[0].awardStatus=2;boxes[1].awardStatus=2;}
   if(State.mode=='signin_sign_error'||State.mode=='signin_stale_sign'||State.mode=='signin_race'||State.mode=='signin_day_change'||State.mode=='signin_late'||State.mode=='signin_silent')today=3;
   if(State.mode=='signin_delay_only')today=1;
   if(State.mode=='signin_utc')time=1793549700; // 2026-11-02 00:15 Beijing, still Nov 1 UTC.
  }
  public static function data():Object {
   var d:Date=new Date((time+28800)*1000),statuses:Array=[],items:Array=[];
   for(var i:int=0;i<31;i++)statuses.push(5);
   statuses[d.dateUTC-1]=today;
   for each(var box:Object in boxes)items.push({boxId:box.boxId,awardStatus:box.awardStatus});
   if(State.mode=='signin_utc'){statuses[0]=1;statuses[1]=3;}
   if(State.mode=='signin_unknown')statuses[d.dateUTC-1]=99;
   if(State.mode=='signin_malformed')statuses=[];
   if(State.mode=='signin_duplicate')items.push({boxId:7,awardStatus:1});
   return {curTime:time,monthSignStatus:statuses,packageBoxes:items,totalMonthSignCount:6};
  }
  public static function request(id:int,req:Object,fn:Function):void {
   stats.requests.push(id);
   var code:int=0;
   if(id==12)stats.queries++;
   else if(id==13){
    stats.signs++;
    if(State.mode=='signin_sign_error')code=51;
    else if(State.mode!='signin_stale_sign')today=4;
    if(State.mode=='signin_race')code=51;
    if(State.mode=='signin_day_change')time+=86400;
    if(State.mode=='signin_normal')boxes[1].awardStatus=1;
    if(State.mode=='signin_utc')State.mode='signin_signed';
   }else if(id==14){
    stats.claims.push(req.boxId);
    if(State.mode=='signin_claim_error')code=51;
    else if(State.mode!='signin_stale_claim')for each(var b:Object in boxes)if(b.boxId==req.boxId)b.awardStatus=2;
   }else throw new Error('unexpected/paid signin protocol');
   if(State.mode=='signin_query_error')code=52;
   var reply:Object={clientMessage:req,error:code,errorStr:'fixture rejection',serverMessage:{ret:{code:code,msg:code?'fixture rejection':''},signInData:data()}};
   if(State.mode=='signin_bad_ret')reply.serverMessage.ret=null;
   if(State.mode=='signin_foreign')reply.clientMessage={};
   if(State.mode=='signin_silent'&&id==13)return;
   if(State.mode=='signin_late'&&id==13){late=function():void{fn(reply);};return;}
   State.later(function():void{fn(reply);});
  }
 }
}
package serverProto.activity {
 public class ProtoSignInQueryRsp {}
 public class ProtoSignInDoRsp {}
 public class ProtoSignInAwardRsp {}
 public class ProtoSignInAwardReq {public var boxId:uint;}
}

package fixture {
 import flash.events.*;
 import com.tencent.morefun.naruto.plugin.worship2.view.main.MainView;
 import com.tencent.morefun.naruto.plugin.worship2.view.apply.ApplyView;
 import com.tencent.morefun.naruto.plugin.ui.box.BoxManager;
 import com.tencent.morefun.naruto.plugin.crew.module.bag.gift.CommGiftView;
 public class WorshipFixture {
  public static var model:Object,stats:Object,medicine:int,late:Function,field:Boolean=false,discount:Boolean=false;
  public static function reset():void {
   field=State.mode.indexOf('worship_field_')==0;if(field)State.mode=State.mode.replace('worship_field_','worship_');discount=State.mode=='worship_discount';
   stats={matches:0,cancels:0,revives:0,arranges:[],signups:0,ended:0,queries:0};medicine=80;late=null;
   var ninjas:Array=[];for(var i:int=0;i<(State.mode=="worship_three"?14:10);i++)ninjas.push({sequence:i,level:100-i,detail:{life:100},cfg:{name:'忍者'+i,ninjaSeries:i,occupyWidth:1,occupyHeight:1},expeditionHasFight:false,isPackage:false});
   model={isSignIn:State.mode!='worship_signup',isWorshipTime:State.mode!='worship_closed',isFightTime:true,isCanEnter:true,chooseNinjaNum:10,reviveTimes:0,maxRevive:2,
    rewardInfo:{isComplete:State.mode=='worship_done',winBattle4:{current:0,total:5},finishedBattle:{current:0,total:3},killedNinja:{current:0,total:4}},
    packageNinjas:ninjas,formationNinjas:ninjas,formation:{arranges:[{sequence:0,location:0},{sequence:1,location:3},{sequence:2,location:6},{sequence:3,location:1}]},
    teamModel:{isJoined:State.mode=='worship_team'},taskModel:{isEscorting:false},enableFightNinjaNum:10,hasMajorNinja:true,
    chooseNinjaInfo:{carry_ninja_list:ninjas.slice(0,4),reserve_ninja_list:ninjas,max_ninja_count:10},
    checkNinjaSeries:function(n:Object):Boolean{for each(var c:Object in model.chooseNinjaInfo.carry_ninja_list)if(c.sequence==n.sequence)return true;return false;},
    addCarryNinja:function(n:Object):void{model.chooseNinjaInfo.carry_ninja_list.push(n);}};
   if(State.mode=='worship_discount'||State.mode=='worship_revive'||State.mode=='worship_poor'||State.mode=='worship_revive_rejected'||State.mode=='worship_revive_stale')ninjas[1].detail.life=0;
   if(State.mode=='worship_poor')medicine=39;
   if(State.mode=='worship_missing')model.packageNinjas=ninjas.slice(0,3);
   if(State.mode=='worship_large')ninjas[1].cfg.occupyHeight=3;
   if(State.mode.indexOf('worship_fallback_')==0){
    model.reviveTimes=model.maxRevive;medicine=0;var alive:int=int(State.mode.substr(17));
    for each(var f:Object in ninjas)f.detail.life=(f.sequence==0||f.sequence>=4&&f.sequence<alive+3)?100:0;
    if(State.mode=='worship_fallback_deadmain'){for each(f in ninjas)f.detail.life=f.sequence>=4&&f.sequence<=7?100:0;}
    model.enableFightNinjaNum=0;for each(f in ninjas)if(f.detail.life>0)model.enableFightNinjaNum++;
   }
   if(State.mode=='worship_exhausted'){for each(var n:Object in ninjas)n.detail.life=0;model.enableFightNinjaNum=0;}
   if(State.mode=='worship_three'){model.maxRevive=9;medicine=500;model.enableFightNinjaNum=14;stats.lineups=[];stats.reviveHistory=[];}
  }
  public static function show(view:String):void {var c:Class=flash.utils.getDefinitionByName('com.tencent.morefun.naruto.plugin.'+(field?'worship':'worship2')+'.view.'+view) as Class;new c();}
  public static function open():void {if(State.mode=='worship_signup'||State.mode=='worship_closed')show('apply.ApplyView');else show('main.MainView');}
  public static function finish():void {
   if(State.mode=='worship_three'){
    var fought:Array=[];
    for each(var a:Object in model.formation.arranges){
     fought.push(a.sequence);model.packageNinjas[a.sequence].detail.life=0;
    }
    stats.lineups.push(fought);stats.reviveHistory.push(model.reviveTimes);
    model.enableFightNinjaNum=0;
    for each(var n:Object in model.packageNinjas)if(n.detail.life>0)model.enableFightNinjaNum++;
    if(stats.lineups.length<6){show('main.MainView');return;}
   }
   model.rewardInfo.isComplete=true;model.rewardInfo.winBattle4.current=5;model.rewardInfo.finishedBattle.current=3;model.rewardInfo.killedNinja.current=4;
   show('main.MainView');
  }
  public static function refresh():void {stats.queries++;model.formation={arranges:model.formation.arranges.concat()};}
  public static function end(panel:Object):void {
   var text:String=model.enableFightNinjaNum==0?'本次斗祭竞技场中你的忍者已全部战败，无法继续战斗。':'恭喜你完成了本次斗祭竞技场。';
   if(field)text=model.enableFightNinjaNum==0?'本次斗祭战场中你的忍者已全部战败，无法继续战斗。已经达成的奖励会在战场结束后以邮件形式发送至邮箱，期待下次斗祭战场中你的活跃。':'恭喜你完成了本次斗祭战场，所有已达成的挑战奖励会在战场结束时以邮件形式发送至邮箱，期待下次斗祭战场中你的活跃。';
   new WorshipNotice(text,function():void{stats.ended++;panel.close();if(!field)new CommGiftView();});
  }
 }
 public class WorshipNotice extends Box {
  public function WorshipNotice(text:String,fn:Function){var t:flash.text.TextField=new flash.text.TextField();t.text=text;content.addChild(t);var b:flash.display.MovieClip=State.button(content,function(e:Event):void{close();fn();});b.label='确定';}
 }
 public class WorshipCommand extends EventDispatcher {public var errorCode:int=0,ecode:int=0;public function reply(failed:Boolean=false):void {dispatchEvent(new Event(failed?'faild':'finish'));}}
 public class WorshipPK extends WorshipCommand {public var m_returnStatus:int=0;}
}
package com.tencent.morefun.naruto.plugin.worship2 {public class Worship2Plugin {}}
package com.tencent.morefun.naruto.plugin.worship2.view.main {
 import fixture.*;import flash.display.*;import flash.events.*;
 public class MainView extends Box {
  private var m_model:Object=WorshipFixture.model,m_pkBtn:MovieClip,m_timerCancleBTN:MovieClip,m_pkcommand:Object,m_inited:Boolean=true;
  public function MainView(){
   m_pkBtn=State.button(this,match);m_timerCancleBTN=State.button(this,cancel);m_timerCancleBTN.visible=false;
   if(m_model.rewardInfo.isComplete||m_model.enableFightNinjaNum==0)State.later(function():void{WorshipFixture.end(thisPanel);});
   var thisPanel:Object=this;
  }
  public function setupFormation():void {State.later(function():void{WorshipFixture.refresh();});}
  private function match(e:Event):void {
   var arr:Array=m_model.formation.arranges;WorshipFixture.stats.lineup=arr.concat();
   if(arr.length!=Math.min(4,m_model.enableFightNinjaNum))throw new Error('remaining living ninja not fully deployed');
   for each(var a:Object in arr)for each(var n:Object in m_model.packageNinjas)if(a.sequence==n.sequence&&n.detail.life<=0)throw new Error('dead ninja deployed');
   WorshipFixture.stats.matches++;m_pkcommand={m_returnStatus:State.mode=='worship_match_failed'?0:1};
   if(State.mode=='worship_match_failed')return;
   if(State.mode=='worship_pending'){
    m_pkcommand=new WorshipPK();m_pkBtn.mouseEnabled=false;m_timerCancleBTN.enabled=false;
    State.later(function():void{m_pkcommand.m_returnStatus=1;m_pkBtn.visible=false;m_timerCancleBTN.visible=true;m_timerCancleBTN.enabled=true;m_pkcommand.reply();});return;
   }
   m_pkBtn.visible=false;m_timerCancleBTN.visible=true;
   if(State.mode=='worship_wait')return;
   Tasks.begin('worship',WorshipFixture.finish);
  }
  private function cancel(e:Event):void {WorshipFixture.stats.cancels++;m_pkcommand.m_returnStatus=0;m_pkBtn.visible=true;m_timerCancleBTN.visible=false;}
 }
}
package com.tencent.morefun.naruto.plugin.worship2.view.apply {
 import fixture.*;import flash.display.*;import flash.events.*;import com.tencent.morefun.naruto.plugin.worship2.view.choose.ChooseView;
 public class ApplyView extends Box {private var m_mode:Object=WorshipFixture.model,entranceBt:MovieClip;
  public function ApplyView(){entranceBt=State.button(this,function(e:Event):void{new ChooseView();close();});}
 }
}
package com.tencent.morefun.naruto.plugin.worship2.view.choose {
 import fixture.*;import flash.display.*;import flash.events.*;import com.tencent.morefun.naruto.plugin.worship2.view.main.MainView;
 public class ChooseView extends Box {private var _model:Object=WorshipFixture.model,m_okbottom:MovieClip;
  public function ChooseView(){m_okbottom=State.button(this,function(e:Event):void{if(_model.chooseNinjaInfo.carry_ninja_list.length!=10)throw new Error('invalid signup');WorshipFixture.stats.signups++;_model.isSignIn=true;close();new MainView();});}
 }
}
package worship2.command {import fixture.*;public class OpenWorship2ApplyCommand {public function call():void{WorshipFixture.open();}}}
package com.tencent.morefun.naruto.plugin.worship2.command {
 import fixture.*;
 public class UpdateWorshipFormationInfoCommand extends WorshipCommand {public function call():void{var me:UpdateWorshipFormationInfoCommand=this;State.later(function():void{WorshipFixture.refresh();me.reply();});}}
 public class ReLeftCommand extends WorshipCommand {
  public var ninja:Object;
  public function call():void{var me:ReLeftCommand=this;WorshipFixture.stats.revives++;
   State.later(function():void{if(State.mode=='worship_revive_rejected'){me.reply(true);return;}
    if(State.mode!='worship_revive_stale'){ninja.detail.life=100;WorshipFixture.model.reviveTimes++;WorshipFixture.medicine-=WorshipFixture.field&&!WorshipFixture.discount?50:40;}me.reply();});
  }
 }
}
package ninja.command {
 import fixture.*;
 public class OperateFormationCommand extends WorshipCommand {
  private var op:int,seq:uint,slot:uint,ft:uint;
  public var respondNeedRefreshNinjaPackage:Boolean;
  public function OperateFormationCommand(o:uint,s:uint,l:uint,f:uint){op=o;seq=s;slot=l;ft=f;if(f!=0&&f!=4&&f!=(WorshipFixture.field?22:23))throw new Error('wrong formation type');}
  public function call():void{var me:OperateFormationCommand=this;if(ft==0){State.later(function():void{me.reply(!GroupFixture.studyEdit(op,seq,slot));});return;}if(ft==4){ArenaFixture.arrange(op,seq,slot,this);return;}WorshipFixture.stats.arranges.push([op,seq,slot]);
   var fn:Function=function():void{
    if(State.mode=='worship_arrange_rejected'){me.reply(true);return;}
    if(State.mode!='worship_arrange_stale'){
     var list:Array=[];for each(var a:Object in WorshipFixture.model.formation.arranges)if(a.sequence!=seq)list.push(a);
     if(op==0)list.push({sequence:seq,location:slot});WorshipFixture.model.formation={arranges:list};
    }me.reply();
   };
   if(State.mode=='worship_late'){WorshipFixture.late=fn;return;}State.later(fn);
  }
 }
}
package serverProto.formation {public class FormationType {public static const FORMATION_TYPE_MINECRAFT_1:int=20,FORMATION_TYPE_MINECRAFT_2:int=21,FORMATION_TYPE_MINECRAFT_3:int=22,FORMATION_TYPE_MINECRAFT_4:int=23;public static const SINGLE_ARENA_INFERIOR:int=4;public static const FORMATION_TYPE_WARWORSHIP2:int=23;public static const FORMATION_TYPE_WARWORSHIP:int=22;}}

package com.tencent.morefun.naruto.plugin.worship {public class WorshipPlugin {}}
package com.tencent.morefun.naruto.plugin.worship.view.main {
 import fixture.*;import flash.display.*;import flash.events.*;
 public class MainView extends Box {
  private var m_model:Object=WorshipFixture.model,m_pkBtn:MovieClip,m_timerCancleBTN:MovieClip,m_pkcommand:Object,m_inited:Boolean=true;
  public function MainView(){
   m_pkBtn=State.button(this,match);m_timerCancleBTN=State.button(this,cancel);m_timerCancleBTN.visible=false;
   if(m_model.rewardInfo.isComplete||m_model.enableFightNinjaNum==0)State.later(function():void{WorshipFixture.end(thisPanel);});
   var thisPanel:Object=this;
  }
  public function setupFormation():void {State.later(function():void{WorshipFixture.refresh();});}
  private function match(e:Event):void {
   var arr:Array=m_model.formation.arranges;WorshipFixture.stats.lineup=arr.concat();
   if(arr.length!=Math.min(4,m_model.enableFightNinjaNum))throw new Error('remaining living ninja not fully deployed');
   for each(var a:Object in arr)for each(var n:Object in m_model.packageNinjas)if(a.sequence==n.sequence&&n.detail.life<=0)throw new Error('dead ninja deployed');
   WorshipFixture.stats.matches++;m_pkcommand={m_returnStatus:State.mode=='worship_match_failed'?0:1};
   if(State.mode=='worship_match_failed')return;
   if(State.mode=='worship_pending'){
    m_pkcommand=new WorshipPK();m_pkBtn.mouseEnabled=false;m_timerCancleBTN.enabled=false;
    State.later(function():void{m_pkcommand.m_returnStatus=1;m_pkBtn.visible=false;m_timerCancleBTN.visible=true;m_timerCancleBTN.enabled=true;m_pkcommand.reply();});return;
   }
   m_pkBtn.visible=false;m_timerCancleBTN.visible=true;
   if(State.mode=='worship_wait')return;
   Tasks.begin('worship',WorshipFixture.finish);
  }
  private function cancel(e:Event):void {WorshipFixture.stats.cancels++;m_pkcommand.m_returnStatus=0;m_pkBtn.visible=true;m_timerCancleBTN.visible=false;}
 }
}
package com.tencent.morefun.naruto.plugin.worship.view.apply {
 import fixture.*;import flash.display.*;import flash.events.*;import com.tencent.morefun.naruto.plugin.worship.view.choose.ChooseView;
 public class ApplyView extends Box {private var m_mode:Object=WorshipFixture.model,entranceBt:MovieClip;
  public function ApplyView(){entranceBt=State.button(this,function(e:Event):void{new ChooseView();close();});}
 }
}
package com.tencent.morefun.naruto.plugin.worship.view.choose {
 import fixture.*;import flash.display.*;import flash.events.*;import com.tencent.morefun.naruto.plugin.worship.view.main.MainView;
 public class ChooseView extends Box {private var _model:Object=WorshipFixture.model,m_okbottom:MovieClip;
  public function ChooseView(){m_okbottom=State.button(this,function(e:Event):void{if(_model.chooseNinjaInfo.carry_ninja_list.length!=10)throw new Error('invalid signup');WorshipFixture.stats.signups++;_model.isSignIn=true;close();new MainView();});}
 }
}
package worship.command {import fixture.*;public class OpenWorshipApplyCommand {public function call():void{WorshipFixture.open();}}}
package com.tencent.morefun.naruto.plugin.worship.command {
 import fixture.*;
 public class UpdateWorshipFormationInfoCommand extends WorshipCommand {public function call():void{var me:UpdateWorshipFormationInfoCommand=this;State.later(function():void{WorshipFixture.refresh();me.reply();});}}
 public class ReLeftCommand extends WorshipCommand {
  public var ninja:Object;
  public function call():void{var me:ReLeftCommand=this;WorshipFixture.stats.revives++;
   State.later(function():void{if(State.mode=='worship_revive_rejected'){me.reply(true);return;}
    if(State.mode!='worship_revive_stale'){ninja.detail.life=100;WorshipFixture.model.reviveTimes++;WorshipFixture.medicine-=WorshipFixture.field&&!WorshipFixture.discount?50:40;}me.reply();});
  }
 }
}

package serverProto.guild {public class ProtoGuildTechEffectId {public static const PROTO_GUILD_TECH_EFFECT_ID_WAR_WORSHIP_REVIVE_COST:int=999;}}

package fixture {
 import flash.events.Event;import flash.events.MouseEvent;import flash.events.EventDispatcher;import flash.display.Sprite;import flash.display.MovieClip;
 import flash.utils.getDefinitionByName;
 import com.tencent.morefun.naruto.plugin.ui.box.BoxManager;
 import com.tencent.morefun.naruto.plugin.worldBoss.executer.ViewExecuter;
 import com.tencent.morefun.naruto.plugin.worldBoss.view.EntryPanelView;import com.tencent.morefun.naruto.plugin.worldBoss.view.BossMapView;import com.tencent.morefun.naruto.plugin.worldBoss.view.TC_View;
 import com.tencent.morefun.naruto.plugin.knowledgeTest.view.scene.KnowledgeTestMainView;
 import com.tencent.morefun.naruto.plugin.worldBoss.view.reward.WorldBossRewardWindow;
 import com.tencent.morefun.naruto.plugin.knowledgeTest.view.panel.KnowledgeTestSignupView;import com.tencent.morefun.naruto.plugin.knowledgeTest.view.panel.KnowledgeTestAwardView;
 import worldBoss.model.WBModel;
 import com.tencent.morefun.naruto.plugin.knowledgeTest.executer.KnowledgeTestViewExecuter;
 public class TimedFixture {
  public static var catView:KnowledgeTestViewExecuter;
  public static var stats:Object,world:Object,view:ViewExecuter,cat:Object,rank:Object,npcModel:Object,main:KnowledgeTestMainView;
  public static function reset():void {
   var at:String='stats';try{
   stats={entries:0,votes:0,confirmations:0,moves:0,signups:0,catEntries:0,results:0,worldStops:0,worldStarts:0,worldExits:0};main=null;catView=new KnowledgeTestViewExecuter();
   at='world model';
   world={state:State.mode=='world_closed'?0:2,todayLeftTimes:3,revivalTime:0,isFinish:false,waitForSpecialBattle:false,status:{isDead:0,hasTodayLeftTimes:State.mode!='world_boss_missing_quota'},worldBossList:[{}],nextWorldBoss:{},autoBattleFlag:false,
    stopAutoBattle:function():void{TimedFixture.world["autoBattleFlag"]=false;TimedFixture.stats.worldStops++;}};
   if(State.mode.indexOf('world_boss_')==0){
    at='define proof model';
    var proofModel:Class=getDefinitionByName('worldBoss.model.BossProofModel') as Class;
    at='construct proof model';
    var proof:Object=new proofModel();
    at='configure proof model';proof.status=TimedFixture.world["status"];TimedFixture.world=proof;
   }
   at='world view';view=new ViewExecuter();
   at='cat data';
   cat={state:State.mode=='cat_closed'?0:State.mode=='cat_enter'?3:1,voteNpcId:State.mode=='cat_voted'?9001:0,npcDataAry:[{npcId:9001,voteNum:5},{npcId:9002,voteNum:12},{npcId:9003,voteNum:7},{npcId:9004,voteNum:12}]};
   rank={question:{hasQuestion:true,no:0,question:'鸣人的梦想是什么？',answerList:['火影','厨师','商人','医生'],dislodgeErrAnswerList:[2],hasIcon:false},userScore:10};
   npcModel={getNpcByListId:function(id:int):Object{if(id<27000501||id>27000504)throw new Error('wrong answer cat');return {getCfg:function():Object{return {id:id+100};}};}};
   base.ApplicationData.singleton.selfInfo.money=State.mode=='cat_poor'?1:500000;
   }catch(e:*){flash.external.ExternalInterface.call('fixtureError','Timed.reset '+at+': '+String(e));throw e;}
  }
  public static function worldBattle():void {
   if(State.mode=='world_idle')return;
   Tasks.begin('world_boss',function():void{
    var at:String='dead';try{
    if(Tasks.stats.battles<2){TimedFixture.world["status"]["isDead"]=1;at='revival';TimedFixture.world["revivalTime"]=3;at='enqueue';State.pending.push({ticks:4,fn:function():void{TimedFixture.world["status"]["isDead"]=0;TimedFixture.world["revivalTime"]=0;if(TimedFixture.world["autoBattleFlag"])TimedFixture.worldBattle();}});}
    else {at='finish';TimedFixture.world["isFinish"]=true;at='stop';TimedFixture.world.stopAutoBattle();at='reward';new WorldBossRewardWindow();}
    }catch(e:*){flash.external.ExternalInterface.call('fixtureError','world settle '+at+' battles='+Tasks.stats.battles+' '+flash.utils.getQualifiedClassName(TimedFixture.world)+' status='+flash.utils.getQualifiedClassName(TimedFixture.world.status)+': '+String(e));throw e;}
   });
  }
  public static function enterCat():void {
   stats.catEntries++;for each(var b:Object in BoxManager.showingList.concat())b.close();
   base.ApplicationData.singleton.globelInfo={sceneId:27000501,sceneToId:27000501};
   if(State.mode=='cat_lobby')new KnowledgeTestMainView();
   main=new KnowledgeTestMainView();catView.setMain(main);
   if(State.mode=='cat_lobby')main.lobbyTimer(540);
  }
  public static function move(id:int,radius:int):void {
   if(id!=27000601&&id!=27000602&&id!=27000604)throw new Error('bad cat target');if(radius!=50)throw new Error('bad cat approach');stats.moves++;
   if(State.mode=='cat_transition'||State.mode=='cat_wait')return;
   State.pending.push({ticks:3,fn:function():void{if(main)main.close();main=null;new KnowledgeTestAwardView();}});
  }
 }
}
package def {public class ExecuterDef {public static const KNOWLEDGE_TEST_VIEW:String='fixture.quizView';}}
package com.tencent.morefun.naruto.plugin.knowledgeTest.executer {
 public class KnowledgeTestViewExecuter {
  private var m_mainView:Object;
  public function setMain(value:Object):void{m_mainView=value;}
 }
}
package worldBoss.model {
 import fixture.State;import fixture.Tasks;import fixture.TimedFixture;import fixture.Box;import fixture.WorshipNotice;
 public class WBModel {
  public static function getInstance():Object{return TimedFixture.world;}
 }
}
package com.tencent.morefun.naruto.plugin.worldBoss {public class WorldBossPlugin{}}
package com.tencent.morefun.naruto.plugin.worldBoss.executer {
 import fixture.State;import fixture.Tasks;import fixture.TimedFixture;import fixture.Box;import fixture.WorshipNotice;import com.tencent.morefun.naruto.plugin.worldBoss.view.EntryPanelView;import com.tencent.morefun.naruto.plugin.worldBoss.view.BossMapView;import com.tencent.morefun.naruto.plugin.worldBoss.view.TC_View;
 public class ViewExecuter {private var _bossMapView:BossMapView;public function enter():void{TimedFixture.stats.entries++;for each(var p:Object in com.tencent.morefun.naruto.plugin.ui.box.BoxManager.showingList.concat())p.close();_bossMapView=new BossMapView();}public function exit():void{if(_bossMapView)_bossMapView.showing=false;TimedFixture.stats.worldExits++;base.ApplicationData.singleton.globelInfo={sceneId:1,sceneToId:1};}}
}
package com.tencent.morefun.naruto.plugin.worldBoss.view {
 import fixture.State;import fixture.Tasks;import fixture.TimedFixture;import fixture.Box;import fixture.WorshipNotice;import flash.display.Sprite;import flash.display.MovieClip;import flash.events.Event;import flash.events.MouseEvent;import flash.events.EventDispatcher;
 public class EntryPanelView extends Box {private var _ui:MovieClip=new MovieClip(),_model:Object=TimedFixture.world;public function EntryPanelView(){addChild(_ui);_ui.matchBtn=State.button(_ui,function(e:Event):void{TimedFixture.view.enter();});_ui.matchBtn.enabled=_model.state==1||_model.state==2;}}
}
package com.tencent.morefun.naruto.plugin.worldBoss.view {
 public class BossMapView {public var showing:Boolean=true;private var _tc:TC_View;public function BossMapView(){_tc=new TC_View();}}
}
package com.tencent.morefun.naruto.plugin.worldBoss.view {
 import fixture.State;import fixture.Tasks;import fixture.TimedFixture;import fixture.Box;import fixture.WorshipNotice;import flash.display.Sprite;import flash.display.MovieClip;import flash.events.Event;import flash.events.MouseEvent;import flash.events.EventDispatcher;
 public class TC_View {private var _ui:MovieClip=new MovieClip();public function TC_View(){State.root.addChild(_ui);_ui.autoBattle_ck=State.button(_ui,autoBattleClickHandler);_ui.autoBattle_ck.selected=false;}private function autoBattleClickHandler(e:MouseEvent):void{TimedFixture.world["autoBattleFlag"]=_ui.autoBattle_ck.selected;if(_ui.autoBattle_ck.selected){TimedFixture.stats.worldStarts++;TimedFixture.worldBattle();}}}
}
package com.tencent.morefun.naruto.plugin.worldBoss.view.reward {
 import fixture.State;import fixture.Tasks;import fixture.TimedFixture;import fixture.Box;import fixture.WorshipNotice;import flash.display.Sprite;import flash.display.MovieClip;import flash.events.Event;import flash.events.MouseEvent;import flash.events.EventDispatcher;
 public class WorldBossRewardWindow extends Box {private var _view:MovieClip=new MovieClip();public function WorldBossRewardWindow(){addChild(_view);_view.exitBtn=State.button(_view,function(e:Event):void{TimedFixture.view.exit();TimedFixture.stats.results++;close();});}}
}
package worldBoss.command {public class OpenWorldBossCommand {public function call():void{new com.tencent.morefun.naruto.plugin.worldBoss.view.EntryPanelView();}}}
package worldBoss.command {public class GetOutWorldBossMapCommand {public function call():void{fixture.TimedFixture.view.exit();}}}
package worldBoss.command {import flash.events.Event;import flash.events.MouseEvent;import flash.events.EventDispatcher;public class GetWorldBossListCommand extends EventDispatcher {public function call():void{var self:GetWorldBossListCommand=this;fixture.State.later(function():void{self.dispatchEvent(new Event('finish'));});}}}
package com.tencent.morefun.naruto.plugin.knowledgeTest {public class KnowledgeTestPlugin{}}
package knowledgeTest.command {public class OpenKnowledgeTestCommand {public function call():void{new com.tencent.morefun.naruto.plugin.knowledgeTest.view.panel.KnowledgeTestSignupView();}}}
package cfgData {public class CFGDataEnum {public static const ENUM_KnowledgeTestNpcCFG:int=700,ENUM_ChristmasTaskCFG:int=701;}}
package cfgData {public class CFGDataLibs {public static function getRowData(kind:int,id:int):Object{return kind==701?fixture.GiftFixture.cfg(id):{name:'忍者'+id};}}}
package com.tencent.morefun.naruto.plugin.knowledgeTest.view.panel {
 import fixture.State;import fixture.Tasks;import fixture.TimedFixture;import fixture.Box;import fixture.WorshipNotice;import flash.display.Sprite;import flash.display.MovieClip;import flash.events.Event;import flash.events.MouseEvent;import flash.events.EventDispatcher;
 public class KnowledgeTestSignupView extends Box {
  private var _signupButton:MovieClip,_rsp:Object=TimedFixture.cat,_ui:MovieClip=new MovieClip(),_voteBtnAry:Array=[],_voteNeedType:uint=11000001,_voteNeedNum:uint=100000;
  public function KnowledgeTestSignupView(){
   if(State.mode=='cat_wrong_currency')_voteNeedType=11000002;if(State.mode=='cat_expensive')_voteNeedNum=200000;
   addChild(_ui);_ui.visible=State.mode!='cat_background';_ui.signIn=new MovieClip();_ui.addChild(_ui.signIn);
   _signupButton=new MovieClip();
   _signupButton.addEventListener(MouseEvent.CLICK,function(e:Event):void{
    if(_rsp.state==1){TimedFixture.stats.signups++;_rsp.state=2;State.later(function():void{_rsp.state=3;});}
    else if(_rsp.state==3)TimedFixture.enterCat();else throw new Error('invalid signup');
   });
   for(var i:int=0;i<4;i++){var b:MovieClip=State.button(_ui,vote);b.index=i;b.enabled=true;_voteBtnAry.push(b);}
  }
  private function vote(e:Event):void {
   var index:int=int(Object(e.currentTarget).index);
   if(index!=1)throw new Error('not highest vote or unstable tie');
   new WorshipNotice('确定要花费 '+_voteNeedNum+' 铜币支持忍者'+_rsp.npcDataAry[index].npcId+'\n(一期只能支持一位忍者哦！)',function():void{
    TimedFixture.stats.confirmations++;State.later(function():void{TimedFixture.stats.votes++;TimedFixture.stats.voted=_rsp.npcDataAry[index].npcId;_rsp.voteNpcId=_rsp.npcDataAry[index].npcId;});
   });
  }
 }
}
package com.tencent.morefun.naruto.plugin.knowledgeTest.view.panel {
 import fixture.State;import fixture.Tasks;import fixture.TimedFixture;import fixture.Box;import fixture.WorshipNotice;import flash.display.Sprite;import flash.display.MovieClip;import flash.events.Event;import flash.events.MouseEvent;import flash.events.EventDispatcher;
 public class KnowledgeTestAwardView extends Box {private var m_ui:MovieClip=new MovieClip();public function KnowledgeTestAwardView(){addChild(m_ui);m_ui.confirmBtn=State.button(m_ui,function(e:Event):void{TimedFixture.stats.results++;close();});}}
}
package com.tencent.morefun.naruto.plugin.knowledgeTest.view.scene {
 import fixture.State;import fixture.Tasks;import fixture.TimedFixture;import fixture.Box;import fixture.WorshipNotice;import flash.display.Sprite;import flash.display.MovieClip;
 public class KnowledgeTestMainView extends Box {
  private var mRankModel:Object=TimedFixture.rank,mCurrentState:int=1,mTimeCounter:int=20,mQuestionPanelUI:MovieClip=new MovieClip(),mModel:Object={},mCallBackFunc:Function;
  public function KnowledgeTestMainView(){modal=false;addChild(mQuestionPanelUI);mQuestionPanelUI.content=new MovieClip();mQuestionPanelUI.content.alpha=1;mQuestionPanelUI.content.visible=true;mQuestionPanelUI.answer=new MovieClip();mQuestionPanelUI.answer.visible=false;mQuestionPanelUI.nextQuestion=new MovieClip();mQuestionPanelUI.nextQuestion.visible=false;mCallBackFunc=showQuestionCounter;}
  private function showQuestionCounter():void{}
  public function lobbyTimer(seconds:int):void{mCurrentState=0;mTimeCounter=seconds;}
  public function destroy():void{close();}
  private function updateState():void{}
  public function transition():void{mCallBackFunc=updateState;TimedFixture.rank.question={hasQuestion:true,no:1,question:'新题',answerList:['1','2','3','4'],dislodgeErrAnswerList:[],hasIcon:false};}
 }
}

package worldBoss.model {
 import fixture.State;import fixture.TimedFixture;
 public class BossProofModel {
  public var state:int=2,todayLeftTimes:int=3,revivalTime:int=0,isFinish:Boolean=false,waitForSpecialBattle:Boolean=false,status:Object;
  private var auto:Boolean=false;
  public function get autoBattleFlag():Boolean{return auto;}
  public function set autoBattleFlag(value:Boolean):void {
   auto=value;if(!auto)return;
   TimedFixture.stats.worldStarts++;
   if(State.mode=='world_boss_verified')TimedFixture.worldBattle();
  }
  public function stopAutoBattle():void{auto=false;TimedFixture.stats.worldStops++;}
  public function startAutoBattle():void{}
 }
}
package worldBoss.command {
 import base.ApplicationData;
 import fixture.*;
 public class GoIntoWorldBossMapCommand {
  public function call():void {
   if(State.mode.indexOf('world_boss_')!=0)return;
   TimedFixture.stats.entries++;
   ApplicationData.singleton.globelInfo={sceneId:1602001,sceneToId:1602001};
  }
 }
}

package fixture {
 import com.tencent.morefun.naruto.plugin.arena.view.MainView;
 import base.ApplicationData;
 import flash.events.Event;
 public class ArenaFixture {
  public static var model:Object,stats:Object,items:Array,matching:Boolean=false,panel:MainView;
  private static var indexed:Array,tracked:Array;
  private static function historicRoster():Boolean{return State.mode.indexOf('arena_first_short_split_badges')==0;}
  private static function coverageRoster():Boolean{return State.mode.indexOf('arena_first_coverage_')==0;}
  private static function remixRoster():Boolean{return State.mode.indexOf('_remix_')>=0;}
  private static function currentBadges():Array{
   var badges:Array=[];
   for each(var n:Object in indexed)if(n.arenaWinFlag===true)badges.push(n.sequence);
   return badges;
  }
  private static const grid:Array=[2,5,8,1,4,7,0,3,6];
  private static function shortStart():Boolean{return State.mode.indexOf('arena_first_short_')==0;}
  private static function splitRoster():Boolean{
   return State.mode.indexOf('arena_first_')==0&&State.mode.indexOf('_split_')>=0;
  }
  // Mirror two separate server lists. Arena storage excludes *all* deployed
  // ninjas. The generic formation response carries no reliable win flags.
  private static function refreshSplit():void{
   if(!splitRoster())return;
   var playing:Object={},details:Array=[],storage:Array=[],won:Array=[],badges:Array=[],plain:Array=[];
   for each(var a:Object in model.formation.arranges)playing[a.sequence]=true;
   for each(var n:Object in indexed){
    var active:Boolean=Boolean(playing[n.sequence]);
    var copy:Object={id:n.id,sequence:n.sequence,cfg:n.cfg,arenaWinFlag:active?false:n.arenaWinFlag,
                     forbbidenFlag:Boolean(n.forbbidenFlag),hireLeftCd:int(n.hireLeftCd)};
    if(active)details.push(copy);
    else{
     storage.push(copy);
     if(copy.arenaWinFlag&&!copy.forbbidenFlag&&!copy.hireLeftCd)badges.push(copy.sequence);
     if(copy.arenaWinFlag===false&&tracked.indexOf(copy.sequence)>=0)won.push(copy.sequence);
     if(copy.arenaWinFlag===false&&historicRoster()&&[1,2,3,5].indexOf(copy.sequence)>=0)plain.push(copy.cfg.name);
    }
   }
   model.storageNinjas=storage;model.formation_ninjas=details;
   stats.detailCount=details.length;stats.benchCount=storage.length;stats.wonBench=won;stats.badges=badges;stats.plain=plain;
   if(details.length==4&&stats.matches==0)stats.filled=true;
   if(stats.moves>0&&details.length==2&&stats.matches==0)stats.shortRestored=true;
  }
  // Simulate the server renumbering the remaining occupants after *each* edit.
  // Do not prescribe the exact cells selected by the client for turns 3/4.
  private static function assignOrder(list:Array):void{
   var order:int=0;
   for each(var cell:int in grid)for each(var unit:Object in list)if(unit.location==cell)unit.order=++order;
  }
  public static function reset():void {
   var ninjas:Array=[];for(var i:int=0;i<5;i++)ninjas.push({sequence:i,cfg:{name:'ninja'+i,occupyHeight:1,occupyWidth:1}});
   model={m_tabIdx:0,baseResponse:{rankInfo:{rank:State.mode=='arena_rank_done'?9:State.mode=='arena_rank_bad'?0:8,score:50}},arenaBadgeDict:{8:{name:'超影'},9:{name:'六道仙人'}},storageNinjas:ninjas,formation_ninjas:ninjas,formation:{arranges:[{sequence:0,location:0},{sequence:1,location:3},{sequence:2,location:6},{sequence:3,location:1}]}};
   stats={readyAtEntry:0,queries:0,rankQueries:0,downgrades:0,claims:0,matches:0,cancels:0,moves:0,types:[],certificates:0};matching=false;panel=null;items=[];
   for(i=0;i<2;i++)items.push({id:100+i,state:1,cfg:{hard:State.mode=='arena_easy'?1:2,name:'restricted',conditions:[{num:1}]},conditions:[{data:[State.mode=='arena_rewards'?1:0]}]});
   if(State.mode=='arena_empty')items=[];
   if(State.mode.indexOf('arena_first')==0){
    // The formation response is deliberately not ordered by initiative.
    // The leader is sequence 4, never sequence 1 or the first array entry.
    model.formation.arranges=[{sequence:3,location:1,order:4},{sequence:0,location:5,order:2},
                              {sequence:4,location:2,order:1},{sequence:2,location:8,order:3}];
    if(shortStart()){
     var shortTeam:Array=[{sequence:0,location:4},{sequence:4,location:8}];
     if(State.mode=='arena_first_short_three')shortTeam.unshift({sequence:3,location:3});
     if(State.mode=='arena_first_short_hero'){
      shortTeam[0].sequence=4;shortTeam[1].sequence=0;
     }
     if(State.mode=='arena_first_short_second'){
      shortTeam[0].sequence=3;shortTeam.push({sequence:0,location:3});
     }
     assignOrder(shortTeam);
     model.formation.arranges=shortTeam;
    }
    if(State.mode=='arena_first_invalid'){
     model.formation.arranges[1].sequence=4;model.formation.arranges[2].sequence=0;
    }
    if(State.mode=='arena_first_ambiguous')model.formation.arranges[0].order=2;
    if(State.mode=='arena_first_zero')for each(var entry:Object in model.formation.arranges)entry.order--;
    stats.teams=[];stats.firsts=[];stats.editedFixed=false;stats.lineup=model.formation.arranges;stats.conflict=false;
    for(i=5;i<9;i++)ninjas.push({sequence:i,cfg:{name:'ninja'+i,occupyHeight:1,occupyWidth:1}});
    var missing:Array=State.mode=='arena_first_complete'?[]:State.mode=='arena_first_stall'?[2,3]:
        State.mode=='arena_first_rotate'?[1,2,5]:State.mode=='arena_first_resume'?[1,6]:[6];
    if(State.mode=='arena_first_short_complete')missing=[];
    if(splitRoster())missing=[1,6];
    if(State.mode=='arena_first_short_two'||State.mode=='arena_first_short_three'||State.mode=='arena_first_short_f8')missing=[1,6];
    if(historicRoster()){
     // Regression: two previously matched pairs, all WITHOUT first-win badges.
     ninjas[1].cfg.name='鸣人';ninjas[2].cfg.name='佐助';ninjas[3].cfg.name='樱';ninjas[5].cfg.name='福禄丸';
     for(i=9;i<=12;i++)ninjas.push({sequence:i,cfg:{name:'badge'+i,occupyHeight:1,occupyWidth:1}});
     missing=State.mode=='arena_first_short_split_badges_empty'?[]:
      State.mode=='arena_first_short_split_badges_solo'?[9]:[9,10,11,12];
    }
    if(coverageRoster()){
     // Twelve legal candidates plus a marked member of the captain's family.
     for(i=9;i<=16;i++)ninjas.push({sequence:i,cfg:{name:'badge'+i,occupyHeight:1,occupyWidth:1}});
     missing=[1,2,3,5,6,9,10,11,12,13,14,15,16];
    }
    if(remixRoster()){
     // 2 and 5 share a family. Other unmarked companions can fill the fourth slot.
     if(State.mode=='arena_first_remix_four')missing=[1,2,3,6];
     else if(State.mode=='arena_first_remix_pair')missing=[1,6];
     else if(State.mode=='arena_first_remix_family_blocked')missing=[2,5,6];
     else if(State.mode=='arena_first_remix_solo'||State.mode=='arena_first_remix_blocked')missing=[6];
     else missing=[2,5];
    }
    // The storage list's true flag is the visible bonus still to earn.
    // Generic formation details have no such signal, even for these ninjas.
    tracked=missing.concat();
    for each(var n:Object in ninjas){n.arenaWinFlag=missing.indexOf(n.sequence)>=0;n.id=n.sequence+600;n.cfg.ninjaSeries=n.sequence;}
    if(!historicRoster())ninjas[7].arenaWinFlag=ninjas[8].arenaWinFlag=true;
    if(State.mode=='arena_first_conflict'||State.mode=='arena_first_remix_blocked'||State.mode=='arena_first_remix_family_blocked')
     ninjas[6].cfg.ninjaSeries=4;
    ninjas[7].forbbidenFlag=true;ninjas[8].hireLeftCd=200;
    if(coverageRoster())ninjas[16].cfg.ninjaSeries=ninjas[4].cfg.ninjaSeries;
    else ninjas[5].cfg.ninjaSeries=2;
    if(State.mode=='arena_first_unknown')delete ninjas[2].arenaWinFlag;
    indexed=ninjas;
    if(coverageRoster()||remixRoster()){stats.outcomes=[];stats.badges=currentBadges();}
    if(State.mode=='arena_first_short_split_push')model.FirstWinNinjaList=[];
    refreshSplit();
    if(State.mode=='arena_first_zero'){
     // Real clients can return the protagonist only in the formation list.
     // Ordinary ninja details may still carry yesterday's arenaWinFlag.
     model.storageNinjas=ninjas.slice(1);model.formation_ninjas=[];
     for each(n in ninjas)model.formation_ninjas.push({id:n.id,sequence:n.sequence,cfg:n.cfg,arenaWinFlag:false});
    }
    items[0].state=2;
   }
   if(State.mode=='arena_arrange')model.formation.arranges=[{sequence:0,location:0},{sequence:1,location:3},{sequence:2,location:6},{sequence:4,location:1}];
   if(State.mode.indexOf('arena_')==0)Tasks.taskModel={arenaTaskDownNum:State.mode=='arena_half'?0:2,getTaskInfosByType:function(n:int):Array{if(n!=8)throw new Error('wrong task type');return items.concat();}};
  }
  public static function match(kind:int=0,useCertificate:Boolean=false):void {
   if(matching)throw new Error('duplicate match');
   if(State.mode.indexOf('arena_first')==0){
    var team:Array=[],families:Object={},needed:Array=[];
    var orderBase:int=State.mode=='arena_first_zero'?0:1;
    for each(var slot:Object in model.formation.arranges){
     var ninja:Object=indexed[slot.sequence];
     if(families[ninja.cfg.ninjaSeries])stats.conflict=true;
     families[ninja.cfg.ninjaSeries]=true;
     var pos:int=int(slot.order)-orderBase;
     if(pos<0||pos>3||team[pos]!=null)stats.conflict=true;
     if(shortStart()){
      if(pos==0&&slot.location!=8||pos==1&&slot.location!=4||pos>1&&grid.indexOf(slot.location)<=grid.indexOf(4))stats.conflict=true;
     }else if(remixRoster()&&model.formation.arranges.length==3&&pos==2){
      if(slot.location!=8&&slot.location!=1)stats.conflict=true;
     }else if([2,5,8,1][pos]!=slot.location)stats.conflict=true;
     team[pos]=slot.sequence;
     if(ninja.arenaWinFlag===true)needed.push(slot.sequence);
    }
    stats.teams.push(team);stats.firsts.push(needed);
   }else if(kind==0)for each(var t:Object in items.slice(0,2))if(t.cfg.hard!=1)throw new Error('matched before downgrade');
   if(useCertificate)stats.certificates++;
   stats.matches++;stats.types.push(kind);matching=true;panel.showMatch();
   if(State.mode=='arena_wait'||State.mode=='arena_rank_wait'||State.mode=='arena_first_wait')return;
   if((State.mode=='arena_first_coverage_loss'&&stats.matches==7)||
      State.mode=='arena_first_remix_f8'||State.mode=='arena_first_short_remix_f8')return;
   State.later(function():void{if(!matching)return;matching=false;
    if(coverageRoster())Tasks.battle.isWin=State.mode=='arena_first_coverage_guard';
    if(remixRoster())Tasks.battle.isWin=stats.matches>(State.mode=='arena_first_remix_four'?2:State.mode=='arena_first_remix_pair'?1:0);
    Tasks.begin('arena',function():void{
    if(State.mode=='arena_first_short_split_push'){
     // The arena push is synchronous; the game discards the payload before
     // the next poll. The bench can still have stale badges for both winners.
     var winners:Array=[];
     for each(var winner:Object in model.formation.arranges)
      if(indexed[winner.sequence].arenaWinFlag)winners.push(indexed[winner.sequence].id);
     stats.pushed=winners.concat();
     model.FirstWinNinjaList=winners;
     ApplicationData.singleton.dispatchEvent(new Event('arena_push_FirstWinNinjaLists'));
     model.FirstWinNinjaList=[];
    }else if(State.mode.indexOf('arena_first')==0&&State.mode!='arena_first_stall'&&!coverageRoster()&&Tasks.battle.isWin)
     for each(var placed:Object in model.formation.arranges)indexed[placed.sequence].arenaWinFlag=false;
    if(coverageRoster()||remixRoster()){
     stats.outcomes.push(Tasks.battle.isWin);stats.badges=currentBadges();
    }
    refreshSplit();
    if(kind==1&&(State.mode!='arena_rank_loss'||stats.matches>1))model.baseResponse.rankInfo.rank=9;
    if(State.mode!='arena_loss'||stats.matches>1)for each(var t:Object in items.slice(0,2))t.conditions[0].data=[1];new MainView();
   });});
  }
  public static function cancel():void {stats.cancels++;matching=false;if(panel)panel.hideMatch();}
  public static function arrange(op:int,seq:uint,loc:uint,cmd:Object):void {
   stats.moves++;
   var first:Boolean=State.mode.indexOf('arena_first')==0;
   if(first&&(seq==0||seq==4))stats.editedFixed=true;
   State.later(function():void{
    if(State.mode!='arena_arrange_stale'){
     var list:Array=[];
     for each(var a:Object in model.formation.arranges)if(a.sequence!=seq)list.push(a);
     if(op==0){
      var added:Object={sequence:seq,location:loc};
      if(first&&!shortStart())added.order=[2,5,8,1].indexOf(loc)+(State.mode=='arena_first_zero'?0:1);
      list.push(added);
     }
     if(shortStart()||remixRoster())assignOrder(list);
     if(State.mode=='arena_first_short_split_shift'&&list.length==4){
      // Both placements succeeded, but the server put a new member second.
      for each(var changed:Object in list){
       if(changed.order==2)changed.order=3;
       else if(changed.order==3)changed.order=2;
      }
      stats.shifted=true;
     }
     model.formation.arranges=list;stats.lineup=list;
     refreshSplit();
    }
    cmd.reply();
   });
  }
 }
}
package com.tencent.morefun.naruto.plugin.arena {public class ArenaPlugin{}}
// Only the original component contract is simulated here. The HUD must not
// create its own Sprite or assume the game's child ordering.
package naruto.component.controls {
 import flash.display.MovieClip;import flash.text.TextField;
 public class ButtonNormalBlue extends MovieClip {
  public var textField:TextField=new TextField();
  public function ButtonNormalBlue(){mouseChildren=false;addChild(new MovieClip());addChild(textField);setSize(105,34);}
  public function set label(s:String):void{textField.text=s;}
  public function get label():String{return textField.text;}
  public function setSize(w:Number,h:Number):void{
   graphics.clear();graphics.beginFill(0);graphics.drawRect(0,0,w,h);graphics.endFill();
   textField.width=w;textField.height=h;
  }
  public function validateAllNow():void{}
  public function dispose():void{textField=null;}
 }
}
package com.tencent.morefun.naruto.plugin.ui.tips {
 import flash.utils.Dictionary;
 public class TipsManager {
  public static var singleton:TipsManager=new TipsManager();
  public var bindings:Dictionary=new Dictionary();
  public function binding(b:Object,msg:String):void{bindings[b]=msg;}
  public function unbinding(b:Object):void{delete bindings[b];}
 }
}
package com.tencent.morefun.naruto.plugin.arena.view {
 import fixture.*;import flash.display.*;import flash.events.*;import flash.geom.Rectangle;
 import naruto.component.controls.ButtonNormalBlue;import com.tencent.morefun.naruto.plugin.ui.tips.TipsManager;
 public class MainView extends Box {
  private var m_model:Object=ArenaFixture.model,m_ui:MovieClip=new MovieClip(),m_timerMaskDiv:MovieClip=new MovieClip();
  public function MainView(){super();ArenaFixture.panel=this;addChild(m_ui);addChild(m_timerMaskDiv);m_timerMaskDiv.visible=false;
   m_ui.restPK_mc=new MovieClip();m_ui.addChild(m_ui.restPK_mc);m_ui.restPK_mc.x=185;m_ui.restPK_mc.y=140;m_ui.restPK_mc.clickEnabled=true;m_ui.restPK_mc.restPKBtn=State.button(m_ui.restPK_mc,function(e:Event):void{ArenaFixture.match();});
   m_ui.pk_mc=new MovieClip();m_ui.addChild(m_ui.pk_mc);m_ui.pk_mc.y=140;m_ui.pk_mc.clickEnabled=true;m_ui.pk_mc.pkbtn=State.button(m_ui.pk_mc,function(e:Event):void{startPK(1,false);});
   m_ui.pk_mc.x=6;m_ui.restPK_mc.x=170;m_ui.pk_mc.y=m_ui.restPK_mc.y=110;
   for each(var fight:MovieClip in [m_ui.pk_mc.pkbtn,m_ui.restPK_mc.restPKBtn]){
    fight.x=3;fight.y=-3;fight.width=136;fight.height=45;
   }
   m_ui.pkMatching=new MovieClip();m_ui.addChild(m_ui.pkMatching);m_ui.pkMatching.cancleBTN=State.button(m_ui.pkMatching,onClickCancelPK);
  }
  public function get model():Object{return m_model;}
  public function setTab(n:int):void{m_model.m_tabIdx=n;}
  private function onClickCancelPK(e:MouseEvent):void{ArenaFixture.cancel();}
  private function startPK(kind:int,useCertificate:Boolean):void{ArenaFixture.match(kind,useCertificate);}
  public function resizeControls(mode:String):void{
   var compact:Boolean=mode!='normal';
   m_ui.pk_mc.x=compact?11:6;m_ui.restPK_mc.x=compact?165:170;
   m_ui.scaleX=m_ui.scaleY=mode=="tiny" ? .8 : 1;
   if(mode=="tiny"){m_ui.pk_mc.x=28;m_ui.restPK_mc.x=223;}
   m_ui.pk_mc.y=m_ui.restPK_mc.y=mode=="tiny"?232:compact?160:110;
   stage.dispatchEvent(new Event(Event.RESIZE));
  }
  private function details(id:String,hit:DisplayObject):Object{
   var b:ButtonNormalBlue=m_ui.getChildByName(id) as ButtonNormalBlue;
   if(!b)return {};
   var a:Rectangle=hit.getBounds(stage),r:Rectangle=b.getBounds(stage);
   var other:DisplayObject=m_ui.getChildByName(id=='FlashLiteArenaFirst'?'FlashLiteArenaRank':'FlashLiteArenaFirst');
   return {exists:Boolean(b.stage&&b.visible),label:b.textField.text,enabled:b.enabled,
           hinted:Boolean(TipsManager.singleton.bindings[b]),clickable:b.mouseEnabled&&b.hasEventListener(MouseEvent.CLICK),
           independent:Boolean(other&&!b.hitTestObject(other)&&!b.hitTestObject(m_ui.pk_mc.pkbtn)&&!b.hitTestObject(m_ui.restPK_mc.restPKBtn)&&!m_ui.getChildByName('FlashLiteArenaFirstInfo')),
           anchored:r.top>=a.bottom+2&&Math.abs(a.x+a.width/2-r.x-r.width/2)<=1&&r.bottom<=stage.stageHeight&&r.left>=0&&r.right<=stage.stageWidth,
           inlinePair:r.left>a.right&&Math.abs(r.y+r.height/2-a.y-a.height/2)<=1&&r.bottom<=stage.stageHeight&&r.left>=0&&r.right<=stage.stageWidth,
           fightWidth:a.width,center:a.x+a.width/2,top:r.y,bottom:r.bottom};
  }
  public function firstButtonDetails():Object{return details('FlashLiteArenaFirst',m_ui.restPK_mc.restPKBtn);}
  public function clickFirst():Boolean{
   var b:Sprite=m_ui.getChildByName('FlashLiteArenaFirst') as Sprite;
   if(!b||!b.stage||!b.visible||!b.mouseEnabled||!ButtonNormalBlue(b).enabled)return false;
   b.dispatchEvent(new MouseEvent(MouseEvent.CLICK,true));return true;
  }
  public function hasQuickButton():Boolean{return m_ui.getChildByName('FlashLiteArenaRank')!=null;}
  public function quickButtonDetails():Object{return details('FlashLiteArenaRank',m_ui.pk_mc.pkbtn);}
  private function clearUI(d:DisplayObject):void{
   // Same recursive child removal as the game's DisplayUtils.clear(m_ui).
   if(d is MovieClip)MovieClip(d).stop();
   if(d is DisplayObjectContainer){var c:DisplayObjectContainer=DisplayObjectContainer(d);while(c.numChildren){clearUI(c.getChildAt(c.numChildren-1));c.removeChildAt(c.numChildren-1);}}
  }
  override public function close():void{super.close();clearUI(m_ui);}
  public function showMatch():void{m_timerMaskDiv.visible=true;m_ui.restPK_mc.visible=false;}
  public function hideMatch():void{m_timerMaskDiv.visible=false;m_ui.restPK_mc.visible=true;}
 }
}
package arena.model {public class ArenaModel {public static const TYPE_DUAN:int=1;}}
package com.tencent.morefun.naruto.plugin.arena.command {
 import fixture.*;
 public class RequestNinjaTroopCommand extends WorshipCommand {
  public function RequestNinjaTroopCommand(option:int){if(option!=0)throw new Error('wrong arena tab');}
  public function call():void{var me:RequestNinjaTroopCommand=this;ArenaFixture.stats.rankQueries++;State.later(function():void{me.reply();});}
 }
}
package arena.command {import fixture.*;import com.tencent.morefun.naruto.plugin.arena.view.MainView;public class OpenArenaCommand {public function call():void{new MainView();}}}
package task.commands {
 import fixture.*;
 public class RequestTaskListCommand extends WorshipCommand {public function call():void{var me:RequestTaskListCommand=this;if(State.mode.indexOf("world_")==0){WorldFixture.stats.queries++;GroupFixture.finish(this);return;}ArenaFixture.stats.queries++;State.later(function():void{me.reply();});}}
 public class RequestRewardTaskCommand extends WorshipCommand {
  public var id:int,awards:Array=[{id:31035001,num:1}];public function RequestRewardTaskCommand(n:int){id=n;}
  public function call():void{var me:RequestRewardTaskCommand=this;if(State.mode.indexOf("world_")==0){WorldFixture.claim(id,this);return;}ArenaFixture.stats.claims++;State.later(function():void{if(State.mode!='arena_claim_stale'){var list:Array=[];for each(var t:Object in ArenaFixture.items)if(t.id!=me.id)list.push(t);ArenaFixture.items=list;}me.reply();});}
 }
}
package RSModel.command {
 import fixture.*;
 public class RequestArenaTaskDownGradeCommand extends WorshipCommand {
  public var taskId:int,newTaskInfo:Object;public function RequestArenaTaskDownGradeCommand(n:int){taskId=n;}
  public function call():void{var me:RequestArenaTaskDownGradeCommand=this;ArenaFixture.stats.downgrades++;State.later(function():void{
   if(State.mode=='arena_downgrade_fail'){me.reply(true);return;}
   for(var i:int=0;i<ArenaFixture.items.length;i++){var t:Object=ArenaFixture.items[i];if(t.id==me.taskId){me.newTaskInfo={id:t.id+1000,state:1,cfg:{hard:State.mode=='arena_downgrade_stale'?2:1,name:'any',conditions:[{num:1}]},conditions:[{data:[0]}]};ArenaFixture.items[i]=me.newTaskInfo;}}
   if(Tasks.taskModel.arenaTaskDownNum>0)Tasks.taskModel.arenaTaskDownNum--;me.reply();
  });}
 }
}
package com.tencent.morefun.naruto.plugin.arena.command {import fixture.*;public class GetFormationPackageNinjaCommand extends WorshipCommand {public function GetFormationPackageNinjaCommand(n:int){if(n!=0)throw new Error('ranked formation');}public function call():void{var me:GetFormationPackageNinjaCommand=this;State.later(function():void{me.reply();});}}}

// The production battle-entry handler reads these public model properties
// before enabling automatic combat. The probe previously omitted the models.
package battle.def {
 public class RequestFightStartTypeDef {public static const FIRST_GUID_FIGHT:int=9999;}
}
package com.tencent.morefun.naruto.plugin.battle.data {
 import fixture.Tasks;
 public class BattleData {
  public static function get singleton():Object{
   return {fightType:Tasks.battle.type,isWatch:Tasks.battle.isWatch,isReplay:false,isSharedReplaying:false};
  }
 }
}
package com.tencent.morefun.naruto.plugin.battle.data {
 import fixture.Tasks;
 public class BattleTypeGroup {
  public static function isEnableAutoType(kind:int):Boolean{
   return Tasks.battle.isFighting&&!Tasks.battle.isWatch&&kind!=15&&kind!=32;
  }
  public static function getAutoStatus(kind:int):Boolean{return Tasks.battle.autoReady;}
  public static function setAutoStatus(kind:int,value:Boolean):void{Tasks.battle.autoReady=value;}
 }
}

package fixture {
 import flash.events.*;import base.ApplicationData;
 public class GroupFixture {
  public static var team:Object,stats:Object,invitation:Function,formation:int=0,done:Boolean=false;
  public static var pendingFormation:int=-1,formationReads:int=0;
  public static var studySlots:Array;
  public static function reset():void {
   team={isJoined:false,id:'',isCaptain:false,members:[]};stats={create:0,invite:0,accept:0,leave:0,formation:0,starts:0,edits:0};formation=0;done=false;
   studySlots=[{location:0,sequence:10,ninjaId:10000101},{location:4,sequence:21,ninjaId:11011821},{location:8,sequence:31,ninjaId:11014511}];
   pendingFormation=-1;formationReads=0;if(State.mode.indexOf('group_formation_')==0)formation=2;
   if(State.mode.indexOf('group_')!=0)return;
   ConnectionFixture.socket=new GroupSocket();
   ApplicationData.singleton.selfInfo={uin:100,role:1,svrId:310,name:'队长',level:100,vip:3};
   Tasks.hub={itemDatas:[{}],isDoingByActivityId:function(id:int):Boolean{return State.mode!='group_closed';}};
   if(State.mode.indexOf('group_jin')==0)join();
   if(State.mode=='group_follower'){join();team.isCaptain=false;}
   if(State.mode=='group_rebel')SealedFixture.model.npcs=[new GroupOtherNpc(),new GroupRebelNpc()];
  }
  public static function member(u:int):Object{return {uin:u,roleId:1,svrId:310,isCaptain:u==100,state:1};}
  public static function join():void {team.isJoined=true;team.id='123456789012345';team.isCaptain=true;team.members=[member(100),member(101)];}
  public static function notify(ui:Boolean=false):void {if(invitation!=null)invitation({serverMessage:{teamId:'123456789012345',captain:{uin:101,roleId:1,svrId:310},captainName:'指定队长'}});if(ui)new GroupInvite();}
  public static function changed():void {team.id='999';}
  public static function finish(cmd:EventDispatcher):void{State.later(function():void{cmd.dispatchEvent(new Event('finish'));});}
  public static function studyPackage():Array {
   return [{sequence:10,id:10000101},{sequence:21,id:11011821},{sequence:31,id:11014511},{sequence:41,id:11002261},{sequence:51,id:11006051}];
  }
  public static function studyFormation():Object {return {formationIndex:formation,arranges:studySlots.concat(),formationName:[]};}
  public static function studyEdit(op:int,seq:uint,slot:uint):Boolean {
   stats.edits++;
   if(State.mode=='group_study_stale')return true;
   for(var i:int=0;i<studySlots.length;i++)if(studySlots[i].location==slot){
    if(op!=1||studySlots[i].sequence!=seq)return false;
    studySlots.splice(i,1);return true;
   }
   if(op==0)for each(var candidate:Object in studyPackage())if(candidate.sequence==seq){studySlots.push({location:slot,sequence:seq,ninjaId:candidate.id});return true;}
   return false;
  }
  public static function rebelResponse(req:Object):Object{if(State.mode.indexOf("world_")==0)return WorldFixture.rebel(req);return {error:0,clientMessage:req,serverMessage:{protoRebelNinjaInfo:{hasRemainTime:true,remainTime:State.mode=='group_rebel'&&!done?60:0,sceneInfoList:[]}}};}
 }
}
package fixture {public class GroupOtherCfg {public var id:int=778;}}
package fixture {public class GroupOtherNpc {public function getCfg():Object{return new GroupOtherCfg();}}}
package fixture {public class GroupRebelNpc {private var isFighting:Boolean=false;public var isDestroyed:Boolean=false;public function getCfg():Object{return {id:777,battleNpcType:7};}}}
package fixture {import flash.text.TextField;import flash.events.*;import com.tencent.morefun.naruto.plugin.team.cmd.RequestRespondInviteMemberCommand;
 public class GroupInvite extends Box {
  public var subName:String='RespondInviteMemberTextBox';private var accepted:Boolean=false;
  public function GroupInvite(){
   name='TextBox';var tf:TextField=new TextField();tf.text='指定队长邀请加入队伍';content.addChild(tf);
   visible=false;
   State.later(function():void{
    var b:Object=State.button(content,function(e:Event):void{accepted=true;new RequestRespondInviteMemberCommand('123456789012345',true).call();close();});
    b.name='yesBtn';b.label='是';
   });
  }
  override public function close():void{if(!accepted)throw new Error('closing invitation rejects the invite');super.close();}
 }
}
package team.cmd {import fixture.*;import flash.events.*;public class RequestCreateTeamCommand extends EventDispatcher {
 public function RequestCreateTeamCommand(n:String,t:int,g:int){}
 public function call():void{GroupFixture.stats.create++;GroupFixture.team={isJoined:true,id:'123456789012345',isCaptain:true,members:[GroupFixture.member(100)]};GroupFixture.finish(this);}
}}
package team.cmd {import fixture.*;import flash.events.*;public class RequestInviteMemberCommand extends EventDispatcher {
 public function RequestInviteMemberCommand(u:uint,r:uint,s:uint){if(u!=101||r!=1||s!=310)throw new Error('wrong invite');}
 public function call():void{GroupFixture.stats.invite++;GroupFixture.finish(this);}
}}
package team.cmd {import fixture.*;import flash.events.*;public class RequestExitTeamCommand extends EventDispatcher {
 public function call():void{GroupFixture.stats.leave++;GroupFixture.team.isJoined=false;GroupFixture.team.members=[];GroupFixture.finish(this);}
}}
package com.tencent.morefun.naruto.plugin.team.cmd {import fixture.*;import flash.events.*;public class RequestRespondInviteMemberCommand extends EventDispatcher {
 public function RequestRespondInviteMemberCommand(id:String,accept:Boolean){if(id!='123456789012345'||!accept)throw new Error('incorrect invite response');}
 public function call():void{GroupFixture.stats.accept++;GroupFixture.join();GroupFixture.team.isCaptain=false;GroupFixture.finish(this);}
}}
package ninja.command {import fixture.*;import flash.events.*;public class RequestFormationCommand extends EventDispatcher {
 public var formation:Object;
 public function RequestFormationCommand(kind:uint){if(kind!=0)throw new Error('wrong formation kind');}
 public function call():void{if(GroupFixture.pendingFormation>=0&&++GroupFixture.formationReads>=3){GroupFixture.formation=GroupFixture.pendingFormation;GroupFixture.pendingFormation=-1;}formation=GroupFixture.studyFormation();GroupFixture.finish(this);}
}}
package ninja.command {import fixture.*;import flash.events.*;public class RequestSwitchFormationCommand extends EventDispatcher {
 public var reqIndex:int,reqType:int;
 public function call():void{if(reqType!=0)throw new Error('wrong formation type');GroupFixture.stats.formation++;
  if(State.mode=='group_formation_lag'){GroupFixture.pendingFormation=reqIndex;GroupFixture.formationReads=0;}
  else if(State.mode=='group_formation_foreign')GroupFixture.formation=1;
  else if(State.mode!='group_formation_stuck'&&(State.mode!='group_formation_retry'||GroupFixture.stats.formation>1))GroupFixture.formation=reqIndex;
  GroupFixture.finish(this);
 }
}}
package player.def {public class VipLevelDef {public static const HIGH_LEVEL_VIP:int=3;}}
package saveTheJinchuurikiCommand {import com.tencent.morefun.naruto.plugin.activity.saveTheJinchuuriki.SaveTheJinchuurikiView;public class OpenSaveTheJinchuurikiCommand {public function call():void{new SaveTheJinchuurikiView();}}}
package com.tencent.morefun.naruto.plugin.activity.saveTheJinchuuriki {public class SaveTheJinchuurikiView extends fixture.Box {}}
package com.tencent.morefun.naruto.plugin.activity.saveTheJinchuuriki {import fixture.*;import flash.events.*;public class GetSaveTheJinchuurikiInfoCommand extends EventDispatcher {
 public var saveTheJinchuurikiInfo:Object;
 public function call():void{saveTheJinchuurikiInfo={hasTotalTimes:State.mode!="group_jin_missing",totalTimes:1,hasChallengeTimes:GroupFixture.done,challengeTimes:GroupFixture.done?1:0,hasIsInFight:false,isInFight:false,errCode:0};GroupFixture.finish(this);}
}}
package battle.command {import fixture.*;import flash.events.*;public class RequestPveFightStartCommand extends EventDispatcher {
 private var practice:Boolean;
 public function RequestPveFightStartCommand(kind:int,a:int,b:int=0){
  practice=kind==23&&a==90050002;
  if(!practice&&kind!=37)throw new Error('wrong battle');
 }
 public function call():void{
  GroupFixture.stats.starts++;
  Tasks.begin(practice?'kakashi_study':'jinchuuriki',function():void{GroupFixture.done=true;});
  if(practice){
   State.later(function():void{
    Tasks.battle.type=23;Tasks.battle.id=State.mode=='group_study_wrong'?90050004:90050002;
    Tasks.battle.isFighting=true;Tasks.battle.update('start');
    dispatchEvent(new Event('finish'));
   });
  }
 }
}}
package com.tencent.morefun.naruto.plugin.battle.data {
 import fixture.*;
 public class UIData {
  public static const singleton:UIData=new UIData();
  public function get self():Object {
   var units:Array=[];
   for each(var row:Object in GroupFixture.studySlots)units.push({pos:row.location,id:State.mode=='group_study_wrong_roster'&&row.location==4?11011821:row.ninjaId,isPetNinja:false});
   return {ninjas:units};
  }
 }
}
package rebel.command {import com.tencent.morefun.naruto.plugin.activity.rebelninja.RebelNinjaEnterPanel;public class OpenRebelNinjaEnterPanelCommand {public function call():void{new RebelNinjaEnterPanel();}}}
package com.tencent.morefun.naruto.plugin.activity.rebelninja {public class RebelNinjaEnterPanel extends fixture.Box {}}
package serverProto.rebelNinja {public dynamic class ProtoGetRebelNinjaInfoRequest {}}
package serverProto.rebelNinja {public dynamic class ProtoGetRebelNinjaInfoResponse {}}

package fixture {public class GroupServerPlugin {public function get socketConnecter():Object{return ConnectionFixture.socket;}}}
package fixture {public class GroupSocket {public var connected:Boolean=true;public function addProtocolListener(id:int,fn:Function):void{GroupFixture.invitation=fn;}}}

package fixture {import base.ApplicationData;public class GuildEventsFixture {
 public static var stats:Object,cross:Object,mix:Object,local:Object,completed:Boolean=false;
 public static function reset():void {
  stats={entries:0,bookings:0,queries:0,leaves:0};completed=false;cross={canEnter:1,gvgBattleStatus:2,round:1,battleFiledData:{status:2}};mix={battleFieldData:{status:1}};local=null;
  if(State.mode.indexOf('ge_')!=0)return;
  ApplicationData.singleton.selfInfo={guild:{guildId:State.mode=='ge_none'?'0':'42'}};
  ApplicationData.singleton.globelInfo={sceneId:1,sceneToId:1};
  if(State.mode=='ge_fight')SealedFixture.model.npcs=[new GuildBeastNpc()];
 }
 public static function warInfo():Object{if(State.mode=='ge_final')return {status:4,round:3,canEnter:false,signedUpCrossGvg:0,canEnterMixGvg:false};return {status:State.mode=='ge_closed'?1:2,round:1,canEnter:State.mode!='ge_denied',can_enter_status:2,signedUpCrossGvg:State.mode.indexOf('ge_cross')==0?1:0,canEnterMixGvg:State.mode.indexOf('ge_mix')==0};}
 public static function reply(id:int,req:Object):Object {
  var data:Object;
  if(id==91){if(req.type!=1)throw new Error('booking mutation forbidden');stats.bookings++;data={hasCaptureEndSec:true,hasCaptureBookingTimes:true,hasServerTime:State.mode!='ge_bad_booking',captureBookingTimes:State.mode=='ge_no_booking'?0:100,serverTime:State.mode=='ge_future'?90:101,captureEndSec:State.mode=='ge_expired'?0:1000,difficulty:2,useMmDungeon:State.mode.indexOf('ge_mm')==0};}
   else {stats.queries++;data={hasRemainderSecond:true,hasGuildBeastCurrentHp:true,hasGuildBeastMaxHp:true,remainderSecond:State.mode=="ge_dead"?0:100,guildBeastCurrentHp:State.mode=='ge_dead'?0:10,guildBeastMaxHp:100,hasRemainderPrizeTimes:true,remainderPrizeTimes:State.mode=='ge_mm_empty'||State.mode=='ge_mm_exit_fail'?0:1};if(id==261122)data={beastDungeon:data};}
  if(id!=91&&completed)data.remainderSecond=0;
  return {error:0,serverMessage:data};
 }
 public static function finishWar():void{cross.battleFiledData.status=5;mix.battleFieldData.status=3;if(local)local.battleStatus=5;}
}}
package fixture {public class GuildBeastNpc {public var isDestroyed:Boolean=false;public function getCfg():Object{return {id:991,battleNpcType:6};}}}
package com.tencent.morefun.naruto.plugin.gvg {public class GvgPlugin {}}
package gvg.command {import flash.events.*;import fixture.*;public class RequestGvgInfoCommand extends EventDispatcher {public var gvgInfo:Object;public function call():void{gvgInfo=GuildEventsFixture.warInfo();GroupFixture.finish(this);}}}
package gvg.command {import fixture.*;import com.tencent.morefun.naruto.plugin.gvg.view.GVGMainView;public class OpenGvgPanelCommand {public function call():void{GuildEventsFixture.stats.entries++;new GVGMainView();}}}
package com.tencent.morefun.naruto.plugin.gvg.view {import fixture.*;public class GVGMainView extends Box {private var gvgData:Object={battleStatus:2};public function GVGMainView(){GuildEventsFixture.local=gvgData;}}}
package crossgvg.command {import fixture.*;import flash.events.*;public class QueryCrossGvgInfoCommand extends EventDispatcher {public function QueryCrossGvgInfoCommand(k:int){}public function call():void{if(State.mode=='ge_cross_denied')GuildEventsFixture.cross.canEnter=2;GroupFixture.finish(this);}}}
package crossgvg.command {import fixture.*;import com.tencent.morefun.naruto.plugin.crossgvg.view.CrossgvgQualifiersView;public class OpenCrossgvgBattleFieldCommand {public function OpenCrossgvgBattleFieldCommand(k:int){if(k!=0)throw new Error('participant only');}public function call():void{GuildEventsFixture.stats.entries++;new CrossgvgQualifiersView();}}}
package com.tencent.morefun.naruto.plugin.crossgvg.view {public class CrossgvgQualifiersView extends fixture.Box {}}
package com.tencent.morefun.naruto.plugin.gvg.view {import fixture.*;public class MixGvgEnterView extends Box {public function show():void{GuildEventsFixture.stats.entries++;if(State.mode=='ge_mix_queue')return;close();new MixGvgMainView();}}}
package com.tencent.morefun.naruto.plugin.gvg.view {public class MixGvgMainView extends fixture.Box {}}
package guildBeast.command {import fixture.*;import flash.events.*;import base.ApplicationData;public class RequestEnterGuildBeastDungeonCommand extends EventDispatcher {public function call():void{GuildEventsFixture.stats.entries++;ApplicationData.singleton.globelInfo={sceneId:State.mode.indexOf("ge_mm")==0?903:900,sceneToId:State.mode.indexOf("ge_mm")==0?903:900};GroupFixture.finish(this);}}}
package guildBeast.command {
 import fixture.*;import flash.events.*;import base.ApplicationData;
 public class RequestLeaveGuildBeastDungeonCommand extends EventDispatcher {
  public function call():void {
   GuildEventsFixture.stats.leaves++;
   if(State.mode=='ge_mm_exit_fail'){var cmd:Object=this;State.later(function():void{cmd.dispatchEvent(new Event('faild'));});return;}
   ApplicationData.singleton.globelInfo.sceneToId=1;
   if(State.mode.indexOf('ge_mm')==0)GroupFixture.finish(this);
  }
 }
}
package serverProto.guild {public dynamic class ProtoGuildBeastCaptureBookingRequest {}}
package serverProto.guild {public dynamic class ProtoGuildBeastCaptureBookingResponse {}}
package serverProto.guild {public dynamic class ProtoGetGuildBeastDungeonShowInfoRequest {}}
package serverProto.guild {public dynamic class ProtoGetGuildBeastDungeonShowInfoResponse {}}
package serverProto.mmDungeon {public dynamic class ProtoGetMMDungeonShowInfoRequest {}}
package serverProto.mmDungeon {public dynamic class ProtoGetMMDungeonShowInfoResponse {}}

package fixture {import base.ApplicationData;import flash.events.*;public class WorldFixture {
 public static var chaseNPC:Object;
 public static var stats:Object,sage:Object,wave:Boolean=false;
 public static function reset():void{
  stats={queries:0,refresh:0,accept:0,claim:0,route:0,entries:0,powers:0,chase:0,target:0,direct:0,
         permits:0,permitUses:0,freeUses:0,ssRequests:0,permitReadsAfter:0,bagQueries:0,bagReplies:0};wave=false;
  if(State.mode.indexOf('world_')!=0)return;
  ApplicationData.singleton.selfInfo={guild:{guildId:'42'},battlePower:1000,uin:100,role:1,svrId:310};
  ApplicationData.singleton.globelInfo={sceneId:2015005,sceneToId:2015005};
  Tasks.hub={itemDatas:[{}],isDoingByActivityId:function(id:int):Boolean{return State.mode!='world_escort_closed';}};
  Tasks.taskModel={escortFreeAcceptTotalNum:2,escortRefreshNum:State.mode=='world_escort_refresh'?1:0,escortFreeAcceptRemainderNum:State.mode=='world_escort_paid'?0:1,escortRemainderNum:1,entries:[],getTaskInfosByType:function(n:int):Array{return Tasks.taskModel.entries;}};
  Tasks.taskModel.entries=[item(1,5,'其他SS'),item(2,4,'S'),item(3,5,'短册街SS')];
  if(State.mode=='world_escort_resume')Tasks.taskModel.entries[0].state=2;
  if(State.mode=='world_escort_refresh')Tasks.taskModel.entries=[item(2,4,'S')];
  if(State.mode=='world_escort_paid')Tasks.taskModel.entries=[item(1,5,'SS')];
  if(State.mode=='world_escort_no_ss'){Tasks.taskModel.escortFreeAcceptRemainderNum=0;Tasks.taskModel.entries=[item(1,5,'SS')];Tasks.taskModel.entries[0].cfg.receiveDeductYuanbao=0;}
  if(State.mode=='world_escort_priced_s'){Tasks.taskModel.entries=[item(1,4,'S')];Tasks.taskModel.entries[0].cfg.receiveDeductYuanbao=10;}
  if(State.mode=='world_escort_bad_fee'){Tasks.taskModel.entries=[item(1,5,'SS')];delete Tasks.taskModel.entries[0].cfg.receiveDeductYuanbao;}
  if(State.mode=='world_escort_reserve'){Tasks.taskModel.escortRemainderNum=2;Tasks.taskModel.escortFreeAcceptRemainderNum=2;Tasks.taskModel.entries=[item(2,4,'S')];}
  if(State.mode=='world_escort_keep_ss'){Tasks.taskModel.escortRefreshNum=4;Tasks.taskModel.entries=[item(1,5,'其他SS'),item(2,4,'S')];}
  if(State.mode.indexOf('world_escort_permit_')==0)setupPermits();
  if(State.mode=='world_chase'){
   Tasks.taskModel.getPraticeRemainderNum=function():int{return 3-stats.claim;};
   Tasks.taskModel.entries=[{id:35001,state:1,conditions:[{state:0}],cfg:{conditions:[{type:20,data:'openui,48,800049',args:'2015001;32001005'}]}}];
   chaseNPC={getNpcByListId:function(id:int):Object{if(id!=32001005)return null;return {visible:true,isInViewPoint:stats.near===true,getCfg:function():Object{return {id:1697,listId:id,name:'伪化鸣人',confirmbox:0,prewarConfirmation:''};},contacted:function():void{if(!stats.near||stats.contacts)throw new Error('invalid NPC contact');stats.contacts=1;Tasks.begin('practice',function():void{Tasks.taskModel.entries[0].state=3;});}};}};
  }
  var own:Array=[];for(var i:int=0;i<5;i++)own.push(player(200+i,0));own.push(player(100,0));
  if(State.mode=='world_sage_top')own.reverse();
  sage={m_selfInfo:{camp:0,playerId:key(100),quitFlag:0,outFlag:0,rebirthCdTime:State.mode=='world_sage_dead'?10:0,protectCd:0},m_campPlayerLists:[own,[player(1,1),player(2,1),player(3,1)],[]],campLiveNumArr:[6,3,0],catch_overNotify:null};
  sage.m_campPlayerLists[1][0].isDead=true;
  sage.getBattleFieldPlayerInfo=function(u:uint,r:uint,s:uint):Object{
   for each(var list:Array in WorldFixture.sage.m_campPlayerLists)for each(var p:Object in list)
    if(p.playerid.uin==u&&p.playerid.roleId==r&&p.playerid.svrId==s)return p;
   return null;
  };
  if(State.mode.indexOf('world_sage')==0)ApplicationData.singleton.globelInfo={sceneId:901,sceneToId:901};
  if(State.mode=='world_arena'||State.mode=='world_target_busy')ApplicationData.singleton.globelInfo={sceneId:902,sceneToId:902};
  if(State.mode=='world_rebel_reject')SealedFixture.model.npcs=[new WorldRejectRebelNpc(),new WorldRebelNpc()];
  if(State.mode=='world_rebel_busy')SealedFixture.model.npcs=[new WorldBusyRebelNpc(),new WorldRebelNpc()];
  if(State.mode=='world_rebel_direct'||State.mode=='world_rebel_route')SealedFixture.model.npcs=[new WorldRebelNpc()];
 }
 public static function key(id:int):Object{return {uin:id,roleId:1,svrId:310};}
 public static function player(id:int,camp:int):Object{return {playerid:key(id),camp:camp,playerName:'player'+id,isOutPvpScene:false,isEnter:true,isFighting:false,isDead:false,rebirthTime:0,winStreakTime:0};}
 public static function item(id:int,hard:int,name:String):Object{return {id:id,state:1,cfg:{id:id,hard:hard,name:name,receiveDeductYuanbao:hard==5?10:0,commitNpcSceneId:0,conditions:[{text:name,data:'world_route'}]}};}
 private static function setupPermits():void{
  var m:Object=Tasks.taskModel;
  m.escortTotalNum=3;m.escortFreeAcceptRemainderNum=0;stats.permits=1;
  switch(State.mode){
   case 'world_escort_permit_chain':m.escortRemainderNum=3;m.escortFreeAcceptRemainderNum=1;break;
   case 'world_escort_permit_stale':m.escortRemainderNum=2;break;
   case 'world_escort_permit_none':stats.permits=0;break;
   case 'world_escort_permit_empty_reply':stats.permits=0;break;
   case 'world_escort_permit_none_s':stats.permits=0;m.escortRefreshNum=3;m.entries=[item(2,4,'S')];break;
   case 'world_escort_permit_wait':m.entries=[item(2,4,'S')];break;
   case 'world_escort_permit_refresh':m.entries=[item(2,4,'S')];m.escortRefreshNum=1;break;
   case 'world_escort_permit_zero_price':m.entries=[item(1,5,'SS')];m.entries[0].cfg.receiveDeductYuanbao=0;break;
   case 'world_escort_permit_bad_price':m.entries=[item(1,5,'SS')];delete m.entries[0].cfg.receiveDeductYuanbao;break;
   case 'world_escort_permit_missing_free':delete m.escortFreeAcceptRemainderNum;break;
   case 'world_escort_permit_missing_total':delete m.escortFreeAcceptTotalNum;break;
   case 'world_escort_permit_bad_free':m.escortFreeAcceptRemainderNum=-1;break;
   case 'world_escort_permit_excess_free':m.escortFreeAcceptRemainderNum=3;break;
   case 'world_escort_permit_missing_quota':delete m.escortRemainderNum;break;
   case 'world_escort_permit_exhausted':m.escortRemainderNum=0;break;
  }
 }
 public static function permitCount():*{
  if(!stats)return 0;
  if(stats.permitUses>0)stats.permitReadsAfter++;
  switch(State.mode){
   case 'world_escort_permit_missing':return undefined;
   case 'world_escort_permit_negative':return -1;
   case 'world_escort_permit_fraction':return 1.5;
   case 'world_escort_permit_nan':return NaN;
   case 'world_escort_permit_empty_reply':return stats.bagReplies>0?0:1;
   case 'world_escort_permit_stale':return 1; // Inventory notification hasn't arrived.
  }
  return stats.permits;
 }
 public static function claim(id:int,cmd:Object):void{
  var m:Object=Tasks.taskModel;stats.claim++;
  if(m.entries[0].id!=id||m.entries[0].state!=3)throw new Error('premature reward');
  if((State.mode=='world_escort_permit_chain'||State.mode=='world_escort_permit_stale')&&m.escortRemainderNum>1){
   m.escortRemainderNum--;
   m.entries=[item(1,5,'其他SS'),item(2,4,'S'),item(4,5,'火之寺SS')];
  }else{m.entries=[];m.escortRemainderNum=0;}
  GroupFixture.finish(cmd);
 }
 public static function route():void {
  stats.route++;
  if(State.mode.indexOf('world_escort_robbed_')==0&&stats.route==1){
   Tasks.kind='escort_robbery';Tasks.battle.isWin=false;
   Tasks.finish=function():void {
    if(State.mode=='world_escort_robbed_claim')Tasks.taskModel.entries[0].state=task.defs.TaskStateDef.COMMIT_ABLE;
    if(State.mode=='world_escort_robbed_unknown')Tasks.taskModel.entries=[];
   };
   Tasks.battle.start();return;
  }
  Tasks.taskModel.entries[0].state=3;
 }
 public static function rebel(req:Object):Object{stats.queries++;return {error:0,clientMessage:req,serverMessage:{protoRebelNinjaInfo:{hasRemainTime:true,remainTime:GroupFixture.done?0:600,hasNextRefreshRemainTime:true,nextRefreshRemainTime:175,sceneInfoList:[{hasNpcNum:State.mode!='world_rebel_unknown',npcNum:State.mode=='world_rebel_direct'||State.mode=='world_rebel_route'||State.mode=='world_rebel_busy'||State.mode=='world_rebel_reject'?1:0,mapId:2015005,playerNum:1}]}}};}
}}
package fixture {public class WorldRebelNpc {public var isDestroyed:Boolean=false,isFighting:Boolean=false;public function get isInViewPoint():Boolean{return State.mode!='world_rebel_route';}public function getCfg():Object{return {id:777,battleNpcType:7};}public function contacted():void{WorldFixture.stats.direct++;Tasks.begin('rebel',function():void{GroupFixture.done=true;});}}}
package bag.def {public class ItemTabs {public static const ALL:int=0;}}
package bag.command {import fixture.*;import flash.events.*;
 public class GetBagTabDataCommand extends EventDispatcher {
  public function GetBagTabDataCommand(tab:int,force:Boolean=false){
   if(tab!=bag.def.ItemTabs.ALL||!force)throw new Error('expected forced inventory refresh');
  }
  public function call():void{
   var me:GetBagTabDataCommand=this,s:Object=WorldFixture.stats;s.bagQueries++;
   if(State.mode=='world_escort_permit_fail'){
    State.later(function():void{me.dispatchEvent(new Event('faild'));});return;
   }
   State.later(function():void{s.bagReplies++;});
   GroupFixture.finish(this);
  }
 }
}
package task.commands {import fixture.*;import flash.events.*;
 public class RequestRefreshTaskCommand extends EventDispatcher {public function RequestRefreshTaskCommand(k:int,p:int=0){if(p!=0)throw new Error('paid refresh');}public function call():void{if(Tasks.taskModel.escortRefreshNum<=0)throw new Error('no free refresh');WorldFixture.stats.refresh++;Tasks.taskModel.escortRefreshNum--;Tasks.taskModel.entries=[WorldFixture.item(3,5,'火之寺SS')];GroupFixture.finish(this);}}
 public class RequestReceiveTaskCommand extends EventDispatcher {
  private var id:int;
  public function RequestReceiveTaskCommand(n:int,p:int=0){id=n;if(p!=0)throw new Error('protection badge');}
  public function call():void{
   var m:Object=Tasks.taskModel,s:Object=WorldFixture.stats,selected:Object;
   for each(var t:Object in m.entries)if(t.id==id)selected=t;
   if(!selected)throw new Error('unknown order');
   var cfg:Object=selected.cfg;
   if(cfg.hard==5){
    s.ssRequests++;
    if(m.escortFreeAcceptRemainderNum>0){m.escortFreeAcceptRemainderNum--;s.freeUses++;}
    else{
     if(m.escortFreeAcceptRemainderNum!==0||!(cfg.receiveDeductYuanbao>0)||s.permits<=0)throw new Error('paid acceptance');
     s.permits--;s.permitUses++;
    }
   }else if(cfg.receiveDeductYuanbao>0)throw new Error('paid acceptance');
   s.accept++;s.target=id;selected.state=2;m.entries=[selected];GroupFixture.finish(this);
  }
 }
}
package com.tencent.morefun.naruto.plugin.pvpBattlefield {public class PvpBattlefieldPlugin {}}
package com.tencent.morefun.naruto.plugin.pvpBattlefield.view.fightResultView {import fixture.*;public class FightResultPanel extends Box {
 public function FightResultPanel(){super();}
 override public function close():void{super.close();WorldFixture.stats.exits=int(WorldFixture.stats.exits)+1;}
}}
package com.tencent.morefun.naruto.plugin.pvpBattlefieldArena {public class PvpBattlefieldArenaPlugin {}}
package com.tencent.morefun.naruto.plugin.pvpBattlefield.view.mainView {import fixture.*;import flash.events.*;public class MainView extends Box {private var m_cmd:Object,m_btnEnter:Object,m_ui:Object={};public function MainView(){m_cmd={result:{status:fixture.State.mode=='world_entry_closed'?0:2,playerState:1}};m_btnEnter=State.button(content,function(e:Event):void{WorldFixture.stats.entries++;base.ApplicationData.singleton.globelInfo={sceneId:901,sceneToId:901};close();});}}}
package com.tencent.morefun.naruto.plugin.pvpBattlefieldArena.view.mainView {
 import fixture.*;import flash.events.*;
 public class MainView extends Box {
  private var m_cmd:Object,m_btnEnter:Object,m_ui:Object={};
  public function MainView(){
   var signup:Boolean=State.mode=='world_hidden_signup'||State.mode=='world_signed_signup';
   m_cmd={result:{status:signup?1:2,playerState:State.mode=='world_hidden_signup'?0:1,autoPoll:false}};
   if(State.mode=='world_stale_auto'&&!WorldFixture.stats.staleSeen){
    WorldFixture.stats.staleSeen=true;m_cmd.result={status:1,playerState:1,autoPoll:true,now:{toNumber:function():Number{return 100;}},nextOpenTime:{toNumber:function():Number{return 100;}}};
   }
   WorldFixture.stats.signups=WorldFixture.stats.autoEnter=0;
   m_ui.checkBox_auto=State.button(content,function(e:Event):void{
    if(m_cmd.result.playerState!=1)throw new Error('auto before signup');
    WorldFixture.stats.autoEnter++;
    State.later(function():void{m_ui.checkBox_auto.selected=true;m_cmd.result.autoPoll=true;m_cmd.result.status=2;m_btnEnter.enabled=true;});
   });
   m_btnEnter=State.button(content,function(e:Event):void{
    if(m_cmd.result.status==1){
     m_btnEnter.enabled=false;WorldFixture.stats.signups++;
     State.later(function():void{m_cmd.result.playerState=1;});return;
    }
    WorldFixture.stats.entries++;if(State.mode=='world_lost_entry'&&WorldFixture.stats.entries==1){close();return;}base.ApplicationData.singleton.globelInfo={sceneId:902,sceneToId:902};close();
   });
   m_btnEnter.enabled=m_cmd.result.playerState==0||m_cmd.result.status==2;
   if(signup)content.visible=false;
  }
 }
}
package pvpBattlefield.command {public class OpenPvpBattlefieldEntranceViewCmd {public function call():void{new com.tencent.morefun.naruto.plugin.pvpBattlefield.view.mainView.MainView();}}}
package pvpBattlefieldArena.command {public class OpenPvpBattlefieldArenaEntranceViewCmd {public function call():void{new com.tencent.morefun.naruto.plugin.pvpBattlefieldArena.view.mainView.MainView();}}}
package com.tencent.morefun.naruto.plugin.pvpBattlefield.command {import fixture.*;import flash.events.*;public class ProtoGetBattleRoyaleFieldInfoCmd extends EventDispatcher {public function call():void{WorldFixture.stats.queries++;GroupFixture.finish(this);}}}
package com.tencent.morefun.naruto.plugin.pvpBattlefieldArena.command {import fixture.*;import flash.events.*;public class ProtoGetBattleRoyaleFieldInfoCmd extends EventDispatcher {public function call():void{WorldFixture.stats.queries++;GroupFixture.finish(this);}}}
package user.command {import fixture.*;import flash.events.*;public class GetOtherUserInfoCommand extends EventDispatcher {public var data:Object;private var id:int;public function GetOtherUserInfoCommand(u:int,r:int,s:int){id=u;}public function call():void{WorldFixture.stats.powers++;data={battlePower:State.mode=='world_sage_unknown'?0:id==2?500:1500};GroupFixture.finish(this);}}}
package player.commands {import fixture.*;public class SelfMoveToPlayerCommand {
 private var id:int;public function SelfMoveToPlayerCommand(u:int,r:int,s:int){id=u;}
 public function call():void{
  WorldFixture.stats.chase++;WorldFixture.stats.target=id;
  if(State.mode=='world_target_busy'&&WorldFixture.stats.chase==1){
   WorldFixture.stats.firstTarget=id;
   for each(var p:Object in WorldFixture.sage.m_campPlayerLists[1])if(p.playerid.uin==id)p.isFighting=true;
   return;
  }
  var scene:int=base.ApplicationData.singleton.globelInfo.sceneId;
  if(scene==901||scene==902)State.later(function():void{Tasks.begin(scene==902?'sage_arena':'sage_field',function():void{});});
 }
}}

package fixture {public class WorldBusyRebelNpc {public var isDestroyed:Boolean=false;public function __flDailyRead():Array{return [true,false,false,true,null];}public function getCfg():Object{return {id:778,battleNpcType:7};}public function contacted():void{throw new Error('must skip fighting NPC');}}}

package fixture {public class WorldRejectRebelNpc {public var isDestroyed:Boolean=false,isInViewPoint:Boolean=true;public function getCfg():Object{return {id:779,battleNpcType:7};}public function contacted():void{Tasks.battle.dispatchEvent(new BattleEvent("fail"));}}}

package fixture {import flash.events.*;import flash.display.*;import flash.utils.getDefinitionByName;import base.ApplicationData;import com.tencent.morefun.naruto.plugin.operatingActivity.activitys.christmas.ChristmasView;import com.tencent.morefun.naruto.plugin.operatingActivity.activitys.christmas.ChristmasProtoExecuter;
 public class GiftFixture {
  public static var panel:ChristmasView,exec:ChristmasProtoExecuter,stats:Object,data:Object,counts:Object,serial:int=0,late:Function;
  public static function gift():Class{return getDefinitionByName('flashlite.TaskGift') as Class;}
  public static function item(id:int,idx:int,flag:int=0,status:int=0):Object{return {id:id,index:idx,flag:flag,status:status};}
  public static function cfg(id:int):Object{
   if(id>=3000&&id<=3006)return {name:'竞技场任务'+id,href:'openui,27'};
   if(id>=16001&&id<=16003)return {name:'生存任务'+id,href:'openui,26'};
   return {name:id==1000?'喜从天降':id==10000?'重在参与V':id==10001?'副本爱好者':id==10002?'体力很足':'充值',href:id==1000?'0':id>=10000&&id<=10002?'openui,1':'2'};
  }
  public static function reset():void{
   if(panel){panel.destroy();if(panel.parent)panel.parent.removeChild(panel);panel=null;}
   if(State.mode.indexOf('gift_')!=0)return;
   exec=new ChristmasProtoExecuter();serial++;stats={query:0,send:0,'delete':0,draw:0,original:0,friends:0,ids:[],invalid:0,timings:[]};counts={};late=null;
   ApplicationData.singleton.selfInfo={uin:999,role:1,svrId:310};
   data={beginTime:now()/1000-60+serial,endTime:now()/1000+3600+serial,taskInfo:State.mode=='gift_flow'?[item(2000,1,0,1),item(10001,4),item(10002,5,0,1),item(10001,90,1,0)]:[item(1000,2),item(10000,3)],taskCount:2};
   if(State.mode=='gift_extended'){
    data.taskInfo=[];
    for(var id:int=3000;id<=3006;id++)data.taskInfo.push(item(id,id));
    for(id=16001;id<=16003;id++)data.taskInfo.push(item(id,id));
   }
   if(State.mode=='gift_delete_stale'||State.mode=='gift_delete_delayed')data.taskInfo=[item(1000,2),item(2000,4)];
   if(State.mode=='gift_draw_stale')data.taskInfo=[];
   panel=new ChristmasView();State.root.addChild(panel);
  }
  public static function now():Number{return new Date().time;}
  public static function click():Boolean{var v:Object=panel.host();var b:Sprite=v.getChildByName('FlashLiteTaskGift') as Sprite;if(!b)return false;b.dispatchEvent(new MouseEvent(MouseEvent.CLICK,true));return true;}
  public static function request(kind:String,cmd:Object):void{
   stats[kind]++;var p:Object={error:0,errorStr:'',clientData:cmd,serverMessage:data};
   var timing:Object={kind:kind,issued:now(),ack:0};stats.timings.push(timing);
   if(kind=='query'&&State.mode=='gift_delete_delayed'&&stats.query==3)data.taskInfo=data.taskInfo.filter(function(t:Object,...rest):Boolean{return t.index!=4;});
   if(kind=='send'){
    var t:Object;for each(var v:Object in data.taskInfo)if(v.index==cmd.index)t=v;
    if(!t||!gift()['allowed'](t))throw new Error('wrong gift');stats.ids.push(t.id);
    var k:String=String(cmd.name.uin),n:int=counts[k]||0;
    if(State.mode=='gift_uncertain'){late=function():void{counts[k]=n+1;exec.deliver(kind,p);};return;}
    if(State.mode=='gift_background'&&k=='1'){p.error=1;p.errorStr='对方任务已经满了';}
    else if(State.mode=='gift_repeat'&&t.id==1000){p.error=1;p.errorStr='对方已经拥有同一任务';}
    else if(n>=(State.mode=='gift_ten'?10:State.mode=='gift_extended'?5:2)){p.error=1;p.errorStr='对方今日接收任务已达上限';}
    else counts[k]=n+1;
   }
   if(kind=='delete'){
    if(cmd.index==90)throw new Error('deleting friend gift');
    if(State.mode!='gift_delete_stale'&&State.mode!='gift_delete_delayed'){var keep:Array=[];for each(v in data.taskInfo)if(v.index!=cmd.index)keep.push(v);data.taskInfo=keep;}
   }
   if(kind=='draw'&&State.mode!='gift_draw_stale'){data.taskInfo.push(item(1000,2));data.taskInfo.push(item(10000,3));}
   State.later(function():void{timing.ack=now();exec.deliver(kind,p);});
  }
 }
}
package com.tencent.morefun.naruto.plugin.operatingActivity {public class OperatingActivityPlugin {}}
package com.tencent.morefun.naruto.plugin.operatingActivity.activitys.christmas {import flash.display.*;import fixture.*;public class ChristmasView extends Sprite {
 private var view:MovieClip;private var _index:int=0;
 public function ChristmasView(){initUI();}
 public function initUI():void{view=new MovieClip();addChild(view);}
 public function host():Object{return view;}
 public function destroy():void{if(view&&view.parent)view.parent.removeChild(view);view=null;}
}}
package com.tencent.morefun.naruto.plugin.operatingActivity.activitys.christmas {import fixture.*;public class ChristmasProtoExecuter {
 public function deliver(kind:String,p:Object):void{if(kind=='query')onQueryRet(p);if(kind=='send')onSendTaskRet(p);if(kind=='delete')deleteTaskRet(p);if(kind=='draw')onGetTaskRet(p);}
 private function onQueryRet(p:Object):void{GiftFixture.stats.original++;}
 private function onSendTaskRet(p:Object):void{GiftFixture.stats.original++;}
 private function deleteTaskRet(p:Object):void{GiftFixture.stats.original++;}
 private function onGetTaskRet(p:Object):void{GiftFixture.stats.original++;}
}}
package com.tencent.morefun.naruto.plugin.operatingActivity.activitys.christmas.command {import flash.events.*;import fixture.*;
 public class ChristmasQueryCommand {public function call():void{GiftFixture.request('query',this);}}
 public class ZengSongTaskCommand extends EventDispatcher {public var name:Object,index:int;public function ZengSongTaskCommand(p:Object,n:int){name=p;index=n;}public function call():void{GiftFixture.request('send',this);}}
 public class DelteTaskCommand extends EventDispatcher {public var index:int;public function DelteTaskCommand(n:int){index=n;}public function call():void{GiftFixture.request('delete',this);}}
}
package operatingActivity.command {import fixture.*;import flash.events.*;public class GetChristCardCommand extends EventDispatcher {public function call():void{GiftFixture.request('draw',this);}}}
package com.tencent.morefun.naruto.plugin.operatingActivity.activitys.redPackage.command {import fixture.*;import flash.events.*;public class FriendListsProtoCommand extends EventDispatcher {
 public var result:Array;
 public function call():void{GiftFixture.stats.friends++;result=[{name:'好友A',playerKey:{uin:1,roleId:1,svrId:310}},{name:'好友B',playerKey:{uin:2,roleId:1,svrId:310}},{name:'好友A重复',playerKey:{uin:1,roleId:1,svrId:310}}];GroupFixture.finish(this);}
}}
package com.tencent.morefun.naruto.util {public class GameTip {public static function show(s:String):void{}}}

package serverProto.activity {public dynamic class ProtoWeekActQueryRsp {}}
package com.tencent.morefun.naruto.plugin.operatingActivity.activitys.zhouMoFuLi {
 public class ZhouMoFuLiView {private var _cellUIArr:Array;private function onCellClick(cell:Object):void{}}
}
package com.tencent.morefun.naruto.plugin.operatingActivity.activitys.daMoTiaoZhan {
 public class DaMoTiaoZhanView {private var _curPage:Object;}
}
package com.tencent.morefun.naruto.plugin.operatingActivity.activitys.daMoTiaoZhan.pageView {
 public class DaMoPage {private var game:Object,_openUIRsp:Object;}
}
package com.tencent.morefun.naruto.plugin.operatingActivity.activitys.daMoTiaoZhan.pageView.daMo {
 import flash.geom.Point;
 public class DaMoGame {private var view:Object,_progress:Object,_cylinders:Array,_isGameOver:Boolean,_fristMC:Object,_hitCount:int;protected function onHammerHit(p:Point):void{}}
}

package serverProto.activity {
 public dynamic class ProtoWeekActAwardReq {}
 public dynamic class ProtoDiceQueryRsp {}
 public dynamic class ProtoDicePutDiceRsp {}
 public dynamic class ProtoDiceAwardRsp {}
}

package fixture {
 import flash.display.MovieClip;
 import flash.events.MouseEvent;
 import flash.utils.getDefinitionByName;
 public class NinjaPropsFixture {
  private static var view:Object;
  public static function invoke(action:String):Object{
   if(action=="open"||action=="open_old"||action=="open_empty"){
    var variant:String=action=="open_old"?"ninjaPropsTraining.NinjaPropsTrainingView":"ninjaPropsTraining2.NinjaPropsTrainingView2";
    var c:Class=getDefinitionByName("com.tencent.morefun.naruto.plugin.operatingActivity.activitys."+variant) as Class;
    view=new c();view.open(action=="open_empty"?0:3);
   }else if(action=="click"){
    var button:Object=view.content.getChildByName("FlashLiteNinjaPropsAuto");
    if(!button)return false;
    button.dispatchEvent(new MouseEvent(MouseEvent.CLICK,true));return true;
   }else if(action=="ack")view.acknowledge();
   else if(action=="sweet")view.content.progress.thumb.x=80;
   else if(action=="outside")view.content.progress.thumb.x=15;
   else if(action=="practice")view.practice();
   else if(action=="close")view.close();
   return view.receipt();
  }
 }
}
package com.tencent.morefun.naruto.plugin.operatingActivity.activitys.ninjaPropsTraining2 {
 import fixture.*;
 import flash.display.MovieClip;
 import flash.events.MouseEvent;

 public class NinjaPropsTrainingView2 extends Box {
  private var _ui:MovieClip,_rsp:Object,_startBtn:MovieClip,_thumb:MovieClip;
  private var _gamying:Boolean=false,_training:Boolean=false,_pauseThumb:Boolean=false,_lockTarget:Boolean=false;
  private var attempts:int=0,misses:int=0,tips:int=0;
  public function open(count:int):void{
   _ui=content;_rsp={remainCount:count};
   _ui.progress=new MovieClip();_ui.addChild(_ui.progress);
   _ui.progress.perfect=new MovieClip();_ui.progress.addChild(_ui.progress.perfect);
   _ui.progress.perfect.graphics.beginFill(0x8a4711);
   _ui.progress.perfect.graphics.drawRect(70,0,20,12);
   _ui.progress.perfect.graphics.endFill();
   _thumb=State.button(_ui.progress);_thumb.y=6;_thumb.x=15;_ui.progress.thumb=_thumb;
   _ui.gameTips=State.button(_ui,function(e:MouseEvent):void{_ui.gameTips.visible=false;_pauseThumb=false;tips++;});
   _ui.gameTips.visible=false;
   _startBtn=State.button(_ui,function(e:MouseEvent):void{_gamying=true;_pauseThumb=true;_ui.gameTips.visible=true;});
   _ui.holemousecontent=State.button(_ui,onShot);
   refresh();
  }
  private function refresh():void {}
  private function destroy():void {}
  private function onShot(e:MouseEvent):void{
   if(_lockTarget||!_gamying||_training||_pauseThumb){misses++;return;}
   if(!_ui.progress.perfect.getBounds(_ui.progress).contains(_thumb.x,_thumb.y))misses++;
   attempts++;_lockTarget=true;_pauseThumb=true;
  }
  public function acknowledge():void{
   _lockTarget=false;_pauseThumb=false;
   _rsp.remainCount--;_gamying=_rsp.remainCount>0;
   refresh();
  }
  public function practice():void{_training=true;_gamying=true;}
  public function receipt():Object{return {attempts:attempts,misses:misses,tips:tips,remain:_rsp.remainCount,attached:!!_ui.getChildByName("FlashLiteNinjaPropsAuto")};}
  override public function close():void{destroy();super.close();}
 }
}
package com.tencent.morefun.naruto.plugin.operatingActivity.activitys.ninjaPropsTraining {
 import fixture.Box;
 import flash.display.MovieClip;
 public class NinjaPropsTrainingView extends Box {
  private var _ui:MovieClip,_rsp:Object,_startBtn:MovieClip,_thumb:MovieClip;
  private var _gamying:Boolean,_training:Boolean,_pauseThumb:Boolean,_lockTarget:Boolean;
  private function refresh():void {}
  private function destroy():void {}
 }
}
