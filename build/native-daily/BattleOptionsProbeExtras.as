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
