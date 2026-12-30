  private static var worshipPreset:Array=[];
  private static function worshipConfiguration(op:String):Object {
   try{
    if(running)return {version:1,code:"already_running",message:"请先停止当前活动再读取或更换队伍"};
    if(op=="worship_roster"){
     var panel:Object=find(WORSHIP_MAIN),m:Object=model("worship2"),team:Array=[];
     if(!panel||!read(panel)[4]||!m||!m.formation||m.formation.arranges.length!=4)return {version:1,code:"roster_unavailable",message:"请在游戏斗祭布阵页面摆好 4 人阵容，等待加载完成后再读取"};
     for each(var a:Object in m.formation.arranges){var n:Object=worshipNinja(m,uint(a.sequence));if(!n||!n.cfg)throw new Error("忍者资料尚未加载");team.push({sequence:uint(a.sequence),location:int(a.location),name:a.sequence==0?"主角":String(n.cfg.name)});}
     return {version:1,code:"ok",team:team};
    }
    // A request only configures this movie's next run; it cannot send game commands.
    var s:String=op.substr(13),parts:Array=s.split(","),seen:Object={},slots:Object={},preset:Array=[];
    if(parts.length!=4)throw new Error("预设必须有 4 位忍者");
    for each(var pair:String in parts){
     if(!/^\d{1,10}:[0-8]$/.test(pair))throw new Error("队伍格式无效");
     var values:Array=pair.split(":"),seq:Number=Number(values[0]),loc:int=int(values[1]);
     if(seq>4294967295||seen[String(seq)]||slots[String(loc)])throw new Error("队伍忍者或位置重复／无效");
     seen[String(seq)]=true;slots[String(loc)]=true;preset.push({sequence:uint(seq),location:loc});
    }
    worshipPreset=preset;return {version:1,code:"ok"};
   }catch(error:*){return {version:1,code:"invalid_team",message:String(error).substr(0,180)};}
  }
  private static function worshipFormation(m:Object):Boolean {
   var n:Object,a:Object,c:Class,desired:Object={},target:Object,arranged:Object={},alive:int=0;
   for each(n in m.packageNinjas)if(n.detail&&n.detail.life>0)alive++;
   var bag:Object=model("bag"),medicine:int=bag?int(bag.getTotalItemNumById(10200011)):0;
   readInfo.medicine=medicine;readInfo.team=worshipPreset;
   // Validate the complete preset before changing any position or consuming an item.
   var occupied:Object={};
   for each(target in worshipPreset){
    n=worshipNinja(m,target.sequence);if(!n||!n.cfg||!n.detail){stop("所选队伍中有未携带的忍者，请在斗祭中选好该队伍后再开始");return false;}
    desired[String(target.sequence)]=target;
    var h:int=int(n.cfg.occupyHeight),w:int=int(n.cfg.occupyWidth),row:int=int(target.location/3),col:int=int(target.location)%3;
    if(h<1||w<1||h>3||w>3||row+h>3||col+w>3){stop("所选队伍站位不适合当前忍者体型，请重新保存阵容");return false;}
    for(var r:int=0;r<h;r++)for(var j:int=0;j<w;j++){var cell:String=String((row+r)*3+col+j);if(occupied[cell]){stop("所选队伍的忍者占位重叠，请重新保存阵容");return false;}occupied[cell]=true;}
   }
   for each(target in worshipPreset){
    n=worshipNinja(m,target.sequence);
    if(n.detail.life<=0){
     if(alive==0||m.reviveTimes>=m.maxRevive||medicine<40){stop("所选队伍成员已战败，复活药或次数不足；已停止，未换成其他忍者");return false;}
     worshipPending={kind:"revive",sequence:uint(n.sequence),revives:uint(m.reviveTimes)};
     c=cls(WORSHIP+"command.ReLeftCommand");var cmd:Object=new c();cmd.ninja=n;
     requestWorship(cmd,"worship_revive","使用已有 40 个复活药复活 "+(n.sequence==0?"主角":String(n.cfg.name)));return false;
    }
   }
   c=cls("ninja.command.OperateFormationCommand");var ft:int=int(cls("serverProto.formation.FormationType")["FORMATION_TYPE_WARWORSHIP2"]);
   for each(a in m.formation.arranges){
    target=desired[String(a.sequence)];
    if(!target||int(a.location)!=int(target.location)){
     worshipPending={kind:"remove",sequence:uint(a.sequence)};
     requestWorship(new c(1,uint(a.sequence),uint(a.location),ft),"worship_arrange","移出与所选队伍或站位不同的忍者");return false;
    }arranged[String(a.sequence)]=true;
   }
   for each(target in worshipPreset)if(!arranged[String(target.sequence)]){
    worshipPending={kind:"add",sequence:uint(target.sequence),location:int(target.location)};
    requestWorship(new c(0,uint(target.sequence),uint(target.location),ft),"worship_arrange","按预设忍者与站位布阵");return false;
   }
   return true;
  }
