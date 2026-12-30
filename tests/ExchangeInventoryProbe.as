package {
 import bag.utils.BagUtils;
 import flash.display.Sprite;
 import flash.events.Event;
 import flash.external.ExternalInterface;
 import flash.text.TextField;
 import flashlite.exchange.ExchangeInventory;

 public class ExchangeInventoryProbe extends Sprite {
  private const shop:StockItemRender = new StockItemRender();
  private const icon:Sprite = new Sprite();

  public function ExchangeInventoryProbe() {
   shop.addChild(icon);
   ExchangeInventory.bind(icon, {id:100});
   addChild(shop);
   var excluded:BlackMarketStoreItem = new BlackMarketStoreItem();
   addChild(excluded);
   var nativeIcon:Sprite = new Sprite();
   excluded.addChild(nativeIcon);
   ExchangeInventory.bindId(nativeIcon, 100);
   var otherIcon:Sprite = new Sprite();
   addChild(otherIcon);
   ExchangeInventory.bindId(otherIcon, 100);
   ExternalInterface.addCallback("exchangeInventoryProbe", function(mode:String):* {
    if (mode == "initial") {
     var initial:Boolean = text(icon) == "有 7" && !text(nativeIcon) && !text(otherIcon);
     BagUtils.model.counts[100] = 8;
     return initial;
    }
    if (mode == "refresh") return text(icon) == "有 8";
    if (mode == "reuse") {
     ExchangeInventory.bindId(icon, 200);
     var reused:Boolean = text(icon) == "有 0";
     removeChild(shop);
     BagUtils.model.counts[200] = 1234;
     addChild(shop);
     var reattached:Boolean = text(icon) == "有 1234";
     ExchangeInventory.clear(icon);
     return reused && reattached && !text(icon);
    }
    return false;
   });
  }

  private function text(target:Sprite):String {
   var label:TextField = target.getChildByName("__flExchangeInventory") as TextField;
   return label && label.visible ? label.text : "";
  }
 }
}
package {
 import flash.display.Sprite;
 public class StockItemRender extends Sprite {}
}
package {
 import flash.display.Sprite;
 public class BlackMarketStoreItem extends Sprite {}
}
package bag.utils {
 public class BagUtils {
  public static var model:Object = {
   counts: {100:7, 200:0},
   getTotalItemNumById: function(id:uint):Number {return Number(this.counts[id]);}
  };
 }
}
