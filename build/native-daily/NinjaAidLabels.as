package flashlite.aid {
 import flash.display.DisplayObjectContainer;
 import flash.events.Event;
 import flash.filters.GlowFilter;
 import flash.text.TextField;
 import flash.text.TextFormat;
 import flash.utils.Dictionary;
 import flash.utils.getDefinitionByName;
 import flash.utils.setTimeout;
 import flash.utils.clearTimeout;

 public final class NinjaAidLabels {
  private static const states:Dictionary = new Dictionary(true);
  private static const cache:Object = {};
  private static const maxima:Object = {};
  private static const queue:Array = [];
  private static var busy:Boolean;

  public static function readConfig(rows:Object):void {
   try {
    for each (var row:Object in rows) {
     var id:int = int(String(row.id).substr(1, 3));
     var level:int = int(row.level);
     if (id > 0 && level > int(maxima[id])) maxima[id] = level;
    }
   } catch (error:Error) {}
  }

  public static function render(card:DisplayObjectContainer, data:Object):void {
   if (!card) return;
   try {
    var label:TextField = card.getChildByName("__flAidProgress") as TextField;
    if (!label) {
     label = new TextField();
     label.name = "__flAidProgress";
     label.x = 8;
     label.y = 4;
     label.width = 104;
     label.height = 34;
     label.multiline = true;
     label.mouseEnabled = false;
     label.selectable = false;
     label.defaultTextFormat = new TextFormat("_sans", 12, 0xFFF0AB, true);
     label.filters = [new GlowFilter(0x18202A, 1, 3, 3, 5)];
     card.addChild(label);
     card.addEventListener(Event.ADDED_TO_STAGE, attached, false, 0, true);
    }
    label.text = "";
    var previous:Object = states[card];
    delete states[card];
    if (!data || !data.unlockFlag || !data.propInfo) return;
    var level:int = int(data.propInfo.lvl);
    var key:String = String(data.ninjaId) + ":" + level;
    var state:Object = {card:card, label:label, data:data, maximum:int(maxima[data.ninjaId]), key:key};
    states[card] = state;
    if (data.propInfo.nodeList is Array && data.propInfo.nodeList.length)
     cache[key] = {info:data.propInfo, time:flash.utils.getTimer()};
    paint(state);
    var cached:Object = cache[key];
    if (card.stage && (!cached || (previous && previous.data !== data && flash.utils.getTimer() - cached.time > 15000)))
     enqueue(state);
   } catch (error:Error) {}
  }

  private static function paint(state:Object):void {
   var level:int = int(state.data.propInfo.lvl);
   var text:String = "等级 " + level + "/" + (state.maximum >= level && state.maximum > 0 ? state.maximum : "—");
   var saved:Object = cache[state.key];
   var detail:Object = saved ? saved.info : null;
   var nodes:Array = detail ? detail.nodeList as Array : null;
   if (nodes && nodes.length) {
    var active:int = 0;
    for each (var node:Object in nodes) if (node && node.lightenFlag) ++active;
    text += "\n节点 " + active + "/" + nodes.length;
   } else {
    text += "\n节点 —";
   }
   state.label.text = text;
  }

  private static function attached(event:Event):void {
   var state:Object = states[event.currentTarget];
   if (state && !cache[state.key]) enqueue(state);
  }

  public static function forget(card:DisplayObjectContainer):void {
   delete states[card];
   card.removeEventListener(Event.ADDED_TO_STAGE, attached);
   for (var i:int = queue.length - 1; i >= 0; --i)
    if (queue[i].card === card) queue.splice(i, 1);
  }

  private static function enqueue(state:Object):void {
   for (var i:int = 0; i < queue.length; i++) {
    if (queue[i].card !== state.card) continue;
    queue[i] = state;
    return;
   }
   queue.push(state);
   if (!busy) {
    busy = true;
    setTimeout(next, 150);
   }
  }

  private static function next():void {
   var state:Object;
   while (queue.length) {
    state = queue.shift();
    var current:Object = states[state.card];
    if (!current || current.key != state.key || !current.card.stage) continue;
    if (cache[current.key] && flash.utils.getTimer() - cache[current.key].time <= 15000) {
     paint(current);
     continue;
    }
    query(current);
    return;
   }
   busy = false;
  }

  private static function query(state:Object):void {
   var timeout:uint;
   var settled:Boolean;
   var cmd:Object;
   var finish:Function = function(event:Event = null):void {
    if (settled) return;
    settled = true;
    clearTimeout(timeout);
    if (cmd) {
     cmd.removeEventListener("finish", finish);
     cmd.removeEventListener("faild", finish);
    }
    try {
     if (event && event.type == "finish" && cmd.rsp) {
      for each (var row:Object in cmd.rsp.ninjaList) {
       if (row.ninjaId == state.data.ninjaId && row.propInfo && int(row.propInfo.lvl) == int(state.data.propInfo.lvl)
           && row.propInfo.nodeList is Array && row.propInfo.nodeList.length) {
        cache[state.key] = {info:row.propInfo, time:flash.utils.getTimer()};
        var current:Object = states[state.card];
        if (current && current.key == state.key && current.card.stage) paint(current);
        break;
       }
      }
     }
    } catch (error:Error) {}
    setTimeout(next, 150);
   };
   try {
    var type:Class = getDefinitionByName("ninjaAid.commands.QueryNinjaAidCommand") as Class;
    cmd = new type();
    cmd.ninjaId = state.data.ninjaId;
    cmd.addEventListener("finish", finish);
    cmd.addEventListener("faild", finish);
    timeout = setTimeout(finish, 6000);
    cmd.call();
   } catch (error:Error) {
    finish();
   }
  }
 }
}
