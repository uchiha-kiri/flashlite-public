import java.io.*;
import com.jpexs.decompiler.flash.SWF;
import com.jpexs.decompiler.flash.abc.ABC;
import com.jpexs.decompiler.flash.abc.types.*;
import com.jpexs.decompiler.flash.abc.types.traits.*;
import com.jpexs.decompiler.flash.abc.avm2.instructions.AVM2Instruction;
import com.jpexs.decompiler.flash.tags.*;
public class PatchGates {
 static ABC abc;static String prefix="com.tencent.morefun.naruto.plugin.huntlife.";
 static int q(String ns,String name){return abc.constants.getMultinameId(Multiname.createQName(false,abc.constants.getStringId(name,true),abc.constants.getNamespaceId(0x16,ns,0,true)),true);}
 static int q(String name){return q("",name);}
 static String simple(int id){return abc.constants.getString(abc.constants.getMultiname(id).name_index);}
 static InstanceInfo cls(String cl){for(InstanceInfo i:abc.instance_info)if(i.getName(abc.constants).getNameWithNamespace(null,abc,abc.constants,true).toRawString().equals(cl))return i;throw new IllegalStateException(cl);}
 static int field(String cl,String name){for(Trait t:cls(cl).instance_traits.traits)if(simple(t.name_index).equals(name))return t.name_index;throw new IllegalStateException(name);}
 static MethodBody body(String cl,String name){for(Trait t:cls(cl).instance_traits.traits)if(t instanceof TraitMethodGetterSetter&&simple(t.name_index).equals(name))return abc.findBody(((TraitMethodGetterSetter)t).method_info);throw new IllegalStateException(name);}
 static class Asm {
  ByteArrayOutputStream b=new ByteArrayOutputStream();Asm op(int v){b.write(v);return this;}
  Asm u(int v){do{int n=v&127;v>>>=7;b.write(n|(v!=0?128:0));}while(v!=0);return this;}
  Asm ifStrictNeSkip(Asm block){
   byte[] bytes=block.bytes();int n=bytes.length;
   if(n>0x7fffff)throw new IllegalArgumentException("branch too long");
   op(0x1a).op(n).op(n>>>8).op(n>>>16);b.writeBytes(bytes);return this;
  }
  Asm ins(int op,int v){return op(op).u(v);}Asm prop(String name){return ins(0x66,q(name));}
  Asm helper(){return ins(0x60,q("flashlite","GatesBridge"));}
  Asm call(String name,int n){return ins(0x4f,q(name)).u(n);}byte[] bytes(){return b.toByteArray();}
 }
 static void prepend(MethodBody body,Asm code){byte[] p=code.bytes(),old=body.getCodeBytes(),all=new byte[p.length+old.length];System.arraycopy(p,0,all,0,p.length);System.arraycopy(old,0,all,p.length,old.length);for(ABCException e:body.exceptions){e.start+=p.length;e.end+=p.length;e.target+=p.length;}body.setCodeBytes(all);body.max_stack=Math.max(6,body.max_stack);body.getCode();body.setModified();}
 static void patch(String panel){
  TraitMethodGetterSetter t=new TraitMethodGetterSetter();t.name_index=q("__flGatesFlags");t.kindType=1;t.disp_id=0;
  t.method_info=abc.addMethodInfo(new MethodInfo(new int[0],q("Array"),0,0,new ValueKind[0],new int[0]));
  MethodBody b=new MethodBody();b.setAbc(abc);b.method_info=t.method_info;b.max_regs=1;b.max_stack=4;b.init_scope_depth=body(panel,"showAt").init_scope_depth;b.max_scope_depth=b.init_scope_depth;b.exceptions=new ABCException[0];b.traits=new Traits();
  Asm a=new Asm();for(String s:new String[]{"isShow","practiceSending","selling","practiceInfoList"})a.op(0xd0).ins(0x66,field(panel,s));a.prop("length").ins(0x56,4).op(0x48);b.setCodeBytes(a.bytes());abc.addMethodBody(b);cls(panel).instance_traits.addTrait(t);
  a=new Asm().helper().op(0xd0).op(0xd0).ins(0x66,field(panel,"ui")).op(0xd0).ins(0x66,field(panel,"model")).op(0xd0).prop("__flGatesFlags").call("attach",4);
  prepend(body(panel,"showAt"),a);
  prepend(body(panel,"destroy"),new Asm().helper().op(0xd0).call("detach",1));
  // The game's listener serves both the auto button and all five NPCs.
  // Route only clicks on this exact native control, before practiceSending
  // changes. Every NPC click falls through to the unmodified game method.
  Asm toggle=new Asm().helper().op(0xd0).call("toggleAutomatic",1).op(0x47);
  prepend(body(panel,"onPractice"),new Asm().op(0xd1).prop("currentTarget")
      .op(0xd0).ins(0x66,field(panel,"ui")).prop("practice_btn_auto").ifStrictNeSkip(toggle));
  for(String method:new String[]{"onPracticeRsp","onSellOrMergeRsp"})prepend(body(panel,method),new Asm().helper().op(0xd1).prop("error").op(0xd1).prop("errorStr").call("response",2));
  // Wrap only the single ShowTextBoxCommand.call inside onQuickMerge.
  // Keep all original merge calculations and all other dialogs unchanged.
  MethodBody merge=body(panel,"onQuickMerge");var code=merge.getCode();int at=-1,callOpcode=0x4f;
  for(int i=0;i<code.code.size();i++){var ins=code.code.get(i);if((ins.definition.instructionCode==0x4f||ins.definition.instructionCode==0x46)&&ins.operands[1]==0&&simple(ins.operands[0]).equals("call")){if(at>=0)throw new IllegalStateException("ambiguous merge dialog");at=i;callOpcode=ins.definition.instructionCode;}}
  if(at<0)throw new IllegalStateException("merge dialog call missing");
  code.replaceInstruction(at,new AVM2Instruction(0,0x60,new int[]{q("flashlite","GatesBridge")}),merge);
  code.insertInstruction(at+1,new AVM2Instruction(0,0x2b,new int[0]),merge);
  code.insertInstruction(at+2,new AVM2Instruction(0,0xd0,new int[0]),merge);
  code.insertInstruction(at+3,new AVM2Instruction(0,callOpcode,new int[]{q("handleMergeDialog"),2}),merge);
  merge.max_stack=Math.max(merge.max_stack,6);merge.setCode(code);merge.setModified();
 }
 public static void main(String[] args)throws Exception {
  SWF swf=new SWF(new FileInputStream(args[0]),false),bridge=new SWF(new FileInputStream(args[1]),false);
  boolean fixture=args.length>3;String panel=fixture?"fixture.PracticePanel":prefix+"view.PracticePanel";
  boolean done=false;
  for(var tag:swf.getAbcList()){
   abc=tag.getABC();boolean found=false;for(InstanceInfo i:abc.instance_info)if(i.getName(abc.constants).getNameWithNamespace(null,abc,abc.constants,true).toRawString().equals(panel))found=true;
   if(!found)continue;
   patch(panel);((Tag)tag).setModified(true);done=true;break;
  }
  if(!done)throw new IllegalStateException("PracticePanel missing");
  int at=0;for(Tag t:swf.getTags()){if(t instanceof ABCContainerTag)break;at++;}
  for(var original:bridge.getAbcList()){
   DoABC2Tag tag=new DoABC2Tag(swf);tag.flags=1;tag.name="FlashLiteNativeGates";tag.setABC(original.getABC());tag.getABC().parentTag=tag;tag.setModified(true);swf.addTag(at++,tag);
  }
  swf.saveTo(new FileOutputStream(args[2]));System.out.println("Added GatesBridge; native auto click routed; original NPC action bodies retained.");
 }
}
