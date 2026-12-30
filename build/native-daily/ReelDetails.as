package flashlite {
 import flash.display.DisplayObject;
 import flash.display.DisplayObjectContainer;
 import flash.display.Sprite;
 import flash.display.Stage;
 import flash.events.Event;
 import flash.events.MouseEvent;
 import flash.geom.Point;
 import flash.geom.Rectangle;
 import flash.text.TextField;
 import flash.text.TextFormat;
 import flash.utils.Dictionary;
 import flash.utils.getDefinitionByName;
 import flash.utils.getQualifiedClassName;

 /** Read only. Uses the current reel levels, never adds a level to its predecessors. */
 public final class ReelDetails {
  private static const UTIL:String="com.tencent.morefun.naruto.plugin.secretRoll.SecretDataUtil";
  private static const CARD:String="com.tencent.morefun.naruto.plugin.secretRoll.views.item::SecretRollItem";
  private static const LAYOUT:String="com.tencent.morefun.naruto.plugin.ui.components.layouts::EasyLayout";
  private static const GOLD:uint=0xffdc8d,INK:uint=0x122538;
  private static var owner:Object,layout:Object,util:Object,button:Sprite,popup:Sprite;
  private static var cards:Dictionary=new Dictionary(true);
  private static var last:String="";
  private static function remove(d:DisplayObject):void {
   if(d&&d.parent)d.parent.removeChild(d);
  }
  private static function hide(e:Event=null):void {
   if(popup&&popup.stage)popup.stage.removeEventListener(MouseEvent.MOUSE_DOWN,outside,true);
   remove(popup);popup=null;last="";
  }
  private static function outside(e:MouseEvent):void {
   if(!popup||!(e.target is DisplayObject)||!popup.contains(e.target as DisplayObject)&&
     (!button||!button.contains(e.target as DisplayObject)))hide();
  }
  private static function clear(e:Event=null):void {
   hide();
   for each(var t:TextField in cards)remove(t);
   cards=new Dictionary(true);
   if(button)button.removeEventListener(MouseEvent.CLICK,toggle);
   if(owner)owner.removeEventListener(Event.REMOVED_FROM_STAGE,clear);
   remove(button);button=null;layout=null;util=null;owner=null;
  }
  private static function label(parent:DisplayObjectContainer,value:String,x:int,y:int,w:int,size:int,
                                color:uint,align:String="left",bold:Boolean=false):TextField {
   var t:TextField=new TextField();
   t.defaultTextFormat=new TextFormat("Microsoft YaHei",size,color,bold,null,null,null,null,align);
   t.mouseEnabled=t.selectable=false;t.width=w;t.height=size+9;t.x=x;t.y=y;t.text=value;
   parent.addChild(t);return t;
  }
  private static function utility(view:Object):Object {
   var c:Class;
   try{c=getDefinitionByName(UTIL) as Class;}catch(missing:*){}
   if(!c&&view.loaderInfo)c=view.loaderInfo.applicationDomain.getDefinition(UTIL) as Class;
   return c?c["getInstance"]():null;
  }
  public static function update(view:Object,enabled:Boolean):void {
   if(owner&&(!enabled||owner!==view||!view.stage))clear();
   if(!enabled||!view||!view.stage)return;
   try{
    var ui:DisplayObjectContainer=view.content as DisplayObjectContainer;
    if(!ui||!ui.stage){if(owner)clear();return;}
    if(!layout||layout.parent!==ui){
     if(owner)clear();
     for(var i:int=0;i<ui.numChildren;i++){
      var item:Object=ui.getChildAt(i);
      if(getQualifiedClassName(item)==LAYOUT){layout=item;break;}
     }
     if(!layout)return;
     util=utility(view);
     if(!util||!util.attrNames||util.attrNames.length<19){clear();return;}
     owner=view;owner.addEventListener(Event.REMOVED_FROM_STAGE,clear,false,0,true);
    }
    if(!layout.visible||!layout.dataProvider||!layout.dataProvider.length){clear();return;}
    refreshCards();
    var mid:Object=Object(ui).midContent;
    var nativeButton:DisplayObject=mid&&mid.visible?mid.totalBtn as DisplayObject:null;
    if(!nativeButton||!nativeButton.stage||!nativeButton.visible){remove(button);hide();return;}
    if(!button){
     button=new Sprite();button.name="FlashLiteReelDetails";button.buttonMode=true;button.mouseChildren=false;
     button.graphics.lineStyle(1,0xc8a568);button.graphics.beginFill(INK,.95);
     button.graphics.drawRoundRect(0,0,86,26,7);button.graphics.endFill();
     label(button,"加成明细",1,2,84,13,GOLD,"center",true);
     button.addEventListener(MouseEvent.CLICK,toggle);
    }
    if(button.parent!==ui)ui.addChild(button);
    var rect:Rectangle=nativeButton.getBounds(ui);
    var stage:Stage=ui.stage;
    var lo:Point=ui.globalToLocal(new Point(0,0)),hi:Point=ui.globalToLocal(new Point(stage.stageWidth,stage.stageHeight));
    button.x=Math.round(Math.min(hi.x-92,rect.right+15));
    button.y=Math.round(Math.max(lo.y+4,Math.min(hi.y-32,rect.y+(rect.height-26)/2)));
    if(popup)render();
   }catch(unavailable:*){clear();}
  }
  private static function refreshCards():void {
   var seen:Dictionary=new Dictionary(true),t:TextField;
   for each(var wrapper:Object in layout.layout.items){
    var card:Object=wrapper?wrapper.target:null;
    if(!card||!card.stage||!card.visible||getQualifiedClassName(card)!=CARD)continue;
    var item:Object=card.data;
    if(!item||card.itemId!=item.id)continue;
    // Stage 1 is empty. Preview the first upgrade's attribute for Lv1 and locked cards.
    var cfg:Object=util.getSecretRollItem(int(item.id),Math.max(2,int(item.lvl)));
    if(!cfg)continue;
    var titles:Array=[];
    for(var i:int=1;i<=19;i++){
     if(i!=6&&Number(cfg["attrValue"+i])>0)titles.push(util.attrNames[i-1]);
    }
    if(!titles.length)continue;
    var value:String=titles.join(" · ");
    t=cards[card];
    if(!t||t.parent!==card){
     remove(t);
     // Native card is 203×114. Keep the lock, Lv and name fields unobscured.
     t=label(card,value,101,10,91,13,GOLD,"center",true);
     t.background=true;t.backgroundColor=INK;t.name="FlashLiteReelAttribute";cards[card]=t;
    }else if(t.text!=value)t.text=value;
    seen[card]=true;
   }
   for(var old:Object in cards)if(!seen[old]){remove(cards[old]);delete cards[old];}
  }
  private static function sum(target:Array,cfg:Object):void {
   if(!cfg)throw new Error("missing attributes");
   for(var i:int=1;i<=19;i++){
    var n:Number=Number(cfg["attrValue"+i]);
    if(!isFinite(n))throw new Error("invalid attribute");
    target[i]=(target[i]||0)+n;
   }
  }
  private static function totals():Object {
   var a:Array=[],b:Array=[],count:int=0,seen:Object={};
   for each(var reel:Object in layout.dataProvider){
    if(!reel||!("unlock" in reel)||!reel.id||seen[reel.id])throw new Error("incomplete list");
    seen[reel.id]=true;
    if(reel.unlock!=1)continue;
    sum(a,util.getSecretRollItem(reel.id,reel.lvl));count++;
    if(!reel.fragmentList)throw new Error("missing fragments");
    for each(var f:Object in reel.fragmentList)sum(b,util.getSecretCanJuanItem(f.id,f.lvl));
   }
   var rows:Array=[];
   for(var i:int=1;i<=19;i++){
    var x:Number=Number(a[i]||0),y:Number=Number(b[i]||0);
    if(x||y)rows.push([util.attrNames[i-1],x,y,x+y]);
   }
   return {rows:rows,count:count};
  }
  private static function toggle(e:MouseEvent):void {
   e.stopPropagation();
   if(popup){hide();return;}
   if(!button||!button.stage||!owner)return;
   try{
    popup=new Sprite();popup.name="FlashLiteReelSummary";
    owner.content.addChild(popup);
    popup.stage.addEventListener(MouseEvent.MOUSE_DOWN,outside,true,0,true);
    render();
   }catch(error:*){hide();}
  }
  private static function render():void {
   var info:Object;
   try{info=totals();}catch(unavailable:*){info={count:0,rows:[],missing:true};}
   var rows:Array=info.rows,w:int=350,h:int=86+Math.max(1,rows.length)*21;
   var key:String=String(info.count)+"|"+String(info.missing)+"|"+rows.join("/");
   if(last!=key){
    last=key;
    while(popup.numChildren)popup.removeChildAt(0);
    popup.graphics.clear();popup.graphics.lineStyle(1,0xcca96e);
    popup.graphics.beginFill(INK,.98);popup.graphics.drawRoundRect(0,0,w,h,12);popup.graphics.endFill();
    popup.graphics.lineStyle();
    label(popup,info.missing?"秘卷加成":"已解锁秘卷  ·  "+info.count+" 卷",14,8,300,16,GOLD,"left",true);
    var close:Sprite=new Sprite();close.buttonMode=true;close.mouseChildren=false;
    close.graphics.beginFill(0xffffff,.01);close.graphics.drawRect(0,0,30,30);close.graphics.endFill();
    label(close,"×",0,1,30,18,GOLD,"center",true);close.x=w-36;close.y=4;
    close.addEventListener(MouseEvent.CLICK,hide);popup.addChild(close);
    var heads:Array=["属性","进阶","残篇","合计"],widths:Array=[97,77,77,75],x:int=12;
    for(var i:int=0;i<4;i++){
     label(popup,heads[i],x,37,widths[i],13,0xa9c1d4,i?"right":"left",true);
     x+=widths[i];
    }
    if(!rows.length)label(popup,info.missing?"资料未齐，请稍后查看":"当前等级尚无属性加成",12,62,w-24,13,0xe4e9ef,"center");
    for(var j:int=0;j<rows.length;j++){
     var top:int=61+j*21;x=12;
     if(!(j%2)){
      popup.graphics.beginFill(0xffffff,.055);popup.graphics.drawRect(9,top,w-18,21);popup.graphics.endFill();
     }
     for(i=0;i<4;i++){
      label(popup,String(rows[j][i]),x,top,widths[i],13,i==3?GOLD:0xe7edf3,i?"right":"left",i==3);
      x+=widths[i];
     }
    }
   }
   var st:Stage=popup.stage;
   var a:Point=popup.parent.globalToLocal(new Point(0,0)),b:Point=popup.parent.globalToLocal(new Point(st.stageWidth,st.stageHeight));
   var scale:Number=Math.max(.1,Math.min(1,(b.x-a.x-12)/w,(b.y-a.y-12)/h));
   popup.scaleX=popup.scaleY=scale;
   popup.x=Math.round((a.x+b.x-w*scale)/2);popup.y=Math.round((a.y+b.y-h*scale)/2);
  }
 }
}
