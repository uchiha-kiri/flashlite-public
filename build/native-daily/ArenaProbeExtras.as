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
