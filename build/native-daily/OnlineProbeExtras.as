package fixture {
 public class OnlineFixture {
  public static var gifts:Array,stats:Object;
  public static function reset():void {
   gifts=[{giftStats:1},{giftStats:1},{giftStats:0}];
   if(State.mode=='online_done')gifts=[{giftStats:2},{giftStats:2},{giftStats:2}];
   if(State.mode=='online_wait')gifts=[{giftStats:0},{giftStats:0},{giftStats:0}];
   if(State.mode=='online_unknown')gifts=[{giftStats:99}];
   stats={queries:0,claims:0,indices:[]};
  }
 }
}
package welfare.commands {import com.tencent.morefun.naruto.plugin.welfare.views.WelfareHallPanel;public class OpenWelfareHallPanelCommand {public function OpenWelfareHallPanelCommand(tab:int=0){}public function call():void{new WelfareHallPanel();}}}
package com.tencent.morefun.naruto.plugin.welfare.views {import fixture.Box;public class WelfareHallPanel extends Box {}}
package com.tencent.morefun.naruto.plugin.welfare.commands {
 import flash.events.*;import fixture.*;
 public class NewOnlineGiftCommand extends EventDispatcher {
  public var type:int,index:int,data:Object;
  public function NewOnlineGiftCommand(kind:int){type=kind;}
  public function call():void {
   if(type==0){OnlineFixture.stats.queries++;State.later(function():void{data={gift:OnlineFixture.gifts,onlineTime:200};dispatchEvent(new Event('finish'));data=null;});}
   else {
    if(!OnlineFixture.gifts[index]||OnlineFixture.gifts[index].giftStats!=1)throw new Error('gift not claimable');
    OnlineFixture.stats.claims++;OnlineFixture.stats.indices.push(index);
    State.later(function():void{if(State.mode=='online_error'){dispatchEvent(new Event('faild'));return;}if(State.mode!='online_stale')OnlineFixture.gifts[index].giftStats=2;dispatchEvent(new Event('finish'));data=null;});
   }
  }
 }
}
package bag.utils {public class BagUtils {public static const MONEY_ID:int=11000001;public static var model:Object={getTotalItemNumById:function(id:int):*{
 if(id==10190196)return fixture.WorldFixture.permitCount();
 if(id==10200009)return fixture.BoardFixture.normal;
 if(id==10200010)return fixture.BoardFixture.small;
 return fixture.State.mode=="resource_forge_poor"?0:10000000;
}};}}
