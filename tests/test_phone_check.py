"""Synthetic display reports only. No device or ADB required."""
from contextlib import redirect_stdout
import io
from pathlib import Path
import shutil
import subprocess
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import phone_check as check

REPORT = """Display Power Controller:
-------------------------
  mDisplayId=0
AutomaticBrightnessStrategy:
  mDisplayId=0
  mAppliedAutoBrightness=true
Display Power State:
  mScreenState=ON
  mScreenBrightness=1.1815E-4
Photonic Modulator State:
  mActualBacklight=0.0059711304
AutomaticBrightnessStrategy:
  mAppliedAutoBrightness=true
BrightnessMaxLuxModifier:
  mAmbientLux=-1.0
Automatic Brightness Controller State:
--------------------------------------
  mAmbientLux=9.821868
  mAmbientLuxValid=true
  mScreenAutoBrightness=0.024263054
  other=PRIVATE
"""
ROW = "9.8219 0.024263054 0.00011815 0.0059711304"


PROPS = """[ro.boot.prjname]: [216AC]
[ro.boot.verifiedbootstate]: [orange]
[ro.product.product.device]: [RED8ACL1]
[ro.product.product.model]: [RMX3301]
[ro.serialno]: [PRIVATE]
"""
POWER = """Power Manager State:
  mDoubleTapWakeEnabled=false
Settings and Configuration:
  mDoubleTapWakeEnabled=true
Other:
  mDoubleTapWakeEnabled=false
"""
FIXTURE = """
id() { echo 2000; }
am() { echo 0; }
getprop() {
    case "$1" in
        ro.build.version.sdk) echo 37 ;;
        sys.boot_completed) echo 1 ;;
        init.svc.fps_hal) echo running ;;
        '') printf '%s' '__PROPS__' ;;
        *) echo PRIVATE ;;
    esac
}
settings() {
    case "$*" in
        '--user 0 get secure double_tap_to_wake') echo 1 ;;
        '--user 0 get secure doze_always_on') echo null ;;
        *) echo PRIVATE ;;
    esac
}
dumpsys() { printf '%s' '__POWER__'; }
"""
CONTROL = ("project=216AC verified=orange device=RED8ACL1 model=RMX3301\n"
           "vbmeta=unlisted flash_locked=unlisted\n"
           "fingerprint_service=running tap_setting=1 tap_power=true always_on=unset")


class DeviceSummary(unittest.TestCase):
    def test_only_complete_filtered_output(self):
        for text in (CONTROL, CONTROL.replace("216AC", "PRIVATE"),
                     CONTROL + "\nPRIVATE", CONTROL.replace("vbmeta", "project"), ""):
            with patch.object(check, "shell", return_value=text), redirect_stdout(io.StringIO()) as out:
                if text == CONTROL:
                    check.device()
                    self.assertIn("vbmeta=unlisted", out.getvalue())
                else:
                    with self.assertRaises(ValueError):
                        check.device()
                    self.assertFalse(out.getvalue())


@unittest.skipUnless(shutil.which("dash"), "needs a Linux shell")
class DeviceFilter(unittest.TestCase):
    def run_script(self, props=PROPS, power=POWER, fixture=FIXTURE, rc=0):
        mock = fixture.replace("__PROPS__", props).replace("__POWER__", power)
        result = subprocess.run(["dash", "-s", "--"], input=(mock + check.DEVICE).encode(),
                                capture_output=True, timeout=5)
        self.assertEqual(result.returncode, rc)
        self.assertNotIn(b"PRIVATE", result.stdout)
        self.assertFalse(result.stderr)
        return result.stdout.decode().strip()

    def test_unlisted_and_empty(self):
        self.assertEqual(self.run_script(), CONTROL)
        for state in (None, "", "locked", "unlocked"):
            for lock in (None, "", "0", "1"):
                props = PROPS
                if state is not None:
                    props += f"[ro.boot.vbmeta.device_state]: [{state}]\n"
                if lock is not None:
                    props += f"[ro.boot.flash.locked]: [{lock}]\n"
                def display(v):
                    return "unlisted" if v is None else v or "empty"
                self.assertIn(f"vbmeta={display(state)} flash_locked={display(lock)}",
                              self.run_script(props))

    def test_incomplete_listing_or_unrecognised_values(self):
        for props in (PROPS.replace("verifiedbootstate", "unrelated"), PROPS + PROPS,
                      PROPS.replace("RED8ACL1", "PRIVATE"), PROPS.replace("216AC", "PRIVATE"),
                      PROPS + "[ro.boot.vbmeta.device_state]: [locked]\n" * 2 +
                      "[ro.boot.flash.locked]: [00]\n"):
            self.assertIn("vbmeta=? flash_locked=?", self.run_script(props))
        failed = FIXTURE.replace("'__PROPS__' ;;", "'__PROPS__'; return 1 ;;")
        self.assertIn("vbmeta=? flash_locked=?", self.run_script(fixture=failed))

    def test_power_and_settings_can_differ(self):
        self.assertIn("tap_setting=1 tap_power=false", self.run_script(power=POWER.replace("true", "false")))
        for report in ("", POWER + POWER, POWER + "DUMP TIMEOUT\n", POWER.replace("true", "PRIVATE")):
            self.assertIn("tap_power=?", self.run_script(power=report))
        bad = FIXTURE.replace("echo running", "echo PRIVATE").replace("echo null", "echo 1; return 2")
        text = self.run_script(fixture=bad)
        self.assertIn("fingerprint_service=?", text)
        self.assertIn("always_on=?", text)

    def test_guard(self):
        for check in ("echo 2000", "echo 0", "echo 37", "sys.boot_completed) echo 1"):
            self.assertFalse(self.run_script(fixture=FIXTURE.replace(check, check + "x"), rc=2))


class PhoneCheck(unittest.TestCase):
    def test_numeric_fields_only(self):
        self.assertEqual(check.sample(ROW), "ON " + ROW)
        self.assertEqual(check.sample("0 1 1e-05 0"), "ON 0 1 1e-05 0")
        for text in ("", "PRIVATE", ROW + "\nPRIVATE", "1 0 0", "1 2 0 0",
                     "-1 0 1 0", "NaN 0 0 0", "0 0 0 1e999", "1000001 0 0 0"):
            self.assertIsNone(check.sample(text))

    def test_abort_before_prompt(self):
        for results in (["0"], ["1", "PRIVATE"]):
            out = io.StringIO()
            with patch.object(check, "shell", side_effect=results), redirect_stdout(out):
                check.brightness()
            self.assertNotIn("PRIVATE", out.getvalue())
            self.assertNotIn("Keep the screen awake", out.getvalue())

    def test_gaps_and_times(self):
        out = io.StringIO()
        with patch.object(check.time, "monotonic", side_effect=[100, 100, 100.25, 100.6, 102, 120]), \
                patch.object(check.time, "sleep"), redirect_stdout(out), \
                patch.object(check, "shell", side_effect=["1", ROW, "PRIVATE", ROW, ""]):
            check.brightness()
        self.assertIn("0.00 0.25 ON " + ROW, out.getvalue())
        self.assertIn("0.60 2.00 - - - - -", out.getvalue())
        self.assertNotIn("PRIVATE", out.getvalue())


@unittest.skipUnless(shutil.which("dash"), "needs a Linux shell")
class PhoneFilter(unittest.TestCase):
    def read(self, report, rc=0):
        mock = "dumpsys() { printf '%s' '" + report + "'; return " + str(rc) + "; }\n"
        result = subprocess.run(["dash", "-s", "--"], input=(mock + check.DISPLAY).encode(),
                                capture_output=True, timeout=5)
        self.assertEqual(result.returncode, 0)
        self.assertEqual(result.stderr, b"")
        return result.stdout.decode().strip()

    def test_ignore_unrelated_lux_and_secondary_displays(self):
        second = REPORT.replace("mDisplayId=0", "mDisplayId=8").replace("9.821868", "555555")
        other = "Other:\n  mAmbientLux=123.0\n  mActualBacklight=0.8\n"
        self.assertEqual(self.read(second + REPORT + other + second), ROW)
        self.assertEqual(self.read(second), "")

    def test_invalid_or_duplicate(self):
        for key, value in (("mScreenState=ON", "mScreenState=DOZE"),
                           ("mAppliedAutoBrightness=true", "mAppliedAutoBrightness=false"),
                           ("mAmbientLuxValid=true", "mAmbientLuxValid=false"),
                           ("9.821868", "-1"), ("0.0059711304", "1.01"),
                           ("1.1815E-4", "NaN"), ("0.024263054", "PRIVATE"),
                           ("9.821868", "12\n  mAmbientLux=NaN")):
            self.assertEqual(self.read(REPORT.replace(key, value, 1)), "")
        self.assertEqual(self.read(REPORT + REPORT), "")

    def test_failed_or_timed_out_query(self):
        self.assertEqual(self.read(REPORT, 1), "")
        self.assertEqual(self.read(REPORT + "*** SERVICE display DUMP TIMEOUT (2000ms) EXPIRED ***\n"), "")
        self.assertEqual(self.read(REPORT + "Permission Denial: PRIVATE\n"), "")


if __name__ == "__main__":
    unittest.main()
