  private static var worshipActiveTeam:Array=[],worshipFallback:Boolean=false,worshipSearchBudget:int=0;
  private static function worshipPlace(candidates:Array,index:int,left:int,used:int,plan:Array,locations:Object):Boolean {
   if(left==0)return true;
   if(index>=candidates.length||candidates.length-index<left||--worshipSearchBudget<=0)return false;
   var n:Object=candidates[index],h:int=int(n.cfg.occupyHeight),w:int=int(n.cfg.occupyWidth);
   if(h>=1&&h<=3&&w>=1&&w<=3){
    var slots:Array=[0,3,6,1,4,7,2,5,8];if(String(n.sequence) in locations)slots.unshift(int(locations[String(n.sequence)]));
    for each(var slot:int in slots){
     var row:int=int(slot/3),col:int=slot%3,mask:int=0;if(row+h>3||col+w>3)continue;
     for(var r:int=0;r<h;r++)for(var j:int=0;j<w;j++)mask|=1<<((row+r)*3+col+j);
     if(mask&used)continue;
     plan.push({sequence:uint(n.sequence),location:slot});
     if(worshipPlace(candidates,index+1,left-1,used|mask,plan,locations))return true;
     plan.pop();
    }
   }
   // Prefer the living main character. Its absence never prevents using the survivors.
   return n.sequence!=0&&worshipPlace(candidates,index+1,left,used,plan,locations);
  }
  private static function worshipSurvivors(m:Object):Array {
   var candidates:Array=[],locations:Object={},plan:Array=[];
   for each(var n:Object in m.packageNinjas)if(n.detail&&n.detail.life>0&&n.cfg)candidates.push(n);
   candidates.sort(function(a:Object,b:Object):int{if(a.sequence==0)return -1;if(b.sequence==0)return 1;return worshipCompare(a,b);});
   for each(var a:Object in m.formation.arranges)locations[String(a.sequence)]=int(a.location);
   worshipSearchBudget=20000;
   if(worshipPlace(candidates,0,Math.min(4,candidates.length),0,plan,locations))return plan;
   return [];
  }
