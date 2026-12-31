import java.io.File;
import java.util.ArrayList;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.TreeMap;
import org.jf.dexlib2.DexFileFactory;
import org.jf.dexlib2.Opcode;
import org.jf.dexlib2.Opcodes;
import org.jf.dexlib2.iface.ClassDef;
import org.jf.dexlib2.iface.Method;
import org.jf.dexlib2.iface.instruction.Instruction;
import org.jf.dexlib2.iface.instruction.formats.Instruction3rc;
import org.jf.dexlib2.iface.reference.MethodReference;
import org.jf.dexlib2.immutable.ImmutableClassDef;
import org.jf.dexlib2.immutable.ImmutableDexFile;
import org.jf.dexlib2.immutable.ImmutableMethod;
import org.jf.dexlib2.immutable.ImmutableMethodImplementation;
import org.jf.dexlib2.immutable.instruction.ImmutableInstruction3rc;
import org.jf.dexlib2.immutable.reference.ImmutableMethodReference;

/** Route one alpha9 stream decision through a same-package comparison helper. */
public final class FramingDex {
    static final String MODE = "Lcom/oplus/ocs/camera/producer/mode/";
    static final String BASE = MODE + "BaseMode;";
    static final String HELPER = MODE + "FrontFraming;";
    static final String SDK = "Lcom/oplus/ocs/camera/common/parameter/SdkCameraDeviceConfig;";
    static final String STR = "Ljava/lang/String;";
    static final Opcodes API = Opcodes.forApi(31);

    static Map<String, ClassDef> read(String path) throws Exception {
        Map<String, ClassDef> result = new TreeMap<>();
        for (ClassDef c : DexFileFactory.loadDexFile(new File(path), API).getClasses()) {
            if (result.put(c.getType(), c) != null) throw new IllegalArgumentException("duplicate");
        }
        return result;
    }

    static boolean target(MethodReference ref) {
        return BASE.equals(ref.getDefiningClass()) && ref.getName().equals("getSurfaceSize")
                && ref.getParameterTypes().equals(List.of(SDK, STR, STR, STR, "I"))
                && ref.getReturnType().equals("Ljava/util/List;");
    }

    static void field(ClassDef owner, String name, String type) {
        for (var field : owner.getFields()) {
            if (field.getName().equals(name) && field.getType().equals(type)
                    && (field.getAccessFlags() & (2 | 8)) == 0) return;
        }
        throw new IllegalStateException("missing instance field " + name);
    }

    static void checkInputs(Map<String, ClassDef> classes) {
        var base = classes.get(BASE);
        var tag = classes.get("Lcom/oplus/ocs/camera/common/util/ApsRequestTag;");
        field(base, "mTagMap", "Ljava/util/Map;");
        field(tag, "mModeName", STR);
        for (String flag : Set.of("mbHighPictureSizeEnable", "mbPhoto10BitsEnable"))
            field(tag, flag, "Z");
        if (!BASE.equals(classes.get(MODE + "PhotoMode;").getSuperclass()))
            throw new IllegalStateException("unexpected photo class");
        for (var m : base.getMethods()) {
            if (target(m) && (m.getAccessFlags() & (2 | 8)) == 0) return;
        }
        throw new IllegalStateException("missing stream selector");
    }

    public static void main(String[] args) throws Exception {
        var classes = read(args[0]);
        checkInputs(classes);
        var extra = read(args[1]);
        if (extra.size() != 1 || !extra.containsKey(HELPER) || classes.containsKey(HELPER))
            throw new IllegalArgumentException("unexpected helper classes");
        ClassDef b = classes.get(BASE);
        var call = new ImmutableMethodReference(HELPER, "select",
                List.of(BASE, SDK, STR, STR, STR, "I"), "Ljava/util/List;");
        boolean declared = false;
        for (Method m : extra.get(HELPER).getMethods()) {
            if (call.equals(m) && (m.getAccessFlags() & 9) == 9) declared = true;
        }
        if (!declared) throw new IllegalStateException("missing helper signature");
        int changed = 0;
        List<Method> methods = new ArrayList<>();
        for (Method m : b.getMethods()) {
            var code = m.getImplementation();
            if (!m.getName().equals("buildStreamSurface") || code == null) {
                methods.add(m);
                continue;
            }
            List<Instruction> instructions = new ArrayList<>();
            for (Instruction i : code.getInstructions()) {
                if (i.getOpcode() == Opcode.INVOKE_VIRTUAL_RANGE) {
                    var invoke = (Instruction3rc) i;
                    if (target((MethodReference) invoke.getReference())) {
                        if (invoke.getRegisterCount() != 6) throw new IllegalStateException();
                        i = new ImmutableInstruction3rc(Opcode.INVOKE_STATIC_RANGE,
                                invoke.getStartRegister(), 6, call);
                        changed++;
                    }
                }
                instructions.add(i);
            }
            var body = new ImmutableMethodImplementation(code.getRegisterCount(), instructions,
                    code.getTryBlocks(), code.getDebugItems());
            methods.add(new ImmutableMethod(BASE, m.getName(), m.getParameters(), m.getReturnType(),
                    m.getAccessFlags(), m.getAnnotations(), m.getHiddenApiRestrictions(), body));
        }
        if (changed != 1) throw new IllegalStateException("unexpected calls: " + changed);
        classes.put(BASE, new ImmutableClassDef(BASE, b.getAccessFlags(), b.getSuperclass(),
                b.getInterfaces(), b.getSourceFile(), b.getAnnotations(), b.getFields(), methods));
        classes.putAll(extra);
        DexFileFactory.writeDexFile(args[2], new ImmutableDexFile(API, classes.values()));
        var written = read(args[2]);
        if (!written.keySet().equals(classes.keySet())) throw new IllegalStateException();
        int redirects = 0, originals = 0;
        for (String owner : List.of(BASE, HELPER)) {
            for (Method m : written.get(owner).getMethods()) {
                if (m.getImplementation() == null) continue;
                for (Instruction ins : m.getImplementation().getInstructions()) {
                    if (!(ins instanceof Instruction3rc range)) continue;
                    if (!(range.getReference() instanceof MethodReference ref)) continue;
                    if (owner.equals(BASE) && m.getName().equals("buildStreamSurface")
                            && ins.getOpcode() == Opcode.INVOKE_STATIC_RANGE && call.equals(ref))
                        redirects++;
                    if (owner.equals(HELPER) && m.getName().equals("select")
                            && ins.getOpcode() == Opcode.INVOKE_VIRTUAL_RANGE && target(ref))
                        originals++;
                }
            }
        }
        if (redirects != 1 || originals != 1) throw new IllegalStateException("call count mismatch");
    }
}
