"""Build two local front Photo comparison JARs. No signing or device operations."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import zipfile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from oem_sdk import write_jar

BASE = "caefb897200be55015591bcc3c04f49a9a37cd73aee4dbac27b78346192e9ecd"
PKG = "com.oplus.ocs.camera"
MODE = PKG + ".producer.mode"
STUBS = {
    "SdkCameraDeviceConfig": "package " + PKG + ".common.parameter; public class SdkCameraDeviceConfig {}",
    "ApsRequestTag": "package " + PKG + """.common.util;
public class ApsRequestTag {
    public boolean mbHighPictureSizeEnable, mbPhoto10BitsEnable;
    public String mModeName;
}""",
    "BaseMode": "package " + MODE + """;
import com.oplus.ocs.camera.common.util.ApsRequestTag;
import com.oplus.ocs.camera.common.parameter.SdkCameraDeviceConfig;
import android.util.*;
import java.util.*;
public abstract class BaseMode {
    protected Map<String,ApsRequestTag> mTagMap = new HashMap<>();
    protected abstract List<Pair<Size,Size>> getSurfaceSize(SdkCameraDeviceConfig config,
        String stream, String camera, String logical, int ratio);
}""",
    "PhotoMode": "package " + MODE + "; public abstract class PhotoMode extends BaseMode {}",
}


def digest(data):
    return hashlib.sha256(data).hexdigest()


def build(sdk, tree, libs, output, trace=False):
    if digest(sdk.read_bytes()) != BASE:
        raise ValueError("Expected the alpha9 Night SDK")
    with zipfile.ZipFile(sdk) as z:
        members = {n: z.read(n) for n in z.namelist()}
    android = tree / "prebuilts/sdk/36/public/android.jar"
    r8 = tree / "prebuilts/r8/r8.jar"
    output.mkdir(parents=True, exist_ok=False)
    cp = str(libs / "*")
    src = output / "base.dex"
    src.write_bytes(members["classes.dex"])
    subprocess.run(["javac", "-proc:none", "-cp", cp, "-d", output, HERE / "FramingDex.java"], check=True)
    stubs = []
    for key, text in STUBS.items():
        path = output / (key + ".java")
        path.write_text(text)
        stubs.append(path)
    report = {"base": BASE, "trace": trace, "scope": "Private comparison only. No live result."}
    for arm in ("control", "wide"):
        out = output / arm
        out.mkdir()
        switch = out / "Trial.java"
        switch.write_text("package " + MODE + "; final class Trial { static final boolean WIDE = "
                          + str(arm == "wide").lower() + "; static final boolean TRACE = "
                          + str(trace).lower() + "; }")
        subprocess.run(["javac", "-proc:none", "--release", "11", "-cp", android, "-d", out,
                        *stubs, switch, HERE / "FrontFraming.java"], check=True)
        helper = out / MODE.replace(".", "/") / "FrontFraming.class"
        subprocess.run(["java", "-cp", r8, "com.android.tools.r8.D8", "--release",
                        "--min-api", "36", "--lib", android, "--output", out, helper], check=True)
        if (b"stream=" in (out / "classes.dex").read_bytes()) != trace:
            raise ValueError("unexpected framing trace state")
        primary = out / "trial.dex"
        subprocess.run(["java", "-cp", str(output) + ":" + cp, "FramingDex", src,
                        out / "classes.dex", primary], check=True)
        jar = output / (arm + ".jar")
        write_jar(jar, {**members, "classes.dex": primary.read_bytes()})
        with zipfile.ZipFile(jar) as z:
            if set(z.namelist()) != members.keys() or any(
                    z.read(k) != v for k, v in members.items() if k != "classes.dex"):
                raise ValueError("unexpected SDK members")
        report[arm] = digest(jar.read_bytes())
    if report["wide"] == report["control"]:
        raise ValueError("expected different arms")
    (output / "result.json").write_text(json.dumps(report, indent=2) + "\n")
    return report


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--trace", action="store_true", help="Log reader sizes for a private comparison")
    for name in ("sdk", "tree", "libs", "output"):
        cli.add_argument(name, type=Path)
    print(build(**vars(cli.parse_args())))
