"""Run the framing helper on the host with small stand-ins for Android value types."""
from pathlib import Path
import subprocess
import sys
import tempfile

from build import HERE, MODE, STUBS

TYPES = {
    "Log": "public class Log { public static int i(String tag, String message) { return 0; }}",
    "Size": """public record Size(int width, int height) {
        public int getWidth() { return width; }
        public int getHeight() { return height; }
    }""",
    "Pair": """public class Pair<A,B> {
        public final A first;
        public final B second;
        private Pair(A a, B b) { first=a; second=b; }
        public static <A,B> Pair<A,B> create(A a, B b) { return new Pair<>(a,b); }
    }""",
}

TEST = """
import android.util.*;
import com.oplus.ocs.camera.common.util.ApsRequestTag;
import com.oplus.ocs.camera.common.parameter.SdkCameraDeviceConfig;
import java.util.*;

class PhotoMode extends BaseMode {
    List<Pair<Size, Size>> sizes;
    int calls;
    protected List<Pair<Size, Size>> getSurfaceSize(SdkCameraDeviceConfig c,
            String stream, String camera, String logical, int ratio) {
        calls++;
        return sizes;
    }
}

class Check {
    static void same(PhotoMode mode, List<Pair<Size, Size>> sizes) {
        mode.sizes = sizes;
        int calls = mode.calls;
        var result = FrontFraming.select(mode, null, "capture_yuv_mfnr", "front_main", "front_main", 0);
        if (result != sizes || mode.calls != calls + 1) throw new AssertionError();
    }

    static void edgeCases() {
        PhotoMode mode = new PhotoMode();
        ApsRequestTag tag = new ApsRequestTag();
        tag.mModeName = "photo_mode";
        mode.mTagMap.put("front_main", tag);
        Size full = new Size(3280,1470);
        same(mode, null);
        same(mode, List.of());
        same(mode, Collections.singletonList(null));
        same(mode, List.of(Pair.create(null, full)));
        same(mode, List.of(Pair.create(full, null)));
        for (Size s : List.of(new Size(3280,1471), new Size(3279,1848), new Size(1470,3280),
                new Size(3216,1440), new Size(3264,1836))) {
            same(mode, List.of(Pair.create(s,s)));
        }
        mode.mTagMap = null;
        same(mode, List.of(Pair.create(full,full)));
    }

    public static void main(String[] args) {
        edgeCases();
        int changed = 0, count = 0;
        for (int mask=0; mask<1024; mask++) {
            PhotoMode mode = (mask & 1) == 0 ? new PhotoMode() : new PhotoMode(){};
            String camera = (mask & 2) == 0 ? "front_main" : "rear_main";
            String stream = (mask & 4) == 0 ? "capture_yuv_mfnr" : "capture_yuv";
            String logical = (mask & 8) == 0 ? "front_main" : "rear_sat";
            ApsRequestTag tag = new ApsRequestTag();
            tag.mModeName = (mask & 16) == 0 ? "photo_mode" : "night_mode";
            tag.mbPhoto10BitsEnable = (mask & 32) != 0;
            tag.mbHighPictureSizeEnable = (mask & 64) != 0;
            if ((mask & 128) == 0) mode.mTagMap.put(logical, tag);
            for (Size original : List.of(new Size(3280,1470), new Size(3280,2464),
                    new Size(3280,1848), new Size(2464,2464), new Size(6560,2940))) {
                Size app = (mask & 256) == 0 ? original : new Size(6560,4928);
                Pair<Size,Size> pair = Pair.create(app, original);
                mode.sizes = (mask & 512) == 0 ? List.of(pair) : List.of(pair,pair);
                int calls = mode.calls;
                var out = FrontFraming.select(mode, null, stream, camera, logical, 0);
                if (mode.calls != calls + 1 || out.get(0).first != app
                        || mode.sizes.get(0).second != original) throw new AssertionError();
                if (Trial.WIDE && mask == 0 && (original.equals(new Size(3280,1470))
                        || original.equals(new Size(3280,1848)))) {
                    var target = original.getHeight() == 1470 ? new Size(3216,1440) : new Size(3264,1836);
                    if (!out.get(0).second.equals(target)) throw new AssertionError();
                    changed++;
                } else if (out != mode.sizes) throw new AssertionError();
                count++;
            }
        }
        if (changed != (Trial.WIDE ? 2 : 0)) throw new AssertionError();
        System.out.println(count + " combinations, changed " + changed + ", 11 edge cases unchanged");
    }
}
"""


def run(root):
    for enabled in (False, True):
        with tempfile.TemporaryDirectory(dir=root) as tmp:
            directory = Path(tmp)
            files = [HERE / "FrontFraming.java"]
            for name, template in STUBS.items():
                if name != "PhotoMode":
                    files.append(directory / (name + ".java"))
                    files[-1].write_text(template)
            for name, template in TYPES.items():
                files.append(directory / (name + ".java"))
                files[-1].write_text("package android.util;\n" + template)
            files.append(directory / "Check.java")
            files[-1].write_text("package " + MODE + ";\n" + TEST
                                 + "class Trial { static final boolean WIDE = "
                                 + str(enabled).lower() + "; static final boolean TRACE = false; }\n")
            subprocess.run(["javac", "-proc:none", "-d", directory, *files], check=True)
            subprocess.run(["java", "-cp", directory, MODE + ".Check"], check=True)


if __name__ == "__main__":
    run(Path(sys.argv[1]))
