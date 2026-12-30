package flashlite {
 import flash.display.*;
 import flash.events.*;
 import flash.external.ExternalInterface;
 import flash.net.URLRequest;
 import flash.utils.getQualifiedClassName;
 import flash.utils.getTimer;
 import flash.utils.Timer;

 // Used only for a helper-owned 800034 entry. The loaded game still handles
 // every drop, validates the board, reports its score and exits in its own code.
 public class PuzzleEntry extends Sprite {
  private var loader:Loader=new Loader();
  private var timer:Timer=new Timer(120);
  private var token:String, game:Object, board:DisplayObjectContainer;
  private var started:Boolean=false, closing:Boolean=false;
  private var readyAt:int, placed:int=0, pieces:int;
  public function PuzzleEntry(){
   var p:Object=loaderInfo.parameters;
   token=String(p.flPuzzle);pieces=int(p.num)*int(p.num);
   if(p.id!="800034"||!/^\d{10,18}$/.test(token)||[16,25,36].indexOf(pieces)<0)return;
   loader.contentLoaderInfo.addEventListener(Event.COMPLETE,loaded);
   loader.contentLoaderInfo.addEventListener(IOErrorEvent.IO_ERROR,loadError);
   loader.contentLoaderInfo.addEventListener(SecurityErrorEvent.SECURITY_ERROR,loadError);
   addChild(loader);
   timer.addEventListener(TimerEvent.TIMER,tick);timer.start();
   // The game supplies both a video CDN URL and a versioned resource URL.
   // Use the latter so this entry and the board share the Flash sandbox.
   var boardUrl:String=p.flBoardPath?String(p.flBoardPath):String(p.path);
   try{loader.load(new URLRequest(boardUrl+(boardUrl.indexOf("?")<0?"?":"&")+"id=800034&result=miniGameResult&finish=miniGameFinish"));}
   catch(error:*){fail("拼图资源加载失败");}
  }
  private function heartbeat(status:String):Boolean {
   return ExternalInterface.call("function(t,s,n){var a=window.__flPuzzleRun;if(!a||a.token!==t||Date.now()-a.time>5000)return false;a.status=s;a.placed=n;return true;}",token,status,placed)===true;
  }
  private function loaded(e:Event):void {try{game=loader.content;}catch(error:*){fail("无法读取拼图画面");}}
  private function loadError(e:Event):void {fail("拼图资源加载失败");}
  private function fail(reason:String):void {
   if(closing)return;closing=true;timer.stop();
   try{heartbeat(reason);}catch(ignored:*){}
   // Use the real close button so the official session receives its quit.
   try{if(game&&game.close_btn)game.close_btn.dispatchEvent(new MouseEvent(MouseEvent.CLICK,true));
       else ExternalInterface.call("miniGameQuit");}catch(ignored2:*){}
  }
  private function tick(e:TimerEvent):void {
   try {
    if(!heartbeat("playing")){fail("拼图代打已停止");return;}
    if(!game)return;
    if(!board){
     for(var i:int=0;i<game.numChildren;i++){
      var child:DisplayObject=game.getChildAt(i);
      if(getQualifiedClassName(child)=="com.piece::PieceControl"){board=child as DisplayObjectContainer;break;}
     }
    }
    if(!board||board.numChildren!=pieces)return;
    if(!started){
     if(!game.hasEventListener("startGame"))return;
     game.dispatchEvent(new Event("startGame"));started=true;return;
    }
    if(placed==pieces){
     for(i=0;i<game.numChildren;i++){
      var end:Object=game.getChildAt(i);
      if(getQualifiedClassName(end)=="com::EndBox"&&end.sure_btn.hasEventListener(MouseEvent.CLICK)){
       timer.stop();heartbeat("finished");end.sure_btn.dispatchEvent(new MouseEvent(MouseEvent.CLICK,true));return;
      }
     }
     return;
    }
    if(getTimer()<readyAt)return;
    for(i=0;i<board.numChildren;i++){
     var piece:Sprite=board.getChildAt(i) as Sprite;
     if(!piece||!piece.hasEventListener(MouseEvent.MOUSE_DOWN))continue;
     var layout:Class=loader.contentLoaderInfo.applicationDomain.getDefinition("com.GameData") as Class;
     piece.dispatchEvent(new MouseEvent(MouseEvent.MOUSE_DOWN,true));
     piece.stopDrag();piece.x=layout["_sx"];piece.y=layout["_sy"];
     stage.dispatchEvent(new MouseEvent(MouseEvent.MOUSE_UP,true));
     if(piece.hasEventListener(MouseEvent.MOUSE_DOWN)){fail("游戏未接受拼块位置");return;}
     placed++;readyAt=getTimer()+520;return;
    }
   }catch(error:*){fail("拼图画面或回调不兼容");}
  }
 }
}
