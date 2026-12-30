package flashlite.replay {
 import flash.external.ExternalInterface;
 import flash.utils.ByteArray;
 import flash.utils.getDefinitionByName;
 import flash.utils.setTimeout;
 import flash.events.Event;
 import flash.system.Security;

 public final class ReplayCapture {
  private static const LIMIT:uint = 16 * 1024 * 1024;
  private static const HEX:String = "0123456789abcdef";
  // Count only actions the actor's own skill configuration classifies as a normal attack.
  private static var attacks:flash.utils.Dictionary = new flash.utils.Dictionary(true);
  private static var noted:flash.utils.Dictionary = new flash.utils.Dictionary(true);
  private static function roundNow():int {
   return int(getDefinitionByName("com.tencent.morefun.naruto.plugin.battle.data.BattleData")["singleton"].curRound);
  }
  public static function noteAction(action:Object,manager:Object):void {
   try {
    var hero:Object=action.activiteHero,unit:Object=manager.getNinjaByPos(hero.pos);
    if(!unit||!unit.data||hero.useSpecialSkill||!hero.skillId||noted[action])return;
    var cfg:Object=getDefinitionByName("skill.config.NinjaSkillConfig")["instance"].getNinjaSkillCfg(unit.data.ninjaId);
    if(!cfg||!cfg.normals||cfg.normals.indexOf(hero.skillId)<0)return;
    var round:int=roundNow(),record:Object=attacks[unit.data];
    noted[action]=true;
    if(!record||record.round!=round)attacks[unit.data]=record={round:round,count:0};
    ++record.count;
   } catch(ignored:*) {}
  }
  public static function normals(actor:Object):int {
   var record:Object=attacks[actor.data];
   return record&&record.round==roundNow()?record.count:0;
  }
  private static var keys:Class;
  private static var model:Object;
  private static var finished:Boolean;
  private static var last:ByteArray;
  private static var sequence:uint;
  private static const recent:Array = [];
  private static var recentBytes:uint;
  private static var held:ByteArray;
  private static var heldSequence:uint;
  private static var outgoing:Object;
  private static var sent:uint;
  private static var uploaded:uint;
  private static var uploadTimer:uint;
  private static const POST:String =
   "function(o,n,h){try{var k='__flReplayOutput';if(!o)window[k]=new Uint8Array(n);"+
   "var a=window[k];if(!a||a.length!==n||o+h.length/2>n)return false;"+
   "for(var i=0;i<h.length;i+=2)a[o+i/2]=parseInt(h.substr(i,2),16);"+
   "if(o+h.length/2===n){delete window[k];var q='__flReplayPost';window[q]=(window[q]||Promise.resolve()).then(function(){"+
   "return fetch('https://flashlite.invalid/__replay_capture_v1__',{method:'POST',mode:'no-cors',credentials:'omit',"+
   "headers:{'Content-Type':'text/plain'},body:a});}).catch(function(){});}"+
   "return true;}catch(e){return false;}}";

  public static function install():void {
   if (model) return;
   try {
    var app:Object = getDefinitionByName("base.ApplicationData")["singleton"];
    var battle:Object = app.getModel(getDefinitionByName("def.ModelDef")["BATTLE"]);
    if (!battle || !ExternalInterface.available) return;
    keys = getDefinitionByName("battle.def.BattleKeyDef") as Class;
    Security.allowDomain("game.huoying.qq.com");
    ExternalInterface.addCallback("__flashliteReplayCapture", request);
    battle.addEventListener(getDefinitionByName("com.tencent.morefun.naruto.model.event.ModelEvent")["UPDATE"], update);
    model = battle;
   } catch (error:Error) {}
  }

  private static function update(event:Event):void {
   try {
    var key:* = Object(event).key;
    if (key === keys["START"]) {finished = false; attacks=new flash.utils.Dictionary(true); noted=new flash.utils.Dictionary(true);}
    if (key === keys["FIGHT_OVER"]) finished = true;
    if (key !== keys["END"] || !finished) return;
    finished = false;
    var record:ByteArray = model.getSharedBattleData() as ByteArray;
    if (!record || record.length < 20 || record.length > LIMIT) return;
    var snapshot:ByteArray = new ByteArray();
    snapshot.writeBytes(record, 0, record.length);
    last = snapshot;
    ++sequence;
    if (!sequence) ++sequence;
    recent.push({id:sequence, data:snapshot});
    recentBytes += snapshot.length;
    while (recent.length > 8 || recentBytes > 2 * LIMIT) {
     recentBytes -= recent.shift().data.length;
    }
    scheduleUpload();
   } catch (error:Error) {}
  }

  private static function freeze(id:uint, data:ByteArray):String {
   heldSequence = id;
   held = data;
   return String(id) + " " + data.length;
  }

  private static function scheduleUpload():void {
   if (!uploadTimer) uploadTimer = setTimeout(upload, 20);
  }

  private static function upload():void {
   uploadTimer = 0;
   if (!outgoing) {
    for each (var item:Object in recent)
     if (item.id > uploaded) {outgoing = item;break;}
    sent = 0;
   }
   if (!outgoing) return;
   var record:ByteArray = outgoing.data;
   try {
    var part:String = toHex(record, sent);
    if (ExternalInterface.call(POST, sent, record.length, part) === true) {
     sent += part.length / 2;
     if (sent < record.length) {scheduleUpload();return;}
    }
   } catch (error:Error) {}
   uploaded = outgoing.id;
   outgoing = null;
   scheduleUpload();
  }

  private static function toHex(record:ByteArray, value:uint):String {
   var end:uint = Math.min(record.length, value + 8192);
   var parts:Array = [];
   for (var i:uint = value; i < end; ++i) {
    var b:uint = record[i];
    parts.push(HEX.charAt(b >>> 4) + HEX.charAt(b & 15));
   }
   return parts.join("");
  }

  private static function request(action:String, argument:String = ""):String {
   var value:uint;
   if (action == "probe") return last ? freeze(sequence, last) : "";
   if (action == "next") {
    value = uint(argument);
    for each (var item:Object in recent)
     if (item.id > value) return freeze(item.id, item.data);
    return "";
   }
   if (action == "release") {
    if (uint(argument) == heldSequence) held = null;
    return "ok";
   }
   if (action != "chunk" || !held) return "";
   var separator:int = argument.indexOf(":");
   if (separator < 1 || uint(argument.substring(0, separator)) != heldSequence) return "";
   value = uint(argument.substring(separator + 1));
   if (value >= held.length) return "";
   return toHex(held, value);
  }
 }
}
