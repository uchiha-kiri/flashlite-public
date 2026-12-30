package com.tencent.morefun.naruto.plugin.ui.layer {public class LayerManager { public static var singleton:Object={}; }}
package com.tencent.morefun.naruto.plugin.ui.box {public class BoxManager { public static var showingList:Array=[]; }}
package com.tencent.morefun.naruto.plugin.motion.manager {public class FightManagerCenter {public static var ninjaMgr:Object;}}
package com.tencent.morefun.naruto.plugin.battle.data {public class UIData {public static var singleton:Object;}}
package com.tencent.morefun.naruto.plugin.battle.data {public class BattleData {public static var singleton:Object={curRound:2};}}
package skill.config {public class NinjaSkillConfig {public static var instance:Object={getNinjaSkillCfg:function(id:int):Object{return {normals:[10]};}};}}
package bag.utils {public class BagUtils {public static var model:Object={getTotalItemNumById:function(id:int):int{return id*2;}};}}
package bag.conf { public class BagItemConf {public static var items:Object={};public static function findDataById(id:int):Object{return items[id];}}}
package reward.cmd { public class GetRewardCfgCommand {public var cfg:Object; public function GetRewardCfgCommand(id:int){}public function call():void{cfg={items:[{itemId:1},{itemId:2}],randomItems:[{itemId:1},{itemId:3},{itemId:4}]};}}}
package base {public class ApplicationData {public static var singleton:Object={selfuin:0,getModel:function(id:String):Object{return {list:[{id:15,starLevel:3,starUpgradeInfo:{needPieceNum:100}}]};}};}}
package user.data {public class NinjaInfoConfig {public static function getNinjaCfgInfo(id:int):Object{return {risingStarTatter:1};}}}
package def {public class ModelDef {public static const NINJA_SELF:String="own";}}
package def {public class PluginDef {public static const TABARD:String="tab";}}
package cfgData {public class CFGDataEnum {public static const ENUM_FashionConfigCFG:int=8;}}
package cfgData {public class CFGDataLibs {public static function getAllData(id:int):Array{return [
 {id:10,name:"冬季",showPropertys:[1],infoTypes:[1],composeItemId:4,composeItemNum:50},
 {id:11,name:"冬日",showPropertys:[1],infoTypes:[2],composeItemId:7,composeItemNum:50},
 {id:12,name:"夏日",showPropertys:[2],infoTypes:[1],composeItemId:8,composeItemNum:50}];}}}
package ninja.conf {public class NinjaDefConfig {public static const PROPERTY:int=9;public static function getDefName(id:int,v:int):String{return "标签"+v;}}}
package demo {
 import flash.display.Sprite;
 public class UserInfoView extends Sprite {
  public var res:Object=new UI();
  public function UserInfoView(){addChild(res as Sprite);}
 }
}
package demo {
 import flash.display.Sprite;import flash.text.TextField;
 public class UI extends Sprite {
  public var combatChange_mc:Sprite=new Sprite(),textFilterUI:Object={searchText:new TextField()};
  public function UI(){addChild(combatChange_mc);combatChange_mc.visible=false;addChild(textFilterUI.searchText);textFilterUI.searchText.x=441;}
 }
}
package demo {
 import flash.display.Sprite;
 public class FashionComposePage extends Sprite {
  public var ui:UI=new UI();
  public var model:Object={dicToArr:function(a:Array):Array{return a;},strArr:["","生命","忍术"]};
  public function FashionComposePage(){addChild(ui);}
 }
}
package demo { import flash.display.Sprite;public class RewardPackageItemTooltip extends Sprite {} }
package demo { import flash.display.Sprite;public class Actor extends Sprite {
 public var data:Object={pos:0,name:"测试忍者",ninjaId:15},buffs:Array=[{cfg:{name:"中毒"},overlay:2},{isOver:true,cfg:{name:"旧状态"}}];
 public function hitTestBody(x:int,y:int):Boolean{return true;}
 public function __flBattleBuffs():Array{return [buffs];}
}}
package {
 import flash.display.*;import flash.events.*;import flash.utils.*;import flash.text.*;import flash.external.ExternalInterface;
 import flashlite.GamePlus;import flashlite.exchange.ExchangeInventory;import flashlite.replay.ReplayCapture;
 import com.tencent.morefun.naruto.plugin.ui.layer.LayerManager;import com.tencent.morefun.naruto.plugin.ui.box.BoxManager;
 import com.tencent.morefun.naruto.plugin.motion.manager.FightManagerCenter;
 import com.tencent.morefun.naruto.plugin.battle.data.*;
 import demo.*;import bag.conf.BagItemConf;
 public class PlusProbe extends Sprite {
  private var hud:UserInfoView=new UserInfoView(),page:FashionComposePage=new FashionComposePage(),tip:RewardPackageItemTooltip=new RewardPackageItemTooltip();
  private var actor:Actor=new Actor(),checks:int=0,errors:Array=[];
  public function PlusProbe(){
   LayerManager.singleton.stage=stage;
   BoxManager.showingList=[{isShow:true,content:page}];
   addChild(hud);addChild(page);addChild(tip);addChild(actor);
   GamePlus.install();setTimeout(start,760);
  }
  private function check(ok:Boolean,what:String):void{checks++;if(!ok)errors.push(what);}
  private function txt(c:DisplayObjectContainer):String{
   if(!c)return "";
   var s:String="";
   for(var i:int=0;i<c.numChildren;i++){
    var x:DisplayObject=c.getChildAt(i);
    if(x is TextField)s+=TextField(x).text;
    if(x is DisplayObjectContainer)s+=txt(x as DisplayObjectContainer);
   }
   return s;
  }
  private function click(d:DisplayObject):void{d.dispatchEvent(new MouseEvent(MouseEvent.CLICK,true));}
  private function start():void{
   try{
    check(hud.res.combatChange_mc.visible,"combat on");
    click(stage.getChildByName("__flEnhance"));
    check(txt(stage).indexOf("视觉补帧")>=0,"menu");
    click(Sprite(stage.getChildAt(stage.numChildren-1)).getChildByName("combat"));
    check(!hud.res.combatChange_mc.visible,"restore original");
    click(stage.getChildByName("__flEnhance"));
    click(page.getChildByName("__flFashionFilter"));
    var find:Function=function():Sprite{return page.getChildByName("__flFashionChoices") as Sprite;};
    check(txt(find()).indexOf("共 3 件")>=0,"all");
    click(find().getChildByName("t+"));check(txt(find()).indexOf("共 2 件")>=0,"tag");
    click(find().getChildByName("a+"));check(txt(find()).indexOf("共 1 件")>=0,"attribute");
    var input:TextField=page.ui.textFilterUI.searchText;
    input.text="夏";input.dispatchEvent(new Event(Event.CHANGE));check(txt(find()).indexOf("没有匹配")>=0,"name");
    input.text="冬";input.dispatchEvent(new Event(Event.CHANGE));click(find().getChildByName("冬季"));
    check(!find()&&input.text=="冬季","native search");
    BagItemConf.items={1:{id:1,name:"甲",cardFragmentNum:30,isFragment:true,ninjaId:15},2:{id:2,name:"乙",cardFragmentNum:80,isFragment:true,ninjaId:16},3:{id:3,name:"兽",beastFragmentNum:50},4:{id:4,name:"冬季"}};
    ExchangeInventory.rememberTooltip(tip,{id:8,val2:75});
    setTimeout(finish,140);
   }catch(e:*){errors.push("start "+e);done();}
  }
  private function finish():void{
   try{
    var s:String=txt(stage);
    for each(var term:String in ["3星  升星 2 / 100","招募 4 / 80","碎片 6 / 50","合成 8 / 50"])check(s.indexOf(term)>=0,term);
    removeChild(tip);check(txt(stage).indexOf("升星 2")<0,"tip cleanup");
    var me:Actor=actor;
    FightManagerCenter.ninjaMgr={getNinjaByPos:function(pos:int):Object{return me;}};
    UIData.singleton={self:{},ours:[{ninjas:[{pos:0}]}],theirs:[]};
    var action:Object={activiteHero:{skillId:10,pos:0}};
    ReplayCapture.noteAction(action,FightManagerCenter.ninjaMgr);ReplayCapture.noteAction(action,FightManagerCenter.ninjaMgr);
    ReplayCapture.noteAction({activiteHero:{skillId:12,pos:0}},FightManagerCenter.ninjaMgr);
    actor.dispatchEvent(new MouseEvent(MouseEvent.CLICK,true,false,0,0,null,false,false,true));
    check(txt(stage).indexOf("中毒 ×2")>=0&&txt(stage).indexOf("旧状态")<0,"buff list");
    check(txt(stage).indexOf("普攻  1 次")>=0,"normal");
    actor.buffs=[];BattleData.singleton.curRound++;
    setTimeout(function():void{
     check(txt(stage).indexOf("中毒")<0&&txt(stage).indexOf("普攻  1 次")<0,"expired");
     removeChild(me);setTimeout(function():void{check(stage.getChildByName("__flStatus")==null,"battle cleanup");done();},630);
    },620);
   }catch(e:*){errors.push("finish "+e);done();}
  }
  private function done():void{ExternalInterface.call("probeResult",{checks:checks,errors:errors});}
 }
}
