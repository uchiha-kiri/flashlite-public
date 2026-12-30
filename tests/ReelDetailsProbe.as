package {
 import flash.display.Sprite;
 import flash.display.MovieClip;
 import flash.display.DisplayObjectContainer;
 import flash.events.MouseEvent;
 import flash.text.TextField;
 import flash.utils.setTimeout;
 import flash.external.ExternalInterface;
 import flashlite.ReelDetails;
 import com.tencent.morefun.naruto.plugin.ui.components.layouts.EasyLayout;
 import com.tencent.morefun.naruto.plugin.secretRoll.views.item.SecretRollItem;
 public class ReelDetailsProbe extends Sprite {
  private var rows:Array=[];
  public function ReelDetailsProbe(){
   super();
   setTimeout(function():void{
    var result:Object=run();
    ExternalInterface.call("probeResult",{checks:rows.length,errors:result.passed?[]:[result.error]});
   },450);
  }
  private function test(name:String,pass:Boolean):void{
   rows.push({name:name,passed:pass});
   if(!pass)throw new Error(name);
  }
  private function labels(s:DisplayObjectContainer):String{
   var out:Array=[];
   for(var i:int=0;i<s.numChildren;i++)if(s.getChildAt(i) is TextField)out.push(TextField(s.getChildAt(i)).text);
   return out.join('|');
  }
  public function run():Object {
   try{
    var view:MovieClip=new MovieClip();addChild(view);
    var content:MovieClip=new MovieClip();view.content=content;view.addChild(content);
    var mid:MovieClip=new MovieClip();content.midContent=mid;content.addChild(mid);
    mid.totalBtn=new Sprite();mid.addChild(mid.totalBtn);
    var layout:EasyLayout=new EasyLayout();content.addChild(layout);
    var a:Object={id:1,lvl:2,unlock:1,fragmentList:[{id:3,lvl:2},{id:3,lvl:1}]};
    var b:Object={id:2,lvl:3,unlock:0,fragmentList:[{id:3,lvl:2}]};
    var c:Object={id:2,lvl:1,unlock:1,fragmentList:[]};
    layout.dataProvider=[a,b];
    var card:SecretRollItem=new SecretRollItem();card.data=a;card.itemId=1;
    layout.layout={items:[{target:card}]};layout.addChild(card);
    ReelDetails.update(view,true);
    test("marker on current card",labels(card)=="生命恢复");
    var btn:Object=content.getChildByName("FlashLiteReelDetails");
    test("independent detail button",btn!==null);
    btn.dispatchEvent(new MouseEvent(MouseEvent.CLICK,true));
    var summary:Object=content.getChildByName("FlashLiteReelSummary");
    test("popup",summary!==null);
    var text:String=labels(summary);
    test("aggregate unlocked only "+text,text.indexOf("已解锁秘卷  ·  1 卷")>=0&&text.indexOf("先攻|16|0|16")>=0&&text.indexOf("生命恢复|3|17|20")>=0&&text.indexOf("体术穿透")<0);
    layout.dataProvider=[a,c];card.data=c;card.itemId=2;
    ReelDetails.update(view,true);
    test("level 1 preview",labels(card)=="体术穿透");
    test("level 1 does not contribute",labels(summary).indexOf("体术穿透")<0);
    c.lvl=3;
    ReelDetails.update(view,true);
    test("changed level",labels(summary).indexOf("体术穿透|13|0|13")>=0);
    a.fragmentList.push({id:5,lvl:2});
    ReelDetails.update(view,true);
    test("no guessed values",labels(summary).indexOf("资料未齐")>=0);
    ReelDetails.update(view,false);
    test("disabled removes everything",!btn.parent&&!summary.parent&&card.numChildren==0);
    ReelDetails.update(view,true);removeChild(view);
    test("removed from stage cleans",card.numChildren==0&&!content.getChildByName("FlashLiteReelDetails"));
    ReelDetails.update(null,false);
    return {passed:true,rows:rows};
   }catch(e:*){return {passed:false,error:String(e),rows:rows};}
  }
 }
}
package com.tencent.morefun.naruto.plugin.ui.components.layouts {
 import flash.display.Sprite;
 public class EasyLayout extends Sprite {public var dataProvider:Array;public var layout:Object;}
}
package com.tencent.morefun.naruto.plugin.secretRoll.views.item {
 import flash.display.Sprite;
 public class SecretRollItem extends Sprite {public var data:Object;public var itemId:int;}
}
package com.tencent.morefun.naruto.plugin.secretRoll {
 public class SecretDataUtil {
  public static function getInstance():Object{return new SecretDataUtil();}
  public var attrNames:Array=["生命","攻击","防御","忍术","抗性","先攻","暴击","暴伤","连击","控制","体术穿透","忍术穿透","伤害减免","生命恢复","风抗","火抗","水抗","土抗","雷抗"];
  private function cfg():Object{var o:Object={};for(var i:int=1;i<=19;i++)o["attrValue"+i]=0;return o;}
  public function getSecretRollItem(id:int,lvl:int):Object{
   var o:Object=cfg();if(lvl==1)return o;
   o.attrValue6=lvl==2?16:34;
   if(id==1)o.attrValue14=3;else o.attrValue11=lvl==2?6:13;return o;
  }
  public function getSecretCanJuanItem(id:int,lvl:int):Object{
   if(id==5)return null;
   var o:Object=cfg();o.attrValue14=lvl==2?17:0;return o;
  }
 }
}
