package flashlite {
 import flash.events.MouseEvent;
 import flash.utils.getDefinitionByName;
 public class CouponGuard {
  private static var active:Object;
  private static function cost(owner:Object,item:Object):int{return item.storeType==10?int(owner.__flDailyPrice()):int(item.price);}
  public static function allowed(item:Object,price:int):Boolean {
   var s:String=String(item.name).replace(/\s/g,"").replace("（","(").replace("）",")");
   var app:Class=getDefinitionByName("base.ApplicationData") as Class;
   if(copper(item))return !item.soldOut&&!item.onlyGoldLimit&&item.num>0&&price>0&&app["singleton"].selfInfo.money>=price;
   var quantityAllowed:Boolean=item.num==1||(item.storeType==3&&item.num==2&&s=="体力药水(小)");
   return (item.storeType==3||item.storeType==10)&&!item.soldOut&&!item.onlyGoldLimit&&price>0&&item.num>0&&
    (!(s=="体力药水"||s=="体力药水(小)"||s=="体力药水(大)")||price<=80&&quantityAllowed)&&
    (item.payingItemId==11300003||(item.storeType==3&&item.payingItemId==11100002))&&app["singleton"].selfInfo.dianquan>=price;
  }
  public static function copper(item:Object):Boolean {
   var bag:Class=getDefinitionByName("bag.utils.BagUtils") as Class;
   return (item.storeType==3||item.storeType==10)&&item.payingItemId==bag["MONEY_ID"];
  }
  public static function buy(owner:Object,handler:Function):void {
   var fields:Array=owner.__flDailyRead();
   if(!allowed(fields[0],cost(owner,fields[0]))||!fields[1].enabled)throw new Error("coupon_only_guard");
   try{active=owner;handler(new MouseEvent(MouseEvent.CLICK,true));}finally{active=null;}
  }
  public static function confirm(command:Object,owner:Object):void {
   if(active===owner){
    var item:Object=owner.__flDailyRead()[0];
    if(!allowed(item,cost(owner,item)))throw new Error("coupon_balance_changed");
    var t:String=String(command.text);
    var validCurrency:Boolean=copper(item)?t.indexOf("铜币")>=0&&t.indexOf("点券")<0&&t.indexOf("元宝")<0:t.indexOf("点券")>=0&&t.indexOf("元宝")<0;
    if(command.flags!=3||command.modal!==true||!(command.closedFun is Function)||!validCurrency)throw new Error("purchase_confirmation_mismatch");
    command.closedFun(1);return;
   }
   command.call();
  }
 }
}
