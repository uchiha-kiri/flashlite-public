package {
    import flash.display.Sprite;
    import flash.events.MouseEvent;
    import flash.external.ExternalInterface;
    import naruto.component.controls.ButtonNormalBlue;
    import com.tencent.morefun.naruto.plugin.mail.command.ProbeMail;

    public class MailWithoutSunProbe extends Sprite {
        private var extractAllBtn:ButtonNormalBlue = new ButtonNormalBlue();
        private var delAllBtn:ButtonNormalBlue = new ButtonNormalBlue();
        private var lockBtn:Boolean;
        private var hasItemMailList:Array = [];

        public function MailWithoutSunProbe() {
            extractAllBtn.x = 448;
            delAllBtn.x = 336;
            addChild(extractAllBtn);
            addChild(delAllBtn);
            requestAllMailItem();
            ExternalInterface.addCallback("probe", probe);
        }

        private function requestAllMailItem():void {}
        public function destroy():void {}
        private function onExtractAllBtnClick(e:MouseEvent):void { ++ProbeMail.nativeClaims; }

        private function probe(action:String):Object {
            var b:ButtonNormalBlue = getChildByName("FlashLiteMailWithoutSun") as ButtonNormalBlue;
            if (action == "start") {
                ProbeMail.reset();
                hasItemMailList = ProbeMail.messages();
                b.dispatchEvent(new MouseEvent(MouseEvent.CLICK));
                b.dispatchEvent(new MouseEvent(MouseEvent.CLICK));
                onExtractAllBtnClick(null);
            } else if (action == "fail") ProbeMail.failId = 8;
            else if (action == "close") destroy();
            else if (action == "open") requestAllMailItem();
            else if (action == "native") onExtractAllBtnClick(null);
            b = getChildByName("FlashLiteMailWithoutSun") as ButtonNormalBlue;
            return {present:!!b, label:b ? b.label : "", enabled:b ? b.enabled : false,
                order:b && delAllBtn.x+delAllBtn.width<b.x && b.x+b.width<extractAllBtn.x,
                nativeClaims:ProbeMail.nativeClaims, queries:ProbeMail.queries, requests:ProbeMail.requests,
                updated:hasItemMailList.filter(function(row:Object,...rest):Boolean{return row.extractItemTime>0;}).map(function(row:Object,...rest):int{return row.id;}),
                notice:ProbeMail.notice, refreshes:ProbeMail.refreshes};
        }
    }
}

package naruto.component.controls {
    import flash.display.Sprite;
    public class ButtonNormalBlue extends Sprite {
        public var label:String, clickSound:String="click", overSound:String="none", enabled:Boolean=true;
        public function ButtonNormalBlue() { setSize(100, 26); }
        public function setSize(w:Number,h:Number):void { graphics.clear(); graphics.beginFill(0x24568A); graphics.drawRect(0,0,w,h); graphics.endFill(); }
        public function dispose():void {}
    }
}

package com.tencent.morefun.naruto.plugin.mail.command {
    import flash.events.Event;
    import flash.events.EventDispatcher;
    import flash.utils.setTimeout;

    public class ProbeMail {
        public static var nativeClaims:int, queries:int, refreshes:int, failId:int;
        public static var requests:Array = [];
        public static var notice:String="";
        public static function reset():void { nativeClaims=queries=refreshes=failId=0; requests=[]; notice=""; }
        private static function letter(id:int, items:Array, taken:int=0):Object {
            var row:Object={id:id,boxType:0,hasItem:items.length>0,extractItemTime:taken,itemList:[],dispatchChangedEvent:function():void{}};
            for each (var item:uint in items) row.itemList.push({id:item,num:1});
            return row;
        }
        public static function messages():Array {
            return [letter(1,[13102001]),letter(2,[12800001,13102001]),letter(3,[13105001]),letter(4,[10190810]),
                letter(5,[]),letter(6,[12800001],1),letter(7,[12800001]),letter(7,[12800001]),letter(8,[12800002])];
        }
    }

    public class RequestAllItemListCommand extends EventDispatcher {
        public var receiveMailDataArr:Array;
        public function call():void {
            ++ProbeMail.queries;
            setTimeout(function():void { receiveMailDataArr=ProbeMail.messages(); dispatchEvent(new Event("finish")); },100);
        }
    }

    public class RequestExtractItemCommand extends EventDispatcher {
        public var remainMailDataArr:Array;
        private var id:int;
        public function RequestExtractItemCommand(id:int) { this.id=id; }
        public function call():void {
            ProbeMail.requests.push(id);
            setTimeout(function():void { dispatchEvent(new Event(id==ProbeMail.failId?"faild":"finish")); },100);
        }
    }
}

package com.tencent.morefun.naruto.plugin.mail.event {
    import flash.events.Event;
    public class BaseMailDataEvent extends Event {
        public static const EXTRACT_All_ITEM_COMPLETE:String="EXTRACT_ALL_ITEM_COMPLETE";
        public function BaseMailDataEvent(type:String) { super(type); }
    }
}

package base {
    import com.tencent.morefun.naruto.plugin.mail.command.ProbeMail;
    import flash.events.Event;
    public class ApplicationData {
        public static const singleton:ApplicationData=new ApplicationData();
        public function dispatchEvent(event:Event):void { ++ProbeMail.refreshes; }
    }
}

package com.tencent.morefun.naruto.util {
    import com.tencent.morefun.naruto.plugin.mail.command.ProbeMail;
    public class GameTip { public static function show(text:String):void { ProbeMail.notice=text; } }
}
