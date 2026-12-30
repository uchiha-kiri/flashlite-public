package com.tencent.morefun.naruto.plugin.battle.data {
    public class BattleData {
        public static const singleton:Object = {isSharedReplaying:false,fightType:73};
    }
}
package com.tencent.morefun.naruto.plugin.battle.data {
    public class UIData {
        public static var singleton:Object;
    }
}
package com.tencent.morefun.naruto.plugin.motion.manager {
    public class FightManagerCenter {
        public static var ninjaMgr:Object;
    }
}
package com.tencent.morefun.naruto.plugin.motion.data {
    public class PassiveEffectConfig {
        public static const buffEffectConfigXml:XML = <SkillInfos>
            <BuffEffectInfo id="40600275" name="宇智波斑[终焉之战]专属中性，提升10%忍术"/>
            <BuffEffectInfo id="40600927" name="大筒木因陀罗战栗专用，全技能提升10%（至多10层）"/>
        </SkillInfos>;
    }
}
package user.data {
    public class NinjaInfoConfig {
        public static function getNinjaCfgInfo(id:uint):Object { return {name:"角色 " + id}; }
    }
}
package def {
    public class ModelDef {
        public static const NINJA_SELF:String = "ninja";
    }
}
package base {
    public class ApplicationData {
        public static var singleton:Object;
    }
}
package skill.config {
    public class SkillConfig {
        public static var instance:Object;
    }
}
package com.tencent.morefun.framework.base {
    public class CommandEvent {
        public static const FINISH:String = "finish";
        public static const FAILD:String = "failed";
    }
}
package user.command {
    import flash.events.EventDispatcher;
    import flash.events.Event;

    public class GetOtherUserInfoCommand extends EventDispatcher {
        public static var ninjas:Array;
        public static var calls:int;
        public var data:Object;
        public function GetOtherUserInfoCommand(uin:uint,role:uint,server:uint,kind:int) {
            data = {uin:uin,serverId:server,roleId:role,ninjaInfos:ninjas};
        }
        public function call():void { ++calls; dispatchEvent(new Event("finish")); }
    }
}
package ninja.command {
    import flash.events.EventDispatcher;
    import flash.events.Event;
    import flash.utils.setTimeout;

    public class RequestNinjaPackageCommand extends EventDispatcher {
        public static var calls:int;
        public var ninjas:Array = [{id:101,sequence:0},{id:102,sequence:11}];
        public function call():void {
            ++calls;
            setTimeout(function():void { dispatchEvent(new Event("finish")); },30);
        }
    }
}
package ninja.command {
    import flash.events.EventDispatcher;
    import flash.events.Event;
    import flash.utils.setTimeout;

    public class RequestNinjaDetailCommand extends EventDispatcher {
        public static var requested:Array;
        public static var response:Array;
        public var ninjaInfos:Array;
        public function RequestNinjaDetailCommand(sequences:Array) { requested = sequences; }
        public function call():void {
            ninjaInfos = response;
            setTimeout(function():void { dispatchEvent(new Event("finish")); },30);
        }
    }
}
package com.tencent.morefun.naruto.plugin.motion.manager.ninja.view {
    public class AttributeChangedUI {
        public function add(change:Object):void {}
    }
}
package com.tencent.morefun.naruto.plugin.motion.manager.ninja {
    import com.tencent.morefun.naruto.plugin.motion.manager.ninja.view.AttributeChangedUI;
    public class Ninja {
        private var buffInfoList:Array = [];
        public var data:Object;
        public var shield:Object;
        public const attributeChangedUI:AttributeChangedUI = new AttributeChangedUI();

        public function Ninja(pos:int) { data = {pos:pos,speed:900+pos}; }
        public function getShiled():Object { return shield; }
        public function addBuff(buff:Object):void { buffInfoList.unshift(buff); }
        public function updateAttribute(change:Object):void {
            for each (var hint:Object in change.baseChangedInfoList) attributeChangedUI.add(hint);
        }
        public function closeBuff(buff:Object, config:Object):void {
            for each (var current:Object in buffInfoList) if (current.buffId == buff.buffId) current.overlay = buff.overlay;
        }
        public function removeBuff(buff:Object):void {
            buffInfoList = buffInfoList.filter(function(current:Object, i:int, list:Array):Boolean {
                return current.buffId != buff.buffId;
            });
        }
    }
}
package com.tencent.morefun.naruto.plugin.battle.messageConverter {
    import com.tencent.morefun.naruto.plugin.motion.manager.FightManagerCenter;
    public class SyncInfoActionConverter {
        public static function convertSyncInfoAction(action:Object):void {
            for each (var current:Object in action.syncInfoAction.ninja) {
                FightManagerCenter.ninjaMgr.getNinjaInfoByPos(current.pos).speed = current.speed;
            }
        }
    }
}
package com.tencent.morefun.naruto.plugin.battle.messageConverter {
    public class PropertyActionConverter {
        public static function convertPropertyChanged(action:Object):void {}
        public static function convertPropertyChangeds(actions:Array):void {}
    }
}


package com.tencent.morefun.naruto.plugin.motion.manager.ninja.data {
    public class NinjaInfo {
        public var pos:int;
        public var ninjaId:uint;
        public var speed:int;
        public var isCall:Boolean;
        public var isCopy:Boolean;
        public var playerId:int;
        public var teamId:int;
        public var skillList:Array = [];
        public function NinjaInfo(pos:int, ninjaId:uint, speed:int) {
            this.pos = pos;
            this.ninjaId = ninjaId;
            this.speed = speed;
        }
        public function clone():NinjaInfo {
            return new NinjaInfo(pos,ninjaId,speed);
        }
    }
}
package com.tencent.morefun.naruto.plugin.motion.player {
    public class TransformPlayer {
        public function playAction(action:Object, manager:Object, buffs:Object, skills:Object, scene:Object):void {
            manager(action.enterNinjaInfo.clone());
        }
    }
}
