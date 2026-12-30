package flashlite {
    import flash.display.DisplayObject;
    import flash.display.DisplayObjectContainer;
    import flash.display.MovieClip;
    import flash.display.Stage;
    import flash.events.Event;
    import flash.utils.Dictionary;
    import flash.utils.getDefinitionByName;

    /**
     * Visual only. Keep the native playheads, effects, events and asset
     * acquisition alive. No generic walk over the HUD or other game panels.
     */
    public final class ReducedEffects {
        private static const P:String = "com.tencent.morefun.naruto.plugin.";
        private static const FRAMEWORK:String = "com.tencent.morefun.framework.apf.core.facade.Facade";
        private static var players:Dictionary = new Dictionary(true);
        private static var paused:Dictionary = new Dictionary(true);
        private static var epoch:uint, onStreet:Boolean;
        private static var manager:Class, renderType:Class, userTitle:Class, honorTitle:Class;
        private static var stage:Stage, faded:Array = [];

        private static function find(path:String):Class {
            try { return getDefinitionByName(path) as Class; } catch (e:Error) {}
            return null;
        }

        public static function update(street:Boolean, battle:Boolean):void {
            if (!street && !onStreet && !battle && !stage) return;
            if (street || onStreet) {
                ++epoch;
                if (street) {
                    try { streetUpdate(); } catch (e:Error) {}
                }
                releaseStreet();
                onStreet = street;
            }
            var target:Stage;
            if (battle) {
                try {
                    if (!manager) manager = find(P + "motion.manager.FightManagerCenter");
                    if (!renderType) renderType = find("com.tencent.morefun.naruto.mmefile.render.MmeAssetRender");
                    if (manager && renderType && manager["sceneMgr"]) {
                        var layers:Class = find(P + "ui.layer.LayerManager");
                        if (layers) target = layers["singleton"].stage as Stage;
                    }
                } catch (error:Error) {}
            }
            attach(target);
        }

        private static function streetUpdate():void {
            var app:Class = find("base.ApplicationData"), scenes:Class = find("world.SceneConfig");
            var facade:Class = find(FRAMEWORK);
            if (!app || !scenes || !facade) return;
            var data:Object = app["singleton"].globelInfo;
            if (!data || data.sceneId != data.sceneToId || data.sceneId <= 0) return;
            var id:int = int(data.sceneId);
            if (scenes["isPvpBattleField"](id) || scenes["isPvpBattleFieldArena"](id) ||
                scenes["isBattleFieldScene"](id) || scenes["isTowerBattleField"](id) ||
                scenes["isWorldBoss"](id)) return;
            var model:Object = facade["getInstance"]().model.retrieveModel("player.PlayerModel");
            if (!model || !model.selfPlayer) return;
            var self:Object = model.selfPlayer.getData();
            if (!self || !uint(self.uin)) return;
            if (!userTitle) userTitle = find(P + "exui.base.UserTitle");
            if (!honorTitle) honorTitle = find(P + "exui.base.HonorTitle");
            for each (var view:Object in model.players) {
                try {
                    if (!view || view === model.selfPlayer || !view.stage || !view.isInViewPoint ||
                        !view.visible || model.selfFollowPlayerList.indexOf(view) >= 0) continue;
                    var actor:Object = view.getData();
                    if (!actor || !uint(actor.uin) || actor.uin == self.uin) continue;
                    if (actor.teamId && actor.teamId != "0" &&
                        (actor.teamId == self.teamId || actor.teamId == model.selfTeamId)) continue;
                    // PlayerView instances can be pooled for another character.
                    // Scope saved flags to the actual data instance, not just the slot.
                    var state:Object = players[view];
                    if (state && state.actor !== actor) {
                        delete players[view];
                        state = null;
                    }
                    if (view.largeMmeVisible) {
                        view.largeMmeVisible = false;
                        if (!state) players[view] = state = {actor:actor};
                    }
                    if (state) state.seen = epoch;
                    freezeTitles(view as DisplayObjectContainer);
                } catch (error:Error) {}
            }
        }

        // BasePlayer's head container is a direct child. Only visit known
        // title widgets and the animation inside, never a pet, name or badge.
        private static function freezeTitles(view:DisplayObjectContainer):void {
            if (!view || !(userTitle || honorTitle)) return;
            for (var i:int = 0; i < view.numChildren; ++i) {
                var head:DisplayObjectContainer = view.getChildAt(i) as DisplayObjectContainer;
                if (!head || !head.visible) continue;
                for (var k:int = 0; k < head.numChildren; ++k) {
                    var item:DisplayObject = head.getChildAt(k);
                    if ((userTitle && item is userTitle) || (honorTitle && item is honorTitle))
                        freeze(item as DisplayObjectContainer, 0);
                }
            }
        }

        private static function freeze(root:DisplayObjectContainer, depth:int):void {
            if (!root || !root.visible) return;
            for (var i:int = 0; i < root.numChildren; ++i) {
                var child:DisplayObjectContainer = root.getChildAt(i) as DisplayObjectContainer;
                if (!child) continue;
                var mc:MovieClip = child as MovieClip;
                if (mc && mc.totalFrames > 1 && "isPlaying" in mc) {
                    if (mc["isPlaying"]) {
                        mc.stop();
                        paused[mc] = {frame:mc.currentFrame, seen:epoch};
                    } else if (paused[mc]) paused[mc].seen = epoch;
                }
                if (depth < 3) freeze(child, depth + 1);
            }
        }

        private static function releaseStreet():void {
            for (var view:Object in players) {
                var state:Object = players[view];
                if (state.seen == epoch) continue;
                delete players[view];
                try {
                    if (view.getData() === state.actor && view.isInViewPoint && !view.largeMmeVisible)
                        view.largeMmeVisible = true;
                } catch (e:Error) {}
            }
            for (var clip:Object in paused) {
                var saved:Object = paused[clip];
                if (saved.seen == epoch) continue;
                delete paused[clip];
                try {
                    if (clip.parent && !clip.isPlaying && clip.currentFrame == saved.frame) clip.play();
                } catch (error:Error) {}
            }
        }

        private static function attach(next:Stage):void {
            if (stage === next) return;
            if (stage) {
                stage.removeEventListener(Event.ENTER_FRAME, restore);
                stage.removeEventListener(Event.EXIT_FRAME, dim);
                stage.removeEventListener(Event.DEACTIVATE, restore);
                restore();
            }
            stage = next;
            if (stage) {
                stage.addEventListener(Event.ENTER_FRAME, restore, false, int.MAX_VALUE);
                stage.addEventListener(Event.EXIT_FRAME, dim, false, -10000);
                stage.addEventListener(Event.DEACTIVATE, restore);
            }
        }

        private static function restore(e:Event = null):void {
            for each (var state:Object in faded) {
                try {
                    if (state.item.alpha == state.reduced) state.item.alpha = state.original;
                } catch (error:Error) {}
            }
            faded.length = 0;
        }

        private static function dim(e:Event):void {
            if (faded.length) restore();
            try {
                var scene:Object = manager["sceneMgr"];
                if (!scene) return;
                // Face, arena and skill effect containers all contain a
                // central Sprite that must remain intact for bodies and UI.
                // Only their direct MME leaves represent the overlays.
                attenuate(scene.faceEffect, 0);
                attenuate(scene.content, 0); // looping environment overlay
                attenuate(scene.effect, .30); // keep enchantment and dodge cues
                var ninjas:Object = manager["ninjaMgr"];
                if (ninjas) {
                    for each (var unit:Object in ninjas.getNinjaMap()) {
                        if (unit && unit.stage === stage) attenuate(unit.skillEffect, 0);
                    }
                }
            } catch (error:Error) { restore(); }
        }

        private static function attenuate(root:DisplayObjectContainer, factor:Number):void {
            if (!root || !root.visible || root.stage !== stage) return;
            for (var i:int = 0; i < root.numChildren; ++i) {
                var item:DisplayObject = root.getChildAt(i);
                if (!(item is renderType) || !item.visible || item.alpha <= 0) continue;
                var value:Number = item.alpha;
                item.alpha = value * factor;
                faded.push({item:item, original:value, reduced:item.alpha});
            }
        }
    }
}
