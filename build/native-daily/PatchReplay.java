import java.io.FileInputStream;
import java.io.FileOutputStream;
import java.util.Arrays;
import java.util.Set;
import com.jpexs.decompiler.flash.SWF;
import com.jpexs.decompiler.flash.abc.ABC;
import com.jpexs.decompiler.flash.abc.avm2.instructions.AVM2Instruction;
import com.jpexs.decompiler.flash.abc.types.ABCException;
import com.jpexs.decompiler.flash.abc.types.MethodBody;
import com.jpexs.decompiler.flash.abc.types.traits.Trait;
import com.jpexs.decompiler.flash.abc.types.traits.TraitMethodGetterSetter;
import com.jpexs.decompiler.flash.tags.ABCContainerTag;
import com.jpexs.decompiler.flash.tags.DoABC2Tag;
import com.jpexs.decompiler.flash.tags.Tag;

public final class PatchReplay {
    private final SWF game;
    private ABC abc;
    private Tag original;
    private static final String GAME = "com.tencent.morefun.naruto.plugin.";

    private PatchReplay(String path) throws Exception {
        game = new SWF(new FileInputStream(path), false);
    }

    private MethodBody find(String className, String methodName, int kind) {
        return find(className, methodName, kind, false);
    }

    private MethodBody find(String className, String methodName, int kind, boolean isStatic) {
        for (var container : game.getAbcList()) {
            abc = container.getABC();
            for (int i = 0; i < abc.instance_info.size(); i++) {
                var instance = abc.instance_info.get(i);
                if (!instance.getName(abc.constants).getNameWithNamespace(null, abc, abc.constants, true)
                        .toRawString().equals(className)) continue;
                var traits = isStatic ? abc.class_info.get(i).static_traits : instance.instance_traits;
                for (Trait trait : traits.traits) {
                    if (trait.kindType == kind && trait instanceof TraitMethodGetterSetter method
                            && name(trait.name_index).equals(methodName)) {
                        original = (Tag) container;
                        return abc.findBody(method.method_info);
                    }
                }
            }
        }
        throw new IllegalStateException(className + "." + methodName);
    }

    private String name(int index) {
        return abc.constants.getString(abc.constants.getMultiname(index).name_index);
    }

    private int q(String namespace, String name) {
        PatchDaily.abc = abc;
        return PatchDaily.q(namespace, name);
    }

    private void prefix(MethodBody body, String namespace, String bridge, String method, int... locals) {
        var hook = new PatchDaily.Asm().ins(0x60, q(namespace, bridge));
        for (int local : locals) hook.op(0xd0 + local);
        prepend(body, hook.ins(0x4f, q("", method)).u(locals.length).bytes(), locals.length + 1);
    }

    private void mailClaimGuard(String view, String method) {
        MethodBody body = find(view, method, 1);
        var hook = new PatchDaily.Asm().ins(0x60, q("flashlite.mail", "MailWithoutSun"))
                .ins(0x46, q("", "busy")).u(0).op(0x12).op(1).op(0).op(0).op(0x47);
        prepend(body, hook.bytes(), 1);
    }

    private void mailWithoutSun(String box, boolean probe) {
        MethodBody attach = find(box, "requestAllMailItem", 1);
        prefix(attach, "flashlite.mail", "MailWithoutSun", "attach", 0);
        PatchDaily.abc = abc;
        PatchDaily.namedGetter(box, "__flMailRead", "extractAllBtn", "delAllBtn", "lockBtn", "hasItemMailList");
        prefix(find(box, "destroy", 1), "flashlite.mail", "MailWithoutSun", "detach", 0);
        mailClaimGuard(box, "onExtractAllBtnClick");
        if (!probe) {
            mailClaimGuard(GAME + "mail.view.itemStorageContent.MailItemGiftRender", "onExtractItemBtnClick");
            mailClaimGuard(GAME + "mail.view.mailContent.ReadMailView", "onExtractItemBtnClick");
        }
    }

    private void trackNinjaClone() {
        var body = find(GAME + "motion.manager.ninja.data.NinjaInfo", "clone", 1);
        var code = body.getCode();
        int end = code.code.size() - 1;
        if (code.code.get(end).definition.instructionCode != 0x48 ||
                code.code.stream().filter(i -> i.definition.instructionCode == 0x48).count() != 1)
            throw new IllegalStateException("Unexpected NinjaInfo.clone return");
        // Keep the returned copy on the stack and pass a duplicate plus this to the bridge.
        code.insertInstruction(end++, new AVM2Instruction(0, 0x2a, new int[0]), body);
        code.insertInstruction(end++, new AVM2Instruction(0, 0x60, new int[]{q("flashlite.battle", "BattleStats")}), body);
        code.insertInstruction(end++, new AVM2Instruction(0, 0x2b, new int[0]), body);
        code.insertInstruction(end++, new AVM2Instruction(0, 0xd0, new int[0]), body);
        code.insertInstruction(end, new AVM2Instruction(0, 0x4f, new int[]{q("", "noteClonedNinja"), 2}), body);
        body.max_stack = Math.max(body.max_stack, 4);
        body.setCode(code);
        body.setModified();
        original.setModified(true);
    }

    private void exchangeIcon(String name, String action) {
        MethodBody body = find(GAME + "exui.item.ItemIcon", name, 1);
        String namespace = "flashlite.exchange";
        String bridge = "ExchangeInventory";
        if (action.equals("clear")) {
            prefix(body, namespace, bridge, action, 0);
            return;
        }
        var code = body.getCode();
        int end = code.code.size() - 1;
        if (code.code.get(end).definition.instructionCode != 0x47 ||
                code.code.stream().filter(i -> i.definition.instructionCode == 0x47).count() != 1)
            throw new IllegalStateException("Unexpected ItemIcon load method return: " + name);
        code.insertInstruction(end, new AVM2Instruction(0, 0x60, new int[]{q(namespace, bridge)}), body);
        code.insertInstruction(end + 1, new AVM2Instruction(0, 0xd0, new int[0]), body);
        code.insertInstruction(end + 2, new AVM2Instruction(0, 0xd1, new int[0]), body);
        code.insertInstruction(end + 3, new AVM2Instruction(0, 0x4f, new int[]{q("", action), 2}), body);
        body.max_stack = Math.max(body.max_stack, 3);
        body.setCode(code);
        body.setModified();
        original.setModified(true);
    }

    private void checkpoint(String className, String method) {
        MethodBody body = find(GAME + "battle." + className, method, 1);
        var hook = new PatchDaily.Asm().ins(0x60, q("flashlite.replay", "ReplayBattleSetup"));
        hook.ins(0x2c, abc.constants.getStringId(method, true));
        prepend(body, hook.ins(0x4f, q("", "checkpoint")).u(1).bytes(), 2);
    }

    private void indraVideo(String view) {
        MethodBody play = find(view, "play", 1);
        int bridge = q("flashlite.video", "IndraVideoClock");
        int stream = PatchDaily.field(view, "netStream");
        int video = PatchDaily.field(view, "video");
        int timer = PatchDaily.field(view, "timeoutTimer");
        int finished = PatchDaily.field(view, "dipathCompleteEvent");
        var code = play.getCode();
        int afterUrl = -1;
        for (int i = 0; i + 1 < code.code.size(); i++) {
            var instruction = code.code.get(i);
            if (instruction.definition.instructionCode != 0x46 || instruction.operands[1] != 1 ||
                    !name(instruction.operands[0]).equals("getVideoQualifiedUrl")) continue;
            int assignment = i + 1;
            int next = code.code.get(assignment).definition.instructionCode;
            if (next == 0x80 || next == 0x82 || next == 0x85) next = code.code.get(++assignment).definition.instructionCode;
            if (next != 0xd5 || afterUrl >= 0)
                throw new IllegalStateException("Unexpected video URL assignment opcode: " + Integer.toHexString(next));
            afterUrl = assignment + 1;
        }
        if (afterUrl < 0) throw new IllegalStateException("Unexpected authoritative video URL assignment");
        code.insertInstruction(afterUrl++, new AVM2Instruction(0, 0x60, new int[]{bridge}), play);
        for (int field : new int[]{stream, video, timer}) {
            code.insertInstruction(afterUrl++, new AVM2Instruction(0, 0xd0, new int[0]), play);
            code.insertInstruction(afterUrl++, new AVM2Instruction(0, 0x66, new int[]{field}), play);
        }
        code.insertInstruction(afterUrl++, new AVM2Instruction(0, 0xd1, new int[0]), play);
        code.insertInstruction(afterUrl++, new AVM2Instruction(0, 0xd0, new int[0]), play);
        code.insertInstruction(afterUrl++, new AVM2Instruction(0, 0x66, new int[]{finished}), play);
        code.insertInstruction(afterUrl, new AVM2Instruction(0, 0x4f, new int[]{q("", "begin"), 5}), play);
        play.max_stack = Math.max(play.max_stack, 6);
        play.setCode(code);
        play.setModified();
        original.setModified(true);

        MethodBody complete = find(view, "dipathCompleteEvent", 1);
        var guard = new PatchDaily.Asm().ins(0x60, bridge).op(0xd0).ins(0x66, stream)
                .ins(0x46, q("", "complete")).u(1).op(0x11).op(1).op(0).op(0).op(0x47);
        prepend(complete, guard.bytes(), 2);
        MethodBody destroy = find(view, "destroy", 1);
        var clear = new PatchDaily.Asm().ins(0x60, bridge).op(0xd0).ins(0x66, stream)
                .ins(0x4f, q("", "clear")).u(1);
        prepend(destroy, clear.bytes(), 2);
    }

    private void prepend(MethodBody body, byte[] leading, int stack) {
        byte[] old = body.getCodeBytes();
        byte[] patched = Arrays.copyOf(leading, old.length + leading.length);
        System.arraycopy(old, 0, patched, leading.length, old.length);
        for (ABCException error : body.exceptions) {
            error.start += leading.length;
            error.end += leading.length;
            error.target += leading.length;
        }
        body.max_stack = Math.max(body.max_stack, stack);
        body.setCodeBytes(patched);
        body.getCode();
        body.setModified();
        original.setModified(true);
    }

    private void afterImport() {
        MethodBody body = find(GAME + "ninjaAid.NinjaAidPlugin", "initialize", 1);
        var code = body.getCode();
        int next = -1;
        for (int i = 1; i < code.code.size(); i++) {
            var instruction = code.code.get(i);
            if (instruction.definition.instructionCode != 0x4f || instruction.operands[1] != 1
                    || !name(instruction.operands[0]).equals("importNinjaAidCfg")) continue;
            if (next >= 0 || code.code.get(i - 1).definition.instructionCode != 0xd2)
                throw new IllegalStateException("Unexpected NinjaAid configuration operand");
            next = i + 1;
        }
        if (next < 0) throw new IllegalStateException("NinjaAid configuration import missing");
        code.insertInstruction(next, new AVM2Instruction(0, 0x60, new int[]{q("flashlite.aid", "NinjaAidLabels")}), body);
        code.insertInstruction(next + 1, new AVM2Instruction(0, 0xd2, new int[0]), body);
        code.insertInstruction(next + 2, new AVM2Instruction(0, 0x4f, new int[]{q("", "readConfig"), 1}), body);
        body.setCode(code);
        body.setModified();
        original.setModified(true);
    }

    private void disconnectBattle() {
        var disabled = Set.of("ServerExecuter", "PerwarServerExecuter", "TestExecuter", "CosHttpExecuter");
        MethodBody body = find(GAME + "battle.BattlePlugin", "initialize", 1);
        var code = body.getCode().code;
        byte[] bytes = body.getCodeBytes().clone();
        int changes = 0;
        for (int i = 1; i + 3 < code.size(); i++) {
            var constructor = code.get(i);
            if (constructor.definition.instructionCode != 0x5d || !disabled.contains(name(constructor.operands[0]))) continue;
            if (code.get(i - 1).definition.instructionCode != 0xd0
                    || code.get(i + 1).definition.instructionCode != 0x4a || code.get(i + 1).operands[1] != 0
                    || code.get(i + 1).operands[0] != constructor.operands[0]
                    || code.get(i + 2).definition.instructionCode != 0x4f
                    || !name(code.get(i + 2).operands[0]).equals("registerExecuter")
                    || code.get(i + 2).operands[1] != 1)
                throw new IllegalStateException("Unexpected BattlePlugin registration sequence");
            Arrays.fill(bytes, (int) code.get(i - 1).getAddress(), (int) code.get(i + 3).getAddress(), (byte) 0x02);
            ++changes;
        }
        if (changes != disabled.size()) throw new IllegalStateException("Missing BattlePlugin network handlers");
        body.setCodeBytes(bytes);
        body.getCode();
        prefix(body, "flashlite.replay", "ReplayBattleSetup", "initialize");
    }

    private void disconnectWatchButton() {
        MethodBody body = find(GAME + "battle.view.BattleView", "setUIData", 1);
        var code = body.getCode().code;
        byte[] bytes = body.getCodeBytes().clone();
        int first = -1, last = -1;
        for (int i = 0; i + 4 < code.size(); ++i) {
            var constructor = code.get(i);
            if (constructor.definition.instructionCode == 0x4f
                    && name(constructor.operands[0]).equals("updateSelfMp") && constructor.operands[1] == 0)
                first = i + 1;
            if (constructor.definition.instructionCode != 0x5d
                    || !name(constructor.operands[0]).equals("SetPKWatchButtonVisibleCommand")) continue;
            var argument = code.get(i + 1);
            var construct = code.get(i + 2);
            var invoke = code.get(i + 3);
            if (argument.definition.instructionCode != 0xd3 || construct.definition.instructionCode != 0x4a
                    || construct.operands[0] != constructor.operands[0] || construct.operands[1] != 1
                    || invoke.definition.instructionCode != 0x4f || !name(invoke.operands[0]).equals("call")
                    || invoke.operands[1] != 0)
                throw new IllegalStateException("Unexpected BattleView watch command");
            last = i + 4;
        }
        if (first < 0 || last <= first || last != code.size() - 1
                || code.get(last).definition.instructionCode != 0x47
                || code.get(first).definition.instructionCode != 0x60
                || !name(code.get(first).operands[0]).equals("Facade"))
            throw new IllegalStateException("Missing BattleView watch command");
        Arrays.fill(bytes, (int) code.get(first).getAddress(), (int) code.get(last).getAddress(), (byte) 0x02);
        body.setCodeBytes(bytes);
        body.getCode();
        body.setModified();
        original.setModified(true);
    }

    private void observeRenderedFrame() {
        MethodBody body = find(GAME + "motion.MotionPlayer", "render", 1);
        var code = body.getCode();
        int last = code.code.size() - 1;
        if (code.code.get(last).definition.instructionCode != 0x47
                || code.code.stream().filter(instruction -> instruction.definition.instructionCode == 0x47).count() != 1)
            throw new IllegalStateException("Unexpected MotionPlayer render end");
        code.insertInstruction(last, new AVM2Instruction(0, 0x60,
                new int[]{q("flashlite.replay", "ReplayBattleSetup")}), body);
        code.insertInstruction(last + 1, new AVM2Instruction(0, 0x4f,
                new int[]{q("", "rendered"), 0}), body);
        var phases = Set.of("preRender", "renderer", "afterRender");
        for (int i = last - 1; i > 0; --i) {
            var call = code.code.get(i);
            if (call.definition.instructionCode != 0x4f || call.operands[1] != 0) continue;
            String phase = name(call.operands[0]);
            if (phase == null || !phases.contains(phase)) continue;
            code.insertInstruction(i - 1, new AVM2Instruction(0, 0x60,
                    new int[]{q("flashlite.replay", "ReplayBattleSetup")}), body);
            code.insertInstruction(i, new AVM2Instruction(0, 0x2c,
                    new int[]{abc.constants.getStringId(phase, true)}), body);
            code.insertInstruction(i + 1, new AVM2Instruction(0, 0x4f,
                    new int[]{q("", "framePhase"), 1}), body);
        }
        body.setCode(code);
        body.setModified();
        original.setModified(true);
    }

    private void finishReplayUi() {
        MethodBody body = find(GAME + "battle.executer.ControlExecuter", "showBattleViewUI", 1);
        var code = body.getCode();
        int next = -1;
        for (int i = 0; i + 1 < code.code.size(); ++i) {
            var instruction = code.code.get(i);
            if (instruction.definition.instructionCode == 0x4f && instruction.operands[1] == 0
                    && name(instruction.operands[0]).equals("changeWatchFlg")) {
                if (next >= 0) throw new IllegalStateException("Duplicate replay UI boundary");
                next = i + 1;
            }
        }
        if (next < 0) throw new IllegalStateException("Missing replay UI boundary");
        var bridge = new PatchDaily.Asm().ins(0x60, q("flashlite.replay", "ReplayBattleSetup"));
        byte[] tail = bridge.ins(0x4f, q("", "showReplayControls")).u(0).op(0x47).bytes();
        int start = (int) code.code.get(next).getAddress();
        byte[] originalBytes = body.getCodeBytes();
        byte[] updated = Arrays.copyOf(originalBytes, start + tail.length);
        System.arraycopy(tail, 0, updated, start, tail.length);
        if (body.exceptions.length != 0) throw new IllegalStateException("Replay UI contains an exception region");
        body.setCodeBytes(updated);
        body.getCode();
        body.setModified();
        original.setModified(true);
    }

    private void addBridge(String path) throws Exception {
        SWF source = new SWF(new FileInputStream(path), false);
        int position = 0;
        for (Tag tag : game.getTags()) {
            if (tag instanceof ABCContainerTag) break;
            ++position;
        }
        for (var item : source.getAbcList()) {
            DoABC2Tag tag = new DoABC2Tag(game);
            tag.flags = 1;
            tag.name = "FlashLite";
            tag.setABC(item.getABC());
            tag.getABC().parentTag = tag;
            tag.setModified(true);
            game.addTag(position++, tag);
        }
    }

    public static void main(String[] args) throws Exception {
        var patch = new PatchReplay(args[1]);
        switch (args[0]) {
            case "mail-without-sun" -> patch.mailWithoutSun(GAME + "mail.view.ItemStorageBox", false);
            case "mail-without-sun-probe" -> patch.mailWithoutSun("MailWithoutSunProbe", true);
            case "exchange" -> {
                patch.exchangeIcon("loadIcon", "bindId");
                patch.exchangeIcon("loadIconByData", "bind");
                patch.exchangeIcon("unload", "clear");
                patch.exchangeIcon("destroy", "clear");
                for (String tooltip : new String[]{"RewardPackageItemTooltip", "CardItemTooltip", "CommonItemTooltip", "BeastFragmentTooltip"}) {
                    patch.prefix(patch.find(GAME + "exui.tooltip." + tooltip, "data", 3),
                            "flashlite.exchange", "ExchangeInventory", "rememberTooltip", 0, 1);
                }
            }
            case "aid" -> {
                patch.afterImport();
                patch.prefix(patch.find(GAME + "ninjaAid.view.render.NinjaListRender", "data", 3),
                        "flashlite.aid", "NinjaAidLabels", "render", 0, 1);
                patch.prefix(patch.find(GAME + "ninjaAid.view.render.NinjaListRender", "dispose", 1),
                        "flashlite.aid", "NinjaAidLabels", "forget", 0);
            }
            case "capture" -> {
                patch.prefix(patch.find(GAME + "battle.BattlePlugin", "initialize", 1),
                        "flashlite.replay", "ReplayCapture", "install");
                patch.prefix(patch.find(GAME + "motion.player.CommonAttackPlayer", "playAction", 1),
                        "flashlite.replay", "ReplayCapture", "noteAction", 1, 2);
                String ninja = GAME + "motion.manager.ninja.Ninja";
                patch.find(ninja, "getShiled", 1);
                PatchDaily.abc = patch.abc;
                PatchDaily.namedGetter(ninja, "__flBattleBuffs", "buffInfoList");
                patch.original.setModified(true);
            }
            case "indra" -> patch.indraVideo(GAME + "battle.view.VideoView");
            case "indra-probe" -> patch.indraVideo("IndraVideoProbe");
            case "battle-stats", "battle-stats-probe" -> {
                String view = args[0].endsWith("-probe") ? "BattleStatsProbe" : GAME + "battle.view.BattleView";
                patch.prefix(patch.find(view, "showUI", 1), "flashlite.battle", "BattleStats", "attach", 0);
                patch.prefix(patch.find(view, "destroy", 1), "flashlite.battle", "BattleStats", "detach", 0);
                patch.prefix(patch.find(GAME + "motion.manager.ninja.view.AttributeChangedUI", "add", 1),
                        "flashlite.battle", "BattleStats", "note", 0, 1);
                String ninja = GAME + "motion.manager.ninja.Ninja";
                for (String method : new String[]{"addBuff", "closeBuff", "removeBuff"}) {
                    patch.prefix(patch.find(ninja, method, 1), "flashlite.battle", "BattleStats", "noteBuff", 0, 1);
                }
                patch.prefix(patch.find(ninja, "updateAttribute", 1),
                        "flashlite.battle", "BattleStats", "noteAttributeChange", 0, 1);
                patch.prefix(patch.find(GAME + "motion.player.TransformPlayer", "playAction", 1),
                        "flashlite.battle", "BattleStats", "noteTransform", 1);
                patch.trackNinjaClone();
                patch.prefix(patch.find(GAME + "battle.messageConverter.SyncInfoActionConverter", "convertSyncInfoAction", 1, true),
                        "flashlite.battle", "BattleStats", "noteSpeedSync", 1);
                String property = GAME + "battle.messageConverter.PropertyActionConverter";
                patch.prefix(patch.find(property, "convertPropertyChanged", 1, true),
                        "flashlite.battle", "BattleStats", "notePropertyAction", 1);
                patch.prefix(patch.find(property, "convertPropertyChangeds", 1, true),
                        "flashlite.battle", "BattleStats", "notePropertyRound", 1);
                patch.find(ninja, "getShiled", 1);
                PatchDaily.abc = patch.abc;
                PatchDaily.namedGetter(ninja, "__flBattleBuffs", "buffInfoList");
                patch.original.setModified(true);
            }
            case "viewer" -> {
                patch.prefix(patch.find("NarutoStartUp", "startUp", 1), "flashlite.replay", "ReplayViewer", "configure", 1);
                patch.prefix(patch.find("Application", "onAdded", 1), "flashlite.replay", "ReplayViewer", "install", 0);
            }
            case "player" -> {
                patch.disconnectBattle();
                patch.disconnectWatchButton();
                patch.finishReplayUi();
                patch.observeRenderedFrame();
                patch.prefix(patch.find(GAME + "battle.executer.ControlExecuter", "updatePlayerInfo", 1),
                        "flashlite.replay", "ReplayBattleSetup", "preparePlayer", 2);
                patch.prefix(patch.find(GAME + "motion.MotionPlayer", "render", 1),
                        "flashlite.replay", "ReplayBattleSetup", "renderStart");
                patch.prefix(patch.find(GAME + "battle.executer.ControlExecuter", "onRenderer", 1),
                        "flashlite.replay", "ReplayBattleSetup", "tickStart");
                patch.prefix(patch.find(GAME + "battle.executer.controlClasses.DebugHelper", "motionPlayerRenderCallBack", 1),
                        "flashlite.replay", "ReplayBattleSetup", "debugFrame", 1);
                patch.prefix(patch.find(GAME + "battle.BattlePlugin", "handlerUncatchError", 1),
                        "flashlite.replay", "ReplayBattleSetup", "report", 1);
                patch.prefix(patch.find(GAME + "battle.executer.ControlExecuter", "doStartBattleCommand", 1),
                        "flashlite.replay", "ReplayBattleSetup", "prepareStart", 1);
                for (String method : new String[]{"onLoadSelfComplete", "onResComplete", "startMotionPlayer", "showBattleViewUI", "changedCustomId", "changeWatchFlg"})
                    patch.checkpoint("executer.ControlExecuter", method);
                for (String method : new String[]{"loadAssets", "onAllAssetsComplete", "dispathComplete"})
                    patch.checkpoint("executer.controlClasses.LoadAssetHelper", method);
                for (String method : new String[]{"setUIData", "updatePetSkillInfo", "updatePlayerViewInfo", "updateSelfMp"})
                    patch.checkpoint("view.BattleView", method);
            }
            default -> throw new IllegalArgumentException(args[0]);
        }
        if (args.length == 4) patch.addBridge(args[3]);
        try (var output = new FileOutputStream(args[2])) {
            patch.game.saveTo(output);
        }
    }
}
