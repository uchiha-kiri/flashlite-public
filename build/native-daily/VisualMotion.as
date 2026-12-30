package flashlite {
    import flash.display.Bitmap;
    import flash.display.DisplayObject;
    import flash.display.DisplayObjectContainer;
    import flash.display.Stage;
    import flash.events.Event;
    import flash.events.MouseEvent;
    import flash.events.TimerEvent;
    import flash.geom.Matrix;
    import flash.utils.Dictionary;
    import flash.utils.Timer;
    import flash.utils.getDefinitionByName;
    import flash.utils.getTimer;

    /**
     * Optional visual half-step. Never set stage.frameRate or advance an
     * animation. A native frame samples poses A and B, presents their midpoint
     * and one timer repaint reveals B. Restore before the next native tick
     * even if the timer was throttled. Only display children are offset; the
     * map, pathing entities and battle units retain their actual coordinates.
     */
    public final class VisualMotion {
        private static const P:String = "com.tencent.morefun.naruto.plugin.";
        private static var enabled:Boolean, host:Stage;
        private static var mapClass:Class, elementClass:Class, managerClass:Class;
        private static var mapView:DisplayObjectContainer;
        private static var discovery:Timer, present:Timer;
        private static var history:Dictionary = new Dictionary(true);
        // Do not store the actual parent in a weak-key history value: a
        // parent strongly owns the child and would pin the whole old scene.
        private static var ids:Dictionary = new Dictionary(true), nextId:uint;
        private static var changed:Array = [];
        private static var serial:uint, last:int, lastMotion:int, previousWidth:int, previousHeight:int;
        private static var sampled:uint, repaints:uint, missed:uint, rejected:uint;
        private static var awaiting:Boolean, extraRenders:uint;
        private static var actors:uint, cameras:uint, bones:uint, bodies:uint;
        private static var count:int;

        public static function install():void {
            if (discovery) return;
            discovery = new Timer(1000);
            discovery.addEventListener(TimerEvent.TIMER, locate);
            // Keep one clock running during motion. In the shipped SWF 13
            // runtime, restarting a one-shot on every tick can postpone it
            // until the following ENTER_FRAME. The timer never drives logic.
            present = new Timer(8);
            present.addEventListener(TimerEvent.TIMER, finish);
        }

        public static function setEnabled(value:Boolean):void {
            install();
            if (value == enabled) return;
            enabled = value;
            if (enabled) {
                locate();
                discovery.start();
            } else {
                discovery.stop();
                attach(null);
                managerClass = mapClass = elementClass = null;
            }
        }

        // RENDER callbacks acknowledge Flash's repaint, not monitor presents.
        public static function stats():Object {
            return {enabled:enabled, attached:host != null, samples:sampled,
                repaintRequests:repaints, extraRenders:extraRenders, interrupted:missed, skipped:rejected,
                mapActors:actors, cameras:cameras, battleLayers:bones, battleMoves:bodies};
        }

        private static function lookup(path:String):Class {
            try { return getDefinitionByName(path) as Class; } catch (e:Error) {}
            return null;
        }

        private static function locate(e:TimerEvent = null):void {
            if (!enabled) return;
            try {
                var layers:Class = lookup(P + "ui.layer.LayerManager");
                if (!layers || !layers["singleton"]) return;
                attach(layers["singleton"].stage as Stage);
                if (!host) return;
                if (!managerClass) managerClass = lookup(P + "motion.manager.FightManagerCenter");
                if (!mapClass) mapClass = lookup(P + "map.views.MapView");
                if (!elementClass) elementClass = lookup("map.element.BaseMapElement");
                if (mapClass && (!mapView || mapView.stage !== host)) mapView = findMap();
            } catch (error:Error) { ++rejected; }
        }

        // Resolve the public MapView once per scene, not once per frame.
        private static function findMap():DisplayObjectContainer {
            var queue:Array = [host], visit:int = 0;
            for (var k:int = 0; k < queue.length && visit < 4096; ++k) {
                var node:DisplayObjectContainer = queue[k];
                for (var i:int = 0; i < node.numChildren && ++visit <= 4096; ++i) {
                    var child:DisplayObjectContainer = node.getChildAt(i) as DisplayObjectContainer;
                    if (!child) continue;
                    if (child is mapClass) return child;
                    if (child.numChildren) queue.push(child);
                }
            }
            return null;
        }

        private static function attach(next:Stage):void {
            if (host === next) return;
            present.stop();
            if (host) {
                host.removeEventListener(Event.ENTER_FRAME, resetPose);
                host.removeEventListener(Event.EXIT_FRAME, sample);
                host.removeEventListener(Event.RENDER, observeRender);
                host.removeEventListener(MouseEvent.MOUSE_DOWN, resetPose, true);
                host.removeEventListener(MouseEvent.MOUSE_UP, resetPose, true);
                host.removeEventListener(Event.DEACTIVATE, resetPose);
                host.removeEventListener(Event.RESIZE, resetPose);
            }
            resetPose(null);
            history = new Dictionary(true);
            ids = new Dictionary(true);
            mapView = null;
            host = next;
            last = 0;
            if (host) {
                host.addEventListener(Event.ENTER_FRAME, resetPose, false, int.MAX_VALUE);
                host.addEventListener(Event.EXIT_FRAME, sample, false, int.MIN_VALUE);
                host.addEventListener(Event.RENDER, observeRender);
                host.addEventListener(MouseEvent.MOUSE_DOWN, resetPose, true, int.MAX_VALUE);
                host.addEventListener(MouseEvent.MOUSE_UP, resetPose, true, int.MAX_VALUE);
                host.addEventListener(Event.DEACTIVATE, resetPose);
                host.addEventListener(Event.RESIZE, resetPose);
            }
        }

        private static function resetPose(e:Event):void {
            awaiting = false;
            if (changed.length) {
                ++missed;
                restore();
            }
            if (e && (e.type == Event.RESIZE || e.type == Event.DEACTIVATE)) last = 0;
        }

        private static function finish(e:TimerEvent):void {
            var now:int = getTimer();
            if (!changed.length) {
                if (now - lastMotion > 400) present.stop();
                return;
            }
            if (now - last < 8) return;
            restore();
            ++repaints;
            awaiting = true;
            host.invalidate();
            e.updateAfterEvent();
        }

        private static function observeRender(e:Event):void {
            if (!awaiting) return;
            awaiting = false;
            ++extraRenders;
        }

        private static function id(node:Object):uint {
            if (!node) return 0;
            var value:uint = uint(ids[node]);
            if (value == 0) ids[node] = value = ++nextId;
            return value;
        }

        private static function restore():void {
            for (var i:int = changed.length - 1; i >= 0; --i) {
                var item:Object = changed[i];
                try {
                    var target:DisplayObject = item.target;
                    var actual:Matrix = target.transform.matrix;
                    // An async asset loader can reuse a layer before our timer.
                    // Never overwrite a newer pose with the saved transform.
                    if (actual && same(actual, item.mid)) target.transform.matrix = item.full;
                } catch (e:Error) { ++rejected; }
            }
            changed.length = 0;
        }

        private static function same(a:Matrix, b:Matrix):Boolean {
            return a.a == b.a && a.b == b.b && a.c == b.c && a.d == b.d && a.tx == b.tx && a.ty == b.ty;
        }

        private static function apply(node:DisplayObject, full:Matrix, mid:Matrix):Boolean {
            if (same(full, mid) || !node.visible || !node.parent || node.mask) return false;
            node.transform.matrix = mid;
            // Flash rounds pixel positions to twips. Compare with actual readback.
            changed.push({target:node, full:full, mid:node.transform.matrix});
            return true;
        }

        private static function sample(e:Event):void {
            if (!enabled || !host) return;
            resetPose(null);
            var now:int = getTimer(), elapsed:int = now - last;
            ++serial;
            var stable:Boolean = last && elapsed >= 14 && elapsed <= 58 &&
                previousWidth == host.stageWidth && previousHeight == host.stageHeight;
            last = now;
            previousWidth = host.stageWidth;
            previousHeight = host.stageHeight;
            var rate:Number = host.frameRate;
            if (!stable || rate < 23 || rate > 31) return;
            try {
                ++sampled;
                count = 0;
                var manager:Object = managerClass ? managerClass["ninjaMgr"] : null;
                if (manager) sampleFight(manager);
                else if (mapView && mapView.stage === host && mapView.visible) sampleMap();
                if (!changed.length) return;
                if (getTimer() - now >= 8) { ++rejected; restore(); return; }
                lastMotion = now;
                if (!present.running) present.start();
            } catch (error:Error) {
                ++rejected;
                restore();
            }
        }

        // Offset the children in the local coordinate system. Do not touch the
        // owner's x/y setters: Ninja.x, for example, also updates combat UI.
        private static function displacement(node:DisplayObjectContainer, limit:int):Boolean {
            if (!node.visible || !node.numChildren) return false;
            var a:Matrix = node.transform.matrix;
            if (!a) return false;
            var old:Object = history[node], prev:Matrix = old ? old.matrix : null;
            var owner:uint = id(node.parent);
            var valid:Boolean = old && old.tick + 1 == serial && old.parent == owner;
            if (!old) history[node] = old = {};
            old.matrix = a;
            old.tick = serial;
            old.parent = owner;
            if (!valid || prev.a != a.a || prev.b != a.b || prev.c != a.c || prev.d != a.d) return false;
            var dx:Number = prev.tx - a.tx, dy:Number = prev.ty - a.ty;
            if ((dx == 0 && dy == 0) || dx * dx + dy * dy > limit * limit || node.numChildren > 72) return false;
            var det:Number = a.a * a.d - a.b * a.c;
            if (Math.abs(det) < .01) return false;
            var x:Number = .5 * (a.d*dx - a.c*dy) / det, y:Number = .5 * (a.a*dy - a.b*dx) / det;
            var applied:Boolean = false;
            for (var i:int = 0; i < node.numChildren; ++i) {
                var child:DisplayObject = node.getChildAt(i);
                var full:Matrix = child.transform.matrix;
                if (!full) continue;
                var mid:Matrix = full.clone();
                mid.tx += x;
                mid.ty += y;
                if (apply(child, full, mid)) applied = true;
            }
            return applied;
        }

        private static function sampleMap():void {
            if (!elementClass) return;
            var map:Object = mapView;
            for each (var layer:DisplayObjectContainer in map.layers) {
                if (!layer || !layer.visible) continue;
                for (var i:int = 0; i < layer.numChildren; ++i) {
                    var entity:DisplayObjectContainer = layer.getChildAt(i) as DisplayObjectContainer;
                    if (!entity || !(entity is elementClass)) continue;
                    if (displacement(entity, 38)) ++actors;
                    var unit:Object = entity;
                    if (unit.needPopupContainer) {
                        var popup:DisplayObjectContainer = unit.popupContainer as DisplayObjectContainer;
                        if (popup && popup.stage === host) displacement(popup, 38);
                    }
                }
            }
            if (displacement(mapView, 64)) ++cameras;
        }

        private static function sampleFight(manager:Object):void {
            for each (var unit:Object in manager.getNinjaMap()) {
                if (!unit || !unit.visible || unit.stage !== host) continue;
                var body:DisplayObjectContainer = unit.body as DisplayObjectContainer;
                if (!body || !body.visible || !body.numChildren) continue;
                var effect:DisplayObjectContainer = unit.effect as DisplayObjectContainer;
                if (effect && displacement(effect, 128)) ++bodies;
                var renderer:Object = body.getChildAt(0);
                if (!(renderer is DisplayObjectContainer) || !("getCurrFrame" in renderer) ||
                    !("getCurrActionName" in renderer)) continue;
                var action:String = String(renderer.getCurrActionName()), frame:int = int(renderer.getCurrFrame());
                if (!action || frame < 0) continue;
                layers(renderer as DisplayObjectContainer, action, frame, 0);
            }
        }

        // Only interpolate persistent layers from adjacent poses of one action.
        // Ignore frame jumps, sword flashes, mirrored cuts and scale collapses.
        private static function layers(root:DisplayObjectContainer, action:String, frame:int, depth:int):void {
            var owner:uint = id(root);
            for (var i:int = 0; i < root.numChildren && ++count <= 768; ++i) {
                var child:DisplayObject = root.getChildAt(i);
                if (!child.visible || child.alpha <= .01) continue;
                // The MME renderer pools sprites by layer index, not asset.
                // A change of bitmap on the same layer is a cut, so do not
                // tween its registration point as if it were the same limb.
                var container:DisplayObjectContainer = child as DisplayObjectContainer;
                var image:Bitmap = container && container.numChildren == 1 ?
                    container.getChildAt(0) as Bitmap : child as Bitmap;
                var texture:uint = image ? id(image.bitmapData) : 0;
                var a:Matrix = child.transform.matrix;
                if (!a) continue;
                var rec:Object = history[child], prev:Matrix = rec ? rec.matrix : null;
                var valid:Boolean = rec && rec.parent == owner && rec.texture == texture && rec.tick + 1 == serial &&
                    rec.action == action && rec.frame + 1 == frame;
                if (!rec) history[child] = rec = {};
                rec.matrix = a;
                rec.parent = owner;
                rec.texture = texture;
                rec.tick = serial;
                rec.action = action;
                rec.frame = frame;
                if (valid && !same(prev, a)) {
                    var mid:Matrix = between(prev, a);
                    if (mid && apply(child, a, mid)) ++bones;
                }
                if (depth < 5 && container && !image)
                    layers(container, action, frame, depth + 1);
            }
        }

        private static function between(a:Matrix, b:Matrix):Matrix {
            var dx:Number = b.tx - a.tx, dy:Number = b.ty - a.ty;
            if (dx*dx + dy*dy > 80*80 || (a.a*a.d-a.b*a.c)*(b.a*b.d-b.b*b.c) <= .0001) return null;
            // Average each oriented basis by its shortest angular arc and
            // interpolate length separately, avoiding shrink on rotation.
            var x:Number = a.a*b.a + a.b*b.b, y:Number = a.c*b.c + a.d*b.d;
            if (x <= 0 || y <= 0) return null;
            var ax:Number = Math.sqrt(a.a*a.a + a.b*a.b), bx:Number = Math.sqrt(b.a*b.a + b.b*b.b);
            var ay:Number = Math.sqrt(a.c*a.c + a.d*a.d), by:Number = Math.sqrt(b.c*b.c + b.d*b.d);
            if (ax > 2*bx || bx > 2*ax || ay > 2*by || by > 2*ay) return null;
            var sx:Number = .5*(ax+bx)/Math.sqrt(2 + 2*x/(ax*bx));
            var sy:Number = .5*(ay+by)/Math.sqrt(2 + 2*y/(ay*by));
            return new Matrix((a.a/ax+b.a/bx)*sx, (a.b/ax+b.b/bx)*sx,
                              (a.c/ay+b.c/by)*sy, (a.d/ay+b.d/by)*sy, a.tx+dx*.5, a.ty+dy*.5);
        }
    }
}
