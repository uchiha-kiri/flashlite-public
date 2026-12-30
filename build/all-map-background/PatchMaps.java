import java.io.*;
import java.util.*;
import com.jpexs.decompiler.flash.SWF;
import com.jpexs.decompiler.flash.abc.ABC;
import com.jpexs.decompiler.flash.abc.types.*;
import com.jpexs.decompiler.flash.abc.types.traits.*;

/** Only MapControl's scenery methods change; pathing/elements/camera stay original. */
public class PatchMaps {
 static ABC abc;
 static String target;
 static int q(String name){return abc.constants.getMultinameId(Multiname.createQName(false,abc.constants.getStringId(name,true),abc.constants.getNamespaceId(0x16,"",0,true)),true);}
 static String simple(int index){return abc.constants.getString(abc.constants.getMultiname(index).name_index);}
 static InstanceInfo cls(){for(InstanceInfo i:abc.instance_info)if(i.getName(abc.constants).getNameWithNamespace(null,abc,abc.constants,true).toRawString().equals(target))return i;throw new IllegalStateException("Missing "+target);}
 static int field(String name){for(Trait t:cls().instance_traits.traits)if(simple(t.name_index).equals(name))return t.name_index;throw new IllegalStateException("Missing field "+name);}
 static MethodBody body(String name){for(Trait t:cls().instance_traits.traits)if(t instanceof TraitMethodGetterSetter && simple(t.name_index).equals(name))return abc.findBody(((TraitMethodGetterSetter)t).method_info);throw new IllegalStateException("Missing method "+name);}
 static class Asm {
  ByteArrayOutputStream out=new ByteArrayOutputStream();
  Asm op(int b){out.write(b);return this;}
  Asm u(int v){do{int n=v&127;v>>>=7;out.write(n|(v!=0?128:0));}while(v!=0);return this;}
  Asm ins(int op,int operand){return op(op).u(operand);}
  Asm prop(String s){return ins(0x66,q(s));}
  Asm call(String s,int n){return ins(0x4f,q(s)).u(n);}
  // layers[0].parent is the MapView Sprite. Draw on it, not an overlay,
  // so its existing mouse handlers still receive empty-ground clicks.
  Asm graphics(){return op(0xd0).ins(0x66,field("layers")).prop("0").prop("parent").prop("graphics");}
  byte[] bytes(){return out.toByteArray();}
 }
 static void replace(String name,Asm a,int stack){MethodBody b=body(name);b.setCodeBytes(a.bytes());b.exceptions=new ABCException[0];b.max_stack=stack;b.getCode();b.setModified();}
 static void patch(){
  Asm a=new Asm();
  // Preserve the real geometry for camera movement and pathfinding; do not
  // retain or instantiate any background tile, decoration, or preview bitmap.
  a.op(0xd0).ins(0x62,4).ins(0x61,field("mapData"));
  a.graphics().call("clear",0);
  a.graphics().op(0x24).op(0).op(0x24).op(1).call("beginFill",2);
  a.graphics().op(0x24).op(0).op(0x24).op(0).ins(0x62,4).prop("mapPixelWidth").ins(0x62,4).prop("mapPixelHeight").call("drawRect",4);
  a.graphics().call("endFill",0).op(0x47);
  replace("setData",a,5);
  replace("update",new Asm().op(0x47),0);
  MethodBody b=body("dispose");byte[] before=new Asm().graphics().call("clear",0).bytes(),old=b.getCodeBytes(),combined=new byte[before.length+old.length];
  System.arraycopy(before,0,combined,0,before.length);System.arraycopy(old,0,combined,before.length,old.length);
  for(ABCException e:b.exceptions){e.start+=before.length;e.end+=before.length;e.target+=before.length;}
  b.setCodeBytes(combined);b.max_stack=Math.max(b.max_stack,1);b.getCode();b.setModified();
 }
 public static void main(String[] args)throws Exception {
  SWF swf=new SWF(new FileInputStream(args[0]),false);
  target=args.length>2?"fixture.MapControl":"com.tencent.morefun.naruto.plugin.map.controls.MapControl";
  for(var tag:swf.getAbcList()){
   abc=tag.getABC();boolean found=false;
   for(InstanceInfo i:abc.instance_info)if(i.getName(abc.constants).getNameWithNamespace(null,abc,abc.constants,true).toRawString().equals(target)){found=true;break;}
   if(!found)continue;
   Map<Integer,byte[]> original=new HashMap<>();for(MethodBody b:abc.bodies)original.put(b.method_info,b.getCodeBytes().clone());
   Set<Integer> changed=new HashSet<>();for(String name:new String[]{"setData","update","dispose"})changed.add(body(name).method_info);
   patch();
   for(MethodBody b:abc.bodies)if(!changed.contains(b.method_info)&&!Arrays.equals(original.get(b.method_info),b.getCodeBytes()))throw new IllegalStateException("Unrelated method changed: "+b.method_info);
   ((com.jpexs.decompiler.flash.tags.Tag)tag).setModified(true);swf.saveTo(new FileOutputStream(args[1]));
   System.out.println("Changed exactly MapControl.setData/update/dispose; all other method bytecode preserved.");return;
  }
  throw new IllegalStateException("MapControl not found");
 }
}
