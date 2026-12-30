package flashlite {
 import flash.display.DisplayObject;
 import flash.display.DisplayObjectContainer;
 import flash.display.Stage;
 import flash.display.Sprite;
 import flash.events.Event;
 import flash.events.MouseEvent;
 import flash.events.TimerEvent;
 import flash.geom.Rectangle;
 import flash.net.SharedObject;
 import flash.text.TextField;
 import flash.text.TextFormat;
 import flash.utils.Timer;
 import flash.utils.getDefinitionByName;
 import flash.utils.getQualifiedClassName;
 import flash.utils.setTimeout;
 import flash.utils.Dictionary;

 public final class GamePlus {
  private static const P:String="com.tencent.morefun.naruto.plugin.";
  private static const options:Array=[
   ["combat","战力变动","恢复「变强」旁的原版入口"],
   ["pieces","碎片明细","悬停查看招募、升星和合成进度"],
   ["reels","秘卷属性","卡片标注与已解锁加成汇总"],
   ["fashion","时装筛选","按名称、标签和加成组合查找"],
   ["status","战斗状态","按住 Shift 点击场上忍者查看"],
   ["street","路人特效","减弱路人称号和大型待机演出"],
   ["effects","战斗特效","减弱出招特效，保留状态提示"],
   ["motion","视觉补帧","实验 · 目标 60 FPS，保持原速"]
  ];
  private static const prefs:Object={combat:true,pieces:true,reels:true,fashion:true,status:true,street:false,effects:false,motion:false};
  private static var root:Stage,store:SharedObject,tab:Sprite,menu:Sprite;
  private static var ticker:Timer,combat:DisplayObject,prior:Boolean,reels:DisplayObject;
  private static var bindOK:Boolean=false;
  private static var watched:Dictionary=new Dictionary(true);
  private static var loadedKey:String="";
  private static function lookup(name:String):Class{return getDefinitionByName(name) as Class;}
  private static function shortName(obj:Object):String{
   var s:String=getQualifiedClassName(obj);return s.substring(s.lastIndexOf(":")+1);
  }
  private static function drawn(d:DisplayObject):Boolean{
   if(!d||!d.stage)return false;
   while(d){if(!d.visible||d.alpha<=0)return false;d=d.parent;}
   return true;
  }
  public static function install():void{
   if(ticker)return;
   ticker=new Timer(500);ticker.addEventListener(TimerEvent.TIMER,update);ticker.start();
  }
  private static function loadSettings():void {
   if(loadedKey)return;
   var app:Object=lookup("base.ApplicationData")["singleton"];
   if(!app.selfuin||!app.selfSrv||!("selfRole" in app))return;
   loadedKey="fl_plus_"+uint(app.selfuin)+"_"+uint(app.selfSrv)+"_"+uint(app.selfRole);
   try{
    store=SharedObject.getLocal(loadedKey,"/");
    for each(var option:Array in options)if(store.data[option[0]] is Boolean)prefs[option[0]]=store.data[option[0]];
   }catch(ignored:*){}
   VisualMotion.setEnabled(prefs.motion);
  }
  private static function initStage():void {
   var stage:Stage=lookup(P+"ui.layer.LayerManager")["singleton"].stage as Stage;
   if(!stage)return;
   root=stage;
   tab=button("增强",0,0,48,menuClick);
   tab.name="__flEnhance";
   root.addChild(tab);
   root.addEventListener(Event.RESIZE,layout);
   root.addEventListener(MouseEvent.CLICK,inspectClick,true);
   root.addEventListener(Event.ADDED,added,true);
   layout();
   scan(root,8);
  }
  private static function layout(e:Event=null):void {
   tab.x=0;tab.y=Math.max(112,int(root.stageHeight*.39));
   if(menu){menu.x=50;menu.y=Math.max(6,Math.min(root.stageHeight-menu.height-6,tab.y-48));}
  }
  private static function discover(d:DisplayObject):void {
   var n:String=shortName(d);
   if(n=="UserInfoView"||n=="SecretRollMainView"||n=="FashionComposePage"||n=="FashionStrongPage"||n=="FashionTransformPage")
    watched[d]=n;
  }
  private static function scan(c:DisplayObjectContainer,depth:int):void{
   if(!depth||!c)return;
   for(var i:int=0;i<c.numChildren;i++){
    var child:DisplayObject=c.getChildAt(i);
    if(child is DisplayObjectContainer){discover(child);scan(child as DisplayObjectContainer,depth-1);}
   }
  }
  private static function added(e:Event):void{
   if(e.target is DisplayObjectContainer){discover(e.target as DisplayObject);if(!combat&&shortName(e.target).indexOf("Hud")>=0)scan(e.target as DisplayObjectContainer,6);}
  }
  private static function update(e:TimerEvent=null):void{
   try{if(!root)initStage();if(!root)return;}catch(entryError:*){return;}
   try{loadSettings();}catch(noIdentity:*){}
   try {
    // A dialog may have built its children before attaching to the HUD.
    for each(var box:Object in lookup(P+"ui.box.BoxManager")["showingList"]){
     if(!box||!box.isShow)continue;
     var n:String=shortName(box);
     if(n=="SecretRollMainView")watched[box]=n;
     if(n=="TabardFrameView")scan(box.content as DisplayObjectContainer,4);
    }
   }catch(noBoxes:*){}
   if(!bindOK)try{lookup("flashlite.exchange.ExchangeInventory")["onDetail"]=remember;bindOK=true;}catch(noTips:*){}
   var page:Object=null;
   reels=null;
   for(var view:Object in watched)try{
    if(!view.stage){delete watched[view];continue;}
    if(!drawn(view as DisplayObject))continue;
    var kind:String=watched[view];
    if(kind=="UserInfoView"){
     if(!combat||combat.stage!==root){
      for(var i:int=0;i<view.numChildren;i++){
       var ui:Object=view.getChildAt(i);
       if("combatChange_mc" in ui&&ui.combatChange_mc){
        combat=ui.combatChange_mc;prior=combat.visible;break;
       }
      }
     }
    }else if(kind=="SecretRollMainView")reels=view as DisplayObject;
    else page=view;
   }catch(badView:*){}
   if(combat&&!combat.stage){combat=null;scan(root,8);}
   if(combat){
    if(combat.visible!=(prefs.combat||prior))combat.visible=prefs.combat||prior;
    root.removeEventListener(Event.ADDED,added,true);
   }else root.addEventListener(Event.ADDED,added,true);
   try{ReelDetails.update(reels,prefs.reels);}catch(noRoll:*){}
   try{ReducedEffects.update(prefs.street,prefs.effects);}catch(noEffect:*){}
   try{checkFashion(prefs.fashion?page:null);}catch(noFashion:*){}
   try{updateStatus();}catch(noStatus:*){clearStatus();}
   try{placeTip();}catch(noTip:*){clearTip();}
  }
  private static function remove(d:DisplayObject):void{if(d&&d.parent)d.parent.removeChild(d);}
  private static function shade(s:Sprite,w:int,h:int,color:uint=0x102332):void{
   s.graphics.clear();s.graphics.lineStyle(1,0x9f8654,.96);s.graphics.beginFill(color,.97);
   s.graphics.drawRoundRect(0,0,w,h,9,9);s.graphics.endFill();
  }
  private static function label(host:Sprite,text:String,x:int,y:int,w:int,color:uint=0xf4ecd9,size:int=13,bold:Boolean=false,h:int=23,align:String="left"):TextField{
   var t:TextField=new TextField();
   t.defaultTextFormat=new TextFormat("Microsoft YaHei",size,color,bold,null,null,null,null,align);
   t.mouseEnabled=t.selectable=false;t.x=x;t.y=y;t.width=w;t.height=h;t.text=text;host.addChild(t);return t;
  }
  private static function button(title:String,x:int,y:int,w:int,fn:Function,key:String="",on:Boolean=false):Sprite{
   var s:Sprite=new Sprite();s.name=key;s.x=x;s.y=y;s.buttonMode=true;s.mouseChildren=false;
   shade(s,w,25,on?0x175b62:0x1a3449);
   label(s,title,1,1,w-2,on?0xbef7d8:0xffe0a0,13,true,23,"center");
   s.addEventListener(MouseEvent.CLICK,fn);return s;
  }
  private static function menuClick(e:MouseEvent):void{
   e.stopPropagation();if(menu){remove(menu);menu=null;return;}showMenu();
  }
  private static function showMenu():void{
   remove(menu);menu=new Sprite();shade(menu,380,335);
   label(menu,"游戏增强",16,10,200,0xffdb8c,16,true);
   menu.addChild(button("关闭",313,9,54,menuClick));
   for(var i:int=0;i<options.length;i++){
    var item:Array=options[i],on:Boolean=prefs[item[0]],y:int=45+32*i;
    menu.addChild(button((on?"开  ":"关  ")+item[1],14,y,109,toggle,item[0],on));
    label(menu,item[2],132,y+2,241,0xd9e6e8);
   }
   label(menu,store?"设置按当前角色保存":"本次会话有效",15,303,350,0xa6bec9,12);
   root.addChild(menu);layout();
  }
  private static function toggle(e:MouseEvent):void{
   e.stopPropagation();var key:String=e.currentTarget.name;
   prefs[key]=!prefs[key];
   if(store)try{store.data[key]=prefs[key];store.flush();}catch(ignored:*){store=null;}
   if(key=="motion")VisualMotion.setEnabled(prefs.motion);
   update();showMenu();
  }
  include "PlusFragments.asinc"
  include "PlusFashion.asinc"
  include "PlusStatus.asinc"
 }
}
