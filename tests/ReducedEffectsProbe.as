package com.tencent.morefun.framework.apf.core.facade {
    public class Facade {
        public static var players:Object;
        public static function getInstance():Object {
            return {model:{retrieveModel:function(id:String):Object {
                return id == "player.PlayerModel" ? Facade.players : null;
            }}};
        }
    }
}

package base {
    public class ApplicationData {
        public static var singleton:Object = {globelInfo:{sceneId:1, sceneToId:1}};
    }
}

package world {
    public class SceneConfig {
        public static function isPvpBattleField(id:int):Boolean { return id == 2; }
        public static function isPvpBattleFieldArena(id:int):Boolean { return false; }
        public static function isBattleFieldScene(id:int):Boolean { return false; }
        public static function isTowerBattleField(id:int):Boolean { return false; }
        public static function isWorldBoss(id:int):Boolean { return false; }
    }
}

package com.tencent.morefun.naruto.mmefile.render {
    import flash.display.Sprite;
    public class MmeAssetRender extends Sprite {}
}

package com.tencent.morefun.naruto.plugin.exui.base {
    import flash.display.Sprite;
    public class UserTitle extends Sprite {}
}

package probes {
    import flash.display.MovieClip;
    public class TitleBackground extends MovieClip {}
}

package probes {
    import flash.display.Sprite;
    public class StreetActor extends Sprite {
        public var isInViewPoint:Boolean = true, largeMmeVisible:Boolean = true;
        private var data:Object;
        public function StreetActor(uin:int, team:String) {
            data = {uin:uin, teamId:team};
        }
        public function getData():Object { return data; }
    }
}

package probes {
    import base.ApplicationData;
    import com.tencent.morefun.framework.apf.core.facade.Facade;
    import com.tencent.morefun.naruto.mmefile.render.MmeAssetRender;
    import com.tencent.morefun.naruto.plugin.exui.base.UserTitle;
    import com.tencent.morefun.naruto.plugin.motion.manager.FightManagerCenter;
    import flash.display.Sprite;
    import flashlite.ReducedEffects;

    public class ReducedEffectsProbe extends Sprite {
        private var hero:StreetActor = new StreetActor(1, "A");
        private var friend:StreetActor = new StreetActor(2, "A");
        private var passer:StreetActor = new StreetActor(3, "B");
        private var hidden:StreetActor = new StreetActor(4, "0");
        private var follower:StreetActor = new StreetActor(5, "0");
        private var title:TitleBackground = new TitleBackground();
        private var environment:MmeAssetRender = new MmeAssetRender(), overlay:MmeAssetRender = new MmeAssetRender();
        private var skill:MmeAssetRender = new MmeAssetRender(), arena:MmeAssetRender = new MmeAssetRender();
        private var buff:MmeAssetRender = new MmeAssetRender(), unit:Sprite = new Sprite();
        private var scene:Object, check:Function;

        public function init(assertion:Function):void {
            check = assertion;
            var head:Sprite = new Sprite(), widget:UserTitle = new UserTitle();
            hidden.largeMmeVisible = false;
            addChild(hero); addChild(friend); addChild(passer); addChild(hidden); addChild(follower);
            passer.addChild(head); head.addChild(widget); widget.addChild(title);
            title.play();
            Facade.players = {selfPlayer:hero, selfTeamId:"A", players:[hero, friend, passer, hidden, follower],
                selfFollowPlayerList:[follower]};
            var front:Sprite = new Sprite(), content:Sprite = new Sprite(), field:Sprite = new Sprite();
            addChild(content); content.addChild(front); front.addChild(field);
            content.addChild(environment); front.addChild(overlay); field.addChild(arena);
            overlay.alpha = .5;
            field.addChild(unit); unit.addChild(skill);
            var center:Sprite = new Sprite();
            unit.addChild(center); center.addChild(buff);
            scene = {content:content, faceEffect:front, effect:field};
            FightManagerCenter.sceneMgr = scene;
            ReducedEffects.update(true, true);
            check(!passer.largeMmeVisible && !hidden.largeMmeVisible &&
                hero.largeMmeVisible && friend.largeMmeVisible && follower.largeMmeVisible, "street exclusions");
            check(title.totalFrames == 2 && !Object(title).isPlaying, "title not paused");
        }

        public function get skillEffect():Sprite { return unit; }

        public function step(tick:int):void {
            check(overlay.alpha == .5 && skill.alpha == 1 && buff.alpha == 1 &&
                arena.alpha == 1 && environment.alpha == 1, "native frame saw dimmed effects");
            if (tick == 8) {
                passer.getData().teamId = "A";
                ReducedEffects.update(true, true);
                check(passer.largeMmeVisible && Object(title).isPlaying, "teammate restoration");
            }
            if (tick == 14) {
                passer.getData().teamId = "0";
                ApplicationData.singleton.globelInfo = {sceneId:2, sceneToId:2};
                ReducedEffects.update(true, true);
                check(passer.largeMmeVisible, "PVP street filtering");
            }
            if (tick == 17) {
                ApplicationData.singleton.globelInfo = {sceneId:1, sceneToId:1};
                ReducedEffects.update(true, true);
                check(!passer.largeMmeVisible, "map resume");
                ReducedEffects.update(false, true);
                check(passer.largeMmeVisible && !hidden.largeMmeVisible && Object(title).isPlaying, "street disabled");
            }
            if (tick == 130) FightManagerCenter.sceneMgr = null;
        }

        public function examine(tick:int):void {
            if (tick < 125) {
                check(overlay.alpha == 0 && environment.alpha == 0 && arena.alpha > .25 &&
                    arena.alpha < .35 && buff.alpha == 1 && unit.alpha == 1, "scene overlay or status");
                check(skill.alpha == (tick < 69 ? 1 : 0), "skill attenuation");
            }
            if (tick == 125) ReducedEffects.update(false, false);
            if (tick >= 125) check(overlay.alpha == .5 && skill.alpha == 1 && arena.alpha == 1, "effects disabled");
        }
    }
}
