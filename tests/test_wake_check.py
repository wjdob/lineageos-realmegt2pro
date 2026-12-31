"""Synthetic input only. These tests never contact a phone."""
import io
from contextlib import redirect_stdout
from pathlib import Path
import shutil
import subprocess
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import wake_check as check

BOOT = "0123456789abcdef"
SAMPLE = b"ready=216AC\nuptime=700\ntoken=0123456789abcdef\nfirst=1\nstarted_ms=6220\nlast=1\ncomplete=yes\n"


class WakeCheck(unittest.TestCase):
    def compare(self, **updates):
        row = check.parse(SAMPLE)
        return check.compare_rows(row, dict(row, **updates))

    def test_comparison(self):
        self.assertIn("same Android", self.compare(uptime="701"))
        self.assertIn("Boot changed", self.compare(token="1"*16, uptime="4"))
        self.assertIn("system_server restarted", self.compare(first="2", last="2", started_ms="700000"))
        for changes in (dict(first="2", last="2"), dict(started_ms="10"), dict(uptime="3")):
            self.assertIn("inconclusive", self.compare(**changes))
        self.assertIn("unavailable", self.compare(ready="21631"))
        self.assertIn("unavailable", self.compare(last="2"))
        self.assertIn("unavailable", check.compare_rows({"ready": "216AC"}, {"ready": "216AC"}))

    def test_first_response_survives_timeout(self):
        failure = subprocess.TimeoutExpired("adb", 12, output=b"ready=21631\nuptime=36\nfirst=12")
        with patch.object(check.subprocess, "run", side_effect=failure):
            record = check.observe(False)
        self.assertEqual(record, {"ready": "21631", "uptime": "36"})
        self.assertIn("interrupted", check.summary(record))
        self.assertIn("compositor=reply", check.summary(dict(record, compositor="reply")))

    def test_disconnect_and_invalid_lines(self):
        for data in (b"", b"unauthorised", SAMPLE + b"ready=216AC\n", SAMPLE + b"loader=reboot,PRIVATE\n",
                     SAMPLE + b"server=PRIVATE\n", SAMPLE + b"power=Awake PRIVATE\n"):
            with self.assertRaises(ValueError):
                check.parse(data)

    def test_disconnect_waits_for_explicit_retry(self):
        before = subprocess.CompletedProcess([], 0, stdout=SAMPLE)
        final = subprocess.CompletedProcess([], 0, stdout=SAMPLE.replace(BOOT.encode(), b"b"*16))
        with patch.object(check.subprocess, "run", side_effect=[before, OSError("PRIVATE"), final]), \
             patch("builtins.input", return_value="") as prompt, \
             patch.object(sys, "argv", ["check", "--compare"]), redirect_stdout(io.StringIO()) as out:
            check.main()
        self.assertEqual(prompt.call_count, 2)
        self.assertIn("Boot changed", out.getvalue())
        self.assertNotIn("PRIVATE", out.getvalue())
        self.assertNotIn(BOOT, out.getvalue())

    def test_partial_samples_skip_ambiguous_values(self):
        row = check.parse(SAMPLE + b"display=OFF\n")
        self.assertNotIn("display=OFF", check.summary({"complete": "yes", "display": "OFF"}))
        row["last"] = "2"
        self.assertNotIn("display=OFF", check.summary(row))
        self.assertIn("unavailable", self.compare(started_ms="0"))
        with patch.object(check.subprocess, "run",
                          return_value=subprocess.CompletedProcess([], 2, stdout=SAMPLE)):
            with self.assertRaises(ValueError):
                check.observe(False)

    def test_two_samples_no_token_in_output(self):
        response = subprocess.CompletedProcess([], 0, stdout=SAMPLE)
        with patch.object(check.subprocess, "run", return_value=response) as run, \
             patch("builtins.input", return_value=""), patch.object(sys, "argv", ["check", "--compare"]), \
             redirect_stdout(io.StringIO()) as out:
            check.main()
        self.assertEqual(run.call_count, 2)
        for args, kw in run.call_args_list:
            self.assertEqual(args[0], ["adb", "shell", "-T", "sh", "-s", "--", "compare"])
            self.assertEqual(kw["input"], check.PROBE.encode())
        self.assertIn("Same boot", out.getvalue())
        self.assertNotIn(BOOT, out.getvalue())


FAKE = r"""
id() { echo 2000; }
getprop() {
    case "$1" in
      ro.build.version.sdk) echo 37 ;;
      ro.product.model) echo RMX3301 ;;
      ro.boot.prjname) echo 216AC ;;
      sys.system_server.start_count) echo 2 ;;
      sys.system_server.start_elapsed) echo 12000 ;;
      ro.boot.bootreason) echo 'reboot,longkey,PRIVATE' ;;
      sys.boot.reason) echo 'reboot,PRIVATE' ;;
    esac
}
dumpsys() {
    case "$3" in
      SurfaceFlinger)
        [ "$*" = '-t 2 SurfaceFlinger --latency' ] || exit 5
        printf '%s\n' '8333333' ;;
      power) printf 'Power Manager State:\n  mWakefulness=Awake\n  mIsPowered=false\n  mBatteryLevel=57\n  mLastSleepReason=timeout\nSettings and Configuration:\n  mIsPowered=true\n  mBatteryLevel=26\nPRIVATE\n' ;;
      input) printf '  DispatchEnabled: true\n  DispatchFrozen: true PRIVATE\n' ;;
      display)
        printf 'Display Devices: size=1\n  DisplayDeviceInfo{"PRIVATE", type INTERNAL, FLAG_ALLOWED_TO_BE_DEFAULT_DISPLAY}\n'
        printf '    mState=OFF\n    mCommittedState=OFF\n    mBrightnessState=-1.0\nLogicalDisplayMapper:\n'
        printf '    mState=ON\nDisplay Power Controller:\n  mDisplayId=1\nDisplay Power Controller Locked State:\n'
        printf 'Display Power Controller Thread State:\nDisplay Power State:\n  mScreenState=ON\n  mScreenReady=true\n'
        printf 'Display Power Controller:\n  mDisplayId=0\nDisplay Power Controller Locked State:\n'
        printf 'Display Power Controller Thread State:\n  mDisplayId=1\nDisplay Power State:\n'
        printf '  mScreenState=OFF\n  mScreenReady=true\n  mScreenUpdatePending=true\n  mColorFadeLevel=0.0\n'
        printf 'Photonic Modulator State:\n  mPendingBacklight=-1.0\n  mStateChangeInProgress=false\n  mBacklightChangeInProgress=false\n'
        printf '  mScreenState=ON\n' ;;
    esac
}
"""


@unittest.skipUnless(sys.platform.startswith("linux") and shutil.which("dash"), "needs Linux dash")
class PhoneFilter(unittest.TestCase):
    def run_filter(self, fake=FAKE, args=()):
        code = check.PROBE.replace("cut -d. -f1 /proc/uptime", "echo 701")
        code = code.replace("IFS= read -r uuid < /proc/sys/kernel/random/boot_id",
                            "uuid=aaaaaaaa-bbbb-cccc-dddd-eeeeeeeeeeee")
        return subprocess.run(["dash", "-s", "--", *args], input=(fake + code).encode(),
                              capture_output=True, timeout=4)

    def test_compositor_reply_and_timeout(self):
        expired = "*** SERVICE 'SurfaceFlinger' DUMP TIMEOUT (2000ms) EXPIRED ***"
        for data, value in (("8333333", "reply"), (expired, "timeout"),
                            (expired+"\n\n"+expired, "timeout"), ("", None),
                            ("8333333\nPRIVATE", None), ("8333333\n"+expired, None),
                            ("16666666\n8333333", None), (expired.replace("2000", "20"), None)):
            with self.subTest(data=data):
                quoted = '"' + data + '"'
                raw = self.run_filter(FAKE.replace("'8333333'", quoted)).stdout
                self.assertNotIn(b"8333333", raw)
                self.assertNotIn(b"PRIVATE", raw)
                row = check.parse(raw)
                self.assertEqual(row.get("compositor"), value)
                self.assertIn("compositor=" + (value or "?"), check.summary(row))
        with self.assertRaises(ValueError):
            check.parse(SAMPLE + b"compositor=PRIVATE\n")

    def test_single_and_comparison(self):
        for args in ((), ("compare",)):
            result = self.run_filter(args=args)
            self.assertEqual(result.returncode, 0)
            self.assertNotIn(b"PRIVATE", result.stdout + result.stderr)
            self.assertNotIn(b"aaaaaaaa-bbbb", result.stdout)
            row = check.parse(result.stdout)
            self.assertEqual("token" in row, bool(args))
            self.assertEqual(row["loader"], "reboot,longkey")
            self.assertEqual(row["android"], "reboot")
            self.assertEqual(row["display"], "OFF")
            self.assertNotIn("frozen", row)
            self.assertEqual(row["last"], "2")
            self.assertEqual(row["power"], "Awake")
            self.assertEqual(row["powered"], "false")
            self.assertEqual(row["battery"], "57")

    def test_ambiguous_failed_and_incomplete_service(self):
        for text in ("  mScreenState=OFF\\n  mScreenState=OFF", "  mScreenState=OFF\\nDUMP TIMEOUT"):
            row = check.parse(self.run_filter(FAKE.replace("  mScreenState=OFF", text)).stdout)
            self.assertNotIn("display", row)
        row = check.parse(self.run_filter(FAKE.replace("PRIVATE\\n' ;;", "PRIVATE\\n'; return 1 ;;")).stdout)
        self.assertNotIn("power", row)

    def test_panel_and_fade(self):
        def read(text):
            return check.parse(self.run_filter(text).stdout)
        normal = read(FAKE)
        self.assertEqual(normal["display"], "OFF")
        self.assertEqual(normal["fade"], "zero")
        self.assertEqual(normal["committed"], "OFF")
        self.assertEqual(normal["target_light"], "off")
        self.assertEqual(normal["adapter_light"], "off")
        self.assertEqual(normal["light_busy"], "false")
        changing = read(FAKE.replace("mState=OFF", "mState=ON")
                        .replace("mPendingBacklight=-1.0", "mPendingBacklight=0.3594")
                        .replace("mBacklightChangeInProgress=false", "mBacklightChangeInProgress=true"))
        self.assertEqual(changing["requested"], "ON")
        self.assertEqual(changing["committed"], "OFF")
        self.assertIn("light_busy=true", check.summary(changing))
        self.assertNotIn("0.3594", check.summary(changing))
        self.assertEqual(changing["target_light"], "positive")
        for invalid in ("NaN", "OFF", "-2.0", "0.5 PRIVATE", "1.1", "PRIVATE=1.0"):
            self.assertNotIn("fade", read(FAKE.replace("Level=0.0", "Level=" + invalid)))

    def test_panel_scope_and_partial_display(self):
        for old, new in (("size=1", "size=2"), ("INTERNAL", "EXTERNAL"),
                         ("LogicalDisplayMapper:", "missing"), ("FLAG_ALLOWED_TO_BE_DEFAULT_DISPLAY", "X")):
            row = check.parse(self.run_filter(FAKE.replace(old, new)).stdout)
            self.assertNotIn("committed", row)
            self.assertEqual(row["display"], "OFF")
        for text in (FAKE.replace("  mDisplayId=1", "  mDisplayId=0"),
                     FAKE.replace("Display Power State:", "unknown"),
                     FAKE.replace("  mDisplayId=0", "  mDisplayId=0\n  mDisplayId=2")):
            self.assertNotIn("display", check.parse(self.run_filter(text).stdout))
        row = check.parse(self.run_filter(FAKE.replace("mCommittedState=OFF", "mCommittedState=OFF\nDUMP TIMEOUT")).stdout)
        self.assertNotIn("requested", row)
        self.assertNotIn("ready_flag", row)
        self.assertNotIn("target_light", row)
        self.assertEqual(row["power"], "Awake")

    def test_power_sections_and_range(self):
        for label in ('Power Manager State:\\nPower Manager State:', 'Other:'):
            row = check.parse(self.run_filter(FAKE.replace('Power Manager State:', label)).stdout)
            self.assertNotIn("powered", row)
        row = check.parse(self.run_filter(FAKE.replace('Level=57', 'Level=101')).stdout)
        self.assertNotIn("battery", row)

    def test_wrong_device_or_privileges(self):
        for field in ("216AC", "2000", "RMX3301", "37"):
            result = self.run_filter(FAKE.replace(field, "0"))
            self.assertEqual(result.returncode, 2)
            self.assertEqual(result.stdout, b"")


if __name__ == "__main__":
    unittest.main()
