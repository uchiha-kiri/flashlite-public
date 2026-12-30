package {
    import base.ApplicationData;
    import com.tencent.morefun.naruto.plugin.battle.data.BattleData;
    import com.tencent.morefun.naruto.plugin.battle.data.UIData;
    import com.tencent.morefun.naruto.plugin.battle.messageConverter.PropertyActionConverter;
    import com.tencent.morefun.naruto.plugin.battle.messageConverter.SyncInfoActionConverter;
    import com.tencent.morefun.naruto.plugin.motion.manager.FightManagerCenter;
    import com.tencent.morefun.naruto.plugin.motion.manager.ninja.Ninja;
    import com.tencent.morefun.naruto.plugin.motion.manager.ninja.data.NinjaInfo;
    import com.tencent.morefun.naruto.plugin.motion.player.TransformPlayer;
    import flash.display.Bitmap;
    import flash.display.DisplayObject;
    import flash.display.DisplayObjectContainer;
    import flash.display.Loader;
    import flash.display.Sprite;
    import flash.display.StageScaleMode;
    import flash.events.Event;
    import flash.events.IOErrorEvent;
    import flash.events.MouseEvent;
    import flash.external.ExternalInterface;
    import flash.net.URLRequest;
    import flash.system.ApplicationDomain;
    import flash.system.LoaderContext;
    import flash.text.TextField;
    import flash.utils.setTimeout;
    import ninja.command.RequestNinjaDetailCommand;
    import ninja.command.RequestNinjaPackageCommand;
    import skill.config.SkillConfig;
    import user.command.GetOtherUserInfoCommand;

    public class BattleStatsProbe extends Sprite {
        private var cold:Boolean;
        private var mismatchedRule:Boolean;
        private var ninjas:Object = {};
        private var artwork:Loader;
        private var renameError:int;
        public function BattleStatsProbe() {
            if (stage) loadArtwork();
            else addEventListener(Event.ADDED_TO_STAGE,loadArtwork);
        }

        private function loadArtwork(event:Event = null):void {
            artwork = new Loader();
            artwork.contentLoaderInfo.addEventListener(Event.COMPLETE,start);
            artwork.contentLoaderInfo.addEventListener(IOErrorEvent.IO_ERROR,function(error:IOErrorEvent):void {
                report(false,"native_artwork_load_failed " + error.text);
            });
            artwork.load(new URLRequest("/native-portraits.swf"),new LoaderContext(false,ApplicationDomain.currentDomain));
        }

        private function start(event:Event = null):void {
            try {
                const asset:Class = artwork.contentLoaderInfo.applicationDomain.getDefinition("ui.battle.SelectorNinjaItem") as Class;
                const native:Object = new asset();
                try { native["hlFlag"].name = "selectedFrame"; }
                catch(error:Error) { renameError = error.errorID; }
            } catch(error:Error) { report(false,"native_artwork_failed " + error.toString()); return; }
            stage.scaleMode = StageScaleMode.NO_SCALE;
            var a:Object = {uin:10,serId:310,roleId:0,ninjas:[member(101,1,210),member(102,2,180)]};
            var b:Object = {uin:20,serId:311,roleId:0,ninjas:[member(201,100,170),member(202,101,120)]};
            UIData.singleton = {self:a,ours:[a],theirs:[b]};
            for each(var unit:Object in a.ninjas.concat(b.ninjas)) {
                ninjas[unit.pos] = new Ninja(unit.pos);
            }
            FightManagerCenter.ninjaMgr = {getNinjaByPos:function(pos:int):Object { return ninjas[pos]; },
                                            getNinjaInfoByPos:function(pos:int):Object { return ninjas[pos] ? ninjas[pos].data : null; },
                                            getNinjaMap:function():Object { return ninjas; }};
            const own:Array = [profile(101,111,0),profile(102,222,11)];
            cold = loaderInfo.parameters.mode == "cold";
            mismatchedRule = loaderInfo.parameters.mode == "changed-description";
            SkillConfig.instance = {getSkill:function(id:int):Object {
                const suffix:String = "的<font color='#4dc831'>速度</font>（至多提升至<font color='#4dc831'>10%</font>）";
                if (id % 100000 == 2265 && id != 21402265) return {desc:"提升己方小队<font color='#4dc831'>2%</font>" + suffix};
                if (id == 21402265) return {desc:"提升自身" + (mismatchedRule ? "3%" : "2%") + suffix};
                if (id % 100000 == 3325) return {desc:"柱间额外提升自身2％的速度（至多叠加5层）"};
                if (id == 21411824) return {desc:"每次造成伤害及受到攻击时，提升自身6%的攻击及忍术"};
                if (id == 21206066) return {desc:"造成伤害将提升自身25%的攻击并回复6%的生命值"};
                if (id == 28001003 || id == 28001104) return {desc:"提升全小队<font color='#4dc831'>12%</font>的攻击和忍术"};
                if (id == 21001955 || id == 21001957 || id == 21001959) return {desc:"使用后提升己方小队100%的攻击及80%的暴击"};
                if (id == 21009017 || id == 21209017 || id == 21309017 || id == 21309018) return {desc:"降低12%的攻击"};
                if (id % 100000 >= 2261 && id % 100000 <= 2263) {
                    return {desc:"并降低" + (id >= 21200000 ? "15%" : "10%") + "的抗性"};
                }
                if (id % 100000 == 14504 || id == 21308524 || id == 21411202 ||
                    id == 21411203 || id >= 21209641 && id <= 21209643) return {desc:"并降低10%的抗性"};
                if (id == 21201275 || id == 21014508 || id == 21512144) return {desc:"并且降低目标8%的抗性（可叠加）"};
                if (id == 21314508) return {desc:"降低12%的抗性（可叠加），压制目标速度为面板属性的100%"};
                if (id == 21214508 || id >= 21414001 && id <= 21414003) return {desc:"并降低目标12%的抗性"};
                return {desc:"并降低目标8%的防御和抗性（可叠加）"};
            },skillKeyDescDatas:{
                111:{id:111,desc:"[衰弱]：忍者的[抗性]属性将被压制到只有面板数值的[60%]"},
                148:{id:148,desc:"防御及抗性将降低[15%]"},
                187:{id:187,desc:"角色速度提升5%，每项追打的回合触发次数增加2次，且受到攻击时将提升自身5%的防御（永久提升）"},
                188:{id:188,desc:"角色速度提升5%，受到攻击时将减免20%的伤害"},
                219:{id:219,desc:"抗性属性将被压制到只有面板数值的[75%]"},
                287:{id:287,desc:"造成伤害时将减少自身[1%]的[体术]及[忍术]，受到伤害时将减少自身[2%]的[防御]及[抗性]"},
                745:{id:745,keys:"暴走+2",desc:"造成伤害时成长自身[14%]的[忍术]及[5%]的[抗性]"},
                757:{id:757,keys:"暴走Y",desc:"造成伤害时成长自身[8%]的[忍术]及[5%]的[抗性]"}
            }};
            const cached:Array = [profile(101,991,0),profile(102,992,11)];
            ApplicationData.singleton = {getModel:function(name:String):Object { return {list:cold ? [] : cached}; }};
            RequestNinjaDetailCommand.response = own.concat([profile(102,999,0)]);
            GetOtherUserInfoCommand.ninjas = [profile(201,333),profile(999,999)];
            PropertyActionConverter.convertPropertyChangeds([{propertyChange:[]},{propertyChange:[
                {hasSide:true,side:0,arg:{hasBodyAttackPercent:true,bodyAttackPercent:12,
                 hasBodyAttackConstant:true,bodyAttackConstant:250,hasNinjaAttackPercent:true,ninjaAttackPercent:12}}]}]);
            PropertyActionConverter.convertPropertyChanged({propertyChange:[
                {hasSide:true,side:1,arg:{hasBodyDefensePercent:true,bodyDefensePercent:-8,
                 hasNinjaDefensePercent:true,ninjaDefensePercent:-15,hasNinjaDefenseRate:true,ninjaDefenseRate:700}},
                {arg:{hasSpeedPercent:true,speedPercent:0,hasSpeedConstant:false,speedConstant:999}}]});
            BattleData.singleton.isSharedReplaying = true;
            PropertyActionConverter.convertPropertyChanged({propertyChange:[{hasSpeedPercent:true,speedPercent:99}]});
            BattleData.singleton.isSharedReplaying = false;
            BattleData.singleton.fightType = 23;
            setTimeout(function():void { showUI(); setTimeout(check,700); },250);
        }

        private function showUI():void {}
        private function destroy():void {}

        private static function member(id:int,pos:int,hp:int):Object {
            return {id:id,pos:pos,hp:hp,hpInfoVisible:true,hpMax:300,name:"忍者 " + id,fashionId:0};
        }

        private static function profile(id:int, attack:int, sequence:int = 0):Object {
            return {id:id,sequence:sequence,detail:{lifeMax:{value:777},attack:{value:attack},firstAttack:2100}};
        }

        private static function buff(id:int, name:String, layers:int = 1, action:int = 1, pos:int = 101):Object {
            return {buffId:id,pos:pos,cfg:{name:name},overlay:layers,type:action};
        }

        private static function hasText(root:DisplayObjectContainer, expected:String):Boolean {
            for(var i:int=0;i<root.numChildren;++i) {
                var field:TextField=root.getChildAt(i) as TextField;
                if(field && field.visible && field.text == expected) return true;
            }
            return false;
        }

        private function check():void {
            const left:Sprite = stage.getChildByName("己方小队") as Sprite;
            const right:Sprite = stage.getChildByName("敌方小队") as Sprite;
            if(!left || !right || !left.visible || !right.visible) { report(false,"panels_missing"); return; }
            const geometry:Boolean = left.x + left.width < (stage.stageWidth - 1300)/2 &&
                                       right.x > (stage.stageWidth + 1300)/2;
            const foldedHeight:Number = left.height;
            const initial:Boolean = hasText(left,"本场生命  210 / 300") && !hasText(left,"111") && !hasText(left,"991") &&
                                    hasText(right,"出手排序值  1000") && !hasText(right,"333") &&
                                    RequestNinjaPackageCommand.calls == 0 && RequestNinjaDetailCommand.requested == null &&
                                    GetOtherUserInfoCommand.calls == 0;
            left.getChildByName("loadProfile").dispatchEvent(new MouseEvent(MouseEvent.CLICK,true));
            setTimeout(function():void {
                const ownLoaded:Boolean = hasText(left,"本人忍者详情") && hasText(left,"111") && !hasText(left,"991") &&
                    RequestNinjaPackageCommand.calls == (cold ? 1 : 0) && RequestNinjaDetailCommand.requested &&
                    RequestNinjaDetailCommand.requested.join(",") == "0,11";
                checkOpen(left,right,geometry,initial && ownLoaded,foldedHeight);
            },550);
        }

        private function checkOpen(left:Sprite,right:Sprite,geometry:Boolean,initial:Boolean,foldedHeight:Number):void {
            const group:Sprite = left.getChildByName("portraits") as Sprite;
            const first:DisplayObject = (group.getChildAt(0) as Sprite).getChildByName("selectedFrame");
            const second:DisplayObject = (group.getChildAt(1) as Sprite).getChildByName("selectedFrame");
            const firstSelected:Boolean = first.visible && !second.visible && first is Bitmap;
            var propagated:int = 0;
            stage.addEventListener(MouseEvent.CLICK,function(event:MouseEvent):void { ++propagated; });
            group.getChildAt(1).dispatchEvent(new MouseEvent(MouseEvent.CLICK,true));
            right.getChildByName("loadProfile").dispatchEvent(new MouseEvent(MouseEvent.CLICK,true));
            const checked:Boolean = hasText(left,"222") && !hasText(left,"992") && hasText(right,"333") &&
                hasText(right,"玩家公开阵容") && GetOtherUserInfoCommand.calls == 1 && propagated == 0;
            (right.getChildByName("portraits") as Sprite).getChildAt(1).dispatchEvent(new MouseEvent(MouseEvent.CLICK,true));
            const selection:Boolean = firstSelected && !first.visible && second.visible;
            UIData.singleton.theirs[0].ninjas[1].hp = 30;
            SyncInfoActionConverter.convertSyncInfoAction({hasSyncInfoAction:true,syncInfoAction:{ninja:[{pos:101,speed:1234}]}});
            ninjas[101].shield = {hp:73,maxHp:90};
            const buffs:Array = [buff(40600145,"仙人模式",2),buff(40400095,"攻击提升"),buff(40400094,"忍术提升"),
                buff(40400269,"防御降低",2),buff(40400212,"抗性降低"),buff(40600146,"抗性降低",2),buff(40600677,"抗性降低"),
                buff(40021009,"猫又吼",2),buff(40600275,"斑的忍术提升",2)];
            for each (var added:Object in buffs) ninjas[101].addBuff(added);
            ninjas[101].attributeChangedUI.add({type:4,value:-5});
            setTimeout(function():void {
                const modifiers:TextField = right.getChildByName("skillModifiers") as TextField;
                const heading:String = "技能说明 · 当前增减幅度\r";
                const changes:String = "攻击  +12%、-12%/层×2\r防御  -8%/层×2\r忍术  +12%、+10%/层×2\r抗性  -8%、-10%/层×2、-15%";
                const shown:String = modifiers.text;
                const refreshed:Boolean = hasText(right,"本场生命  30 / 300") && !hasText(right,"999") &&
                    hasText(right,"未找到对应忍者") && hasText(right,"出手排序值  1234") &&
                    hasText(right,"最近属性变化  攻击 ↓") && hasText(right,"本场护盾  73 / 90") &&
                    shown == heading + (mismatchedRule ? "" : "速度  +4%\r") + changes;
                ninjas[101].closeBuff(buff(40600145,"仙人模式",7,3),null);
                ninjas[101].removeBuff(buff(40400212,"抗性降低",0,2));
                const nightGuy:Object = buff(40600797,"夜凯");
                buffs.push(nightGuy);
                ninjas[101].addBuff(nightGuy);
                setTimeout(function():void {
                    const capped:Boolean = modifiers.text == heading + (mismatchedRule ? "" : "速度  +10%\r") +
                        changes.replace("攻击  +12%、", "攻击  +12%、+100%、").replace("抗性  -8%、", "抗性  ");
                    ninjas[101].shield = null;
                    for each (var expiredBuff:Object in buffs) {
                        ninjas[101].removeBuff(buff(expiredBuff.buffId,expiredBuff.cfg.name,0,2));
                    }
                    setTimeout(function():void {
                        const expired:Boolean = hasText(right,"本场护盾  无") && hasText(right,"当前增减益  无") && !modifiers.text;
                        left.getChildByName("loadProfile").dispatchEvent(new MouseEvent(MouseEvent.CLICK,true));
                        const folded:Boolean = !hasText(left,"222") && !hasText(left,"本人忍者详情") && left.height == foldedHeight;
                        checkIndra(modifiers,function(indra:Boolean):void {
                            checkObito(right,modifiers,function(obito:Boolean):void {
                                destroy();
                                const cleaned:Boolean = !stage.getChildByName("己方小队") && !stage.getChildByName("敌方小队");
                                report(geometry && initial && checked && refreshed && capped && expired && selection && folded && indra && obito && cleaned,
                                       [geometry,initial,checked,refreshed,capped,expired,selection,folded,indra,obito,cleaned,"native_rename_error="+renameError].join(",") +
                                       (refreshed ? "" : " shown=" + shown.replace(/\r/g," | ")));
                            });
                        });
                    },500);
                },500);
            },500);
        }

        private function checkIndra(modifiers:TextField, done:Function):void {
            const indra:Ninja = ninjas[101];
            indra.data.ninjaId = 11014511;
            indra.addBuff(buff(40600930,"暴走+2"));
            indra.addBuff(buff(40400094,"忍术提升"));
            indra.addBuff(buff(40400254,"抗性降低",2));
            indra.addBuff(buff(40620385,"衰弱"));
            indra.addBuff(buff(40620296,"压制先攻"));
            indra.addBuff(buff(40600927,"战栗成长",12));
            const first:Object = growth(14);
            indra.updateAttribute(first);
            indra.updateAttribute(first);
            indra.removeBuff(buff(40600930,"暴走+2",1,4));
            indra.addBuff(buff(40600930,"暴走+2",1,4));
            indra.updateAttribute(growth(14));
            indra.updateAttribute(growth(8));
            setTimeout(function():void {
                const locked:Boolean = modifiers.text.indexOf("速度  锁到面板 100%（须佐能乎）") >= 0 &&
                    modifiers.text.indexOf("忍术  +12%") >= 0 &&
                    modifiers.text.indexOf("抗性  -12%/层×2、锁到面板 60%（衰弱）") >= 0 &&
                    modifiers.text.indexOf("技能伤害  +10%/层×10（战栗，上限10层）") >= 0 &&
                    modifiers.text.indexOf("暴走+2 · 本场×2\r单次 忍术 +14%、抗性 +5%") >= 0 &&
                    modifiers.text.indexOf("已识别效果乘算估算") < 0;
                indra.removeBuff(buff(40600930,"暴走+2",0,2));
                indra.removeBuff(buff(40620385,"衰弱",0,2));
                setTimeout(function():void {
                    const between:Boolean = modifiers.text.indexOf("暴走+2 · 本场×2") >= 0 &&
                        modifiers.text.indexOf("衰弱") < 0 && modifiers.text.indexOf("抗性  -12%/层×2") >= 0;
                    indra.addBuff(buff(40600930,"暴走+2"));
                    indra.updateAttribute(growth(14));
                    indra.removeBuff(buff(40600930,"暴走+2",0,2));
                    indra.addBuff(buff(40600925,"暴走Y"));
                    indra.updateAttribute(growth(8));
                    setTimeout(function():void {
                        const switched:Boolean = modifiers.text.indexOf("暴走+2 · 本场×3") >= 0 &&
                            modifiers.text.indexOf("暴走Y · 本场×1\r单次 忍术 +8%、抗性 +5%") >= 0;
                        done(locked && between && switched);
                    },500);
                },500);
            },500);
        }

        private function checkObito(right:Sprite, modifiers:TextField, done:Function):void {
            const roster:Array = UIData.singleton.theirs[0].ninjas;
            const before:Ninja = new Ninja(101);
            before.data.ninjaId = 11006051;
            before.data.playerId = before.data.teamId = 0;
            ninjas[101] = before;
            roster[1].id = 11006051;
            GetOtherUserInfoCommand.ninjas.push(profile(11006051,444));
            setTimeout(function():void {
                (right.getChildByName("portraits") as Sprite).getChildAt(1).dispatchEvent(new MouseEvent(MouseEvent.CLICK,true));
                const loaded:Boolean = hasText(right,"444") && GetOtherUserInfoCommand.calls == 1;
                before.addBuff(buff(40620130,"神威·虚空转移"));
                const attack:Object = {pos:101,baseChangedInfoList:[{type:4,value:25}]};
                before.updateAttribute(attack);
                before.updateAttribute(attack);
                before.updateAttribute({pos:101,baseChangedInfoList:[{type:4,value:10}]});
                const form:NinjaInfo = new NinjaInfo(101,11006062,1400);
                new TransformPlayer().playAction({enterNinjaInfo:form},function(data:Object):void {
                    ninjas[101] = new Ninja(101);
                    ninjas[101].data = data;
                    roster[1].id = data.ninjaId;
                },null,null,null);
                const obito:Ninja = ninjas[101];
                obito.addBuff(buff(40620130,"神威·虚空转移"));
                obito.updateAttribute({pos:101,baseChangedInfoList:[{type:4,value:25}]});
                obito.removeBuff(buff(40620130,"神威·虚空转移",0,2));
                obito.addBuff(buff(40030040,"神威标记"));
                obito.addBuff(buff(40600256,"电伤"));
                obito.addBuff(buff(40600289,"黑炎"));
                obito.addBuff(buff(40550001,"提升7%暴伤（可叠加）",2));
                obito.addBuff(buff(40550002,"提升15%暴击率的概率"));
                obito.updateAttribute({pos:101,baseChangedInfoList:[{type:7,value:-2},{type:5,value:-2}]});
                setTimeout(function():void {
                    const applied:Boolean = hasText(right,"444") && hasText(right,"出手排序值  1400") &&
                        modifiers.text.indexOf("防御  -15%") >= 0 &&
                        modifiers.text.indexOf("抗性  锁到面板 75%（电伤）、-15%") >= 0 &&
                        modifiers.text.indexOf("暴伤  +7%/层×2") >= 0 && modifiers.text.indexOf("暴击  +15%") < 0 &&
                        modifiers.text.indexOf("神威·虚空转移 · 本场×2\r单次 攻击 +25%") >= 0 &&
                        modifiers.text.indexOf("黑炎 · 当前状态×1\r单次 防御 -2%、抗性 -2%") >= 0;
                    const noTarget:Boolean = modifiers.text.indexOf("直伤指数") < 0;
                    UIData.singleton.ours.push({uin:0,serId:0,roleId:0,ninjas:[member(19995002,501,220)]});
                    obito.removeBuff(buff(40600289,"黑炎",0,2));
                    obito.addBuff(buff(40620130,"神威·虚空转移"));
                    obito.addBuff(buff(40630016,"2级暴走"));
                    obito.updateAttribute({pos:101,baseChangedInfoList:[{type:4,value:25},{type:5,value:5}]});
                    setTimeout(function():void {
                        const removed:Boolean = modifiers.text.indexOf("黑炎 · 当前状态") < 0 &&
                            modifiers.text.indexOf("神威·虚空转移 · 本场×3") >= 0 &&
                            modifiers.text.indexOf("直伤指数 116.7（第2次＝100）") >= 0 &&
                            modifiers.text.indexOf("录像拟合 · 卡卡西分身 / 多技能") >= 0;
                        const other:Ninja = new Ninja(101);
                        other.data.ninjaId = 11006062;
                        ninjas[101] = other;
                        setTimeout(function():void {
                            const separate:Boolean = modifiers.text.indexOf("神威·虚空转移") < 0 &&
                                modifiers.text.indexOf("直伤指数") < 0 && !hasText(right,"444");
                            checkJointCurve(right,modifiers,function(joint:Boolean):void {
                                checkRecipients(right,modifiers,function(recipients:Boolean):void {
                                    done(loaded && applied && noTarget && removed && separate && joint && recipients);
                                });
                            });
                        },500);
                    },500);
                },500);
            },500);
        }

        private function checkJointCurve(right:Sprite, modifiers:TextField, done:Function):void {
            const subject:Ninja = new Ninja(101);
            subject.data.ninjaId = 11014511;
            ninjas[101] = subject;
            UIData.singleton.theirs[0].ninjas[1].id = 11014511;
            right.getChildByName("loadProfile").dispatchEvent(new MouseEvent(MouseEvent.CLICK,true));
            const portraits:Sprite = right.getChildByName("portraits") as Sprite;
            portraits.getChildAt(1).dispatchEvent(new MouseEvent(MouseEvent.CLICK,true));
            subject.addBuff(buff(40600930,"暴走+2"));
            subject.updateAttribute(growth(14));
            setTimeout(function():void {
                const outOfSample:Boolean = modifiers.text.indexOf("超出录像样本（8–32次）") >= 0 &&
                    modifiers.text.indexOf("直伤指数") < 0;
                for (var i:int = 1; i < 10; ++i) subject.updateAttribute(growth(14));
                setTimeout(function():void {
                    const conditional:Boolean = modifiers.text.indexOf("直伤指数 119.4（第8次＝100）") >= 0 &&
                        modifiers.text.indexOf("录像拟合 · 雷狱·炎袭 / 目标黑炎同步") >= 0;
                    subject.removeBuff(buff(40600930,"暴走+2",0,2));
                    subject.addBuff(buff(40600925,"暴走Y"));
                    subject.updateAttribute(growth(8));
                    setTimeout(function():void {
                        done(outOfSample && conditional && modifiers.text.indexOf("直伤指数") < 0);
                    },500);
                },500);
            },500);
        }

        private function checkRecipients(right:Sprite, modifiers:TextField, done:Function):void {
            const party:Array = UIData.singleton.theirs[0].ninjas;
            const shisui:Ninja = new Ninja(101);
            shisui.data.ninjaId = 11011821;
            shisui.data.skillList = [21411824];
            ninjas[101] = shisui;
            party[1].id = 11011821;
            const ally:Ninja = ninjas[100];
            shisui.addBuff(buff(40630016,"2级暴走"));
            ally.addBuff(buff(40630016,"2级暴走",1,1,100));
            shisui.addBuff(buff(40600145,"仙人模式",2));
            const together:Object = {pos:101,baseChangedInfoList:[{type:4,value:6},{type:6,value:6},{type:5,value:5}]};
            shisui.updateAttribute(together);
            shisui.updateAttribute(together);
            ally.updateAttribute({pos:100,baseChangedInfoList:[{type:5,value:5},{type:4,value:6},{type:6,value:6}]});
            right.getChildByName("loadProfile").dispatchEvent(new MouseEvent(MouseEvent.CLICK,true));
            const group:Sprite = right.getChildByName("portraits") as Sprite;
            group.getChildAt(1).dispatchEvent(new MouseEvent(MouseEvent.CLICK,true));
            const ownSpeed:String = mismatchedRule ? "速度  +5%（2级暴走）" : "速度  +4%、+5%（2级暴走）";
            const onOwner:Boolean = modifiers.text.indexOf(ownSpeed) >= 0 && modifiers.text.indexOf("追打次数  +2次（2级暴走）") >= 0 &&
                modifiers.text.indexOf("剑跃炎成长 · 本场×1\r单次 攻击 +6%、忍术 +6%") >= 0 &&
                modifiers.text.indexOf("暴走受击成长 · 本场×1\r单次 防御 +5%") >= 0;
            group.getChildAt(0).dispatchEvent(new MouseEvent(MouseEvent.CLICK,true));
            const onlyActual:Boolean = modifiers.text.indexOf("速度  +5%（2级暴走）") >= 0 &&
                modifiers.text.indexOf("剑跃炎成长") < 0 && modifiers.text.indexOf("暴走受击成长 · 本场×1") >= 0;
            ally.addBuff(buff(40600145,"仙人模式",1,1,100));
            ally.removeBuff(buff(40630016,"2级暴走",0,2,100));
            setTimeout(function():void {
                const teamSpeed:Boolean = modifiers.text.indexOf("速度  +2%") >= 0;
                const expired:Boolean = modifiers.text.indexOf("追打次数") < 0 &&
                    modifiers.text.indexOf("+5%（2级暴走）") < 0 && modifiers.text.indexOf("暴走受击成长 · 本场×1") >= 0;
                ally.removeBuff(buff(40600145,"仙人模式",0,2,100));
                setTimeout(function():void {
                    done(onOwner && onlyActual && (mismatchedRule || teamSpeed) && expired &&
                        modifiers.text.indexOf("速度  +") < 0);
                },500);
            },500);
        }

        private static function growth(ninjutsu:int):Object {
            return {pos:101,baseChangedInfoList:[{type:6,value:ninjutsu},{type:7,value:5}]};
        }

        private static function report(ok:Boolean, result:String):void { ExternalInterface.call("statsResult",ok,result); }
    }
}
