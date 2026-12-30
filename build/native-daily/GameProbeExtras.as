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
