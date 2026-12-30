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
