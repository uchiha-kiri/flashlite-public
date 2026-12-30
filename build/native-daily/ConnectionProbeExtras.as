package fixture {
 import com.tencent.morefun.naruto.plugin.ui.box.SysBox;
 public class ConnectionFixture {
  public static var socket:Object={connected:true};
  public static function configure(mode:String):Object {
   State.reset();socket={connected:true};
   if(mode=="unknown"){socket=null;return {};}
   if(mode=="closed"){socket={connected:false};return {};}
   if(mode=="online")return {};
   var text:String=mode=="manual"?"当前账号未进行实名认证":mode=="similar"?"提示：你已掉线，请重新登录游戏或联系客服":"你已掉线，请重新登录游戏";
   if(mode.indexOf("sync")==0)text="您的数据与服务器数据不能及时同步，通常是因为您的网络状况不佳导致，请重新登录游戏";
   if(mode=="sync_similar")text="上次出现提示："+text;
   var box:SysBox=new SysBox(text);box.name=mode=="wrong_name"?"ordinary.box":mode=="server_down"?"sys.serverDown":"sys.relogin";
   if(mode.indexOf("sync")==0)box.name="";
   if(mode=="sync_hidden")box.isShow=false;
   if(mode=="sync_mixed"){var manual:SysBox=new SysBox("当前账号未进行实名认证");manual.name="sys.relogin";}
   if(mode=="hidden")box.isShow=false;
   if(mode=="mixed"){var other:SysBox=new SysBox("账号在别处登录，请重新登录");other.name="sys.relogin";}
   return {};
  }
 }
}
package com.tencent.morefun.naruto.plugin.ui.box {
 import fixture.Box;import flash.text.TextField;import flash.display.MovieClip;
 public class SysBox extends Box {
  public function SysBox(text:String){super();var t:TextField=new TextField();t.htmlText=text;content.addChild(t);var button:MovieClip=new MovieClip();var label:TextField=new TextField();label.text="确定";button.addChild(label);content.addChild(button);}
 }
}
