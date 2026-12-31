"""Read-only checks for the Realme GT 2 Pro. Run with Python 3 and adb on PATH.

Connect one authorised phone. Use device, camera or brightness.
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


# A single getprop query prints a blank for both missing and empty entries.
# Only this allowlist leaves the phone. The shell can have limited visibility.
DEVICE = r"""
exec 2>/dev/null
[ "$(id -u)" = 2000 ] && [ "$(am get-current-user)" = 0 ] || exit 2
[ "$(getprop ro.build.version.sdk)" = 37 ] && [ "$(getprop sys.boot_completed)" = 1 ] || exit 2
{ getprop 2>/dev/null && echo props_complete; } | awk '
function field(name, pattern,   v) {
    if (!complete || seen[name]>1) return "?"
    if (!seen[name]) return "unlisted"
    v=values[name]
    if (v=="[]") return "empty"
    if (v !~ /^\[.+\]$/) return "?"
    v=substr(v,2,length(v)-2)
    return (v ~ pattern ? v : "?")
}
/^\[ro\.(boot\.(prjname|verifiedbootstate|vbmeta\.device_state|flash\.locked)|product\.product\.(device|model))\]: / {
    end=index($0,"]:")
    name=substr($0,2,end-2)
    seen[name]++
    values[name]=substr($0,end+3)
}
/^props_complete$/ { ok++ }
END {
    complete=(ok==1 && $0=="props_complete")
    p=field("ro.boot.prjname","^(21631|216AC)$")
    b=field("ro.boot.verifiedbootstate","^(orange|yellow|red|green)$")
    d=field("ro.product.product.device","^RED8ACL1$")
    m=field("ro.product.product.model","^RMX330[01]$")
    print "project=" p, "verified=" b, "device=" d, "model=" m
    if (p !~ /^216(31|AC)$/ || b !~ /^(orange|yellow|red|green)$/ || d!="RED8ACL1" || m !~ /^RMX330[01]$/)
        complete=0
    print "vbmeta=" field("ro.boot.vbmeta.device_state","^(locked|unlocked)$"),
          "flash_locked=" field("ro.boot.flash.locked","^[01]$")
}'
service=$(getprop init.svc.fps_hal) || service=?
case "$service" in running|restarting|stopped) ;; *) service=? ;; esac
pref() {
    v=$(settings --user 0 get secure "$1") || v=?
    case "$v" in 0|1) echo "$v" ;; null) echo unset ;; *) echo "?" ;; esac
}
tap=$(pref double_tap_to_wake)
aod=$(pref doze_always_on)
power=$({ dumpsys -t 2 power 2>&1 && echo power_complete; } | awk '
/DUMP TIMEOUT|Permission Denial|^Error |^Exception / { bad++ }
/^[^ ]/ { active=($0=="Settings and Configuration:"); sections+=active }
active && /^  mDoubleTapWakeEnabled=/ {
    count++
    if ($0 ~ /=(true|false)$/) value=substr($0,index($0,"=")+1)
}
END {
    if (!bad && sections==1 && count==1 && $0=="power_complete" && value ~ /^(true|false)$/) print value
    else print "?"
}')
[ "$(am get-current-user)" = 0 ] || exit 2
echo "fingerprint_service=$service tap_setting=$tap tap_power=$power always_on=$aod"
"""

_FIELDS = {
    "project": "21631|216AC", "verified": "orange|yellow|red|green",
    "device": "RED8ACL1", "model": "RMX330[01]",
    "vbmeta": "locked|unlocked", "flash_locked": "[01]",
    "fingerprint_service": "running|restarting|stopped", "tap_setting": "0|1|unset",
    "tap_power": "true|false", "always_on": "0|1|unset",
}


def device():
    text = shell(DEVICE, 15)
    fields = text.split()
    if len(fields) != len(_FIELDS):
        raise ValueError
    for (name, pattern), field in zip(_FIELDS.items(), fields):
        key, _, value = field.partition("=")
        if key != name or not re.fullmatch(pattern + r"|unlisted|empty|\?", value):
            raise ValueError
    print(*fields[:4])
    print(*fields[4:7])
    print(*fields[7:])
    print("Unlisted means this ADB shell did not list the key. Empty means it listed a blank value.")
    print("A question mark means unknown. These readings cannot confirm calibration or a wake event.")


# Several controllers print their own lux readings. Keep the dump on the
# phone and select one awake, adaptive reading from logical display 0.
DISPLAY = r"""
{ dumpsys -t 2 display 2>&1 && echo display_query_complete; } | awk '
    function number(x,limit) {
        return length(x)<=20 && x ~ /^[0-9]+([.][0-9]+)?([Ee][-+]?[0-9][0-9]?)?$/ && x+0<=limit
    }
    /^display_query_complete$/ { done++; next }
    /DUMP TIMEOUT|Permission Denial|^Error |^Exception / { bad++; next }
    /^Display Power Controller:$/ { section=$0; active=0; ids=0; next }
    /^-+$/ { next }
    /^[^ ]/ { section=$0; next }
    section=="Display Power Controller:" && /^  mDisplayId=/ {
        if(++ids>1) bad++
        active=($0=="  mDisplayId=0")
        if(active) count++
        next
    }
    !active { next }
    {
        p=index($0,"=")
        if(!p) next
        k=substr($0,1,p-1); v=substr($0,p+1)
        if(section=="Display Power State:") {
            if(k=="  mScreenState") { on++; if(v!="ON") bad++ }
            if(k=="  mScreenBrightness") { r++; req=v }
        }
        if(section=="Photonic Modulator State:" && k=="  mActualBacklight") { b++; sw=v }
        if(section=="AutomaticBrightnessStrategy:" && k=="  mAppliedAutoBrightness") {
            applied++
            if(v!="true") bad++
        }
        if(section=="Automatic Brightness Controller State:") {
            if(k=="  mAmbientLux") { l++; lux=v }
            if(k=="  mAmbientLuxValid") { valid++; if(v!="true") bad++ }
            if(k=="  mScreenAutoBrightness") { t++; target=v }
        }
    }
    END {
        if(!bad && done==1 && $0=="display_query_complete" && count==1 && on==1 &&
           r==1 && b==1 && applied && l==1 && valid==1 && t==1 &&
           number(lux,1000000) && number(target,1) && number(req,1) && number(sw,1))
            printf "%.4f %.9g %.9g %.9g\n",lux,target,req,sw
    }'
"""


def sample(text):
    values = text.split()
    if len(values) != 4:
        return None
    for value, limit in zip(values, (1000000, 1, 1, 1)):
        if not re.fullmatch(r"[0-9]{1,7}(?:\.[0-9]{1,12})?(?:e[+-]?[0-9]{1,2})?", value):
            return None
        if float(value) > limit:
            return None
    return "ON " + " ".join(values)


def brightness():
    if shell("settings get system screen_brightness_mode") != "1":
        print("Adaptive brightness is off or unavailable. No settings changed.")
        return
    if not sample(shell(DISPLAY)):
        print("No valid reading. Check that the screen is awake and adaptive brightness is active.")
        return
    scale = shell("settings get global animator_duration_scale")
    if scale in ("0", "0.0", "0.5", "1", "1.0", "1.5", "2", "2.0", "5", "5.0", "10", "10.0", "null"):
        print("Animator setting", "default" if scale == "null" else scale)
    print("Keep the screen awake. After 5 seconds move from shade into normal room light.")
    print("start_s end_s state lux auto_target screen_request framework_backlight", flush=True)
    start = time.monotonic()
    while True:
        begin = time.monotonic() - start
        if begin >= 20:
            break
        data = sample(shell(DISPLAY))
        end = time.monotonic() - start
        print(f"{begin:.2f} {end:.2f}", data or "- - - - -", flush=True)
        time.sleep(0.35)
    print("Dashes mark gaps. These software readings cannot show every panel change.")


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
    parser.add_argument("check", choices=["device", "brightness", "camera"])
    args = parser.parse_args()
    try:
        if args.check == "device":
            device()
            return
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
