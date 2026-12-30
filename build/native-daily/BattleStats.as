package flashlite.battle {
    import flash.display.Bitmap;
    import flash.display.BitmapData;
    import flash.display.DisplayObject;
    import flash.display.Sprite;
    import flash.events.Event;
    import flash.events.MouseEvent;
    import flash.events.TimerEvent;
    import flash.external.ExternalInterface;
    import flash.geom.Matrix;
    import flash.geom.Rectangle;
    import flash.text.TextField;
    import flash.text.TextFormat;
    import flash.utils.Dictionary;
    import flash.utils.getDefinitionByName;
    import flash.utils.Timer;

    public final class BattleStats {
        private static const BATTLE:String = "com.tencent.morefun.naruto.plugin.battle.data.";
        private static const MANAGER:String = "com.tencent.morefun.naruto.plugin.motion.manager.FightManagerCenter";
        private static const IMAGE:String = "com.tencent.morefun.naruto.plugin.exui.base.Image";
        private static const COMMAND_EVENT:String = "com.tencent.morefun.framework.base.CommandEvent";
        private static const RAMPAGE_STATS:Object = {pattern:/成长自身(\d+(?:\.\d+)?)%的忍术及(\d+(?:\.\d+)?)%的抗性/, stats:[6,7]};
        private static const HIT_ATTACK:Object = {pattern:/造成伤害(?:时|将)?提升自身(\d+(?:\.\d+)?)%的?攻击/, stats:[4]};
        private static const HIT_DEFENCE:Object = {pattern:/受到攻击时将提升自身(\d+(?:\.\d+)?)%的防御（永久提升）/, stats:[5]};

        // Each trigger is attached to the actor receiving the attribute packet.
        private static const EVENT_RULES:Array = [
            {id:40600930, keyword:745, name:"暴走+2", lasting:true, changes:[RAMPAGE_STATS]},
            {id:40600925, keyword:757, name:"暴走Y", lasting:true, changes:[RAMPAGE_STATS]},
            {id:40620130, skill:21206066, name:"神威·虚空转移", lasting:true, changes:[HIT_ATTACK]},
            {id:40600137, keyword:154, name:"神威·虚空转移", lasting:true, changes:[HIT_ATTACK]},
            {id:40600016, keyword:185, name:"暴走受击成长", lasting:true, changes:[HIT_DEFENCE]},
            {id:40620016, keyword:186, name:"暴走受击成长", lasting:true, changes:[HIT_DEFENCE]},
            {id:40630016, keyword:187, name:"暴走受击成长", lasting:true, changes:[HIT_DEFENCE]},
            {id:21411824, skill:21411824, passive:true, name:"剑跃炎成长", lasting:true, changes:[
                {pattern:/每次造成伤害及受到攻击时，提升自身(\d+(?:\.\d+)?)%的攻击及忍术/, stats:[4,6], shared:true}
            ]},
            {id:40600289, keyword:287, name:"黑炎", lasting:false, changes:[
                {pattern:/造成伤害时将减少自身(\d+(?:\.\d+)?)%的体术及忍术/, stats:[4,6], shared:true, sign:-1},
                {pattern:/受到伤害时将减少自身(\d+(?:\.\d+)?)%的防御及抗性/, stats:[5,7], shared:true, sign:-1}
            ]}
        ];

        private static const RAMPAGE_SPEED:Object = {stat:"速度", pattern:/角色速度提升(\d+(?:\.\d+)?)%/, unit:"%"};
        private static const RAMPAGE_CHASE:Object = {stat:"追打次数", pattern:/每项追打的回合触发次数增加(\d+)次/, unit:"次"};
        private static const RECIPIENT_RULES:Object = {
            40600016:{keyword:185, name:"暴走", changes:[RAMPAGE_SPEED,RAMPAGE_CHASE]},
            40620016:{keyword:186, name:"1级暴走", changes:[RAMPAGE_SPEED,RAMPAGE_CHASE]},
            40630016:{keyword:187, name:"2级暴走", changes:[RAMPAGE_SPEED,RAMPAGE_CHASE]},
            40640016:{keyword:188, name:"2级暴走Y", changes:[RAMPAGE_SPEED,
                {stat:"受击减伤", pattern:/受到攻击时将减免(\d+(?:\.\d+)?)%的伤害/, unit:"%"}]}
        };
        private static const GROWTH_CURVES:Array = /* REPLAY_GROWTH_CURVES */ [];
        private static const CHANGES:Object = {3:"先攻",4:"攻击",5:"防御",6:"忍术",7:"抗性",8:"暴击"};
        // Buff IDs and skill variants come from SkillInfos.xml. The percentages
        // must agree across the corresponding descriptions in the live client.
        private static const RESISTANCE_DROP:RegExp = /降低(?:目标|受击者|敌方阵营至多\d+名男性敌人)?(\d+(?:\.\d+)?)%的(?:防御[和与])?抗性/;
        private static const MODIFIERS:Array = [
            {buffs:[40600145], stats:["速度"], skills:[21002265,21202265,21302265,21402265,21203325,21303325,21403325],
             pattern:/提升(?:己方小队|自身)(\d+(?:\.\d+)?)%的速度[(]至多(?:提升至(\d+(?:\.\d+)?)%|叠加(\d+)层)[)]/, sign:"+", capped:true},
            {buffs:[40400095,40400094], stats:["攻击","忍术"], skills:[28001003,28001104],
             pattern:/提升全小队(\d+(?:\.\d+)?)%的攻击和忍术/, sign:"+"},
            {buffs:[40600797], stats:["攻击"], skills:[21001955,21001957,21001959],
             pattern:/提升己方小队(\d+(?:\.\d+)?)%的攻击/, sign:"+"},
            {buffs:[40021009], stats:["攻击"], skills:[21009017,21209017,21309017,21309018],
             pattern:/降低(\d+(?:\.\d+)?)%的攻击/, sign:"-", layered:true},
            // This passive's active buff gives a ninjutsu hint on each recorded layer.
            // The value is in BuffEffect.xml because several attacks can trigger it.
            {buffs:[40600275], stats:["忍术"], effectName:/提升(\d+(?:\.\d+)?)%忍术$/, sign:"+", layered:true},
            {buffs:[40400269], stats:["防御"], skills:[21014001,21014002,21014003,21214001,21214002,21214003,
                 21314001,21314002,21314003,21013904,21010635,21013808,21000297,21511715,21711715],
             pattern:/降低(?:目标|敌方阵营至多\d+名男性敌人)?(\d+(?:\.\d+)?)%的防御(?:[和与]抗性)?[(]可叠加[)]/, sign:"-", layered:true},
            {buffs:[40400212], stats:["抗性"], skills:[21201275,21014508,21014001,21014002,21014003,21214001,21214002,
                 21214003,21314001,21314002,21314003,21010635,21013808,21512144,21511715,21711715],
             pattern:RESISTANCE_DROP, sign:"-", layered:true},
            {buffs:[40400254], stats:["抗性"], skills:[21214508,21314508,21414001,21414002,21414003],
             pattern:RESISTANCE_DROP, sign:"-", layered:true},
            {buffs:[40620296], stats:["速度"], skills:[21314508],
             pattern:/压制目标速度为面板属性的(\d+(?:\.\d+)?)%/, lockName:"须佐能乎"},
            {buffs:[40620385], stats:["抗性"], keyword:111,
             pattern:/衰弱[：:].*?抗性属性将被压制到只有面板数值的(\d+(?:\.\d+)?)%/, lockName:"衰弱"},
            {buffs:[40600256], stats:["抗性"], keyword:219,
             pattern:/抗性属性将被压制到只有面板数值的(\d+(?:\.\d+)?)%/, lockName:"电伤"},
            {buffs:[40030040,40030040], stats:["防御","抗性"], keyword:148,
             pattern:/防御及抗性将降低(\d+(?:\.\d+)?)%/, sign:"-"},
            {buffs:[40600927], stats:["技能伤害"], effectName:/全技能提升(\d+(?:\.\d+)?)%[(（]至多(\d+)层[)）]$/,
             sign:"+", layered:true, stackLimit:true},
            {buffs:[40600146], stats:["抗性"], skills:[21411202,21411203,21209641,21209642,21209643,21002261,21002262,
                 21002263,21214504,21314504,21514504,21614504,21714504,21814504,21308524],
             pattern:RESISTANCE_DROP, sign:"-", layered:true},
            {buffs:[40600677], stats:["抗性"], skills:[21202261,21202262,21202263,21302261,21302262,21302263],
             pattern:RESISTANCE_DROP, sign:"-", layered:true}
        ];
        private static const MODIFIER_STATS:Array = ["生命","速度","先攻","攻击","防御","忍术","抗性","暴击","暴伤","连击","控制","技能伤害","受击减伤","追打次数"];
        private static const PROPERTY_FIELDS:Array = ["bodyAttack", "bodyDefense", "ninjaAttack", "ninjaDefense", "speed"];
        private static const PROPERTY_TERMS:Array = ["Percent", "Constant", "Rate"];
        private static const LABELS:Array = ["生命", "攻击", "防御", "忍术", "抗性", "先攻", "暴击", "暴伤", "连击", "控制"];
        private static const FIELDS:Array = ["lifeMax", "attack", "defence", "ninjutsu", "resistance", "firstAttack", "critAttack", "critHarm", "continuousAttack", "control"];
        private static var active:BattleStats;
        private static var propertyEvents:uint;

        private var view:Sprite;
        private var panels:Array;
        private const timer:Timer = new Timer(200);
        private const profiles:Object = {};
        private const hints:Object = {};
        private const own:Object = {details:{}, attempted:false, packageRead:false};
        private var last:Number = 0;
        private var ownerKey:String;
        private var uiClass:Class;
        private var battleMode:int;
        private var calibrationTargets:Object;
        private var managerClass:Class;
        private var configClass:Class;
        private var border:BitmapData;
        private var borderChecked:Boolean;
        private var space:int = -1;
        private var updateFailed:Boolean;
        private var attributeEvents:uint;
        private var directionEvents:uint;
        private var hpChanges:uint;
        private var speedChanges:uint;
        private var buffSamples:uint;
        private var modifierChanges:uint;
        private var buffChanges:uint;
        private var shieldChanges:uint;
        private var hintSamples:uint;
        private const seenHints:Object = {};
        private const modifierRules:Object = {};
        private const eventRules:Object = {};
        private const recipientRules:Object = {};
        private const namedModifiers:Object = {};
        private var effectNames:Object;
        private const actorStates:Dictionary = new Dictionary(true);
        private const transformed:Dictionary = new Dictionary(true);
        private const seenChanges:Dictionary = new Dictionary(true);
        private var effectEventSamples:uint;

        public static function attach(view:Sprite):void {
            if (!view.stage || (active && active.view === view)) return;
            try {
                if (definition(BATTLE + "BattleData").singleton.isSharedReplaying) return;
                if (active) active.close();
                var panel:BattleStats = new BattleStats(view);
                active = panel;
                panel.update();
            } catch (error:Error) {
                log("attach_failed " + error.errorID);
                if (active && active.view === view) active.close();
            }
        }

        public static function detach(view:Sprite):void {
            if (active && active.view === view) active.close();
        }

        public static function note(source:Object, change:Object):void {
            const panel:BattleStats = active;
            if (!panel || !change) return;
            ++panel.attributeEvents;
            if (!CHANGES[change.type] || change.value == 0) return;
            const sample:String = change.type + ":" + change.value;
            if (panel.hintSamples < 24 && !panel.seenHints[sample]) {
                panel.seenHints[sample] = true;
                ++panel.hintSamples;
                log("attribute_hint type=" + int(change.type) + " raw=" + int(change.value));
            }
            try {
                for each (var ninja:Object in panel.managerClass.ninjaMgr.getNinjaMap()) {
                    if (ninja.attributeChangedUI === source && ninja.data) {
                        panel.hints[ninja.data.pos] = {ninja:ninja.data, text:CHANGES[change.type] + (change.value > 0 ? " ↑" : " ↓")};
                        if (panel.directionEvents++ == 0) log("first_direction_event");
                        return;
                    }
                }
            } catch(error:Error) {}
        }

        public static function noteBuff(ninja:Object, buff:Object):void {
            const panel:BattleStats = active;
            if (!panel || !buff) return;
            try {
                // Type 4 refreshes the state by removing and re-adding it in the same call.
                if (buff.type == 2 && buff.buffId == 40600289 || buff.type == 5 && buff.oldBuffId == 40600289) {
                    const state:Object = panel.actorState(ninja);
                    delete state.effects["40600289:0"];
                    delete state.effects["40600289:1"];
                }
                if (panel.buffSamples >= 48) return;
                for each (var modifier:Object in MODIFIERS) {
                    if (modifier.buffs.indexOf(buff.buffId) < 0) continue;
                    ++panel.buffSamples;
                    log("skill_buff pos=" + buff.pos + " id=" + buff.buffId + " action=" + buff.type +
                        " layers=" + buff.overlay + " order=" + (ninja.data ? ninja.data.speed : 0));
                    return;
                }
            } catch(error:Error) {}
        }

        public static function noteTransform(action:Object):void {
            const panel:BattleStats = active;
            if (!panel || !action) return;
            try {
                const next:Object = action.enterNinjaInfo;
                const previous:Object = next ? panel.managerClass.ninjaMgr.getNinjaByPos(next.pos) : null;
                if (!previous || !previous.data || previous.data.playerId != next.playerId ||
                    previous.data.teamId != next.teamId || previous.data.isCall || previous.data.isCopy ||
                    next.isCall || next.isCopy) return;
                // Only the official transform action can transfer identity. An unrelated unit may reuse a slot.
                panel.transformed[next] = panel.actorState(previous);
            } catch(error:Error) {}
        }

        public static function noteClonedNinja(copy:Object, source:Object):void {
            const panel:BattleStats = active;
            if (panel && panel.transformed[source]) panel.transformed[copy] = panel.transformed[source];
        }

        private function actorState(ninja:Object):Object {
            const data:Object = ninja.data;
            var state:Object = actorStates[ninja];
            if (state && state.data === data) return state;
            const previous:Object = data ? transformed[data] : null;
            const rootId:uint = previous ? previous.rootId : data ? data.ninjaId : 0;
            state = {data:data, rootId:rootId, effects:previous ? previous.effects : {}};
            if (previous) delete transformed[data];
            actorStates[ninja] = state;
            return state;
        }

        public static function noteAttributeChange(ninja:Object, change:Object):void {
            const panel:BattleStats = active;
            if (!panel || !change || panel.seenChanges[change]) return;
            try {
                const data:Object = ninja.data;
                const parts:Array = change.baseChangedInfoList as Array;
                if (!data || change.pos != data.pos || !parts || !parts.length) return;
                const quantities:Object = {};
                for each (var part:Object in parts) {
                    if (!part || !CHANGES[part.type] || !part.value) continue;
                    const token:String = part.type + ":" + part.value;
                    quantities[token] = int(quantities[token]) + 1;
                }
                const buffs:Array = ninja.__flBattleBuffs()[0] as Array;
                const equipped:Array = "skillList" in data ? data.skillList as Array : null;
                const matches:Array = [];
                const claims:Object = {};
                for each (var rule:Object in EVENT_RULES) {
                    if (rule.passive ? !equipped || equipped.indexOf(rule.skill) < 0 : !hasBuff(buffs,int(rule.id)))
                        continue;
                    const entries:Array = panel.readEventRule(rule);
                    for (var i:int = 0; entries && i < entries.length; ++i) {
                        const candidate:Object = entries[i];
                        if (!candidate || !candidate.tokens.every(function(token:String, index:int, source:Array):Boolean {
                            return quantities[token] > 0;
                        })) continue;
                        for each (var used:String in candidate.tokens)
                            claims[used] = int(claims[used]) + 1;
                        matches.push({rule:rule, candidate:candidate, index:i});
                    }
                }
                // A packet can contain several independent deltas. When two
                // rules want the same entry, leave attribution ambiguous.
                for each (var match:Object in matches) {
                    if (!match.candidate.tokens.every(function(token:String, index:int, source:Array):Boolean {
                        return claims[token] <= quantities[token];
                    })) continue;
                    panel.seenChanges[change] = true;
                    const state:Object = panel.actorState(ninja);
                    const key:String = match.rule.id + ":" + match.index;
                    var item:Object = state.effects[key];
                    if (!item) state.effects[key] = item = {
                        name:match.rule.name, detail:match.candidate.detail, lasting:match.rule.lasting,
                        offense:match.candidate.offense, id:match.rule.id, signature:match.candidate.signature, count:0
                    };
                    ++item.count;
                    if (panel.effectEventSamples++ < 128)
                        log("attribute_proc pos=" + data.pos + " buff=" + item.id +
                            " count=" + item.count + " values=" + item.signature);
                }
            } catch(error:Error) {}
        }

        private static function hasBuff(buffs:Array, id:int):Boolean {
            for each (var buff:Object in buffs) {
                if (buff && buff.buffId == id && buff.overlay > 0) return true;
            }
            return false;
        }

        private function readEventRule(rule:Object):Array {
            if (rule.id in eventRules) return eventRules[rule.id] as Array;
            const source:Object = rule.keyword ? skillKeyword(int(rule.keyword)) : readSkill(int(rule.skill));
            if (!source || !source.desc) return null;
            const desc:String = cleanSkillText(String(source.desc));
            const rules:Array = [];
            for each (var term:Object in rule.changes) {
                const fields:Array = term.pattern.exec(desc);
                if (!fields) {
                    rules.push(null);
                    continue;
                }
                const tokens:Array = [];
                const details:Array = [];
                var offense:Boolean = false;
                for (var i:int = 0; i < term.stats.length; ++i) {
                    const stat:int = term.stats[i];
                    const number:Number = Number(fields[term.shared ? 1 : i+1]) * (term.sign || 1);
                    if (!number || !isFinite(number)) break;
                    tokens.push(stat + ":" + number);
                    details.push(CHANGES[stat] + " " + (number > 0 ? "+" : "") + number + "%");
                    offense = offense || stat == 4 || stat == 6;
                }
                if (tokens.length == term.stats.length) {
                    tokens.sort();
                    rules.push({tokens:tokens, signature:tokens.join(","), detail:details.join("、"), offense:offense});
                } else {
                    rules.push(null);
                }
            }
            eventRules[rule.id] = rules;
            return rules;
        }

        private static function readSkill(id:int):Object {
            const config:Object = definition("skill.config.SkillConfig").instance;
            return config ? config.getSkill(id) : null;
        }

        public static function noteSpeedSync(action:Object):void {
            const panel:BattleStats = active;
            if (!panel || !action || !action.hasSyncInfoAction) return;
            try {
                const manager:Object = panel.managerClass.ninjaMgr;
                if (!manager) return;
                for each (var synced:Object in action.syncInfoAction.ninja) {
                    const before:Object = manager.getNinjaInfoByPos(synced.pos);
                    if (!before || before.speed === synced.speed) continue;
                    if (panel.speedChanges++ < 36) log("speed_sync pos=" + synced.pos +
                        " before=" + before.speed + " after=" + synced.speed);
                }
            } catch(error:Error) {}
        }

        public static function notePropertyRound(actions:Array):void {
            for each (var action:Object in actions) recordProperty(action, "round");
        }

        public static function notePropertyAction(action:Object):void {
            recordProperty(action, "action");
        }

        private static function recordProperty(action:Object, source:String):void {
            if (!action || propertyEvents >= 96) return;
            try {
                const battle:Object = definition(BATTLE + "BattleData").singleton;
                if (battle && battle.isSharedReplaying) return;
                for each (var change:Object in action.propertyChange) {
                    if (propertyEvents >= 96) break;
                    if (!change) continue;
                    const wrapped:Boolean = "arg" in change;
                    const arg:Object = wrapped ? change.arg : change;
                    if (!arg) continue;
                    const values:Array = [];
                    for each (var stat:String in PROPERTY_FIELDS) {
                        for each (var term:String in PROPERTY_TERMS) {
                            const field:String = stat + term;
                            const present:String = "has" + field.charAt(0).toUpperCase() + field.substr(1);
                            if (present in arg && arg[present]) values.push(field + "=" + int(arg[field]));
                        }
                    }
                    if (!values.length) continue;
                    ++propertyEvents;
                    const side:String = wrapped && change.hasSide ? String(int(change.side)) : "absent";
                    log("fight_property source=" + source + " type=" + (battle ? int(battle.fightType) : 0) +
                        " side=" + side + " " + values.join(" "));
                }
            } catch (error:Error) {}
        }

        public function BattleStats(host:Sprite) {
            view = host;
            uiClass = definition(BATTLE + "UIData");
            battleMode = int(definition(BATTLE + "BattleData").singleton.fightType);
            managerClass = definition(MANAGER);
            configClass = definition("user.data.NinjaInfoConfig");
            panels = [makePanel("己方小队"), makePanel("敌方小队")];
            for each (var panel:Object in panels) view.stage.addChild(panel.root);
            view.addEventListener(Event.REMOVED_FROM_STAGE, removed);
            timer.addEventListener(TimerEvent.TIMER, update);
            timer.start();
        }

        private static function definition(name:String):Class { return getDefinitionByName(name) as Class; }

        private function removed(event:Event):void { close(); }

        private function close():void {
            timer.stop();
            log("live_updates hp=" + hpChanges + " speed=" + speedChanges + " buffs=" + buffChanges +
                " shield=" + shieldChanges + " direction=" + directionEvents + " attribute_events=" + attributeEvents +
                " modifier_changes=" + modifierChanges + " fight_properties=" + propertyEvents);
            propertyEvents = 0;
            timer.removeEventListener(TimerEvent.TIMER, update);
            view.removeEventListener(Event.REMOVED_FROM_STAGE, removed);
            stopRequest(own);
            for each (var profile:Object in profiles) stopRequest(profile);
            for each (var panel:Object in panels) {
                clearPortraits(panel);
                if (panel.root.parent) panel.root.parent.removeChild(panel.root);
            }
            if (border) border.dispose();
            if (active === this) active = null;
        }

        private function update(event:TimerEvent = null):void {
            const now:Number = new Date().time;
            if (now - last < 240 || !view.stage) return;
            last = now;
            try {
                const margin:int = (view.stage.stageWidth - 1300) / 2;
                const width:int = Math.min(236, margin - 22);
                const fits:Boolean = width >= 164;
                if (space != int(fits)) {
                    space = int(fits);
                    log((fits ? "layout_visible " : "layout_narrow ") + view.stage.stageWidth + "x" + view.stage.stageHeight);
                }
                for each (var panel:Object in panels) panel.root.visible = fits;
                if (!fits) return;
                const ui:Object = uiClass.singleton;
                if (!ui || !ui.self || !managerClass.ninjaMgr) return;
                ownerKey = key(ui.self);
                expireRequest(own, now);
                for each (var profile:Object in profiles) expireRequest(profile, now);
                const inset:int = (margin - width) / 2;
                const top:int = Math.max(12, (view.stage.stageHeight - 825) / 2 + 15);
                render(panels[0], ui.ours, ui.theirs, width, inset, top);
                render(panels[1], ui.theirs, ui.ours, width, view.stage.stageWidth - inset - width, top);
                updateFailed = false;
            } catch (error:Error) {
                if (!updateFailed) log("update_failed " + error.errorID);
                updateFailed = true;
            }
        }

        private function render(panel:Object, players:Array, opponents:Array, width:int, x:int, y:int):void {
            try {
                calibrationTargets = {};
                for each (var player:Object in opponents) {
                    for each (var target:Object in player.ninjas) calibrationTargets[target.id] = true;
                }
                updatePanel(panel, roster(players), width, x, y);
                panel.failed = false;
            } catch (error:Error) {
                if (!panel.failed) log("panel_failed " + error.errorID);
                panel.failed = true;
                put(panel.message, "属性面板暂不可用");
            }
        }

        private static function log(message:String):void {
            try {
                if (ExternalInterface.available) ExternalInterface.call("console.log", "FLASHLITE_BATTLE_STATS " + message);
            } catch (error:Error) {}
        }

        private function roster(players:Array):Array {
            var result:Array = [];
            for each (var player:Object in players) {
                for each (var member:Object in player.ninjas) {
                    const actor:Object = managerClass.ninjaMgr.getNinjaByPos(member.pos);
                    var current:Object = actor ? actor.data : null;
                    if (member.isPetNinja || (current && (current.isCall || current.isCopy))) continue;
                    const state:Object = actor && current ? actorState(actor) : null;
                    const trainingId:uint = state && state.rootId ? state.rootId : member.id;
                    const name:String = member.name || ninjaName(member.id);
                    result.push({player:player, member:member, actor:actor, current:current, name:name,
                                 trainingId:trainingId, id:key(player) + "/" + member.pos + "/" + trainingId});
                }
            }
            return result;
        }

        private static function key(player:Object):String { return player.uin + ":" + player.serId + ":" + player.roleId; }

        private function ninjaName(id:uint):String {
            try {
                const cfg:Object = configClass.getNinjaCfgInfo(id);
                if (cfg) return String(cfg.name) + (cfg.title || "");
            } catch(error:Error) {}
            return "忍者 " + id;
        }

        private function makePanel(title:String):Object {
            var root:Sprite = new Sprite();
            root.name = title;
            root.mouseEnabled = false;
            var panel:Object = {root:root, title:text(root, title, 16, 0xF2DFB5, true),
                                portraits:new Sprite(), images:[], cells:[], selected:null,
                                name:text(root, "", 14, 0xFCF6E9, true),
                                hp:text(root, "", 13, 0xE6E1D7), speed:text(root, "", 13, 0xE6E1D7),
                                shield:text(root, "", 13, 0xE6E1D7), effects:text(root, "", 12, 0xE4C896),
                                hint:text(root, "", 13, 0xD2BE9F),
                                verifiedEffect:text(root, "", 12, 0xE4C896),
                                tag:text(root, "场外养成", 12, 0xB8AB93, true), labels:[], values:[],
                                message:text(root, "", 12, 0xB8AB93), load:new Sprite(), showProfile:false};
            root.addChild(panel.portraits);
            panel.portraits.name = "portraits";
            panel.portraits.mouseEnabled = false;
            panel.effects.multiline = panel.effects.wordWrap = true;
            panel.verifiedEffect.multiline = panel.verifiedEffect.wordWrap = true;
            panel.verifiedEffect.name = "skillModifiers";
            panel.load.buttonMode = true;
            panel.load.mouseChildren = false;
            panel.load.name = "loadProfile";
            root.addChild(panel.load);
            panel.loadLabel = text(panel.load, "查看养成", 12, 0xE5C287, true);
            panel.load.graphics.beginFill(0x332B20);
            panel.load.graphics.drawRoundRect(0,0,64,23,6,6);
            panel.load.graphics.endFill();
            panel.load.addEventListener(MouseEvent.CLICK, function(event:MouseEvent):void {
                event.stopImmediatePropagation();
                if (!panel.selected) return;
                panel.showProfile = !panel.showProfile;
                if (panel.showProfile) {
                    const playerKey:String = key(panel.selected.player);
                    if (playerKey === ownerKey && !own.command) {
                        own.details = {};
                        own.packageRead = own.attempted = false;
                    } else if (profiles[playerKey] && !profiles[playerKey].command) {
                        delete profiles[playerKey];
                    }
                }
                last = 0;
                update();
            });
            for each (var label:String in LABELS) {
                panel.labels.push(text(root, label, 13, 0xC9BFA9));
                panel.values.push(text(root, "—", 13, 0xF5F1E8, false, "right"));
            }
            return panel;
        }

        private function updatePanel(panel:Object, entries:Array, width:int, x:int, y:int):void {
            panel.entries = entries;
            const signature:String = entries.map(function(row:Object, i:int, rows:Array):String {
                return row.id + "/" + row.member.id + "/" + row.member.fashionId;
            }).join(";");
            if (panel.signature !== signature || panel.width !== width) {
                rebuild(panel, entries, width);
                panel.signature = signature;
                panel.width = width;
            }
            panel.root.x = x;
            panel.root.y = y;
            panel.selected = null;
            for each (var row:Object in entries) {
                if (row.id === panel.selection) panel.selected = row;
            }
            if (!panel.selected && entries.length) {
                panel.selected = entries[0];
                panel.selection = panel.selected.id;
            }
            for each (var cell:Object in panel.cells) {
                const selected:Boolean = cell.id === panel.selection;
                if (cell.selected !== selected) {
                    cell.selected = selected;
                    const g:Object = cell.button.graphics;
                    g.clear();
                    g.lineStyle(1, selected ? 0xDEB46B : 0x5D554A);
                    g.beginFill(selected ? 0x473725 : 0x292823);
                    g.drawRoundRect(0,0,34,36,5,5);
                    g.endFill();
                    cell.frame.visible = selected;
                }
            }
            const entry:Object = panel.selected;
            renderLive(panel, entry);
            put(panel.name, entry ? entry.name : "");
            renderProfile(panel, entry);
        }

        private function renderProfile(panel:Object, entry:Object):void {
            const canRead:Boolean = entry && entry.player.uin > 0 && entry.player.serId > 0;
            panel.load.visible = panel.tag.visible = canRead;
            const expanded:Boolean = canRead && panel.showProfile;
            put(panel.loadLabel, expanded ? "收起养成" : "查看养成");
            layoutProfile(panel, expanded, canRead);
            if (!expanded) return;
            const playerKey:String = key(entry.player);
            const isOwn:Boolean = playerKey === ownerKey;
            if (isOwn && !own.attempted) requestOwn(panel.entries);
            if (!isOwn && !profiles[playerKey]) requestProfile(entry.player);
            const profile:Object = isOwn ? own : profiles[playerKey];
            const detail:Object = isOwn ? own.details[entry.trainingId] : findDetail(profile && profile.ninjas, entry.trainingId);
            const status:String = detail ? (isOwn ? "本人忍者详情" : "玩家公开阵容") :
                (profile && profile.status || "未找到对应忍者");
            put(panel.message, status);
            for (var i:int = 0; i < FIELDS.length; ++i) {
                var value:* = detail ? detail[FIELDS[i]] : null;
                if (value && typeof value == "object") value = "value" in value ? value.value : null;
                put(panel.values[i], typeof value == "number" && isFinite(value) ? String(value) : "—");
            }
        }

        private function renderLive(panel:Object, entry:Object):void {
            var hp:String = "—", speed:Number = NaN, shieldValue:String = "—", effects:String = "—", direction:String = "—";
            var verifiedEffect:String = "";
            if (entry) {
                const member:Object = entry.member;
                const live:Object = entry.current;
                if (member.hpInfoVisible && member.hpMax > 0) hp = member.hp + " / " + member.hpMax;
                if (live && live.speed > 0) speed = live.speed;
                const hint:Object = hints[member.pos];
                if (hint && hint.ninja === live) direction = hint.text;
                if (entry.actor) {
                    const shield:Object = entry.actor.getShiled();
                    shieldValue = shield && shield.maxHp > 0 ? shield.hp + " / " + shield.maxHp : "无";
                    const buffs:Array = entry.actor.__flBattleBuffs()[0] as Array;
                    if (buffs) {
                        effects = describeBuffs(buffs);
                        verifiedEffect = describedModifiers(buffs);
                    }
                    const recorded:Object = actorState(entry.actor).effects;
                    const observed:String = describeEvents(recorded,buffs);
                    if (observed) verifiedEffect += (verifiedEffect ? "\r" : "") + observed;
                    const curve:String = describeGrowthCurve(recorded);
                    if (curve) verifiedEffect += (verifiedEffect ? "\r" : "") + curve;
                }
            }
            const previous:Object = panel.live;
            const sameEntry:Boolean = entry && previous && previous.id === entry.id && previous.actor === entry.actor;
            if (sameEntry) {
                if (previous.hp !== hp && hpChanges++ == 0) log("first_hp_update");
                if (previous.shield !== shieldValue && shieldChanges++ == 0) log("first_shield_update");
                if (previous.effects !== effects && buffChanges++ == 0) log("first_buff_update");
            }
            if (entry && (!sameEntry || previous.modifiers !== verifiedEffect) &&
                (verifiedEffect || sameEntry && previous.modifiers)) {
                if (modifierChanges++ < 48) log("modifier_display pos=" + entry.member.pos + " cause=" +
                    (sameEntry ? "effects" : "selection") + " value=" +
                    (verifiedEffect ? verifiedEffect.replace(/^技能说明 · 当前增减幅度\r/, "").split("\r").join(" | ") : "none"));
            }
            panel.live = entry ? {id:entry.id,actor:entry.actor,hp:hp,shield:shieldValue,effects:effects,
                                  modifiers:verifiedEffect} : null;
            put(panel.hp, "本场生命  " + hp);
            put(panel.speed, "出手排序值  " + (isFinite(speed) ? String(speed) : "—"));
            put(panel.shield, "本场护盾  " + shieldValue);
            put(panel.effects, "当前增减益  " + effects);
            put(panel.hint, "最近属性变化  " + direction);
            put(panel.verifiedEffect, verifiedEffect);
        }

        private function describedModifiers(buffs:Array):String {
            const activeBuffs:Object = {};
            for each (var buff:Object in buffs) {
                if (!buff || buff.overlay <= 0) continue;
                const existing:Object = activeBuffs[buff.buffId];
                if (!existing || existing.overlay < buff.overlay) activeBuffs[buff.buffId] = buff;
            }
            const byStat:Object = {};
            const known:Object = {};
            for each (var modifier:Object in MODIFIERS) {
                for (var i:int = 0; i < modifier.buffs.length; ++i) {
                    const id:int = int(modifier.buffs[i]);
                    if (!activeBuffs[id]) continue;
                    known[id] = true;
                    const rule:Object = modifierRule(modifier);
                    if (!rule) continue;
                    var layers:int = int(activeBuffs[id].overlay);
                    if (rule.maxLayers > 0) layers = Math.min(layers,rule.maxLayers);
                    const amount:Number = modifier.capped ? Math.min(layers * rule.step,rule.cap) : rule.step;
                    const label:String = modifier.lockName ? "锁到面板 " + amount + "%（" + modifier.lockName + "）" :
                        modifier.sign + Number(amount.toFixed(6)) + "%" +
                        (modifier.layered && layers > 1 ? "/层×" + layers : "") +
                        (rule.maxLayers > 0 ? "（战栗，上限" + rule.maxLayers + "层）" : "");
                    addModifier(byStat,modifier.stats[i],label);
                }
            }
            for each (var activeBuff:Object in activeBuffs) {
                if (known[activeBuff.buffId]) continue;
                const recipient:Array = readRecipientRule(int(activeBuff.buffId));
                if (recipient) {
                    for each (var value:Object in recipient) addModifier(byStat,value.stat,value.label);
                    continue;
                }
                const generic:Object = namedModifier(activeBuff);
                if (!generic) continue;
                for each (var name:String in generic.stats) {
                    addModifier(byStat,name,generic.value +
                        (generic.layered && activeBuff.overlay > 1 ? "/层×" + activeBuff.overlay : ""));
                }
            }
            const lines:Array = [];
            for each (var stat:String in MODIFIER_STATS) {
                if (byStat[stat]) lines.push(stat + "  " + byStat[stat].join("、"));
            }
            return lines.length ? "技能说明 · 当前增减幅度\r" + lines.join("\r") : "";
        }

        private function readRecipientRule(id:int):Array {
            const rule:Object = RECIPIENT_RULES[id];
            if (!rule) return null;
            if (id in recipientRules) return recipientRules[id] as Array;
            const keyword:Object = skillKeyword(int(rule.keyword));
            if (!keyword || !keyword.desc) return null;
            const description:String = cleanSkillText(String(keyword.desc));
            const result:Array = [];
            for each (var entry:Object in rule.changes) {
                const match:Array = entry.pattern.exec(description);
                if (match) result.push({stat:entry.stat, label:"+" + match[1] + entry.unit + "（" + rule.name + "）"});
            }
            recipientRules[id] = result;
            return result;
        }

        private function namedModifier(buff:Object):Object {
            if (!effectNames) {
                try {
                    const passive:Class = definition("com.tencent.morefun.naruto.plugin.motion.data.PassiveEffectConfig");
                    const xml:XML = passive.buffEffectConfigXml;
                    if (xml) {
                        effectNames = {};
                        for each (var node:XML in xml.BuffEffectInfo) effectNames[int(node.@id)] = String(node.@name);
                    }
                } catch(error:Error) { effectNames = {}; }
            }
            const primary:String = effectNames && effectNames[buff.buffId] || "";
            const fallback:String = buff.cfg && buff.cfg.name || "";
            return parseModifierName(primary) || parseModifierName(fallback);
        }

        private function parseModifierName(value:String):Object {
            const name:String = value.replace(/\s+/g,"").replace(/％/g,"%");
            if (name in namedModifiers) return namedModifiers[name];
            // A name with a chance, lock, or trigger condition has no simple attribute interpretation.
            const match:Array = /^(提升|降低)(\d+(?:\.\d+)?)%的?(体术|攻击|忍术|防御|抗性|速度|先攻|暴击|暴伤|连击|控制)(?:[和及与](体术|攻击|忍术|防御|抗性|速度|先攻|暴击|暴伤|连击|控制))?(?:[（(](多层叠加|可叠加|不可叠加)[）)])?$/.exec(name);
            const names:Array = match ? [match[3] == "体术" ? "攻击" : match[3]] : [];
            if (match && match[4]) names.push(match[4] == "体术" ? "攻击" : match[4]);
            const result:Object = names.length ? {stats:names,value:(match[1] == "降低" ? "-" : "+") + match[2] + "%",
                                                 layered:match[5] == "多层叠加" || match[5] == "可叠加"} : null;
            namedModifiers[name] = result;
            return result;
        }

        private function describeGrowthCurve(effects:Object):String {
            for each (var curve:Object in GROWTH_CURVES) {
                if (curve.mode != battleMode) continue;
                const proc:Object = effects[curve.event];
                if (!proc || proc.signature != curve.signature) continue;
                // The model covers one source effect. Another persistent growth
                // event can change the result even with the same target.
                for (var key:String in effects) {
                    if (key != curve.event && effects[key].lasting && effects[key].offense) return "";
                }
                var sameTarget:Boolean = false;
                for each (var targetId:uint in curve.targets) {
                    if (calibrationTargets[targetId]) {
                        sameTarget = true;
                        break;
                    }
                }
                if (!sameTarget) continue;
                const count:int = proc.count;
                if (count < curve.first || count > curve.last)
                    return "直伤参考 · 超出录像样本（" + curve.first + "–" + curve.last + "次）";
                const factor:Number = Math.pow((1 + curve.step * count) / (1 + curve.step * curve.first), curve.power);
                return "直伤指数 " + (100 * factor).toFixed(1) + "（第" + curve.first + "次＝100）\r" + curve.scope;
            }
            return "";
        }

        private static function describeEvents(effects:Object, buffs:Array):String {
            const lines:Array = [];
            for each (var rule:Object in EVENT_RULES) {
                for (var i:int = 0; i < 2; ++i) {
                    const item:Object = effects[rule.id + ":" + i];
                    if (!item || !item.lasting && !hasBuff(buffs,int(item.id))) continue;
                    const scope:String = item.lasting ? "本场" : "当前状态";
                    lines.push(item.name + " · " + scope + "×" + item.count + "\r单次 " + item.detail);
                }
            }
            return lines.join("\r");
        }

        private static function addModifier(stats:Object, stat:String, label:String):void {
            if (!stats[stat]) stats[stat] = [];
            if (stats[stat].indexOf(label) < 0) stats[stat].push(label);
        }

        private function modifierRule(modifier:Object):Object {
            const id:int = modifier.buffs[0];
            if (id in modifierRules) return modifierRules[id];
            const rule:Object = readModifierRule(modifier);
            modifierRules[id] = rule;
            log(rule ? "skill_desc buff=" + id + " step=" + rule.step + (modifier.capped ? " cap=" + rule.cap : "") :
                "skill_desc_unavailable buff=" + id);
            return rule;
        }

        private static function readModifierRule(modifier:Object):Object {
            try {
                if (modifier.effectName) {
                    const passive:Class = definition("com.tencent.morefun.naruto.plugin.motion.data.PassiveEffectConfig");
                    const xml:XML = passive.buffEffectConfigXml;
                    for each (var node:XML in xml.BuffEffectInfo) {
                        if (int(node.@id) != modifier.buffs[0]) continue;
                        const label:Array = modifier.effectName.exec(String(node.@name).replace(/\s+/g, "").replace(/％/g, "%"));
                        const stepFromEffect:Number = label ? Number(label[1]) : NaN;
                        const maxLayers:int = label && modifier.stackLimit ? int(label[2]) : 0;
                        return isFinite(stepFromEffect) && stepFromEffect > 0 && (!modifier.stackLimit || maxLayers > 0) ?
                            {step:stepFromEffect,cap:stepFromEffect,maxLayers:maxLayers} : null;
                    }
                    return null;
                }
                const config:Object = definition("skill.config.SkillConfig").instance;
                if (modifier.keyword) {
                    const keyword:Object = skillKeyword(modifier.keyword);
                    const lock:Array = keyword ? modifier.pattern.exec(cleanSkillText(keyword.desc)) : null;
                    const percent:Number = lock ? Number(lock[1]) : NaN;
                    return percent >= 0 && percent <= 100 ? {step:percent,cap:percent} : null;
                }
                var rule:Object;
                for each (var id:int in modifier.skills) {
                    const skill:Object = config.getSkill(id);
                    if (!skill || !skill.desc) return null;
                    const plain:String = cleanSkillText(skill.desc)
                        .replace(/％/g, "%").replace(/（/g, "(").replace(/）/g, ")");
                    const match:Array = modifier.pattern.exec(plain);
                    if (!match) return null;
                    const step:Number = Number(match[1]);
                    const cap:Number = !modifier.capped ? step : match[2] ? Number(match[2]) : step * Number(match[3]);
                    if (!isFinite(step) || !isFinite(cap) || step <= 0 || cap < step) return null;
                    if (rule && (rule.step != step || rule.cap != cap)) return null;
                    rule = {step:step,cap:cap};
                }
                return rule;
            } catch (error:Error) { return null; }
        }

        private static function skillKeyword(id:int):Object {
            const config:Object = definition("skill.config.SkillConfig").instance;
            return config.skillKeyDescDatas ? config.skillKeyDescDatas[id] : null;
        }

        private static function cleanSkillText(value:String):String {
            return value.replace(/<[^>]*>/g, "").replace(/[\s\[\]]+/g, "").replace(/％/g, "%");
        }

        private static function describeBuffs(buffs:Array):String {
            const names:Array = [];
            var remaining:int = 0;
            for each (var buff:Object in buffs) {
                if (!buff || buff.buffId <= 0) continue;
                const name:String = buff.cfg && buff.cfg.name ? buff.cfg.name : "状态 " + buff.buffId;
                if (names.length < 4) names.push(name + (buff.overlay > 1 ? "×" + buff.overlay : ""));
                else ++remaining;
            }
            return names.length ? names.join("、") + (remaining ? " +" + remaining : "") : "无";
        }

        private function rebuild(panel:Object, entries:Array, width:int):void {
            clearPortraits(panel);
            const columns:int = Math.max(1, int((width - 20) / 40));
            for (var i:int = 0; i < entries.length; ++i) {
                const button:Sprite = portrait(panel, entries[i], i);
                button.x = 10 + (i % columns) * 40;
                button.y = 37 + int(i / columns) * 42;
            }
            const start:int = 40 + Math.ceil(entries.length / columns) * 42;
            position(panel.title,10,8,width-20);
            position(panel.name,10,start,width-20);
            position(panel.hp,10,start+24,width-20);
            position(panel.speed,10,start+44,width-20);
            position(panel.shield,10,start+64,width-20);
            position(panel.effects,10,start+84,width-20);
            panel.effects.height = 37;
            position(panel.hint,10,start+122,width-20);
            position(panel.verifiedEffect,10,start+142,width-20);
            panel.profileTable = -1;
        }

        private static function layoutProfile(panel:Object, expanded:Boolean, canRead:Boolean):void {
            const width:int = panel.width;
            const effectHeight:int = panel.verifiedEffect.text ? Math.ceil(panel.verifiedEffect.textHeight) + 6 : 0;
            const top:int = panel.verifiedEffect.y + effectHeight + 6;
            const table:int = top+42;
            if (panel.profileTable == table && panel.profileExpanded === expanded && panel.profileCanRead === canRead) return;
            panel.profileTable = table;
            panel.profileExpanded = expanded;
            panel.profileCanRead = canRead;
            panel.verifiedEffect.height = effectHeight || 4;
            position(panel.tag,10,top,width-20);
            panel.load.x = width-74;
            panel.load.y = top-4;
            position(panel.message,10,top+21,width-20);
            panel.message.visible = expanded;
            const g:Object = panel.root.graphics;
            g.clear();
            g.lineStyle(1,0x6D5C46,0.9);
            g.beginFill(0x151819,0.94);
            const height:int = expanded ? table+LABELS.length*21+8 : top+(canRead ? 23 : 6);
            g.drawRoundRect(0,0,width,height,12,12);
            g.endFill();
            g.lineStyle();
            for (var i:int = 0; i < LABELS.length; ++i) {
                const y:int = table+i*21;
                if (expanded && i % 2 == 0) {
                    g.beginFill(0x292A27);
                    g.drawRect(9,y,width-18,20);
                    g.endFill();
                }
                position(panel.labels[i],13,y,width-26);
                position(panel.values[i],width/2,y,width/2-13);
                panel.labels[i].visible = panel.values[i].visible = expanded;
            }
        }

        private function portrait(panel:Object, entry:Object, index:int):Sprite {
            const button:Sprite = new Sprite();
            const id:String = entry.id;
            button.buttonMode = true;
            button.mouseChildren = false;
            panel.portraits.addChild(button);
            position(text(button,String(index+1),13,0xF0E4CF,true,"center"),1,9,32);
            try {
                const imageType:Class = definition(IMAGE);
                const asset:Class = definition("def.NinjaAssetDef");
                const image:Object = new imageType(32,34,false,true);
                const clip:Sprite = new Sprite();
                clip.scrollRect = new Rectangle(0,0,32,34);
                clip.x = clip.y = 1;
                clip.addChild(image as DisplayObject);
                button.addChild(clip);
                panel.images.push(image);
                image.load(asset.getAsset(asset.HEAD_SMALL,entry.member.id,false,1,entry.member.fashionId));
            } catch (error:Error) {}
            const frame:DisplayObject = selectedFrame();
            frame.name = "selectedFrame";
            frame.visible = false;
            button.addChild(frame);
            panel.cells.push({id:id, button:button, frame:frame, selected:null});
            button.addEventListener(MouseEvent.CLICK,function(event:MouseEvent):void {
                event.stopImmediatePropagation();
                panel.selection = id;
                last = 0;
                update();
            });
            return button;
        }

        private function selectedFrame():DisplayObject {
            if (!borderChecked) {
                borderChecked = true;
                border = nativeFrame();
                log(border ? "border_native" : "border_fallback");
            }
            if (border) {
                const image:Bitmap = new Bitmap(border);
                image.x = image.y = -2;
                return image;
            }
            const fallback:Sprite = new Sprite();
            fallback.graphics.lineStyle(2,0xEBD180);
            fallback.graphics.drawRect(-1,-1,36,38);
            return fallback;
        }

        private static function nativeFrame():BitmapData {
            var pixels:BitmapData;
            try {
                const type:Class = definition("ui.battle.SelectorNinjaItem");
                const source:Object = new type();
                const frame:DisplayObject = source["hlFlag"] as DisplayObject;
                const bounds:Rectangle = frame.getBounds(frame);
                if (bounds.width > 0 && bounds.height > 0) {
                    const sx:Number = 38 / bounds.width;
                    const sy:Number = 40 / bounds.height;
                    pixels = new BitmapData(38,40,true,0);
                    frame.visible = true;
                    pixels.draw(frame,new Matrix(sx,0,0,sy,-bounds.x*sx,-bounds.y*sy),null,null,null,true);
                    if (!pixels.getColorBoundsRect(0xFF000000,0,false).isEmpty()) return pixels;
                }
            } catch (error:Error) {}
            if (pixels) pixels.dispose();
            return null;
        }

        private static function clearPortraits(panel:Object):void {
            for each (var image:Object in panel.images) {
                try { image.dispose(); } catch (error:Error) {}
            }
            panel.images.length = 0;
            panel.cells.length = 0;
            while(panel.portraits.numChildren) panel.portraits.removeChildAt(0);
        }

        private static function ownNinjas():Object {
            try {
                const app:Object = definition("base.ApplicationData").singleton;
                const model:Object = app.getModel(definition("def.ModelDef").NINJA_SELF);
                return model ? model.list : null;
            } catch(error:Error) { return null; }
        }

        private static function findDetail(ninjas:Object, id:uint):Object {
            return usableDetail(findNinja(ninjas, id));
        }

        private static function findNinja(ninjas:Object, id:uint):Object {
            if (!ninjas) return null;
            var match:Object;
            for each (var ninja:Object in ninjas) {
                if (ninja.id != id) continue;
                if (match) return null;
                match = ninja;
            }
            return match;
        }

        private static function usableDetail(ninja:Object):Object {
            const detail:Object = ninja ? ninja.detail : null;
            return detail && detail.lifeMax && detail.lifeMax.value > 0 ? detail : null;
        }

        private function requestOwn(entries:Array):void {
            if (own.command) return;
            own.attempted = true;
            own.status = "正在读取养成资料…";
            const ids:Array = [];
            for each (var entry:Object in entries) {
                if (key(entry.player) === ownerKey && ids.indexOf(entry.trainingId) < 0) ids.push(entry.trainingId);
            }
            try { readOwnDetails(ids, ownNinjas()); }
            catch (error:Error) {
                stopRequest(own);
                own.status = "养成资料读取失败";
            }
        }

        private function readOwnDetails(ids:Array, ninjas:Object):void {
            const sequences:Array = [];
            const expected:Object = {};
            var found:int = 0;
            for each (var id:uint in ids) {
                const ninja:Object = findNinja(ninjas, id);
                if (!ninja || typeof ninja.sequence !== "number" || ninja.sequence < 0) continue;
                ++found;
                expected[ninja.sequence] = id;
                sequences.push(ninja.sequence);
            }
            if (found < ids.length && !own.packageRead) {
                own.packageRead = true;
                const packageType:Class = definition("ninja.command.RequestNinjaPackageCommand");
                issue(own, new packageType(), function(command:Object):void {
                    try { readOwnDetails(ids, command && command.ninjas ? command.ninjas : ninjas); }
                    catch (error:Error) { own.status = "养成资料读取失败"; }
                });
            } else if (sequences.length) {
                const detailType:Class = definition("ninja.command.RequestNinjaDetailCommand");
                issue(own, new detailType(sequences), function(command:Object):void {
                    if (command && command.ninjaInfos) {
                        for each (var row:Object in command.ninjaInfos) {
                            const detail:Object = usableDetail(row);
                            if (detail && expected[row.sequence] === row.id) own.details[row.id] = detail;
                        }
                        own.status = "";
                    } else own.status = "养成资料读取失败";
                });
            } else {
                own.status = "";
            }
        }

        private function requestProfile(player:Object):void {
            const id:String = key(player);
            if (id === ownerKey || !player.uin || !player.serId || (profiles[id] && profiles[id].command)) return;
            const profile:Object = {status:"正在读取养成资料…"};
            profiles[id] = profile;
            try {
                const cls:Class = definition("user.command.GetOtherUserInfoCommand");
                issue(profile, new cls(player.uin,player.roleId,player.serId,2), function(command:Object):void {
                    const data:Object = command ? command.data : null;
                    if (data && data.uin == player.uin && data.roleId == player.roleId && data.serverId == player.serId && data.ninjaInfos) {
                        profile.ninjas = data.ninjaInfos;
                        profile.status = "";
                    } else profile.status = "资料不可用";
                });
            } catch(error:Error) {
                stopRequest(profile);
                profile.status = "资料不可用";
            }
        }

        private static function issue(profile:Object,command:Object,reply:Function):void {
            const types:Class = definition(COMMAND_EVENT);
            profile.started = new Date().time;
            profile.command = command;
            profile.types = [types.FINISH,types.FAILD];
            profile.reply = function(event:Event):void {
                stopRequest(profile);
                reply(event.type === types.FINISH ? command : null);
            };
            for each (var type:String in profile.types) command.addEventListener(type,profile.reply);
            command.call();
        }

        private static function expireRequest(profile:Object, now:Number):void {
            if (profile.command && now - profile.started > 8000) {
                stopRequest(profile);
                profile.status = "读取超时";
            }
        }

        private static function stopRequest(profile:Object):void {
            if (!profile.command) return;
            for each (var type:String in profile.types) profile.command.removeEventListener(type,profile.reply);
            profile.command = null;
            profile.reply = null;
        }

        private static function text(parent:Sprite, label:String, size:int, color:uint, bold:Boolean = false, align:String = "left"):TextField {
            const field:TextField = new TextField();
            field.defaultTextFormat = new TextFormat("Microsoft YaHei",size,color,bold,null,null,null,null,align);
            field.selectable = false;
            field.mouseEnabled = false;
            field.width = 66;
            field.height = size + 8;
            field.text = label;
            parent.addChild(field);
            return field;
        }

        private static function position(field:TextField,x:int,y:int,width:int):void {
            field.x = x;
            field.y = y;
            field.width = width;
        }

        private static function put(field:TextField, value:String):void {
            if (field.text !== value) field.text = value;
        }
    }
}
