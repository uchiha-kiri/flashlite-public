import java.io.*;
import com.jpexs.decompiler.flash.SWF;
import com.jpexs.decompiler.flash.tags.*;
public class Inspect {
 public static void main(String[] args)throws Exception {
  SWF s=new SWF(new FileInputStream(args[0]),false);
  for(var t:s.getTags())if(t instanceof SymbolClassTag)System.out.println(((SymbolClassTag)t).getTagToNameMap());
  for(var a:s.getAbcList())for(var c:a.getABC().instance_info){String n=c.getName(a.getABC().constants).getNameWithNamespace(null,a.getABC(),a.getABC().constants,true).toRawString();if(n.contains("DailyProbe")||n.contains("GameTasks")||n.contains("Tasks")||n.contains("HudPlugin"))System.out.println(n);}
 }
}
