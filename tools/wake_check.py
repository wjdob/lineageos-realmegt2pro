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

# Skip a dump on failure. Select only the built-in display controller.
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
    kind=="display" && /^Display Power Controller:$/ {controller=1; primary=0}
    controller && /^  mDisplayId=/ {primary=($0=="  mDisplayId=0")}
    primary && /^  mScreenState=(ON|OFF|DOZE|DOZE_SUSPEND|ON_SUSPEND)$/ {
        sub(/^.*=/,""); screen=$0; n++
    }
    primary && /^  mScreenReady=(true|false)$/ {sub(/^.*=/,""); ready=$0; r++}
    /^  mScreenUpdatePending=/ {controller=0; primary=0}
    kind=="input" && /^  DispatchFrozen: (true|false)$/ {frozen=$2; f++}
    kind=="input" && /^  DispatchEnabled: (true|false)$/ {enabled=$2; e++}
    END {
        if ($0!="query_complete" || bad || (kind=="power" && sections!=1)) exit
        if (b==1) print "battery=" battery
        if (p==1) print "power=" power
        if (a==1) print "powered=" powered
        if (s==1) print "sleep=" sleep_reason
        if (n==1) print "display=" screen
        if (r==1) print "ready_flag=" ready
        if (f==1) print "frozen=" frozen
        if (e==1) print "input=" enabled
    }'
}
dump power
dump display
dump input
server last
echo complete=yes
"""

REASON = ("(?:reboot|shutdown|kernel_panic|cold|warm|hard|watchdog|powerkey|longkey|"
          "power_on|hw_reset|battery|brownout|reboot_longkey|hard_reset|power_key|pmic_watchdog)"
          "(?:,(?:longkey|powerkey|powerloss|cold|warm|thermal|battery|userrequested|ota|shell|watchdog|hung|oom|bug|sysrq))?")
FIELDS = {
    "ready": "21631|216AC", "uptime": "[0-9]{1,10}", "token": "[0-9a-f]{16}",
    "loader": REASON, "android": REASON, "first": "[1-9][0-9]{0,5}",
    "started_ms": "[0-9]{1,14}", "last": "[1-9][0-9]{0,5}",
    "power": "Awake|Dozing|Dreaming|Asleep", "powered": "true|false",
    "sleep": "timeout|power_button|inattentive|application|sleep_button|force_suspend",
    "battery": "[0-9]|[1-9][0-9]|100", "display": "ON|OFF|DOZE|DOZE_SUSPEND|ON_SUSPEND",
    "ready_flag": "true|false", "frozen": "true|false", "input": "true|false", "complete": "yes",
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
              ("android", "android"), ("server_starts", "first")]
    status = "Shell responded."
    if row.get("complete") and row.get("first") == row.get("last"):
        fields.extend([("power", "power"), ("plugged", "powered"), ("battery_pct", "battery"),
                       ("last_sleep", "sleep"), ("display", "display"),
                       ("screen_ready", "ready_flag"), ("input_enabled", "input"),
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
