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
