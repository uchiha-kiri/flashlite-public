import java.io.*;
import java.util.*;
import com.jpexs.decompiler.flash.SWF;
import com.jpexs.decompiler.flash.abc.ABC;
import com.jpexs.decompiler.flash.abc.types.*;
import com.jpexs.decompiler.flash.abc.types.traits.*;

/** Validate the serialized patch and compare the original APIs on the classes it touches. */
public class CheckDailyUpgrade {
    private static String type(ABC abc, int id) {
        if (id == 0) return "*";
        Multiname name = abc.constants.getMultiname(id);
        if (name.kind == Multiname.TYPENAME) {
            List<String> args = new ArrayList<>();
            for (int param : name.params) args.add(type(abc, param));
            return type(abc, name.qname_index) + "<" + String.join(",", args) + ">";
        }
        if (name.kind != Multiname.QNAME && name.kind != Multiname.QNAMEA)
            throw new IllegalStateException("Unsupported signature multiname " + name.kind);
        Namespace ns = abc.constants.getNamespace(name.namespace_index);
        return ns.kind + ":" + ns.getRawName(abc.constants) + "::" + abc.constants.getString(name.name_index);
    }

    private static String signature(ABC abc, Trait trait) {
        if (trait instanceof TraitSlotConst slot) return type(abc, slot.type_index);
        if (trait instanceof TraitMethodGetterSetter method) {
            MethodInfo m = abc.method_info.get(method.method_info);
            List<String> params = new ArrayList<>();
            for (int p : m.param_types) params.add(type(abc, p));
            List<String> defaults = new ArrayList<>();
            if (m.optional != null) for (ValueKind v : m.optional) defaults.add(v.toASMString(abc));
            return params + " -> " + type(abc, m.ret_type) + " rest=" + m.flagNeed_rest()
                + " optional=" + defaults;
        }
        throw new IllegalStateException("Unsupported member: " + type(abc, trait.name_index));
    }

    private static void put(Map<String,String> map, String key, String value) {
        if (map.putIfAbsent(key, value) != null) throw new IllegalStateException("Duplicate: " + key);
    }

    private static String className(ABC abc, InstanceInfo i) {
        return i.getName(abc.constants).getNameWithNamespace(null, abc, abc.constants, true).toRawString();
    }

    private static String injectedCode(ABC abc, MethodBody body) {
        StringBuilder code = new StringBuilder();
        for (var ins : body.getCode().code) {
            int op = ins.definition.instructionCode;
            code.append(op).append('(');
            for (int i = 0; ins.operands != null && i < ins.operands.length; i++) {
                // PatchDaily emits getproperty, getlex, callproperty and callpropvoid. Resolve
                // their multinames across constant pools; local-name matching can bind a newly
                // introduced private member with the same name but a different namespace.
                if (i == 0 && (op == 0x66 || op == 0x60 || op == 0x46 || op == 0x4f))
                    code.append(type(abc, ins.operands[i]));
                else code.append(ins.operands[i]);
                code.append(',');
            }
            code.append(')');
        }
        return code.toString();
    }

    private static final class Contract {
        Map<String,String> original = new TreeMap<>();
        Map<String,String> injected = new TreeMap<>();
        Set<String> bridgeClasses = new TreeSet<>();
        Map<String,String> hooks = new TreeMap<>();
        int preservedBodies;
    }

    private static boolean hook(String mode, String cls, String name) {
        String root = "com.tencent.morefun.naruto.plugin.";
        if (mode.equals("HudPlugin")) return cls.equals(root + "hud.HudPlugin") && name.equals("initialize");
        if (mode.equals("RankingStorePlugin"))
            return cls.equals(root + "rankingstore.view.items.StoreItem") && name.equals("confirmToBuy");
        String gift = root + "operatingActivity.activitys.christmas.";
        if (!mode.equals("OperatingActivityPlugin")) return false;
        if (cls.equals(gift + "ChristmasView")) return Set.of("initUI", "destroy").contains(name);
        String activities = root + "operatingActivity.activitys.";
        if (cls.equals(activities + "ninjaPropsTraining.NinjaPropsTrainingView")
                || cls.equals(activities + "ninjaPropsTraining2.NinjaPropsTrainingView2"))
            return name.equals("refresh") || name.equals("destroy");
        return cls.equals(gift + "ChristmasProtoExecuter")
            && Set.of("onQueryRet", "onSendTaskRet", "deleteTaskRet", "onGetTaskRet").contains(name);
    }

    private static SWF read(String path) throws Exception {
        try (InputStream stream = new BufferedInputStream(new FileInputStream(path))) {
            return new SWF(stream, false);
        }
    }

    private static Contract inspect(String source, String patched, String mode) throws Exception {
        SWF from = read(source), to = read(patched);
        Contract c = new Contract();
        int extra = to.getAbcList().size() - from.getAbcList().size();
        if (extra < 0) throw new IllegalStateException("Removed original ABC");
        for (int i = 0; i < extra; i++) {
            ABC a = to.getAbcList().get(i).getABC();
            for (InstanceInfo cls : a.instance_info)
                if (!c.bridgeClasses.add(className(a, cls))) throw new IllegalStateException("Duplicate bridge class");
        }
        for (int i = 0; i < from.getAbcList().size(); i++) {
            ABC a = from.getAbcList().get(i).getABC(), b = to.getAbcList().get(i + extra).getABC();
            if (a.instance_info.size() != b.instance_info.size()) throw new IllegalStateException("Changed original class list");
            Set<Integer> expectedEdits = new HashSet<>();
            for (int j = 0; j < a.instance_info.size(); j++) {
                InstanceInfo src = a.instance_info.get(j), dst = b.instance_info.get(j);
                String cls = className(a, src);
                if (!cls.equals(className(b, dst))) throw new IllegalStateException("Displaced class " + cls);
                List<Trait> original = src.instance_traits.traits, result = dst.instance_traits.traits;
                if (result.size() < original.size()) throw new IllegalStateException("Removed traits from " + cls);
                boolean touched = result.size() != original.size();
                for (int k = 0; k < original.size(); k++) {
                    Trait t = original.get(k);
                    if (t.name_index != result.get(k).name_index || t.kindType != result.get(k).kindType)
                        throw new IllegalStateException("Replaced original trait in " + cls);
                    String name = a.constants.getString(a.constants.getMultiname(t.name_index).name_index);
                    if (name.startsWith("__flDaily") || cls.startsWith("flashlite."))
                        throw new IllegalStateException("Source contains an existing bridge: " + cls + "." + name);
                    if (hook(mode, cls, name) && t instanceof TraitMethodGetterSetter m) {
                        expectedEdits.add(m.method_info);
                        put(c.hooks, cls + "/" + name, signature(a, t));
                        touched = true;
                    }
                }
                if (!touched) continue;
                put(c.original, cls + "/super", type(a, src.super_index));
                for (Trait t : original)
                    put(c.original, cls + "/" + type(a, t.name_index) + "#" + t.kindType, signature(a, t));
                for (Trait t : result.subList(original.size(), result.size())) {
                    String name = b.constants.getString(b.constants.getMultiname(t.name_index).name_index);
                    if (!(t instanceof TraitMethodGetterSetter m) || !name.startsWith("__flDaily") || b.findBody(m.method_info) == null)
                        throw new IllegalStateException("Unexpected or bodyless injected member in " + cls);
                    put(c.injected, cls + "/" + type(b, t.name_index) + "#" + t.kindType,
                        signature(b, t) + " " + injectedCode(b, b.findBody(m.method_info)));
                }
            }
            for (MethodBody body : a.bodies) {
                MethodBody target = b.findBody(body.method_info);
                if (target == null) throw new IllegalStateException("Removed original body " + body.method_info);
                if (!Arrays.equals(body.getCodeBytes(), target.getCodeBytes())) {
                    if (!expectedEdits.remove(body.method_info))
                        throw new IllegalStateException("Unexpected change to original game method " + body.method_info);
                    if (!mode.equals("RankingStorePlugin")) {
                        byte[] old = body.getCodeBytes(), patchedBody = target.getCodeBytes();
                        int prefix = patchedBody.length - old.length;
                        if (prefix <= 0 || !Arrays.equals(old, 0, old.length, patchedBody, prefix, patchedBody.length))
                            throw new IllegalStateException("Injected callback overwrote original code");
                    }
                } else c.preservedBodies++;
            }
            if (!expectedEdits.isEmpty()) throw new IllegalStateException("Missing expected patch to original callback");
        }
        if (c.injected.isEmpty() && c.hooks.isEmpty()) throw new IllegalStateException("No verified accessors/hooks");
        return c;
    }

    private static Map<String,String> exchangeContract(String path) throws Exception {
        var result = new TreeMap<String,String>();
        var hooks = Set.of("loadIcon", "loadIconByData", "unload", "destroy");
        boolean bridge = false;
        for (var tag : read(path).getAbcList()) {
            ABC abc = tag.getABC();
            for (var instance : abc.instance_info) {
                String cls = className(abc, instance);
                if (cls.equals("flashlite.exchange.ExchangeInventory")) bridge = true;
                if (Set.of("RewardPackageItemTooltip", "CardItemTooltip", "CommonItemTooltip", "BeastFragmentTooltip")
                        .stream().anyMatch(n -> cls.equals("com.tencent.morefun.naruto.plugin.exui.tooltip." + n))) {
                    for (Trait t : instance.instance_traits.traits) {
                        if (t.kindType == 3 && t instanceof TraitMethodGetterSetter m &&
                                "data".equals(abc.constants.getString(abc.constants.getMultiname(t.name_index).name_index))) {
                            if (abc.findBody(m.method_info) == null) throw new IllegalStateException(cls);
                            put(result, cls, type(abc, t.name_index) + signature(abc, t));
                        }
                    }
                }
                if (!cls.equals("com.tencent.morefun.naruto.plugin.exui.item.ItemIcon")) continue;
                put(result, "super", type(abc, instance.super_index));
                for (Trait t : instance.instance_traits.traits) {
                    String name = abc.constants.getString(abc.constants.getMultiname(t.name_index).name_index);
                    if (hooks.contains(name) && t.kindType == 1 && t instanceof TraitMethodGetterSetter m) {
                        if (abc.findBody(m.method_info) == null) throw new IllegalStateException(name);
                        put(result, name, type(abc, t.name_index) + signature(abc, t));
                    }
                }
            }
        }
        if (!bridge || result.size()!=9 || !result.keySet().containsAll(hooks)) throw new IllegalStateException("Incomplete exchange UI");
        return result;
    }

    public static void main(String[] args) throws Exception {
        if (args.length == 3 && args[0].equals("verify-exchange")) {
            if (!exchangeContract(args[1]).equals(exchangeContract(args[2])))
                throw new IllegalStateException("ItemIcon contract changed");
            return;
        }
        String mode = args[0];
        Contract base = inspect(args[1], args[2], mode), next = inspect(args[3], args[4], mode);
        for (var e : base.original.entrySet())
            if (!e.getValue().equals(next.original.get(e.getKey())))
                throw new IllegalStateException("Game member changed or missing: " + e.getKey());
        if (!base.injected.equals(next.injected) || !base.hooks.equals(next.hooks) || !base.bridgeClasses.equals(next.bridgeClasses))
            throw new IllegalStateException("Candidate did not retain the expected accessors or embedded bridge classes");
        System.out.println(base.original.size() + " " + base.injected.size() + " " + next.preservedBodies);
    }
}
