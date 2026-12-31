#!/system/bin/sh
# Use from Command Prompt or a POSIX shell with one authorised phone.
# adb shell -T sh -s -- device < tools/phone_check.sh
# adb shell -T sh -s -- brightness < tools/phone_check.sh
# Only selected readings leave the phone. No root, setting changes or saved files.
[ "$#" = 1 ] || exit 2
if [ "$1" = device ]; then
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
exit
fi

[ "$1" = brightness ] || exit 2
exec 2>/dev/null
[ "$(id -u)" = 2000 ] && [ "$(am get-current-user)" = 0 ] || exit 2
[ "$(getprop ro.build.version.sdk)" = 37 ] && [ "$(getprop sys.boot_completed)" = 1 ] || exit 2
project=$(getprop ro.boot.prjname)
case "$project" in 21631|216AC) ;; *) exit 2 ;; esac
case "$(getprop ro.product.model)" in RMX3300|RMX3301) ;; *) exit 2 ;; esac

# Keep one valid, awake sample from the primary display.
sample() {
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
}

# Wall time matches the driver's ktime_get_real_ts64. Reduce epoch time
# before arithmetic in mksh. Check for clock changes against boot time.
clock_ms() {
    date -u '+%s%3N' | awk '/^[0-9]+$/ && length($0)==13 {printf "%.0f\n",$0%86400000}'
}
boot_ms() {
    awk '$1 ~ /^[0-9]+\.[0-9][0-9]$/ {printf "%.0f\n", ($1*1000)%86400000}' /proc/uptime
}

# The preference may differ from ValueAnimator's effective scale. Keep
# the adapter check separate from the logical display 0 power section.
ramp_context() {
    pref=$(settings --user 0 get global animator_duration_scale)
    case "$pref" in
        0|0.0|0.5|1|1.0|1.5|2|2.0|5|5.0|10|10.0) ;;
        null) pref=unset ;;
        *) pref=unknown ;;
    esac
    adapter=$(dumpsys -t 2 display | awk '
    /^[[:space:]]*mPhysicalDisplayId=/ {
        selected=($0 ~ /^[[:space:]]*mPhysicalDisplayId=4630946358012694401$/)
        if(selected) found++
        next
    }
    selected && /^[[:space:]]*mBacklightAdapter=/ {
        rows++
        if ($0 ~ /^[[:space:]]*mBacklightAdapter=BacklightAdapter \[useSurfaceControl=true \(force_anyway[?] (true|false)\), backlight=/ ||
            $0 ~ /^[[:space:]]*mBacklightAdapter=BacklightAdapter \[useSurfaceControl=false \(force_anyway[?] true\), backlight=/) path="surface"
        else if ($0 ~ /^[[:space:]]*mBacklightAdapter=BacklightAdapter \[useSurfaceControl=false \(force_anyway[?] false\), backlight=/) path="fallback"
    }
    END {if(found==1 && rows==1) print path}')
    case "$adapter" in surface|fallback) ;; *) adapter=unknown ;; esac
    # The composer defaults to 255 when its maximum-level read fails.
    # Keep only the recognised numeric limit from a single hardware row.
    cap=$(dumpsys -t 3 SurfaceFlinger | awk '
    /^[[:space:]]*FPS min:[0-9]+ max:[0-9]+ cur:[0-9]+ TransferTime: [0-9]+us AllowedModeSwitch: [0-9]+ PanelModeCaps: 0x[0-9a-f]+ MaxBrightness:[0-9]+([.]0+)?[[:space:]]*$/ {
        rows++
        split($NF,p,":")
        if (p[2]+0==4095 || p[2]+0==255) ceiling=p[2]+0
    }
    END {if (rows==1 && ceiling) print ceiling; else print "unknown"}')
    case "$cap" in 255|4095) ;; *) cap=unknown ;; esac
    printf 'animator_preference=%s brightness_path=%s composer_max=%s\n' "$pref" "$adapter" "$cap"
}

# The driver logs a request before the assignment. Count only the later
# setter result or a getter result. Neither guarantees the current state.
# Keep only complete S6E3HC3 batches produced during this check.
# Individual entries use UTC time of day. Anchor them to the enclosing
# kernel timestamp. A final partial batch may never reach the log.
driver() {
    { timeout 3 logcat -b kernel -d -v epoch -t 8000 && echo log_complete; } |
    awk -v start="$1" -v span="$2" '
    /^log_complete$/ { ok++; next }
    /^[ ]*[0-9]{10}\.[0-9]{3} +[0-9]+ +[0-9]+ I +(: *)?oplus_backlight_smooth_(set|get)_debug = [01] *$/ {
        if ($NF=="0") direct++
        else smooth++
        next
    }
    /^[ ]*[0-9]{10}\.[0-9]{3} +[0-9]+ +[0-9]+ I +(: *)?<S6E3HC3> len:[0-9]+ dsi_display_set_backlight / {
        stamp=int($1*1000+0.5)
        if(stamp<start || stamp>start+span+3000) next
        sub(/^.* I +(: *)?<S6E3HC3> /,"")
        if(NF!=3 || length($3)!=substr($1,5)+0 || split($3,items,",")!=51 || items[51]!="") {bad++; next}
        for(i=1;i<=50;i++) {
            if(items[i] !~ /^[0-9]{2}:[0-9]{2}:[0-9]{2}\.[0-9]{3}:[0-9]{1,4}$/ ||
               split(items[i],a,/[:.]/)!=5 || a[1]+0>23 || a[2]+0>59 || a[3]+0>59 || a[5]+0>4095) {bad++; next}
            ms=3600000*a[1]+60000*a[2]+1000*a[3]+a[4]
            rel=(ms-start%86400000+86400000)%86400000
            if(rel>span) continue
            if((n && rel<last) || start+rel>stamp+100) {bad++; next}
            if(++n>3000) {bad++; next}
            level=a[5]+0
            if(n>1) {
                step=level-prev
                if(step>rise) {rise=step; rt=rel; r0=prev; r1=level; rg=rel-last}
                if(-step>fall) {fall=-step; ft=rel; f0=prev; f1=level; fg=rel-last}
            } else first=rel
            last=rel; prev=level
        }
    }
    END {
        complete=(ok==1 && $0=="log_complete")
        mode="unknown"
        if(complete && (direct || smooth)) mode=(direct && smooth ? "both" : direct ? "direct" : "smooth")
        print "logged_backlight=" mode
        if(!complete || bad || n<2) {print "driver=unknown"; exit}
        printf "driver=partial records=%d start_ms=%d end_ms=%d\n",n,first,last
        if(rise) printf "rise_ms=%d gap_ms=%d from=%d to=%d\n",rt,rg,r0,r1
        if(fall) printf "fall_ms=%d gap_ms=%d from=%d to=%d\n",ft,fg,f0,f1
    }'
}

[ "$(settings --user 0 get system screen_brightness_mode)" = 1 ] && [ -n "$(sample)" ] ||
    { echo 'Check that the display is awake and adaptive brightness is active.'; exit 3; }
echo "project=$project"
ramp_context
echo 'Keep the screen awake. Move into room light at 5 seconds and back to shade at 12.'
echo 'start_ms end_ms lux target request framework_backlight'
epoch=$(date -u '+%s%3N')
base=$(printf '%s\n' "$epoch" | awk '/^[0-9]+$/ && length($0)==13 {printf "%.0f\n",$0%86400000}')
boot=$(boot_ms)
[ -n "$base" ] && [ -n "$boot" ] || exit 4
span=0
i=0
while [ "$span" -lt 20000 ] && [ "$i" -lt 50 ]; do
    begin=$(clock_ms)
    data=$(sample)
    end=$(clock_ms)
    [ -n "$begin" ] && [ -n "$end" ] && [ -n "$data" ] && [ "$(am get-current-user)" = 0 ] ||
        { echo 'Incomplete reading. Skip this run.'; exit 4; }
    begin=$(( (begin - base + 86400000) % 86400000 ))
    end=$(( (end - base + 86400000) % 86400000 ))
    [ "$begin" -ge "$span" ] && [ "$end" -ge "$begin" ] && [ "$end" -le 23000 ] || exit 4
    printf '%d %d %s\n' "$begin" "$end" "$data"
    span=$end
    i=$((i + 1))
    if [ "$span" -lt 20000 ] && [ "$i" -lt 50 ]; then sleep 0.40; fi
done
finish=$(boot_ms)
[ -n "$finish" ] && [ "$(am get-current-user)" = 0 ] || exit 4
drift=$(( (finish - boot + 86400000) % 86400000 - span ))
[ "$span" -ge 19500 ] && [ "$drift" -ge -150 ] && [ "$drift" -le 150 ] ||
    { echo 'Clock or sample coverage uncertain. Skip this run.'; exit 4; }
driver "$epoch" "$span"
