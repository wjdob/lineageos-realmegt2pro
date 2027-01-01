"""Exercise the selfie event filter with local text fixtures only."""
from pathlib import Path
import shutil
import subprocess
import unittest

SCRIPT = Path(__file__).resolve().parents[1] / "tools/ferrari_selfie_check.sh"
MOCK = r"""
id() { echo 2000; }
am() { echo 0; }
getprop() {
    case "$1" in
        ro.product.model) echo RMX3301 ;;
        ro.build.version.sdk) echo 37 ;;
        ro.boot.prjname) echo 216AC ;;
        ro.build.version.incremental) echo RMX3301.1797970603.a806750bc112 ;;
    esac
}
pidof() { [ "$1" = com.oplus.camera ] && echo 123; }
date() { echo 1798657998.100; }
timeout() {
    [ "$*" = "45 logcat -b main -v epoch -T 1 --pid=123" ] || return 7
    cat <<'END'
__FIXTURE__
END
    return 124
}
"""
START = "1798657998.200 123 567 I Camera: "
REQUEST = "setInverseColor, contextHash: -177, inverseColor: true, showAnimation: false"
LAYOUT = "InverseMaskView: setMaskToLayoutMode, data: PRIVATE, mbInverseColor: false, startTime: 9999"
RESPOND = "CameraTest Shutter Respond Start"
DEBUG = "1798657998.200 123 567 D OCAM_"
TORCH = DEBUG + "CameraUIManager: animateTakePicture, !getScreenTorchState: {}, !getAutoDetectTorchState: {}"
PREVIEW = DEBUG + "CameraPreviewUI: animateTakePicture, !mbInverseColor: {}, inverseColor: {}"
VIEW = "1798657998.200 123 567 V OCAM_ScreenTorchManager: "
INVERSE = DEBUG + "InverseManager: setInverseColor, "


@unittest.skipUnless(shutil.which("dash"), "needs a Linux shell")
class SelfieCheck(unittest.TestCase):
    def simulate(self, lines, code=0, mock=MOCK):
        result = subprocess.run(
            ["dash", "-c", mock.replace("__FIXTURE__", "\n".join(lines)) + SCRIPT.read_text()],
            text=True, capture_output=True, timeout=5)
        self.assertEqual(result.returncode, code, result.stdout)
        self.assertNotIn("PRIVATE", result.stdout + result.stderr)
        self.assertNotIn("1798657998", result.stdout)
        return result.stdout.splitlines()[1:]

    def test_scoped_relative_events(self):
        messages = [RESPOND + ", count: 2", RESPOND, REQUEST, LAYOUT,
                    "InverseMaskView: setPositionPoint, start anim.",
                    REQUEST.replace("true", "false"), LAYOUT.replace("false", "true"),
                    "capture, failed in screen torch mode"]
        self.assertEqual(self.simulate([START + m for m in messages]),
                         ["ms event", "100 respond", "100 request_on", "100 layout_off",
                          "100 position_start", "100 request_off", "100 layout_on",
                          "100 torch_failure"])

    def test_other_process_outside_window_or_ambiguous_marker(self):
        self.simulate([START + RESPOND, START.replace("123", "124") + REQUEST,
                       START.replace(".200", ".099") + REQUEST,
                       "1798658043.100 123 567 I Camera: " + LAYOUT,
                       START + "PRIVATE, mbInverseColor: true, startTime: 9876"], 4)

    def test_negated_fields(self):
        for a, shown, local in (("true", "hidden", "off"), ("false", "shown", "on")):
            for b, auto, manager in (("true", "false", "on"), ("false", "true", "off")):
                with self.subTest(a=a, b=b):
                    self.assertEqual(self.simulate([TORCH.format(a, b), PREVIEW.format(a, b)]),
                                     ["ms event", "100 screen_torch_" + shown, "100 auto_torch_" + auto,
                                      "100 preview_inverse_" + local, "100 manager_inverse_" + manager])

    def test_requests_without_identity_or_view_contents(self):
        lines = [VIEW + "startScreenTorch, mScreenTorchView: null",
                 VIEW + "startScreenTorch, mScreenTorchView: android.view.View{PRIVATE 1 2}",
                 INVERSE + "return, contextHash: -177", INVERSE + "color return, contextHash: 177",
                 INVERSE + "animation running, contextHash: 178", VIEW + "stopScreenTorch"]
        self.assertEqual(self.simulate(lines), ["ms event", "100 torch_start_request",
                         "100 torch_start_request", "100 request_unregistered",
                         "100 request_unchanged", "100 animation_interrupted", "100 torch_stop_request"])

    def test_mask_flags_without_geometry(self):
        template = (DEBUG.replace(" D ", " V ") + "InverseMaskView: setPositionPoint, point: "
                    "PRIVATE => PRIVATE, oriOfPoint: 0 => 90, radius: 123 => 234, "
                    "anim: true, forceUpdate: false, mAlpha: {}, inverseAble: {}, shown: {}")
        rows = [template.format("1.0", "true", "true"), template.format("0.0", "false", "true"),
                template.format("0.4", "true", "false")]
        self.assertEqual(self.simulate(rows), ["ms event", "100 mask_shown", "100 inverse_registered",
                         "100 mask_alpha_one", "100 mask_shown", "100 inverse_unregistered",
                         "100 mask_alpha_zero", "100 mask_hidden", "100 inverse_registered",
                         "100 mask_alpha_partial"])
        self.simulate([rows[0].replace(old, new) for old, new in (
            ("shown: true", "shown: false PRIVATE"), ("1.0,", "1.1,"), ("1.0,", "NaN,"),
            ("inverseAble: true,", "inverseAble: none,"), ("point:", "other:"),
            ("InverseMaskView", "CameraPreviewUI"), (" V ", " D "))], 4)
        self.simulate(rows * 18, 3)

    def test_shutter_delegates(self):
        chosen = DEBUG + "AnimateTakePictureManager: getAnimateTakeInterface, got {} delegate"
        requested = DEBUG.replace(" D ", " V ") + (
            "AnimateIn{}Delegate: animateTakePicture, showDuration: {}, hideDuration: {}")
        end = DEBUG.replace(" D ", " E ") + "AnimateInGpuDelegate: onAnimationEnd, featureState: false"
        rows = [chosen.format("cpu"), requested.format("Cpu", 17, 50),
                requested.format("Cpu", 83, 167), chosen.format("Gpu"),
                requested.format("Gpu", 17, 50), end, requested.format("Gpu", 83, 3000)]
        self.assertEqual(self.simulate(rows), ["ms event", "100 cpu_selected",
                         "100 cpu_fade_17_50", "100 cpu_fade_other", "100 gpu_selected",
                         "100 gpu_fade_17_50", "100 gpu_end", "100 gpu_fade_other"])

    def test_unrelated_or_incomplete_delegates(self):
        text = DEBUG.replace(" D ", " V ") + (
            "AnimateInGpuDelegate: animateTakePicture, showDuration: 17, hideDuration: 50")
        self.simulate([text.replace(old, new) for old, new in (
            ("17,", "84,"), ("17,", "17"), ("50", "3001"), ("50", "49"), ("50", "PRIVATE"),
            ("V ", "E "), ("123 ", "456 "), ("Gpu", "Other"), ("hideDuration", "showDuration"),
            ("50", "50 PRIVATE"))], 4)

    def test_incomplete_or_unrelated_pairs(self):
        sample = PREVIEW.format("false", "false")
        self.simulate([TORCH.format("0", "false"), TORCH.format("true", "unknown"),
                       sample.replace("123", "124"), sample.replace(" D ", " V "),
                       sample.replace("CameraPreviewUI", "CameraUIManager"),
                       sample.replace("!mb", "mb"), sample + " PRIVATE", sample[:-1],
                       VIEW + "stopScreenTorch PRIVATE", VIEW + "startScreenTorch, mScreenTorchView:",
                       INVERSE + "color return, contextHash: PRIVATE"], 4)
        out = self.simulate([sample] * 80 + [TORCH.format("true", "false")], 3)
        self.assertFalse(any("preview_inverse" in line for line in out))

    def test_early_exit_and_excess_events(self):
        for log, mock in (([START + REQUEST], MOCK.replace("return 124", "return 0")),
                          ([START + REQUEST] * 161, MOCK)):
            out = self.simulate(log, 3, mock)
            self.assertFalse(any("request_on" in line for line in out))

    def test_scope_and_pid(self):
        for a, b in (("216AC", "unknown"), ("echo 2000", "echo 0"),
                     ("echo 123", "echo 123 456"), ("a806750bc112", "other")):
            self.simulate([START + REQUEST], 2, MOCK.replace(a, b))

    def test_capture_markers_when_debug_logging_is_missing(self):
        click = START + "onShutterButtonClick, ShutterButton.id: PRIVATE"
        burst = START.replace(".200", ".265") + "takePicture, captureBurst request to HAL, repeating: PRIVATE"
        touch = START + "takePictureTouchDownStage2, captureBurst request to HAL, mPictureCallback: PRIVATE"
        self.assertEqual(self.simulate([click, burst, touch]), [
            "ms event", "100 shutter_click", "165 capture_request", "100 capture_request"])
        self.simulate([click.replace("123", "124"), burst.replace(".265", ".099"),
                       touch.replace("HAL", "other")], 4)

    def test_native31_r2(self):
        for project in ("216AC", "21631"):
            mock = MOCK.replace("216AC", project).replace(
                "1797970603.a806750bc112", "1798755896.d9033ad6f049")
            self.assertEqual(self.simulate([PREVIEW.format("true", "false")], mock=mock),
                             ["ms event", "100 preview_inverse_off", "100 manager_inverse_off"])

    def test_native30_reporter_with_unknown_or_unavailable_values(self):
        mock = MOCK.replace("1797970603.a806750bc112", "1798657998.4ec03b59e3fe")
        message = PREVIEW.format("true", "false")
        self.assertEqual(self.simulate([message], mock=mock),
                         ["ms event", "100 preview_inverse_off", "100 manager_inverse_off"])
        for old, new in (("echo 37", "echo 36"), ("am() { echo 0", "am() { echo 10"),
                         ("RMX3301 ;;", "other ;;"), ("echo 123", "echo 0")):
            self.simulate([message], 2, mock.replace(old, new))
        self.simulate([], 4, mock)

    def test_changed_process_discards_partial_output(self):
        mock = "unset pid\n" + MOCK.replace("&& echo 123", '&& { if [ -n "$pid" ]; then echo 124; else echo 123; fi; }')
        out = self.simulate([START + REQUEST], 3, mock)
        self.assertFalse(any("request_on" in line for line in out))

    def test_candidate(self):
        mock = MOCK.replace("216AC", "21631").replace(
            "1797970603.a806750bc112", "1798657998.4ec03b59e3fe")
        self.assertEqual(self.simulate([START + LAYOUT], mock=mock), ["ms event", "100 layout_off"])
