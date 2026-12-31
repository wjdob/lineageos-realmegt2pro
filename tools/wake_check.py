"""Check a dark screen on LineageOS 24.0 for the Realme GT 2 Pro.

Run once, or use --compare on the same phone before and after a natural
incident. Only an ordinary authorised ADB connection is needed. The
comparison keeps a short boot token in memory and prints no identifiers.
"""

import argparse
import re
import subprocess


# Send a fixed script on stdin. Keep system dumps and the boot UUID on the phone.
PROBE = r"""
exec 2>/dev/null
[ "$(id -u)" = 2000 ] || exit 2
[ "$(getprop ro.build.version.sdk)" = 37 ] || exit 2
case "$(getprop ro.product.model)" in RMX3300|RMX3301) ;; *) exit 2 ;; esac
project=$(getprop ro.boot.prjname)
case "$project" in 21631|216AC) ;; *) exit 2 ;; esac
echo "ready=$project"
cut -d. -f1 /proc/uptime | sed -nE 's/^([0-9]{1,10})$/uptime=\1/p'
if [ "$1" = compare ] && IFS= read -r uuid < /proc/sys/kernel/random/boot_id &&
    printf '%s\n' "$uuid" | grep -Eq '^[0-9a-f]{8}(-[0-9a-f]{4}){3}-[0-9a-f]{12}$'; then
    printf '%s' "$uuid" | sha256sum | cut -c1-16 | sed -nE 's/^([0-9a-f]{16})$/token=\1/p'
fi

reason() {
    reason_text=$(getprop "$2")
    value=$(printf '%s\n' "$reason_text" | cut -d, -f1)
    detail=$(printf '%s\n' "$reason_text" | cut -s -d, -f2)
    case "$detail" in
      longkey|powerkey|powerloss|cold|warm|thermal|battery|userrequested|ota|shell|watchdog|hung|oom|bug|sysrq) ;;
      *) detail= ;;
    esac
    case "$value" in
      reboot|shutdown|kernel_panic|cold|warm|hard|watchdog|powerkey|longkey|power_on|hw_reset|battery|brownout|reboot_longkey|hard_reset|power_key|pmic_watchdog)
        if [ -n "$detail" ]; then value="$value,$detail"; fi
        echo "$1=$value" ;;
    esac
}
reason loader ro.boot.bootreason
reason android sys.boot.reason

server() {
    getprop sys.system_server.start_count | sed -nE "s/^([1-9][0-9]{0,5})$/$1=\1/p"
}
server first
getprop sys.system_server.start_elapsed | sed -nE 's/^([0-9]{1,14})$/started_ms=\1/p'

# A single query without a layer name runs on the compositor main thread.
# Keep no period or layer data. dumpsys can write its timeout banner twice.
{ dumpsys -t 2 SurfaceFlinger --latency && echo query_complete; } |
    awk -v expired="*** SERVICE 'SurfaceFlinger' DUMP TIMEOUT (2000ms) EXPIRED ***" '
    $0=="" {next}
    $0==expired {timeouts++; next}
    $0=="query_complete" {done++; next}
    /^[1-9][0-9]+$/ && length($0)>=7 && length($0)<=10 {periods++; next}
    {bad=1}
    END {
        if (bad || done!=1 || $0!="query_complete") exit
        if (!timeouts && periods==1) print "compositor=reply"
        if (!periods && (timeouts==1 || timeouts==2)) print "compositor=timeout"
    }'

# Drop failed or incomplete service dumps.
dump() {
    { dumpsys -t 2 "$1" && echo query_complete; } | awk -v kind="$1" '
    /timed out|DUMP TIMEOUT|Permission Denial/ {bad=1}
    kind=="power" && /^Power Manager State:$/ {state=1; sections++}
    /^Settings and Configuration:$/ {state=0}
    state && /^  mWakefulness=(Awake|Dozing|Dreaming|Asleep)$/ {
        sub(/^.*=/,""); power=$0; p++
    }
    state && /^  mBatteryLevel=([0-9]|[1-9][0-9]|100)$/ {sub(/^.*=/,""); battery=$0; b++}
    state && /^  mIsPowered=(true|false)$/ {sub(/^.*=/,""); powered=$0; a++}
    state && /^  mLastSleepReason=(timeout|power_button|inattentive|application|sleep_button|force_suspend)$/ {
        sub(/^.*=/,""); sleep_reason=$0; s++
    }
    kind=="input" && /^  DispatchFrozen: (true|false)$/ {frozen=$2; f++}
    kind=="input" && /^  DispatchEnabled: (true|false)$/ {enabled=$2; e++}
    END {
        if ($0!="query_complete" || bad || (kind=="power" && sections!=1)) exit
        if (b==1) print "battery=" battery
        if (p==1) print "power=" power
        if (a==1) print "powered=" powered
        if (s==1) print "sleep=" sleep_reason
        if (f==1) print "frozen=" frozen
        if (e==1) print "input=" enabled
    }'
}
dump power
# The display request, framework commit and screen-ready flag can disagree.
# Limit output to the built-in panel and controller 0. No display names or IDs.
{ dumpsys -t 2 display && echo query_complete; } | awk -F= '
function state(s) {return s ~ /^(OFF|ON|DOZE|DOZE_SUSPEND|ON_SUSPEND)$/}
function level(s,fade) {
    if (!fade && s=="-1.0") return "off"
    if (s=="0.0") return "zero"
    if (s=="1.0") return fade ? "full" : "positive"
    if (s ~ /^(0\.[0-9]+|[1-9]\.[0-9]+E-[0-9]+)$/ && s+0>0 && s+0<1)
        return fade ? "partial" : "positive"
    return ""
}
function emit(k,v) {if (v!="" && count[k]==1) print k "=" v}
/timed out|DUMP TIMEOUT|Permission Denial/ {bad=1}
/^Display Devices: size=/ {lists++; single=($0=="Display Devices: size=1"); next}
single && /^  DisplayDeviceInfo[{]/ {
    devices++
    panel=(index($0,", type INTERNAL,") && index($0,"FLAG_ALLOWED_TO_BE_DEFAULT_DISPLAY"))
    next
}
/^LogicalDisplayMapper:$/ {single=0; panel=0; mapped++; next}
panel && /^    mState=/ {count["requested"]++; if (NF==2 && state($2)) request=$2}
panel && /^    mCommittedState=/ {count["committed"]++; if (NF==2 && state($2)) commit=$2}
panel && /^    mBrightnessState=/ {count["adapter_light"]++; if (NF==2) applied=level($2,0)}
/^Display Power Controller:$/ {header=1; id=0; primary=0; phase=0; next}
header && /^  mDisplayId=/ {id++; primary=($0=="  mDisplayId=0"); if (primary) found++; next}
/^Display Power Controller Locked State:$/ {header=0; if (id!=1) primary=0; next}
header || !primary {next}
/^Display Power Controller Thread State:$/ {phase=1; next}
/^Display Power State:$/ && phase==1 {phase=2; power++; next}
/^Photonic Modulator State:$/ && phase==2 {phase=3; modulator++; next}
phase==2 && /^  mScreenState=/ {count["display"]++; if (NF==2 && state($2)) screen=$2}
phase==2 && /^  mScreenReady=/ {count["ready_flag"]++; if ($0~/=(true|false)$/ && NF==2) ready=$2}
phase==2 && /^  mColorFadeLevel=/ {count["fade"]++; if (NF==2) fade=level($2,1)}
phase==3 && /^  mPendingBacklight=/ {count["target_light"]++; if (NF==2) target=level($2,0)}
phase==3 && /^  mStateChangeInProgress=/ {count["state_busy"]++; if (NF==2 && $0~/=(true|false)$/) busy=$2}
phase==3 && /^  mBacklightChangeInProgress=/ {
    count["light_busy"]++
    if (NF==2 && $0~/=(true|false)$/) changing=$2
    phase=4
}
END {
    if ($0!="query_complete" || bad) exit
    if (lists==1 && devices==1 && mapped==1 && !single) {
        emit("requested",request)
        emit("committed",commit)
        emit("adapter_light",applied)
    }
    if (found!=1 || power!=1) exit
    emit("display",screen)
    emit("ready_flag",ready)
    emit("fade",fade)
    if (modulator==1) {
        emit("target_light",target)
        emit("state_busy",busy)
        emit("light_busy",changing)
    }
}'
dump input
server last
echo complete=yes
"""

REASON = ("(?:reboot|shutdown|kernel_panic|cold|warm|hard|watchdog|powerkey|longkey|"
          "power_on|hw_reset|battery|brownout|reboot_longkey|hard_reset|power_key|pmic_watchdog)"
          "(?:,(?:longkey|powerkey|powerloss|cold|warm|thermal|battery|userrequested|ota|shell|watchdog|hung|oom|bug|sysrq))?")
SCREEN = "ON|OFF|DOZE|DOZE_SUSPEND|ON_SUSPEND"
FIELDS = {
    "ready": "21631|216AC", "uptime": "[0-9]{1,10}", "token": "[0-9a-f]{16}",
    "loader": REASON, "android": REASON, "first": "[1-9][0-9]{0,5}",
    "started_ms": "[0-9]{1,14}", "last": "[1-9][0-9]{0,5}",
    "power": "Awake|Dozing|Dreaming|Asleep", "powered": "true|false",
    "sleep": "timeout|power_button|inattentive|application|sleep_button|force_suspend",
    "battery": "[0-9]|[1-9][0-9]|100", "display": SCREEN,
    "requested": SCREEN, "committed": SCREEN, "fade": "zero|partial|full",
    "adapter_light": "off|zero|positive", "target_light": "off|zero|positive",
    "light_busy": "true|false", "state_busy": "true|false",
    "compositor": "reply|timeout", "ready_flag": "true|false", "frozen": "true|false", "input": "true|false", "complete": "yes",
}


def parse(data):
    values = {}
    for line in data.decode("ascii", "replace").splitlines():
        if not line:
            continue
        key, sep, value = line.partition("=")
        if key not in FIELDS or key in values or not sep or not re.fullmatch(FIELDS[key], value):
            raise ValueError
        values[key] = value
    if "ready" not in values:
        raise ValueError
    return values


def observe(compare):
    cmd = ["adb", "shell", "-T", "sh", "-s"]
    if compare:
        cmd.extend(["--", "compare"])
    try:
        proc = subprocess.run(cmd, input=PROBE.encode(), capture_output=True, timeout=12)
        if proc.returncode == 2:
            raise ValueError
        data = proc.stdout
    except subprocess.TimeoutExpired as exc:
        data = exc.stdout or b""
    # A transport loss can leave the last field half-written.
    return parse(data[:data.rfind(b"\n") + 1])


def summary(row):
    fields = [("project", "ready"), ("uptime_s", "uptime"), ("bootloader", "loader"),
              ("android", "android"), ("server_starts", "first"), ("compositor", "compositor")]
    status = "Shell responded."
    if row.get("complete") and row.get("first") and row["first"] == row.get("last"):
        fields.extend([("power", "power"), ("plugged", "powered"), ("battery_pct", "battery"),
                       ("last_sleep", "sleep"), ("display", "display"),
                       ("screen_ready", "ready_flag"), ("fade", "fade"),
                       ("requested", "requested"), ("committed", "committed"),
                       ("state_busy", "state_busy"), ("target_light", "target_light"),
                       ("adapter_light", "adapter_light"), ("light_busy", "light_busy"),
                       ("input_enabled", "input"),
                       ("input_frozen", "frozen")])
    else:
        status += " Service check interrupted."
    return status + " " + " ".join(f"{label}={row.get(key, '?')}" for label, key in fields)


def compare_rows(old, new):
    if old["ready"] != new["ready"] or not all("token" in v for v in (old, new)):
        return "Boot comparison unavailable."
    if old["token"] != new["token"]:
        return "Boot changed. A forced restart can also cause this."
    if all("uptime" in v for v in (old, new)) and int(new["uptime"]) < int(old["uptime"]):
        return "Boot comparison inconclusive."
    for row in (old, new):
        if (not row.get("complete") or not int(row.get("started_ms", "0")) or not row.get("first")
                or row["first"] != row.get("last")):
            return "Same boot. Android service comparison unavailable."
    diff = int(new["first"]) - int(old["first"])
    later = int(new["started_ms"]) - int(old["started_ms"])
    if diff > 0 and later > 0:
        return "Same boot. Android system_server restarted."
    if diff == later == 0:
        return "Same boot and same Android system_server start."
    return "Same boot. Android service comparison inconclusive."


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--compare", action="store_true", help="wait locally between two checks")
    args = parser.parse_args()
    try:
        before = observe(args.compare)
        print(summary(before), flush=True)
        if args.compare:
            if "token" not in before:
                parser.exit(1, "Boot comparison unavailable. Keep the single result.\n")
            input("Leave this window open. Press Enter only if the problem occurs naturally. ")
            try:
                after = observe(True)
            except (OSError, ValueError, subprocess.SubprocessError):
                print("No usable response. Loss of ADB alone cannot establish a shutdown.")
                input("For one retry, press Enter when the same phone is available, or Ctrl+C to stop. ")
                after = observe(True)
            print(summary(after))
            print(compare_rows(before, after))
    except (OSError, ValueError, subprocess.SubprocessError):
        parser.exit(1, "No usable response. Check one authorised Android 17 phone and ordinary ADB.\n"
                       "Losing ADB alone cannot establish a shutdown.\n")
    except (EOFError, KeyboardInterrupt):
        parser.exit(1, "\nStopped.\n")


if __name__ == "__main__":
    main()
