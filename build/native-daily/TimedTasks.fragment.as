  // Timed activities use the original entry, movement and battle handlers.
  private static const WB_ENTRY:String=P+"worldBoss.view.EntryPanelView";
  private static const WB_REWARD:String=P+"worldBoss.view.reward.WorldBossRewardWindow";
  private static const CAT_ENTRY:String=P+"knowledgeTest.view.panel.KnowledgeTestSignupView";
  private static const CAT_MAIN:String=P+"knowledgeTest.view.scene.KnowledgeTestMainView";
  private static const CAT_REWARD:String=P+"knowledgeTest.view.panel.KnowledgeTestAwardView";
  private static var timedPreview:Boolean=false,timedSeen:Boolean=false,worldBossOwned:Boolean=false,catMoveOwned:Boolean=false;
  private static var timedStarted:Number=0,timedActionAt:Number=0,catSignupSent:int=-1;
  private static var catQuestion:Object,catQuestionKey:String="",catAnsweredKey:String="";
  private static var timedLease:Timer;
  private static var catBetEnabled:Boolean=false,catBetPending:Boolean=false,catBetConfirmed:Boolean=false,catBetChecked:Boolean=false;
  private static var catBetId:int=0,catBetCost:int=0,catBetName:String="",catBetNote:String="";
  private static var timedQuery:Object,timedQueryReady:Boolean=false,timedQueryFailed:Boolean=false;
  private static function timedQueryEvent(e:Event):void {if(running&&e.currentTarget===timedQuery){timedQueryReady=true;timedQueryFailed=e.type=="faild";}}
  private static function releaseTimedQuery():void {if(timedQuery){timedQuery.removeEventListener("finish",timedQueryEvent);timedQuery.removeEventListener("faild",timedQueryEvent);timedQuery=null;}}
  private static function isTimed(name:String):Boolean {return name=="world_boss"||name=="cat_quiz";}
  private static function timedModel():Object {return cls("worldBoss.model.WBModel")["getInstance"]();}
  private static function worldBossMap():Object {var e:Object=executer("worldBoss.IWorldBoss");return e?read(e)[0]:null;}
  private static function timedPhase(name:String):void {if(phase!=name)go(name);}
  private static function timedHeartbeat(e:Event):void {
   if(running&&isTimed(task)&&new Date().time-(lastStep>0?lastStep:timedStarted)>10000)stop("活动通道中断，已停止自动推进");
  }
  private static function timedRelease():void {
   releaseTimedQuery();
   if(timedLease){timedLease.stop();timedLease.removeEventListener(TimerEvent.TIMER,timedHeartbeat);timedLease=null;}
   if(worldBossOwned){worldBossOwned=false;var m:Object=timedModel();m.stopAutoBattle();if(m.autoBattleFlag)m.autoBattleFlag=false;}
   if(catMoveOwned){catMoveOwned=false;command("player.commands.StopSelfMoveCommand");}
  }
  private static function timedBegin(preview:Boolean):void {
   timedPreview=preview;timedSeen=false;worldBossOwned=catMoveOwned=false;timedStarted=new Date().time;timedActionAt=0;
   catSignupSent=-1;catQuestion=null;catWaitSeconds=-1;catWaitRound=-1;catQuestionKey=catAnsweredKey="";readInfo={preview:preview};
   catBetPending=catBetConfirmed=catBetChecked=false;catBetId=catBetCost=0;catBetName=catBetNote="";
   timedLease=new Timer(1000);timedLease.addEventListener(TimerEvent.TIMER,timedHeartbeat);timedLease.start();
   if(task=="world_boss"){
    var map:Object=worldBossMap();
    if(!owner&&!(map&&map.showing)){
     var queryClass:Class=cls("worldBoss.command.GetWorldBossListCommand");timedQuery=new queryClass();timedQueryReady=timedQueryFailed=false;
     timedQuery.addEventListener("finish",timedQueryEvent);timedQuery.addEventListener("faild",timedQueryEvent);timedQuery["call"]();
    }
   }else if(!owner&&catScene()!=1)command("knowledgeTest.command.OpenKnowledgeTestCommand");
   lastAction=preview?"打开活动页面（仅测试，不自动报名或战斗）":"打开活动原生入口";
  }
  private static function worldBossStep():void {
   var map:Object=worldBossMap(),p:Object=find(WB_ENTRY),reward:Object=find(WB_REWARD),m:Object=timedModel();
   readInfo={preview:timedPreview,state:int(m.state),remaining:int(m.todayLeftTimes),revivalSeconds:int(m.revivalTime),battles:battles};
   if(timedQuery){
    if(!timedQueryReady){blocked="waiting_activity_state";return;}
    if(timedQueryFailed||!m.worldBossList||!m.worldBossList.length||!m.nextWorldBoss){stop("九尾活动列表未返回，保留游戏提示，未进入地图");return;}
    releaseTimedQuery();command("worldBoss.command.OpenWorldBossCommand");go("opening");return;
   }
   if(timedPreview){if(p||map&&map.showing||reward){stop("九尾页面已打开，供手动测试；未启动自动战斗",true);}return;}
   if(phase=="battle"){
    battleStep();if(phase=="settlement")go("world_boss_wait");return;
   }
   if(reward){timedPhase("world_boss_reward");if(click(read(reward)[0].exitBtn,"九尾结算后退出"))stop("九尾活动结算已确认",true);return;}
   if(map&&map.showing){
    timedSeen=true;
    if(m.isFinish||int(m.state)==3){
     timedPhase("world_boss_reward");
     // Let the game's own reward notification open its result window first.
     if(new Date().time-entered>8000){command("worldBoss.command.GetOutWorldBossMapCommand");stop("九尾已结束，退出活动地图",true);}return;
    }
    if(int(m.todayLeftTimes)<=0&&!m.waitForSpecialBattle){command("worldBoss.command.GetOutWorldBossMapCommand");stop("九尾今日挑战次数已用完",true);return;}
    if(!worldBossOwned){
     for each(var box:Object in boxes())if(box.isShow&&box.modal){blocked="modal:"+type(box);return;}
     var tc:Object=read(map)[0],ui:Object=tc?read(tc)[0]:null;
     if(!ui||!exposed(ui.autoBattle_ck)){blocked="waiting_world_boss_controls";return;}
     worldBossOwned=true;
     if(!m.autoBattleFlag){ui.autoBattle_ck.selected=true;lastAction="启用九尾原生自动战斗";var toggle:Function=read(tc)[1] as Function;toggle(new MouseEvent(MouseEvent.CLICK));}
     if(!m.autoBattleFlag){worldBossOwned=false;stop("九尾自动战斗未启用，请检查游戏状态");return;}
    }
    // Some encounters expose the normal preparation panel before the START event.
    var pre:Object=executer("prewarLogic"),prep:Array=pre?read(pre):null;
    if(prep&&prep[1]&&prep[0]&&prep[0].stage&&!expectedBattle&&!battle.isFighting){armBattle();battleStep();return;}
    if(phase=="battle")return;
    if(!m.autoBattleFlag){stop("九尾原生自动战斗已关闭");return;}
    timedPhase(int(m.state)==1?"world_boss_preheat":m.status&&int(m.status.isDead)==1?"world_boss_revive":"world_boss_wait");
    return;
   }
   if(timedSeen){stop("已离开九尾地图，停止自动挑战");return;}
   if(!p){blocked="waiting_activity_page";return;}
   owner=p;
   if(int(m.state)==0||int(m.state)==3){complete("九尾当前未开放，已跳过；可用测试按钮单独打开页面");return;}
   if(int(m.state)!=1&&int(m.state)!=2){blocked="waiting_activity_state";return;}
   if(phase=="timed_enter"){blocked="waiting_activity_enter";return;}
   if(click(read(p)[0].matchBtn,"进入九尾活动地图"))go("timed_enter");
  }
  private static function catSignature(q:Object):String {return q?String(q.no)+"|"+String(q.question)+"|"+q.answerList.join("\u001f"):"";}
  private static function catBet(a:Array):Boolean {
   var rsp:Object=a[1],balance:Number=Number(cls("base.ApplicationData")["singleton"].selfInfo.money);
   readInfo.betEnabled=catBetEnabled;readInfo.betName=catBetName;readInfo.betCost=catBetCost;readInfo.betNote=catBetNote;
   if(!catBetEnabled)return false;
   if(int(rsp.voteNpcId)>0){catBetPending=false;catBetChecked=true;catBetNote="本期已支持，不重复押注";return false;}
   if(catBetPending){
    timedPhase("cat_vote");
    if(!catBetConfirmed){
     if(int(a[4])!=11000001||int(a[5])!=catBetCost||!isFinite(balance)||balance<catBetCost){stop("喵问答押注前费用或铜币发生变化，请手动处理确认框");return true;}
     confirmKnown(["确定要花费"+catBetCost+"铜币支持"+catBetName+"(一期只能支持一位忍者哦！)"]);
     if(confirmOwner)catBetConfirmed=true;
    }
    blocked="waiting_cat_vote_reply";return true;
   }
   if(catBetChecked)return false;
   catBetChecked=true;
   if(int(a[4])!=11000001||int(a[5])<=0||int(a[5])>100000){catBetNote="费用不符合最多 10 万铜币规则，跳过押注";return false;}
   catBetCost=int(a[5]);
   if(!isFinite(balance)||balance<catBetCost){catBetNote="铜币不足，跳过押注";return false;}
   var rows:Array=rsp.npcDataAry as Array,index:int=-1,votes:Number=-1;
   if(!rows||rows.length!=4){catBetChecked=false;return false;}
   for(var i:int=0;i<4;i++)if(rows[i]&&Number(rows[i].voteNum)>votes){votes=Number(rows[i].voteNum);index=i;}
   if(index<0){catBetNote="票数无效，跳过押注";return false;}
   catBetId=int(rows[index].npcId);
   var cfg:Object=cls("cfgData.CFGDataLibs")["getRowData"](cls("cfgData.CFGDataEnum")["ENUM_KnowledgeTestNpcCFG"],catBetId);
   if(!cfg||!cfg.name){catBetNote="支持对象信息未加载，跳过押注";return false;}
   catBetName=String(cfg.name);
   if(!a[3]||!a[3][index].enabled||!exposed(a[3][index])){catBetChecked=false;return false;}
   catBetPending=true;confirmOwner=null;go("cat_vote");
   click(a[3][index],"喵问答支持当前得票最高者："+catBetName+"（"+catBetCost+" 铜币）");return true;
  }
  private static function catReady(a:Array):Boolean {
   var q:Object=a[0]?a[0].question:null,ui:Object=a[3];
   // SHOW_ANSWER temporarily shares state 1. The live timer callback distinguishes
   // it from the real answer window, including the old-panel fade-out interval.
   return q&&q.hasQuestion&&int(a[1])==1&&int(a[2])>0&&a[5]===a[6]&&ui&&ui.content.visible&&ui.content.alpha>=.99&&!ui.answer.visible&&!ui.nextQuestion.visible;
  }
  private static var catWaitSeconds:int=-1,catWaitRound:int=-1;
  private static var outsideQuizSince:Number=0;
  private static function catScene():int {
   var g:Object=cls("base.ApplicationData")["singleton"].globelInfo,sc:Class=cls("world.SceneConfig");
   if(!g||!g.sceneId||g.sceneId!=g.sceneToId||!sc["getSceneInfo"](g.sceneId))return -1;
   return sc["isKnowledge"](g.sceneId)?1:0;
  }
  private static function pruneQuizPanels():void {
   var panels:Array=[];
   for each(var box:Object in boxes())if(box.isShow&&type(box)==CAT_MAIN)panels.push(box);
   if(!panels.length){outsideQuizSince=0;return;}
   var handler:Object=executer(cls("def.ExecuterDef")["KNOWLEDGE_TEST_VIEW"]);
   if(!handler)return;
   var live:Object=read(handler)[0];
   var now:Number=new Date().time;
   if(catScene()==0){
    if(!outsideQuizSince)outsideQuizSince=now;
   }else outsideQuizSince=0;
   for each(box in panels){
    if(box===live){
     if(!outsideQuizSince||now-outsideQuizSince<4000)continue;
     handler.__flDetachMainView();
    }
    cls(P+"ui.box.BoxManager")["hide"](box);box.destroy();
   }
  }
  private static function catMainPanel():Object {
   // The game may leave an old FullSceneMapBox in showingList when it creates
   // another one. Start/next-question events go only to the view executer's owner.
   for each(var box:Object in boxes())if(box.isShow&&type(box)==CAT_MAIN){
    var handler:Object=executer(cls("def.ExecuterDef")["KNOWLEDGE_TEST_VIEW"]);
    var live:Object=handler?read(handler)[0]:null;
    return live&&live.isShow&&type(live)==CAT_MAIN&&boxes().indexOf(live)>=0?live:null;
   }
   return null;
  }
  private static function catStep():void {
   var award:Object=find(CAT_REWARD),p:Object=catMainPanel(),signup:Object=(!award&&!p)?find(CAT_ENTRY):null,a:Array,q:Object;
   if(timedPreview){if(signup||p||award)stop("喵问答页面已打开，供手动测试；未自动报名或作答",true);return;}
   if(award){timedPhase("cat_reward");if(click(read(award)[0].confirmBtn,"确认喵问答结算"))stop("喵问答结算已确认",true);return;}
   if(p&&catScene()!=0){
    timedSeen=true;owner=p;a=read(p);q=a[0]?a[0].question:null;
    readInfo={preview:false,number:q?int(q.no)+1:0,remainingSeconds:int(a[2]),score:a[0]?a[0].userScore:0};
    if(!catReady(a)){
     timedPhase("cat_wait");
     var seconds:int=int(a[2]),round:int=int(readInfo.number);
     if(seconds>=0&&(round!=catWaitRound||seconds<catWaitSeconds||catWaitSeconds<0))entered=new Date().time;
     catWaitRound=round;catWaitSeconds=seconds;
     readInfo.waitProgressAt=entered;
     lastAction=seconds>0?"等待游戏倒计时":"等待游戏发布题目";
     return;
    }
    var key:String=catSignature(q);
    if(catAnsweredKey==key){timedPhase("cat_answer_wait");return;}
    // FullSceneMapBox's UI is in a separate layer; inspect unrelated modal boxes
    // instead of treating that UI as a child of the scene box.
    for each(var b:Object in boxes())if(b.isShow&&b.modal&&b!==p){blocked="modal:"+type(b);return;}
    catQuestion=q;catQuestionKey=key;
    readInfo.question=String(q.question);readInfo.options=q.answerList.concat();readInfo.excluded=q.dislodgeErrAnswerList.concat();readInfo.hasImage=Boolean(q.hasIcon);
    timedPhase("cat_answer");return;
   }
   if(timedSeen){timedPhase("cat_reward");blocked="waiting_cat_result";return;}
   if(!signup){blocked="waiting_activity_page";return;}
   owner=signup;a=read(signup);var response:Object=a[1];
   if(!response){blocked="waiting_activity_state";return;}
   var stateId:int=int(response.state);readInfo={preview:false,state:stateId};
   if(stateId==0||stateId==4){complete("喵问答当前不能报名／进入，已跳过；可用测试按钮打开页面");return;}
   if((stateId!=3||catBetPending)&&catBet(a))return;
   if(stateId==2){timedPhase("cat_signup_wait");lastAction="服务器已确认报名，等待开放入场";return;}
   if(stateId!=1&&stateId!=3){stop("喵问答返回未知报名状态，未继续");return;}
   if(catSignupSent==stateId){blocked="waiting_activity_enter";return;}
   if(!a[0].mouseEnabled){blocked="waiting_activity_state";return;}
   // Native eligibility and the signup handler are per account. A background
   // tab may hide the whole panel even when its signup button is enabled.
   if(!a[2]||!a[2].signIn){blocked="waiting_activity_state";return;}
   catSignupSent=stateId;go("timed_enter");
   lastAction=stateId==1?"喵问答免费报名":"进入喵问答场地";
   a[0].dispatchEvent(new MouseEvent(MouseEvent.CLICK,true));
  }
  private static function catAnswer(index:int):void {
   if(!running||task!="cat_quiz"||phase!="cat_answer")return;
   var p:Object=catMainPanel(),a:Array=p?read(p):null;
   if(!a||!catReady(a)||a[0].question!==catQuestion||catSignature(catQuestion)!=catQuestionKey){catQuestion=null;go("cat_wait");return;}
   if(index<0||index>=catQuestion.answerList.length||catQuestion.dislodgeErrAnswerList.indexOf(index)>=0)throw new Error("无效或已排除的喵问答选项");
   for each(var b:Object in boxes())if(b.isShow&&b.modal&&b!==p){blocked="modal:"+type(b);return;}
   var npcs:Object=model("npc.NpcModel"),npc:Object=npcs?npcs.getNpcByListId(27000501+index):null;
   var cfg:Object=npc?npc.getCfg():null;
   if(!cfg){blocked="waiting_cat_answer_npc";return;}
   // Exactly the same command and 50px approach radius as StrangerNpc.onMouseDown.
   var c:Class=cls("player.commands.SelfMoveToNpcCommand"),move:Object=new c(cfg.id,50);
   catMoveOwned=true;catAnsweredKey=catQuestionKey;lastAction="喵问答：走向选项 "+String.fromCharCode(65+index);go("cat_answer_wait");move["call"]();
  }

