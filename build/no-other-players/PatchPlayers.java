import java.io.*;
import java.nio.file.*;
import java.util.*;
import com.jpexs.decompiler.flash.SWF;
import com.jpexs.decompiler.flash.abc.ABC;
import com.jpexs.decompiler.flash.abc.types.*;
import com.jpexs.decompiler.flash.abc.types.traits.*;

/** Version-pinned, additive AVM2 guards. Original method instructions are preserved. */
public class PatchPlayers {
 static final String ROOT="com.tencent.morefun.naruto.plugin.player.";
 static final String HELPER="flashliteSuppressWorldVisuals";
 static ABC abc;
 static int q(String ns,String name){return abc.constants.getMultinameId(Multiname.createQName(false,abc.constants.getStringId(name,true),abc.constants.getNamespaceId(0x16,ns,0,true)),true);}
 static int q(String name){return q("",name);}
 static String simple(int index){return abc.constants.getString(abc.constants.getMultiname(index).name_index);}
 static InstanceInfo cls(String name){for(InstanceInfo i:abc.instance_info)if(i.getName(abc.constants).getNameWithNamespace(null,abc,abc.constants,true).toRawString().equals(name))return i;throw new IllegalStateException("Missing class "+name);}
 static TraitMethodGetterSetter method(String cl,String name){for(Trait t:cls(cl).instance_traits.traits)if(t instanceof TraitMethodGetterSetter && simple(t.name_index).equals(name))return (TraitMethodGetterSetter)t;throw new IllegalStateException("Missing method "+cl+"."+name);}
 static MethodBody body(String cl,String name){return abc.findBody(method(cl,name).method_info);}
 static class Asm {
  ByteArrayOutputStream out=new ByteArrayOutputStream();Map<String,Integer> labels=new HashMap<>();List<Object[]> jumps=new ArrayList<>();
  Asm op(int b){out.write(b);return this;}
  Asm u(int v){do{int n=v&127;v>>>=7;out.write(n|(v!=0?128:0));}while(v!=0);return this;}
  Asm ins(int op,int operand){return op(op).u(operand);}
  Asm prop(String s){return ins(0x66,q(s));}
  Asm call(String s,int n){return ins(0x46,q(s)).u(n);}
  Asm jump(int opcode,String label){op(opcode);jumps.add(new Object[]{out.size(),label});op(0).op(0).op(0);return this;}
  Asm label(String s){labels.put(s,out.size());return this;}
  byte[] bytes(){byte[] b=out.toByteArray();for(Object[] j:jumps){int at=(int)j[0],off=labels.get((String)j[1])-at-3;b[at]=(byte)off;b[at+1]=(byte)(off>>8);b[at+2]=(byte)(off>>16);}return b;}
 }
 static void prepend(MethodBody b,byte[] prefix){byte[] old=b.getCodeBytes(),all=new byte[prefix.length+old.length];System.arraycopy(prefix,0,all,0,prefix.length);System.arraycopy(old,0,all,prefix.length,old.length);for(ABCException e:b.exceptions){e.start+=prefix.length;e.end+=prefix.length;e.target+=prefix.length;}b.setCodeBytes(all);b.max_stack=Math.max(6,b.max_stack);b.getCode();b.setModified();}
 static void helper(String base,String reference){
  TraitMethodGetterSetter t=new TraitMethodGetterSetter();t.name_index=q(HELPER);t.kindType=1;t.disp_id=0;
  MethodInfo mi=new MethodInfo(new int[0],q("Boolean"),0,0,new ValueKind[0],new int[0]);t.method_info=abc.addMethodInfo(mi);
  MethodBody b=new MethodBody();b.setAbc(abc);b.method_info=t.method_info;b.max_regs=4;b.max_stack=4;
  b.init_scope_depth=body(base,reference).init_scope_depth;b.max_scope_depth=b.init_scope_depth+1;b.exceptions=new ABCException[0];b.traits=new Traits();
  Asm a=new Asm();a.op(0xd0).op(0x30).op(0xd0).call("getData",0).op(0xd5);
  a.op(0xd1).jump(0x12,"no").op(0xd1).prop("uin").jump(0x12,"no");
  a.ins(0x60,q("base","ApplicationData")).prop("singleton").op(0xd6);
  a.op(0xd2).jump(0x12,"no");
  a.op(0xd1).op(0xd2).prop("selfuin").op(0xd2).prop("selfRole").op(0xd2).prop("selfSrv").call("equeal",3).jump(0x11,"no");
  a.op(0xd2).prop("globelInfo").prop("sceneToId").op(0x2a).jump(0x11,"scene").op(0x29).op(0xd2).prop("globelInfo").prop("sceneId");
  a.label("scene").op(0x73).op(0xd7);
  a.op(0xd3).op(0x24).op(0).jump(0x16,"no");
  a.ins(0x60,q("world","SceneConfig")).op(0xd3).op(0x24).op(1).call("isSceneType",2).jump(0x11,"yes");
  a.ins(0x60,q("world","SceneConfig")).op(0xd3).op(0x24).op(3).call("isSceneType",2).op(0x48);
  a.label("yes").op(0x26).op(0x48).label("no").op(0x27).op(0x48);
  b.setCodeBytes(a.bytes());abc.addMethodBody(b);cls(base).instance_traits.addTrait(t);
 }
 static void guard(String cl,String name,boolean hide,boolean falseResult){
  MethodBody b=body(cl,name);Asm a=new Asm();a.op(0xd0).call(HELPER,0).jump(0x12,"original");
  if(hide)for(String p:new String[]{"visible","mouseEnabled","mouseChildren"})a.op(0xd0).op(0x27).ins(0x61,q(p));
  a.op(falseResult?0x27:0x47);if(falseResult)a.op(0x48);a.label("original");prepend(b,a.bytes());
  System.out.println("guard "+cl+"."+name);
 }
 static void destroyWithoutAllocating(){
  MethodBody b=body(ROOT+"views.PlayerView","destroy");int count=0;int field=0;
  for(Trait t:cls(ROOT+"views.PlayerView").instance_traits.traits)if(simple(t.name_index).equals("_pkEffectRenderer"))field=t.name_index;
  if(field==0)throw new IllegalStateException("PK field missing");
  for(int i=0;i<b.getCode().code.size();i++){
   var ins=b.getCode().code.get(i);
   if(ins.definition.instructionName.equals("getproperty")&&simple(ins.operands[0]).equals("pkEffectRenderer")){b.replaceInstruction(i,new com.jpexs.decompiler.flash.abc.avm2.instructions.AVM2Instruction(ins.getAddress(),ins.definition,new int[]{field}));count++;}
  }
  if(count!=1)throw new IllegalStateException("Expected one allocating getter in destroy, got "+count);b.getCode();b.setModified();
 }
 static void noPool(){
  MethodBody b=body(ROOT+"managers.PlayerViewManager","disposePlayerView");
  Asm a=new Asm();a.op(0xd2).ins(0x4f,q("destroy")).u(0).op(0x47);b.setCodeBytes(a.bytes());b.exceptions=new ABCException[0];b.max_stack=1;b.getCode();b.setModified();
 }
 public static void main(String[] args)throws Exception{
  SWF swf=new SWF(new FileInputStream(args[0]),false);
  String base=args.length>2?"fixture.Actor":ROOT+"players.BasePlayer";
  for(var tag:swf.getAbcList()){
   abc=tag.getABC();boolean found=false;for(InstanceInfo i:abc.instance_info)if(i.getName(abc.constants).getNameWithNamespace(null,abc,abc.constants,true).toRawString().equals(base)){found=true;break;}
   if(!found)continue;
   if(args.length>2){helper(base,"initUI");guard(base,"initUI",true,false);guard(base,"effect",false,false);}
   else{
    helper(base,"initUI");
    for(String m:new String[]{"initUI","initResRenderer","changeNinja","changeNinja_startLoad","onPropertyUpdate","playAction"})guard(base,m,m.equals("initUI"),false);
    guard(base,"hitTestPoint",false,true);
    String view=ROOT+"views.PlayerView";
    for(String m:new String[]{"initUI","onPropertyUpdate","updatePetId","playIdleAction","preOutdoorEffect","showSmiley","showDialog","showHpChanged","showMpChanged","showStrengthChanged","showLevelUp","setAllowTargetPos","showWaterHit","updateWaterWave","showFightingAnimation","showFightingIcon","showLookBattle","showCaptainIcon","updateCamp","playOutdoorEffect","changeNinja_startLoad"})guard(view,m,m.equals("initUI"),false);
    destroyWithoutAllocating();noPool();
   }
   ((com.jpexs.decompiler.flash.tags.Tag)tag).setModified(true);swf.saveTo(new FileOutputStream(args[1]));System.out.println("Saved "+args[1]);return;
  }
  throw new IllegalStateException("Base class not found");
 }
}
