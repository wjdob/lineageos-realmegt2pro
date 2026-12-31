package com.oplus.ocs.camera.producer.mode;

import android.util.Log;
import android.util.Pair;
import android.util.Size;
import com.oplus.ocs.camera.common.parameter.SdkCameraDeviceConfig;
import com.oplus.ocs.camera.common.util.ApsRequestTag;
import java.util.Collections;
import java.util.List;

/** Private alpha9 comparison. Preserve the requested output size and all reader limits. */
public final class FrontFraming {
    private FrontFraming() {}

    public static List<Pair<Size, Size>> select(BaseMode mode, SdkCameraDeviceConfig config,
            String stream, String camera, String logical, int ratio) {
        List<Pair<Size, Size>> sizes = mode.getSurfaceSize(config, stream, camera, logical, ratio);
        if (mode.getClass() != PhotoMode.class || !"front_main".equals(camera)
                || !"front_main".equals(logical) || sizes == null || sizes.size() != 1
                || !("capture_yuv_mfnr".equals(stream) || "capture_yuv".equals(stream))) {
            return sizes;
        }
        Pair<Size, Size> pair = sizes.get(0);
        if (pair == null || pair.first == null || pair.second == null) return sizes;
        ApsRequestTag tag = mode.mTagMap == null ? null : mode.mTagMap.get(logical);
        boolean eligible = tag != null && "photo_mode".equals(tag.mModeName)
                && !tag.mbHighPictureSizeEnable && !tag.mbPhoto10BitsEnable;
        List<Pair<Size, Size>> output = choose(sizes, stream, eligible, Trial.WIDE);
        if (Trial.TRACE) {
            Log.i("FrontFraming", "stream=" + stream + " output=" + pair.first + " original="
                    + pair.second + " reader=" + output.get(0).second + " eligible=" + eligible);
        }
        return output;
    }

    static List<Pair<Size, Size>> choose(List<Pair<Size, Size>> sizes, String stream,
            boolean eligible, boolean wide) {
        if (!wide || !eligible || !"capture_yuv_mfnr".equals(stream)) return sizes;
        Pair<Size, Size> pair = sizes.get(0);
        if (!pair.first.equals(pair.second)) return sizes;
        // These two unlisted secondary sizes both negotiated a 4:3 buffer on ferrari.
        if (pair.second.getWidth() != 3280) return sizes;
        Size reader;
        switch (pair.second.getHeight()) {
            case 1470: reader = new Size(3216, 1440); break;
            case 1848: reader = new Size(3264, 1836); break;
            default: return sizes;
        }
        return Collections.singletonList(Pair.create(pair.first, reader));
    }
}
