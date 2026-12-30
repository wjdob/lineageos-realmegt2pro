"""Read-only checks for the Realme GT 2 Pro. Run with Python 3 and adb on PATH.

Connect one authorised phone. Run python phone_check.py camera or brightness.
Review the summary before sharing. No root, file transfers or settings changes.
"""

import argparse
import re
import subprocess
import time


def shell(command, seconds=6):
    result = subprocess.run(
        ["adb", "shell", command], capture_output=True, timeout=seconds, check=True
    )
    return result.stdout.decode("utf-8", "replace").strip()


def number(text):
    return text if re.fullmatch(r"-?\d{1,8}(?:\.\d{1,12})?(?:E-?\d{1,2})?", text) else "-"


def sample(text):
    fields = {}
    for line in text.splitlines():
        key, _, value = line.strip().partition("=")
        if key == "mAmbientLux" and value.startswith("-"):
            continue
        if key == "mScreenState":
            fields[key] = value if value in ("ON", "OFF", "DOZE") else "-"
        elif number(value) != "-":
            fields[key] = value
    return " ".join(fields.get(key, "-") for key in
                    ("mScreenState", "mAmbientLux", "mScreenAutoBrightness",
                     "mScreenBrightness", "mActualBacklight"))


def brightness():
    if shell("settings get system screen_brightness_mode") != "1":
        print("Adaptive brightness is off or unavailable. No settings changed.")
        return
    print("Keep the screen awake. After 5 seconds move from shade into normal room light.")
    print("seconds state lux auto_target screen_request framework_backlight")
    start = time.monotonic()
    while time.monotonic() - start < 20:
        data = shell("dumpsys display | grep -E '^ *(mScreenState|mAmbientLux|"
                     "mScreenAutoBrightness|mScreenBrightness|mActualBacklight)='")
        print(f"{time.monotonic() - start:.2f}", sample(data), flush=True)
        time.sleep(0.35)
    print("A dash means unavailable. Backlight is a software value.")


# Read only two camera tags. Summarise on the phone so no log lines leave it.
CAMERA = r"""
command -v timeout >/dev/null && command -v awk >/dev/null || exit 1
start=$(date '+%m-%d %H:%M:%S.%3N') || exit 1
{
  timeout 20 logcat -b main -v brief -T "$start" 'facebeauty_debug:V' 'OPLUS_LOG:V' '*:S'
  echo "end_status=$?"
} | awk '
/^end_status=/ { status=$0; next }
{
  s=tolower($0)
  if (s ~ /facebeauty_debug.*aideblemish level: *0\.00([^0-9]|$)/) zero++
  else if (s ~ /facebeauty_debug.*aideblemish level: *(0\.[0-9][0-9]|1\.00)([^0-9]|$)/) positive++
  if (s ~ /facebeauty_debug.*mapsfbparams\[/) params++
  if (s ~ /oplus_log.*formatconverter_scalearea /) scale++
}
END {print status,zero+0,positive+0,params+0,scale+0}'
"""


def camera():
    print("Take one front Photo now. Wait 20 seconds before the next shot.", flush=True)
    result = shell(CAMERA, 28)
    match = re.fullmatch(r"end_status=(?:124|143) (\d+) (\d+) (\d+) (\d+)", result)
    if not match:
        raise ValueError
    print("Log counts for blemish level zero, positive, beauty parameters, scaling")
    print(*match.groups())
    print("Zero counts can mean the build omitted these messages. No image was read.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("check", choices=["brightness", "camera"])
    args = parser.parse_args()
    try:
        project = shell("getprop ro.boot.prjname")
        print("Project", project if project in ("21631", "216AC") else "other or hidden")
        if args.check == "camera":
            camera()
        else:
            brightness()
    except (OSError, subprocess.SubprocessError, ValueError):
        parser.exit(1, "Check failed. Verify adb, one authorised connection and shell access.\n")


if __name__ == "__main__":
    main()
