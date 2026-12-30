package flashlite.exchange {
 import flash.display.DisplayObject;
 import flash.display.DisplayObjectContainer;
 import flash.events.Event;
 import flash.events.TimerEvent;
 import flash.text.TextField;
 import flash.text.TextFieldAutoSize;
 import flash.text.TextFormat;
 import flash.utils.Dictionary;
 import flash.utils.Timer;
 import flash.utils.getDefinitionByName;
 import flash.utils.getQualifiedClassName;

 public final class ExchangeInventory {
  public static var onDetail:Function;
  public static function rememberTooltip(tip:Object, item:Object):void {
   try { if(onDetail != null) onDetail(tip, item); } catch (ignore:*) {}
  }
  private static const states:Dictionary = new Dictionary(true);
  private static const active:Dictionary = new Dictionary(true);
  private static const nativeCounts:Dictionary = new Dictionary(true);
  private static const timer:Timer = new Timer(700);
  private static const labelName:String = "__flExchangeInventory";

  public static function bind(icon:DisplayObjectContainer, data:Object):void {
   try { bindId(icon, data ? uint(data.id) : 0); } catch (error:Error) { clear(icon); }
  }

  public static function bindId(icon:DisplayObjectContainer, id:uint):void {
   clear(icon);
   if (!id) return;
   if (icon.stage) {
    if (isExchange(icon)) start(icon, id);
   } else {
    states[icon] = id;
    icon.addEventListener(Event.ADDED_TO_STAGE, attached, false, 0, true);
   }
  }

  private static function isExchange(icon:DisplayObjectContainer):Boolean {
   var exchange:Boolean = false;
   for (var parent:DisplayObject = icon.parent; parent; parent = parent.parent) {
    var type:String = getQualifiedClassName(parent);
    var separator:int = type.lastIndexOf("::");
    var name:String = separator >= 0 ? type.substr(separator + 2) : type;
    if (name == "BlackMarketStoreItem" || name == "XingJiaoStoreItem")
     return false; // These cards already show the game's owned count.
    if (name == "StoreItem") {
     nativeCounts[icon] = findOwnText(parent as DisplayObjectContainer, 4);
     exchange = true;
    }
    if (/^(StockItemRender|ShopItemRender[12]|ExchangeItemInfoRender)$/.test(name) ||
        /^(VarietyShop|BetShop)/.test(name) ||
        /(Exchange|Redeem|DuiHuan).*(View|Panel|Render|Item|Box|Window)$/i.test(name)) exchange = true;
   }
   return exchange;
  }

  private static function findOwnText(root:DisplayObjectContainer, depth:int):TextField {
   if (!root || !depth) return null;
   var field:TextField = root.getChildByName("ownNumText") as TextField;
   if (field) return field;
   for (var index:int = 0; index < root.numChildren; index++) {
    field = findOwnText(root.getChildAt(index) as DisplayObjectContainer, depth - 1);
    if (field) return field;
   }
   return null;
  }

  private static function attached(event:Event):void {
   var icon:DisplayObjectContainer = event.currentTarget as DisplayObjectContainer;
   if (icon && states[icon] && isExchange(icon)) start(icon, uint(states[icon]));
  }

  private static function start(icon:DisplayObjectContainer, id:uint):void {
   states[icon] = id;
   active[icon] = true;
   icon.addEventListener(Event.REMOVED_FROM_STAGE, detached, false, 0, true);
   icon.addEventListener(Event.ADDED_TO_STAGE, attached, false, 0, true);
   if (!timer.hasEventListener(TimerEvent.TIMER)) timer.addEventListener(TimerEvent.TIMER, refresh);
   if (!timer.running) timer.start();
   paint(icon, id);
  }

  private static function detached(event:Event):void {
   delete active[event.currentTarget];
   stopIfIdle();
  }

  public static function clear(icon:DisplayObjectContainer):void {
   delete states[icon];
   delete nativeCounts[icon];
   if (active[icon]) {
    delete active[icon];
    stopIfIdle();
   }
   icon.removeEventListener(Event.ADDED_TO_STAGE, attached);
   icon.removeEventListener(Event.REMOVED_FROM_STAGE, detached);
   var label:DisplayObject = icon.getChildByName(labelName);
   if (label) icon.removeChild(label);
  }

  private static function stopIfIdle():void {
   for (var icon:Object in active) return;
   timer.stop();
  }

  private static function refresh(event:TimerEvent):void {
   for (var key:Object in active) {
    var icon:DisplayObjectContainer = key as DisplayObjectContainer;
    if (!icon || !icon.stage) delete active[key];
    else paint(icon, uint(states[key]));
   }
   stopIfIdle();
  }

  private static function paint(icon:DisplayObjectContainer, id:uint):void {
   var existing:TextField = nativeCounts[icon] as TextField;
   var label:TextField = icon.getChildByName(labelName) as TextField;
   if (existing && existing.visible && existing.text.indexOf("已拥有") >= 0) {
    if (label) label.visible = false;
    return;
   }
   var count:Number = NaN;
   try {
    var bag:Class = getDefinitionByName("bag.utils.BagUtils") as Class;
    if (bag && bag["model"]) count = Number(bag["model"].getTotalItemNumById(id));
   } catch (error:Error) {}
   if (!label) {
    label = new TextField();
    label.name = labelName;
    label.mouseEnabled = false;
    label.selectable = false;
    label.autoSize = TextFieldAutoSize.LEFT;
    label.background = true;
    label.backgroundColor = 0x142430;
    label.defaultTextFormat = new TextFormat("_sans", 11, 0xAAE8AF, true);
    icon.addChild(label);
   }
   label.visible = true;
   var text:String = "有 " + (isFinite(count) && count >= 0 ? String(Math.floor(count)) : "—");
   if (label.text == text) return;
   label.text = text;
   label.scaleX = 1;
   var width:Number = icon.width;
   if (width > 0 && label.width > width) label.scaleX = width / label.width;
  }
 }
}
