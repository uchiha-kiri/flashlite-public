 internal class NinjaPropsAuto {
  private static const SHOT_TIMEOUT:int=12000;
  private static const SWEET_ZONE_TIMEOUT:int=18000;
  private static const WIDTH:int=172;
  public var view:Object;
  private var canClick:Function,button:Sprite,label:TextField;
  private var running:Boolean=false,pending:int=-1,deadline:Number=0;

  public function NinjaPropsAuto(owner:Object,canClick:Function){
   view=owner;this.canClick=canClick;
   var ui:Object=view.__flDailyRead()[0];
   var bar:Object=ui.progress.getBounds(ui);
   button=new Sprite();
   button.name="FlashLiteNinjaPropsAuto";
   button.buttonMode=true;
   button.mouseChildren=false;
   button.x=bar.x+(bar.width-WIDTH)/2;
   button.y=bar.y+bar.height+8;
   label=new TextField();
   label.defaultTextFormat=new TextFormat("Microsoft YaHei",13,0xffebc6,true,null,null,null,null,"center");
   label.width=WIDTH;label.height=22;label.y=3;label.selectable=false;
   button.addChild(label);
   button.addEventListener(MouseEvent.CLICK,onClick);
   paint("自动投掷");
   ui.addChild(button);
  }

  public function detach():void{
   stop("活动页面已关闭");
   button.removeEventListener(MouseEvent.CLICK,onClick);
   if(button.parent)button.parent.removeChild(button);
  }

  private function paint(text:String):void{
   button.graphics.clear();
   button.graphics.lineStyle(1,0xcc9b4a);
   button.graphics.beginFill(running?0x78372a:0x155071);
   button.graphics.drawRoundRect(0,0,WIDTH,25,6);
   button.graphics.endFill();
   label.text=text;
  }

  private function stop(text:String):void{
   view.removeEventListener(Event.ENTER_FRAME,onFrame);
   running=false;paint(text);
   try{ExternalInterface.call("console.log","FLASHLITE_NINJA_PROPS "+text);}catch(error:*){}
  }

  private function remaining(fields:Array):int{
   var count:Number=fields[1]?Number(fields[1].remainCount):NaN;
   return isFinite(count)&&count>=0&&count==Math.floor(count)?int(count):-1;
  }

  private function available():Boolean{
   var bridge:Class=getDefinitionByName("flashlite.DailyBridge") as Class;
   return !bridge["isBusy"]()&&bridge["connection"]()<2&&canClick(button);
  }

  private function click(target:Object):void{
   target.dispatchEvent(new MouseEvent(MouseEvent.CLICK,true));
  }

  private function onClick(event:MouseEvent):void{
   event.stopImmediatePropagation();
   if(running){stop("已暂停 · 点击继续");return;}
   try{
    var fields:Array=view.__flDailyRead(),count:int=remaining(fields);
    if(count<0){paint("等待游戏加载");return;}
    if(pending>=0&&count!=pending-1){paint("上次结果待确认");return;}
    pending=-1;
    if(count==0){paint("今日投掷已完成");return;}
    if(!available()){paint("请先处理当前任务");return;}
    if(fields[4]&&fields[5]){paint("请先退出练习投掷");return;}
    running=true;deadline=new Date().time+SWEET_ZONE_TIMEOUT;
    paint("停止自动投掷");
    if(!fields[4])click(fields[2]);
    view.addEventListener(Event.ENTER_FRAME,onFrame);
   }catch(error:*){stop("投掷未能启动");}
  }

  private function onFrame(event:Event):void{
   try{
    var fields:Array=view.__flDailyRead(),ui:Object=fields[0],thumb:Object=fields[3];
    var now:Number=new Date().time,count:int=remaining(fields);
    if(!ui||!button.stage||count<0){stop("投掷界面已离开");return;}
    if(pending>=0){
     if(count==pending-1){
      pending=-1;deadline=now+SWEET_ZONE_TIMEOUT;
      if(count==0)stop("今日投掷已完成");
     }else if(count!=pending||now>=deadline)stop("上次结果待确认");
     return;
    }
    if(count==0){stop("今日投掷已完成");return;}
    if(!fields[4]||fields[5]){stop("正式投掷已结束");return;}
    if(now>=deadline){stop("甜区未命中 · 点击继续");return;}
    if(ui.gameTips.visible){
     if(available())click(ui.gameTips);
     return;
    }
    if(!thumb||!thumb.visible||fields[6]||fields[7])return;
    var progress:Object=ui.progress,sweet:Object=progress.perfect.getBounds(progress);
    if(!sweet.contains(thumb.x,thumb.y)||!available())return;
    pending=count;deadline=now+SHOT_TIMEOUT;
    click(ui.holemousecontent);
   }catch(error:*){stop("投掷状态未确认");}
  }
 }
