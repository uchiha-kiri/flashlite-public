import java.io.*;import java.util.*;
import com.jpexs.decompiler.flash.SWF;
import com.jpexs.decompiler.flash.abc.ABC;
import com.jpexs.decompiler.flash.abc.types.traits.*;
public class CheckOriginal {
 public static void main(String[]args)throws Exception{
  String[] modules={"ExamPlugin","DungeonPlugin","InfiniteIdolPlugin","UniverseFuzionPlugin","RankingStorePlugin","HudPlugin","QuizPlugin","AIPlugin","PrewarPlugin","RankbattlePlugin","BefallDungeonPlugin","ExpeditionaryPlugin","Worship2Plugin","WorshipPlugin","WorldBossPlugin","KnowledgeTestPlugin","ArenaPlugin"};
  int preserved=0,changed=0;
  for(String module:modules){
   SWF old=new SWF(new FileInputStream(args[0]+"/"+module+".swf"),false);
   SWF fresh=new SWF(new FileInputStream(args[0]+"/"+module+".patched.swf"),false);
   int extra=fresh.getAbcList().size()-old.getAbcList().size();
   if(extra!=(module.equals("HudPlugin")?3:module.equals("RankingStorePlugin")?1:0))throw new Error("Unexpected bridge count");
   for(int index=0;index<old.getAbcList().size();index++){
    ABC a=old.getAbcList().get(index).getABC(),b=fresh.getAbcList().get(index+extra).getABC();
    HashSet<Integer> allowed=new HashSet<>();
    for(var cl:a.instance_info){
     String name=cl.getName(a.constants).getNameWithNamespace(null,a,a.constants,true).toRawString();
     for(var t:cl.instance_traits.traits)if(t instanceof TraitMethodGetterSetter){
      String method=a.constants.getString(a.constants.getMultiname(t.name_index).name_index);
      if((module.equals("HudPlugin")&&name.endsWith(".hud.HudPlugin")&&method.equals("initialize"))||
        (module.equals("RankingStorePlugin")&&name.endsWith(".items.StoreItem")&&method.equals("confirmToBuy")))allowed.add(((TraitMethodGetterSetter)t).method_info);
     }
    }
    for(int i=0;i<a.method_info.size();i++){
     var x=a.findBody(i);if(x==null)continue;var y=b.findBody(i);if(y==null)throw new Error("Deleted body "+module+":"+i);
     if(!Arrays.equals(x.getCodeBytes(),y.getCodeBytes())){
      if(!allowed.remove(i))throw new Error("Unexpected original body change "+module+":"+i);changed++;
     }else preserved++;
    }
    if(!allowed.isEmpty())throw new Error("Expected patch missing "+module);
   }
  }
  System.out.println("Original method bodies retained: "+preserved+"; targeted HUD init / store confirmation wrappers: "+changed);
 }
}
