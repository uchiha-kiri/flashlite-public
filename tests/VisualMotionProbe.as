package com.tencent.morefun.naruto.plugin.ui.layer {
    public class LayerManager { public static var singleton:Object = {}; }
}

package com.tencent.morefun.naruto.plugin.motion.manager {
    public class FightManagerCenter { public static var ninjaMgr:Object, sceneMgr:Object; }
}

package com.tencent.morefun.naruto.plugin.map.views {
    import flash.display.Sprite;
    public class MapView extends Sprite {
        public var layers:Vector.<Sprite> = new Vector.<Sprite>();
    }
}

package map.element {
    import flash.display.Sprite;
    public class BaseMapElement extends Sprite {
        public var needPopupContainer:Boolean = true;
        public var popupContainer:Sprite = new Sprite();
    }
}

package probes {
    import flash.display.Sprite;
    public class Renderer extends Sprite {
        public var frame:int, action:String = "idle";
        public function getCurrFrame():int { return frame; }
        public function getCurrActionName():String { return action; }
    }
}

package {
    import com.tencent.morefun.naruto.plugin.ui.layer.LayerManager;
    import com.tencent.morefun.naruto.plugin.motion.manager.FightManagerCenter;
    import com.tencent.morefun.naruto.plugin.map.views.MapView;
    import flash.display.Bitmap;
    import flash.display.BitmapData;
    import flash.display.Sprite;
    import flash.events.Event;
    import flash.external.ExternalInterface;
    import flash.utils.getTimer;
    import flashlite.VisualMotion;
    import map.element.BaseMapElement;
    import probes.Renderer;
    import probes.ReducedEffectsProbe;
    public class VisualMotionProbe extends Sprite {
        private var map:MapView = new MapView(), entity:BaseMapElement = new BaseMapElement();
        private var street:Sprite = new Sprite(), label:Sprite = new Sprite(), icon:Sprite = new Sprite();
        private var actors:Sprite = new Sprite(), popup:Sprite = new Sprite();
        private var effect:Sprite = new Sprite(), body:Sprite = new Sprite(), arm:Sprite = new Sprite();
        private var renderer:Renderer = new Renderer();
        private var art:Bitmap = new Bitmap(new BitmapData(10, 10, false, 0xff8800));
        private var tick:int, start:int, mapHits:int, fightHits:int, errors:Array = [];
        private var expectedActor:Number = 0, expectedCamera:Number = 0, expectedArm:Number = 0;
        private var expectedEffect:Number = 0;
        private var rate:Number;
        private var fx:ReducedEffectsProbe = new ReducedEffectsProbe();
        private var displayedMap:int, displayedFight:int, midpointTick:int;

        public function VisualMotionProbe() {
            loaderInfo.uncaughtErrorEvents.addEventListener("uncaughtError", function(e:Object):void {
                e.preventDefault();
                ExternalInterface.call("probeResult", {errors:[String(e.error)], tick:tick});
            });
            if (stage) startProbe(); else addEventListener(Event.ADDED_TO_STAGE, startProbe);
        }

        private function startProbe(e:Event = null):void {
            rate = stage.frameRate;
            LayerManager.singleton.stage = stage;
            addChild(map);
            map.addChild(street); map.addChild(actors); map.addChild(popup);
            map.layers.push(street, actors, popup);
            actors.addChild(entity); entity.addChild(icon);
            popup.addChild(entity.popupContainer); entity.popupContainer.addChild(label);
            addChild(effect); effect.addChild(body); body.addChild(renderer); renderer.addChild(arm);
            arm.addChild(art);
            for each (var item:Sprite in [icon, label, arm]) {
                item.graphics.beginFill(0xff6600);
                item.graphics.drawRect(0, 0, 9, 9);
            }
            VisualMotion.install();
            check(!VisualMotion.stats().enabled, "default enabled");
            VisualMotion.setEnabled(true);
            addChild(fx);
            fx.init(check);
            stage.addEventListener(Event.ENTER_FRAME, step);
            stage.addEventListener(Event.EXIT_FRAME, examine, false, int.MIN_VALUE);
            stage.addEventListener(Event.RENDER, paint);
            start = getTimer();
        }

        private function check(ok:Boolean, why:String):void {
            if (!ok && errors.length < 8) errors.push(tick + " " + why);
        }

        private function step(e:Event):void {
            check(stage.frameRate == rate, "changed game clock");
            check(icon.x == 0 && label.x == 0 && actors.x == 0 && street.x == 0, "map restoration");
            check(arm.x == expectedArm && body.x == 0, "fight restoration");
            ++tick;
            fx.step(tick);
            if (tick <= 68) {
                expectedActor += tick == 44 ? 160 : 8;
                expectedCamera -= tick == 44 ? 180 : 4;
                map.x = expectedCamera;
                entity.x = entity.popupContainer.x = expectedActor;
            } else {
                if (tick == 69) FightManagerCenter.ninjaMgr = {
                    getNinjaMap:function():Array { return [{visible:true, stage:effect.stage, body:body,
                        effect:effect, skillEffect:fx.skillEffect}]; }
                };
                expectedEffect += 10;
                effect.x = expectedEffect;
                ++renderer.frame;
                if (tick == 92) renderer.action = "strike";
                if (tick == 101) art.bitmapData = new BitmapData(7, 10, false, 0x00ffcc);
                expectedArm += 6;
                arm.x = expectedArm;
                arm.rotation += 3;
            }
        }

        private function paint(e:Event):void {
            if (tick <= 68) {
                if (icon.x == -4 && street.x == 2) midpointTick = tick;
                else if (midpointTick == tick && icon.x == 0 && street.x == 0) ++displayedMap;
            } else {
                if (arm.x == expectedArm - 3 && body.x == -5) midpointTick = tick;
                else if (midpointTick == tick && arm.x == expectedArm && body.x == 0) ++displayedFight;
            }
        }

        private function examine(e:Event):void {
            stage.invalidate();
            fx.examine(tick);
            check(entity.x == expectedActor && entity.popupContainer.x == expectedActor &&
                map.x == expectedCamera && effect.x == expectedEffect, "touched simulation");
            if (tick == 44) check(icon.x == 0 && actors.x == 0, "teleport blended");
            if (tick == 92) check(arm.x == expectedArm, "cross-action blend");
            if (tick == 101) check(arm.x == expectedArm, "cross-asset blend");
            if (tick <= 68 && icon.x == -4 && actors.x == 2 && street.x == 2 && label.x == -4) ++mapHits;
            if (tick >= 69 && arm.x == expectedArm - 3 && body.x == -5) ++fightHits;
            if (tick == 129) {
                VisualMotion.setEnabled(false);
                check(arm.x == expectedArm && body.x == 0, "disable restoration");
            }
            if (tick > 129) check(arm.x == expectedArm && body.x == 0, "disabled replay");
            if (tick == 135) {
                check(mapHits >= 35 && fightHits >= 35, "missing midpoint poses");
                check(displayedMap >= 10 && displayedFight >= 20, "missing alternating RENDER poses");
                var stats:Object = VisualMotion.stats();
                check(!stats.enabled && !stats.attached && stats.extraRenders >= 35, "no timely repaints");
                stage.removeEventListener(Event.EXIT_FRAME, examine);
                stage.removeEventListener(Event.ENTER_FRAME, step);
                stage.removeEventListener(Event.RENDER, paint);
                ExternalInterface.call("probeResult", {stats:stats, errors:errors, mapHits:mapHits,
                    displayedMap:displayedMap, displayedFight:displayedFight,
                    fightHits:fightHits, ticks:tick, rate:rate, elapsed:getTimer()-start});
            }
        }
    }
}
