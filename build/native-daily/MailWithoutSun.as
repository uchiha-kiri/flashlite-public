package flashlite.mail {
    import flash.display.DisplayObject;
    import flash.display.DisplayObjectContainer;
    import flash.events.Event;
    import flash.events.MouseEvent;
    import flash.geom.Rectangle;
    import flash.utils.Dictionary;
    import flash.utils.getDefinitionByName;
    import flash.utils.setTimeout;
    import flash.utils.clearTimeout;

    public final class MailWithoutSun {
        private static const PREFIX:String = "com.tencent.morefun.naruto.plugin.mail.";
        private static const LABEL:String = "<b>领取非日印邮件</b>";
        private static const owners:Dictionary = new Dictionary(true);
        private static var active:MailWithoutSun;

        private var owner:Object;
        private var button:Object;
        private var nativeDelete:DisplayObject;
        private var originalDeleteX:Number;
        private var queue:Array = [];
        private var pending:Object;
        private var pendingMail:Object;
        private var timeout:uint;
        private var count:int;

        private static function cls(name:String):Class { return getDefinitionByName(name) as Class; }
        private static function tip(text:String):void { cls("com.tencent.morefun.naruto.util.GameTip")["show"](text); }

        public static function attach(owner:Object):void {
            if (owners[owner]) return;
            try { owners[owner] = new MailWithoutSun(owner); } catch (error:Error) {}
        }

        public static function detach(owner:Object):void {
            var instance:MailWithoutSun = owners[owner];
            if (!instance) return;
            instance.button.removeEventListener(MouseEvent.CLICK, instance.click);
            if (instance.button.parent) instance.button.parent.removeChild(instance.button);
            instance.button.dispose();
            if (instance.nativeDelete.parent) instance.nativeDelete.x = instance.originalDeleteX;
            delete owners[owner];
            instance.owner = null;
            instance.queue.length = 0;
            // An in-flight command still owns its receipt and blocks a second batch.
            if (active === instance && !instance.pending) instance.complete("");
        }

        public static function busy():Boolean { return active != null; }

        public function MailWithoutSun(owner:Object) {
            this.owner = owner;
            var fields:Array = owner.__flMailRead();
            var original:Object = fields[0];
            var host:DisplayObjectContainer = original.parent;
            nativeDelete = fields[1] as DisplayObject;
            originalDeleteX = nativeDelete.x;
            var control:Class = cls("naruto.component.controls.ButtonNormalBlue");
            button = new control();
            button.name = "FlashLiteMailWithoutSun";
            button.label = LABEL;
            button.clickSound = original.clickSound;
            button.overSound = original.overSound;
            var wantedWidth:Number = Math.max(original.width, 123);
            if ("setSize" in button) button.setSize(wantedWidth, original.height);
            else button.width = wantedWidth;
            host.addChild(button);
            button.y = original.y;
            var existing:Rectangle = original.getBounds(host);
            var newBounds:Rectangle = button.getBounds(host);
            button.x += existing.left - newBounds.right - 8;
            nativeDelete.x += button.getBounds(host).left - nativeDelete.getBounds(host).right - 8;
            button.addEventListener(MouseEvent.CLICK, click);
        }

        public static function eligible(mail:Object):Boolean {
            if (!mail || !(mail.id > 0) || mail.extractItemTime !== 0 || !mail.hasItem || !mail.itemList || !mail.itemList.length) return false;
            for each (var item:Object in mail.itemList) {
                if (!item || !(item.id > 0) || !(item.num > 0) ||
                    item.id == 13102001 || item.id == 13105001 || item.id == 10190810 ||
                    ("name" in item && /日\s*(?:之\s*)?印/.test(String(item.name)))) return false;
            }
            return true;
        }

        private function click(event:MouseEvent):void {
            if (active || owner.__flMailRead()[2]) return;
            active = this;
            count = 0;
            button.enabled = false;
            try {
                var query:Class = cls(PREFIX + "command.RequestAllItemListCommand");
                send(new query());
            } catch (error:Error) { complete("邮件附件查询失败"); }
        }

        private function send(command:Object):void {
            pending = command;
            command.addEventListener("finish", reply);
            command.addEventListener("faild", reply);
            timeout = setTimeout(expired, 15000);
            command["call"]();
        }

        private function detachCommand():void {
            clearTimeout(timeout);
            if (!pending) return;
            pending.removeEventListener("finish", reply);
            pending.removeEventListener("faild", reply);
            pending = null;
        }

        private function expired():void { complete("等待邮件回执超时，已停止"); }

        private function reply(event:Event):void {
            var command:Object = pending;
            var mail:Object = pendingMail;
            detachCommand();
            pendingMail = null;
            if (event.type != "finish" || ("errorCode" in command && command.errorCode) ||
                (mail && command.remainMailDataArr && command.remainMailDataArr.length)) {
                complete("邮件领取失败，已停止");
                return;
            }
            try {
                if (mail) {
                    ++count;
                    if (owner) {
                        for each (var row:Object in owner.__flMailRead()[3]) {
                            if (row.id == mail.id && row.boxType == mail.boxType) {
                                row.extractItemTime = 1;
                                row.dispatchChangedEvent();
                            }
                        }
                    }
                } else if (owner) {
                    var seen:Object = {};
                    var excluded:Object = {};
                    for each (var listed:Object in command.receiveMailDataArr) {
                        if (listed && listed.id > 0 && !eligible(listed)) excluded[listed.id] = true;
                    }
                    for each (var candidate:Object in command.receiveMailDataArr) {
                        if (candidate && candidate.id > 0 && !excluded[candidate.id] && !seen[candidate.id]) {
                            seen[candidate.id] = true;
                            queue.push(candidate);
                        }
                    }
                }
                if (!owner || !button.stage || !queue.length) { complete(""); return; }
                pendingMail = queue.shift();
                var extract:Class = cls(PREFIX + "command.RequestExtractItemCommand");
                send(new extract(pendingMail.id));
            } catch (error:Error) { complete("处理邮件附件时已停止"); }
        }

        private function complete(reason:String):void {
            detachCommand();
            pendingMail = null;
            queue.length = 0;
            if (active === this) active = null;
            if (count) {
                try {
                    var mailEvent:Class = cls(PREFIX + "event.BaseMailDataEvent");
                    cls("base.ApplicationData")["singleton"].dispatchEvent(new mailEvent(mailEvent["EXTRACT_All_ITEM_COMPLETE"]));
                } catch (error:Error) {}
            }
            if (!owner) return;
            button.enabled = true;
            tip(reason ? reason + "。已领取 " + count + " 封" : count ? "已领取 " + count + " 封非日印邮件" : "没有可领取的非日印邮件");
        }
    }
}
