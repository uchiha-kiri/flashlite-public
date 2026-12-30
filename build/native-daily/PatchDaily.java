import java.io.*;
import com.jpexs.decompiler.flash.SWF;
import com.jpexs.decompiler.flash.abc.ABC;
import com.jpexs.decompiler.flash.abc.types.*;
import com.jpexs.decompiler.flash.abc.types.traits.*;
import com.jpexs.decompiler.flash.tags.*;
import com.jpexs.decompiler.flash.abc.avm2.instructions.AVM2Instruction;
public class PatchDaily {
 static ABC abc;
 static String prefix="com.tencent.morefun.naruto.plugin.";
 static int q(String ns,String name){return abc.constants.getMultinameId(Multiname.createQName(false,abc.constants.getStringId(name,true),abc.constants.getNamespaceId(0x16,ns,0,true)),true);}
 static int q(String name){return q("",name);}
 static String simple(int id){return abc.constants.getString(abc.constants.getMultiname(id).name_index);}
 static InstanceInfo cls(String name){for(InstanceInfo i:abc.instance_info)if(i.getName(abc.constants).getNameWithNamespace(null,abc,abc.constants,true).toRawString().equals(name))return i;throw new IllegalStateException(name);}
 static int field(String cl,String name){for(Trait t:cls(cl).instance_traits.traits)if(simple(t.name_index).equals(name))return t.name_index;throw new IllegalStateException(cl+"."+name);}
 static int instanceScope(String cl){return abc.findBody(abc.class_info.get(abc.instance_info.indexOf(cls(cl))).cinit_index).init_scope_depth+1;}
 static class Asm {ByteArrayOutputStream b=new ByteArrayOutputStream();Asm op(int v){b.write(v);return this;}Asm u(int v){do{int n=v&127;v>>>=7;b.write(n|(v!=0?128:0));}while(v!=0);return this;}Asm ins(int op,int n){return op(op).u(n);}byte[] bytes(){return b.toByteArray();}}
 static void getter(String cl,String...fields){
  namedGetter(cl,"__flDailyRead",fields);
 }
 static void namedGetter(String cl,String accessor,String...fields){
  TraitMethodGetterSetter t=new TraitMethodGetterSetter();t.name_index=q(accessor);t.kindType=1;t.disp_id=0;
  t.method_info=abc.addMethodInfo(new MethodInfo(new int[0],q("Array"),0,0,new ValueKind[0],new int[0]));
  MethodBody b=new MethodBody();b.setAbc(abc);b.method_info=t.method_info;b.max_regs=1;b.max_stack=fields.length;b.init_scope_depth=instanceScope(cl);b.max_scope_depth=b.init_scope_depth;b.exceptions=new ABCException[0];b.traits=new Traits();
  Asm a=new Asm();for(String f:fields)a.op(0xd0).ins(0x66,field(cl,f));a.ins(0x56,fields.length).op(0x48);b.setCodeBytes(a.bytes());abc.addMethodBody(b);cls(cl).instance_traits.addTrait(t);
 }
 static void quizDetach(String cl){
  TraitMethodGetterSetter t=new TraitMethodGetterSetter();t.name_index=q("__flDetachMainView");t.kindType=1;
  t.method_info=abc.addMethodInfo(new MethodInfo(new int[0],q("void"),0,0,new ValueKind[0],new int[0]));
  MethodBody b=new MethodBody();b.setAbc(abc);b.method_info=t.method_info;b.max_regs=1;b.max_stack=2;
  b.init_scope_depth=instanceScope(cl);b.max_scope_depth=b.init_scope_depth;b.exceptions=new ABCException[0];b.traits=new Traits();
  b.setCodeBytes(new Asm().op(0xd0).op(0x20).ins(0x61,field(cl,"m_mainView")).op(0x47).bytes());
  abc.addMethodBody(b);cls(cl).instance_traits.addTrait(t);
 }
 static void callbackHook(String cl,String method,String bridge,String callback,int local){
  MethodBody b=null;for(Trait t:cls(cl).instance_traits.traits)if(t instanceof TraitMethodGetterSetter&&simple(t.name_index).equals(method))b=abc.findBody(((TraitMethodGetterSetter)t).method_info);
  if(b==null)throw new IllegalStateException(cl+"."+method);
  byte[] prefixCode=new Asm().ins(0x60,q("flashlite",bridge)).op(local==0?0xd0:0xd1).ins(0x4f,q(callback)).u(1).bytes();
  byte[] old=b.getCodeBytes(),all=new byte[prefixCode.length+old.length];System.arraycopy(prefixCode,0,all,0,prefixCode.length);System.arraycopy(old,0,all,prefixCode.length,old.length);
  for(ABCException e:b.exceptions){e.start+=prefixCode.length;e.end+=prefixCode.length;e.target+=prefixCode.length;}b.setCodeBytes(all);b.max_stack=Math.max(4,b.max_stack);b.getCode();b.setModified();
 }
 static void giftHook(String cl,String method,String callback,int local){
  callbackHook(cl,method,"TaskGift",callback,local);
 }
 static void patch(String mode){
  if(mode.equals("NpcPlugin")){
   getter(prefix+"npc.npcs.BattleNpc","isFighting","isDied","isWinning","isSufficeTaskShow","requestPveCommand");
  }else if(mode.equals("TaskPlugin")){
   getter(prefix+"task.views.TaskTrackPanel","taskTrackPanelUI","textChanged","refreshIcons","refreshGuide");
  }else if(mode.equals("OperatingActivityPlugin")){
   String weekend=prefix+"operatingActivity.activitys.";
   getter(weekend+"zhouMoFuLi.ZhouMoFuLiView","_cellUIArr","onCellClick");
   getter(weekend+"daMoTiaoZhan.DaMoTiaoZhanView","_curPage");
   getter(weekend+"daMoTiaoZhan.pageView.DaMoPage","game","_openUIRsp");
   getter(weekend+"daMoTiaoZhan.pageView.daMo.DaMoGame","view","_progress","_cylinders","onHammerHit","_isGameOver","_fristMC","_hitCount");
   String cl=prefix+"operatingActivity.activitys.christmas.";
   getter(cl+"ChristmasView","view","_index");
   giftHook(cl+"ChristmasView","initUI","attach",0);giftHook(cl+"ChristmasView","destroy","detach",0);
   giftHook(cl+"ChristmasProtoExecuter","onQueryRet","onQuery",1);
   giftHook(cl+"ChristmasProtoExecuter","onSendTaskRet","onSend",1);
   giftHook(cl+"ChristmasProtoExecuter","deleteTaskRet","onDelete",1);
   giftHook(cl+"ChristmasProtoExecuter","onGetTaskRet","onDraw",1);
   for(String view:new String[]{"ninjaPropsTraining.NinjaPropsTrainingView","ninjaPropsTraining2.NinjaPropsTrainingView2"}){
    String training=weekend+view;
    getter(training,"_ui","_rsp","_startBtn","_thumb","_gamying","_training","_pauseThumb","_lockTarget");
    callbackHook(training,"refresh","GameTasks","attachNinjaProps",0);
    callbackHook(training,"destroy","GameTasks","detachNinjaProps",0);
   }
  }else if(mode.equals("PvpBattlefieldPlugin")||mode.equals("PvpBattlefieldArenaPlugin")){
   getter(prefix+(mode.equals("PvpBattlefieldPlugin")?"pvpBattlefield.":"pvpBattlefieldArena.")+"view.mainView.MainView","m_cmd","m_btnEnter","m_ui");
  }else if(mode.equals("GvgPlugin")){
   getter(prefix+"gvg.view.GVGMainView","gvgData");
  }else if(mode.equals("ArenaPlugin")){
   getter(prefix+"arena.view.MainView","m_model","m_ui","m_timerMaskDiv","onClickCancelPK","startPK");
  }else if(mode.equals("WorldBossPlugin")){
   getter(prefix+"worldBoss.view.EntryPanelView","_ui","_model");
   getter(prefix+"worldBoss.executer.ViewExecuter","_bossMapView");
   getter(prefix+"worldBoss.view.BossMapView","_tc");
   getter(prefix+"worldBoss.view.TC_View","_ui","autoBattleClickHandler");
   getter(prefix+"worldBoss.view.reward.WorldBossRewardWindow","_view");
  }else if(mode.equals("KnowledgeTestPlugin")){
   getter(prefix+"knowledgeTest.executer.KnowledgeTestViewExecuter","m_mainView");
   quizDetach(prefix+"knowledgeTest.executer.KnowledgeTestViewExecuter");
   getter(prefix+"knowledgeTest.view.panel.KnowledgeTestSignupView","_signupButton","_rsp","_ui","_voteBtnAry","_voteNeedType","_voteNeedNum");
   getter(prefix+"knowledgeTest.view.scene.KnowledgeTestMainView","mRankModel","mCurrentState","mTimeCounter","mQuestionPanelUI","mModel","mCallBackFunc","showQuestionCounter");
   getter(prefix+"knowledgeTest.view.panel.KnowledgeTestAwardView","m_ui");
  }else if(mode.equals("Worship2Plugin")||mode.equals("WorshipPlugin")){
   String worship=prefix+(mode.equals("WorshipPlugin")?"worship.":"worship2.");
   getter(worship+"view.main.MainView","m_model","m_pkBtn","m_timerCancleBTN","m_pkcommand","m_inited");
   getter(worship+"view.apply.ApplyView","m_mode","entranceBt");
   getter(worship+"view.choose.ChooseView","_model","m_okbottom");
  }else if(mode.equals("ExamPlugin")){
   getter(prefix+"exam.view.ExamPanel","_ui","_data","_functionBar","_model","_showTween","_switchBtn");
   getter(prefix+"exam.view.TeamExamPanel","_ui","_model","_showTween");
  }else if(mode.equals("InfiniteIdolPlugin")){
   getter(prefix+"idol.view.IdolMainView","_mainUI","_model","_currD","_lockUI","confirmRadius","dungeonList");
   getter(prefix+"idol.view.RadiusCheckDialog","_ui","_onOk");
  }else if(mode.equals("VarietyShopPlugin")){
   getter(prefix+"varietyShop.view.VarietyShopView","shopData","mTabBar","_searchInput","layoutUpdate");
   getter(prefix+"varietyShop.view.render.StockItemRender","mStepper","mView","buy");
  }else if(mode.equals("UniverseFuzionPlugin")){
   getter(prefix+"universeFuzion.MainPanelView","_page","_tabIndex");
   getter(prefix+"universeFuzion.rankbattle.view.RankbattlePanelView","_model","_content");
   getter(prefix+"universeFuzion.rankbattle.view.ContentView","_players");
   getter(prefix+"universeFuzion.rankbattle.view.PlayerView","_ui","_data","_index");
   getter(prefix+"universeFuzion.bet.view.BetShopView","score","itemList2","itemListInfo2","tabBar","command","itemListInfo1","itemList1","requestData");
   getter(prefix+"universeFuzion.bet.view.render.ShopItemRender1","_data","num","buyButton","onAskResult");
   getter(prefix+"universeFuzion.bet.view.render.ShopItemRender2","_data","num","buyButton","onAskResult");
  }else if(mode.equals("DungeonPlugin")){
   getter(prefix+"dungeon.view.wipeout.DungeonWipeoutWindow","_view","_delegate","_batchCount");
   getter(prefix+"dungeon.view.wipeout.UniversalWipeoutWindow","_view","_delegate");
   getter(prefix+"dungeon.view.wipeout.TeamExamWipeoutWindow","_ui");
   getter(prefix+"dungeon.view.reward.SimpleDungeonRewardsWindow","_view","_notRequestQuitDungeon","_extraData","_callback");
   getter(prefix+"dungeon.view.teamNewDungeon.TeamNewDungeonPanel","list","teamDungeonModel");
   getter(prefix+"dungeon.view.teamNewDungeon.TeamNewDungeonItemRenderer","res","mCurrDungeonInfo");
   getter(prefix+"dungeon.view.teamNewDungeon.EnterConfirmWindow","_view");
   getter(prefix+"dungeon.view.reward.TeamNewDungeonRewardPanel","res","selectOver","selectCardTime");
  }else if(mode.equals("QuizPlugin")){
   getter(prefix+"quiz.view.QuizPanel","view","showingInfo","answerTabBar","requestAnswerCmd","requestRewardCmd");
  }else if(mode.equals("AIPlugin")){
   getter(prefix+"ai.executer.AILogicExecuter","currAI");
  }else if(mode.equals("PrewarPlugin")){
   getter(prefix+"prewar.executer.PrewarExecuter","prewarPanel","optioning");
   getter(prefix+"prewar.view.PrewarPanel","_readyBtn","_prewarModel");
  }else if(mode.equals("RankbattlePlugin")){
   getter(prefix+"rankbattle.view.RankbattlePanelView","_content");
   getter(prefix+"rankbattle.view.ContentView","_model","_players");
   getter(prefix+"rankbattle.view.PlayerView","_ui","_data");
  }else if(mode.equals("BefallDungeonPlugin")){
   getter(prefix+"befallDungeon.view.window.BefallDungeonChallengeWindow","_view","_data");
   getter(prefix+"befallDungeon.view.window.BefallDungeonAwardPanel","_okBtn");
   getter(prefix+"befallDungeon.view.window.BefallDungeonScorePanel","_ui");
  }else if(mode.equals("ExpeditionaryPlugin")){
   getter(prefix+"expeditionary.newExpedition.view.ExpeditionaryMainView","_model","smallIcons","checkStartBattle","requestGetBonus","checkOneKeyGetBonus","checkGKState");
   getter(prefix+"expeditionary.newExpedition.model.ExpeditionModel","_datas");
  }else if(mode.equals("RankingStorePlugin")){
   getter(prefix+"rankingstore.view.BaseStorePanel","_ui","_data","_items");
   getter(prefix+"rankingstore.view.items.StoreItems","_items");
   // Read the original discounted price; do not duplicate game pricing rules.
   String travel=prefix+"rankingstore.view.items.XingJiaoStoreItem";
   TraitMethodGetterSetter price=new TraitMethodGetterSetter();price.name_index=q("__flDailyPrice");price.kindType=1;price.disp_id=0;
   price.method_info=abc.addMethodInfo(new MethodInfo(new int[0],q("int"),0,0,new ValueKind[0],new int[0]));
   MethodBody priceBody=new MethodBody();priceBody.setAbc(abc);priceBody.method_info=price.method_info;priceBody.max_regs=1;priceBody.max_stack=1;
   priceBody.init_scope_depth=instanceScope(travel);priceBody.max_scope_depth=priceBody.init_scope_depth;priceBody.exceptions=new ABCException[0];priceBody.traits=new Traits();
   priceBody.setCodeBytes(new Asm().op(0xd0).ins(0x46,field(travel,"getPrice")).u(0).op(0x48).bytes());abc.addMethodBody(priceBody);cls(travel).instance_traits.addTrait(price);
   String cl=prefix+"rankingstore.view.items.StoreItem";
   getter(cl,"_data","_buyButton","_ui");
   TraitMethodGetterSetter t=new TraitMethodGetterSetter();t.name_index=q("__flDailyBuy");t.kindType=1;t.disp_id=0;
   t.method_info=abc.addMethodInfo(new MethodInfo(new int[0],q("void"),0,0,new ValueKind[0],new int[0]));
   MethodBody b=new MethodBody();b.setAbc(abc);b.method_info=t.method_info;b.max_regs=1;b.max_stack=3;b.init_scope_depth=instanceScope(cl);b.max_scope_depth=b.init_scope_depth;b.exceptions=new ABCException[0];b.traits=new Traits();
   b.setCodeBytes(new Asm().ins(0x60,q("flashlite","CouponGuard")).op(0xd0).op(0xd0).ins(0x66,field(cl,"onBuy")).ins(0x4f,q("buy")).u(2).op(0x47).bytes());abc.addMethodBody(b);cls(cl).instance_traits.addTrait(t);
   MethodBody confirm=null;for(Trait tr:cls(cl).instance_traits.traits)if(tr instanceof TraitMethodGetterSetter&&simple(tr.name_index).equals("confirmToBuy"))confirm=abc.findBody(((TraitMethodGetterSetter)tr).method_info);
   if(confirm==null)throw new IllegalStateException("confirmToBuy missing");
   var code=confirm.getCode();int at=-1,opcode=0;
   for(int i=0;i<code.code.size();i++){var ins=code.code.get(i);if((ins.definition.instructionCode==0x4f||ins.definition.instructionCode==0x46)&&ins.operands[1]==0&&simple(ins.operands[0]).equals("call")){if(at>=0)throw new IllegalStateException("ambiguous confirmation");at=i;opcode=ins.definition.instructionCode;}}
   if(at<0)throw new IllegalStateException("confirmation call missing");
   code.replaceInstruction(at,new AVM2Instruction(0,0x60,new int[]{q("flashlite","CouponGuard")}),confirm);
   code.insertInstruction(at+1,new AVM2Instruction(0,0x2b,new int[0]),confirm);code.insertInstruction(at+2,new AVM2Instruction(0,0xd0,new int[0]),confirm);
   code.insertInstruction(at+3,new AVM2Instruction(0,opcode,new int[]{q("confirm"),2}),confirm);confirm.max_stack=Math.max(4,confirm.max_stack);confirm.setCode(code);confirm.setModified();
  }else if(mode.equals("HudPlugin")){
   MethodBody b=null;for(Trait t:cls(prefix+"hud.HudPlugin").instance_traits.traits)if(t instanceof TraitMethodGetterSetter&&simple(t.name_index).equals("initialize"))b=abc.findBody(((TraitMethodGetterSetter)t).method_info);
   if(b==null)throw new IllegalStateException("initialize missing");
   byte[] p=new Asm().ins(0x60,q("flashlite","DailyBridge")).ins(0x4f,q("init")).u(0).bytes(),old=b.getCodeBytes(),all=new byte[p.length+old.length];System.arraycopy(p,0,all,0,p.length);System.arraycopy(old,0,all,p.length,old.length);
   for(ABCException e:b.exceptions){e.start+=p.length;e.end+=p.length;e.target+=p.length;}b.setCodeBytes(all);b.max_stack=Math.max(4,b.max_stack);b.getCode();b.setModified();
  }else throw new IllegalStateException(mode);
 }
 public static void main(String[]args)throws Exception{
  SWF swf=new SWF(new FileInputStream(args[0]),false);String mode=args[3];boolean done=false;
  for(var tag:swf.getAbcList()){
   abc=tag.getABC();boolean main=false;for(InstanceInfo i:abc.instance_info)if(i.getName(abc.constants).getNameWithNamespace(null,abc,abc.constants,true).toRawString().endsWith("."+mode))main=true;
   if(!main)continue;patch(mode);((Tag)tag).setModified(true);done=true;break;
  }
  if(!done)throw new IllegalStateException(mode+" missing");
  if(mode.equals("HudPlugin")||mode.equals("RankingStorePlugin")){
   SWF bridge=new SWF(new FileInputStream(args[1]),false);int at=0;for(Tag t:swf.getTags()){if(t instanceof ABCContainerTag)break;at++;}
   for(var original:bridge.getAbcList()){DoABC2Tag tag=new DoABC2Tag(swf);tag.flags=1;tag.name="FlashLiteNativeDaily";tag.setABC(original.getABC());tag.getABC().parentTag=tag;tag.setModified(true);swf.addTag(at++,tag);}
   if(mode.equals("HudPlugin"))for(int i=4;i<args.length;i++){
    SWF extra=new SWF(new FileInputStream(args[i]),false);
    for(var original:extra.getAbcList()){DoABC2Tag tag=new DoABC2Tag(swf);tag.flags=1;tag.name="FlashLiteGameTasks";tag.setABC(original.getABC());tag.getABC().parentTag=tag;tag.setModified(true);swf.addTag(at++,tag);}
   }
  }
  swf.saveTo(new FileOutputStream(args[2]));System.out.println(mode+": additive read accessors / HUD initialization only; original action bodies retained");
 }
}
