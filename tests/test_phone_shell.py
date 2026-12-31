"""ADB-only reporting tests with synthetic Android responses."""
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

from test_phone_check import CONTROL, FIXTURE, POWER, PROPS, REPORT, ROW, check


SCRIPT = Path(__file__).resolve().parents[1] / "tools/phone_check.sh"
CLOCK = 1798675199000  # one second before UTC midnight
DEVICE = FIXTURE.replace("__PROPS__", PROPS).replace("__POWER__", POWER)
FIX = r"""
getprop() {
    case "$1" in
        ro.product.model) echo RMX3301 ;;
        ro.build.version.sdk) echo 37 ;;
        sys.boot_completed) echo 1 ;;
        ro.boot.prjname) echo 216AC ;;
        *) echo PRIVATE ;;
    esac
}
settings() {
    case "$*" in
        '--user 0 get system screen_brightness_mode') echo 1 ;;
        '--user 0 get global animator_duration_scale') echo 0.5 ;;
        *) echo PRIVATE ;;
    esac
}
dumpsys() {
    case "$*" in
        '-t 3 SurfaceFlinger') echo PRIVATE; echo ' FPS min:1 max:120 cur:90 TransferTime: 123us AllowedModeSwitch: 1 PanelModeCaps: 0x3 MaxBrightness:4095' ;;
        '-t 2 display') printf '%s\n' '__REPORT__' ;;
    esac
}
date() {
    read m < clock
    printf '1798675%06d\n' "$m"
    echo $((m + 500)) > clock
}
sleep() { :; }
timeout() {
    [ "$*" = '3 logcat -b kernel -d -v epoch -t 8000' ] || return 5
    printf '%s\n' '__LOG__'
}
"""


def batch(rows=None):
    if rows is None:
        rows = [(i * 100, 25 if i < 10 or i >= 25 else 90) for i in range(50)]
    fields = ""
    for offset, level in rows:
        minutes, ms = divmod((CLOCK + offset) % 86400000, 60000)
        h, m = divmod(minutes, 60)
        fields += f"{h:02d}:{m:02d}:{ms//1000:02d}.{ms%1000:03d}:{level},"
    return ("1798675204.000  7 11 I : <S6E3HC3> len:"
            f"{len(fields)} dsi_display_set_backlight {fields}")


def body(log="", report=REPORT, mode="brightness", drift=0):
    if mode == "device":
        return DEVICE + SCRIPT.read_text()
    fixtures = DEVICE + FIX.replace("__LOG__", log).replace("__REPORT__", report)
    return fixtures + SCRIPT.read_text().replace("\nepoch=$(date", """
boot_ms() {
    if [ "$i" = 20 ]; then echo __END__; else echo 400; fi
}
epoch=$(date""".replace("__END__", str(20400 + drift)))


class Source(unittest.TestCase):
    def test_same_display_and_property_checks(self):
        for text in (check.DEVICE, check.DISPLAY):
            self.assertEqual(SCRIPT.read_text().count(text.strip()), 1)


@unittest.skipUnless(shutil.which("dash"), "needs a Linux shell")
class Shell(unittest.TestCase):
    def execute(self, mode="brightness", log="", report=REPORT, code=0, drift=0, change=None):
        script = body(log, report, mode, drift)
        if change:
            script = script.replace(*change)
        with tempfile.TemporaryDirectory() as work:
            Path(work, "clock").write_text("199000\n")
            result = subprocess.run(["dash", "-s", "--", mode], input=script, cwd=work,
                                    env={"LC_ALL": "C", "PATH": "/usr/bin:/bin"}, timeout=6,
                                    text=True, capture_output=True)
        self.assertEqual(result.returncode, code, result.stdout[-240:])
        for private in ("PRIVATE", "1798675", "23:59:", "00:00:", "S6E3HC3"):
            self.assertNotIn(private, result.stdout + result.stderr)
        return result.stdout.strip()

    def test_device(self):
        self.assertEqual(self.execute("device"), CONTROL)
        self.execute("device", code=2, change=("id() { echo 2000", "id() { echo 0"))
        self.execute("other", code=2)

    def test_midnight_and_partial_driver_data(self):
        result = self.execute(log="PRIVATE\n" + batch())
        self.assertIn("project=216AC", result)
        self.assertIn("animator_preference=0.5 brightness_path=unknown composer_max=4095", result)
        self.assertEqual(result.count(ROW), 20)
        self.assertIn("19500 20000 " + ROW, result)
        self.assertIn("driver=partial records=50 start_ms=0 end_ms=4900", result)
        self.assertIn("rise_ms=1000 gap_ms=100 from=25 to=90", result)
        self.assertIn("fall_ms=2500 gap_ms=100 from=90 to=25", result)

    def test_only_logged_driver_results(self):
        write = "1798675198.000  7 11 I : oplus_backlight_smooth_set_debug = 0"
        read = "1798675200.000  7 11 I oplus_backlight_smooth_get_debug = 1"
        for log, expected in ((write, "direct"), (read, "smooth"), (write + "\n" + read, "both"),
                              ("1798675198.000  7 11 E : backlight_smooth_enable = 0", "unknown"),
                              (write + " PRIVATE", "unknown"), (write.replace(" I :", " I app:"), "unknown"),
                              (read[:-1] + "2", "unknown"), ("", "unknown")):
            result = self.execute(log=log + "\n" + batch())
            self.assertIn("logged_backlight=" + expected + "\n", result)
            self.assertIn("driver=partial records=50", result)
        failed = self.execute(log=write, change=("&& echo log_complete", "&& false"))
        self.assertIn("logged_backlight=unknown\ndriver=unknown", failed)
        self.assertIn("logged_backlight=direct\ndriver=unknown", self.execute(log=write))

    def test_invalid_or_inactive(self):
        self.execute(code=2, change=("echo 216AC", "echo PRIVATE"))
        self.execute(code=2, change=("am() { echo 0", "am() { echo 12"))
        self.execute(code=3, change=("screen_brightness_mode') echo 1", "screen_brightness_mode') echo 0"))
        self.execute(code=3, report=REPORT.replace("mAmbientLuxValid=true", "mAmbientLuxValid=false"))
        self.execute(code=3, report=REPORT + "\nDUMP TIMEOUT\n")
        self.execute(code=4, drift=2000)

    def test_missing_stale_or_invalid_batches(self):
        samples = ["", batch().replace("1798675204", "1798588804"), batch() + "PRIVATE",
                   batch().replace("0:90,", "0:99,", 1) + "\n" + batch(),
                   batch().replace("1798675204", "1798675200"),
                   batch().replace(":25,", ":9999,", 1), batch().replace(" I :", " I app:")]
        for row in samples:
            result = self.execute(log=row)
            self.assertIn("driver=unknown", result)
            self.assertNotIn("rise_ms", result)


if __name__ == "__main__":
    unittest.main()
