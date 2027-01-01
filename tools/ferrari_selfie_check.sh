#!/system/bin/sh
# Read-only, 45 seconds. Start in ordinary front Photo with Camera already open.
# adb shell -T sh -s < ferrari_selfie_check.sh
exec 2>/dev/null
unsupported() { echo 'Use Native29 r2, Native30 or Native31 r2, the main user and ordinary ADB.'; exit 2; }
[ "$#" -eq 0 ] && [ "$(id -u)" = 2000 ] && [ "$(am get-current-user)" = 0 ] || unsupported
[ "$(getprop ro.product.model)" = RMX3301 ] && [ "$(getprop ro.build.version.sdk)" = 37 ] || unsupported
case "$(getprop ro.boot.prjname)" in 21631|216AC) ;; *) unsupported ;; esac
case "$(getprop ro.build.version.incremental)" in
    RMX3301.1797970603.a806750bc112|RMX3301.1798657998.4ec03b59e3fe|RMX3301.1798755896.d9033ad6f049) ;;
    *) unsupported ;;
esac
app=com.oplus.camera
pid=$(pidof "$app")
case "$pid" in ''|*[!0-9]*|0) echo 'Open Realme Camera first.'; exit 2 ;; esac
start=$(date +%s.%3N)
case "$start" in
    [0-9][0-9][0-9][0-9][0-9][0-9][0-9][0-9][0-9][0-9].[0-9][0-9][0-9]) ;;
    *) exit 2 ;;
esac
echo 'Ready for 45 seconds.'
# Report event names and elapsed milliseconds only. The shutter click and
# capture requests are anchors when debug or verbose messages are missing.
# The shared Shutter Respond message cannot identify the animation path.
rows=$(
    {
        timeout 45 logcat -b main -v epoch -T 1 --pid="$pid"
        echo "exit=$?"
    } | awk -v p="$pid" -v start="$start" '
    function event(k) {
        if(++n<=160) printf "%d %s\n",int(1000*($1-start)+0.5),k
    }
    /^exit=(124|143)$/ { timed=1; next }
    $1 ~ /^[0-9]+\.[0-9]+$/ && $2==p && $3~/^[0-9]+$/ && $1>=start && $1<start+45 {
        if (index($0,"onShutterButtonClick, ShutterButton.id: ")) {
            event("shutter_click")
            next
        }
        if (index($0,"takePicture, captureBurst request to HAL, repeating: ") ||
            index($0,"takePictureTouchDownStage2, captureBurst request to HAL, mPictureCallback: ")) {
            event("capture_request")
            next
        }
        # The position log includes geometry. Keep only the three flags
        # at its end. isShown() itself has no alpha or occlusion check.
        if ($4=="V" && $5=="OCAM_InverseMaskView:" && $6=="setPositionPoint," &&
            $7=="point:" && NF>=14 && $(NF-5)=="mAlpha:" &&
            $(NF-4)~/^(0([.][0-9]+)?|1([.]0+)?),$/ &&
            $(NF-3)=="inverseAble:" && $(NF-2)~/^(true|false),$/ &&
            $(NF-1)=="shown:" && $NF~/^(true|false)$/) {
            alpha=substr($(NF-4),1,length($(NF-4))-1)+0
            event($NF=="true" ? "mask_shown" : "mask_hidden")
            event($(NF-2)=="true," ? "inverse_registered" : "inverse_unregistered")
            event(alpha==0 ? "mask_alpha_zero" : (alpha==1 ? "mask_alpha_one" : "mask_alpha_partial"))
            next
        }
        # A delegate can be cached. A duration message identifies the
        # animation setup even when the selection message was earlier.
        if ($4=="D" && $5=="OCAM_AnimateTakePictureManager:" && NF==9 &&
            $6=="getAnimateTakeInterface," && $7=="got" && $9=="delegate") {
            if ($8=="cpu") event("cpu_selected")
            if ($8=="Gpu") event("gpu_selected")
            next
        }
        if ($4=="V" && ($5=="OCAM_AnimateInCpuDelegate:" || $5=="OCAM_AnimateInGpuDelegate:") &&
            NF==10 && $6=="animateTakePicture," && $7=="showDuration:" && $9=="hideDuration:" &&
            $8~/^[0-9][0-9]?,$/ && $10~/^[0-9]{2,4}$/) {
            delay=substr($8,1,length($8)-1)
            if (delay+0<=83 && $10+0>=50 && $10+0<=3000) {
                kind=($5=="OCAM_AnimateInCpuDelegate:" ? "cpu" : "gpu")
                event(kind (delay+0==17 && $10+0==50 ? "_fade_17_50" : "_fade_other"))
            }
            next
        }
        if ($4=="E" && $5=="OCAM_AnimateInGpuDelegate:" && NF==8 &&
            $6=="onAnimationEnd," && $7=="featureState:" && $8~/^(true|false)$/) {
            event("gpu_end")
            next
        }
        # Camera negates both torch flags and only the first preview flag.
        # Emit each pair together, before checking other message types.
        if ($4=="D" && $6=="animateTakePicture," && NF==10 &&
            $8~/^(true|false),$/ && $10~/^(true|false)$/) {
            if ($5=="OCAM_CameraUIManager:" && $7=="!getScreenTorchState:" &&
                $9=="!getAutoDetectTorchState:") {
                event($8=="false," ? "screen_torch_shown" : "screen_torch_hidden")
                event($10=="false" ? "auto_torch_true" : "auto_torch_false")
            }
            if ($5=="OCAM_CameraPreviewUI:" && $7=="!mbInverseColor:" &&
                $9=="inverseColor:") {
                event($8=="false," ? "preview_inverse_on" : "preview_inverse_off")
                event($10=="true" ? "manager_inverse_on" : "manager_inverse_off")
            }
            next
        }
        if ($4=="V" && $5=="OCAM_ScreenTorchManager:") {
            if ($6=="startScreenTorch," && $7=="mScreenTorchView:" && NF>=8) event("torch_start_request")
            if ($6=="stopScreenTorch" && NF==6) event("torch_stop_request")
            next
        }
        if ($4=="D" && $5=="OCAM_InverseManager:" && $6=="setInverseColor," &&
            $(NF-1)=="contextHash:" && $NF~/^-?[0-9]+$/) {
            if (NF==9 && $7=="return,") event("request_unregistered")
            if (NF==10 && $7=="color" && $8=="return,") event("request_unchanged")
            if (NF==10 && $7=="animation" && $8=="running,") event("animation_interrupted")
            next
        }
        if (/CameraTest Shutter Respond Start, count: [0-9]+[[:space:]]*$/) event("respond")
        if (/setInverseColor, contextHash: -?[0-9]+, inverseColor: (true|false), showAnimation: (true|false)/) {
            if (/contextHash: -?[0-9]+, inverseColor: true,/) event("request_on")
            else event("request_off")
        }
        if (/InverseMaskView/ && /setMaskToLayoutMode, data: /) {
            if (/, mbInverseColor: true, startTime:/) event("layout_on")
            else if (/, mbInverseColor: false, startTime:/) event("layout_off")
        }
        if (/InverseMaskView/ && /setPositionPoint, start anim[.]/) event("position_start")
        if (/capture, failed in screen torch mode/) event("torch_failure")
    }
    END {if(!timed || n>160) exit 3}
    '
) || { echo 'Incomplete log window. Discard this run.'; exit 3; }
[ "$(pidof "$app")" = "$pid" ] || { echo 'Camera changed or closed. Discard this run.'; exit 3; }
[ -n "$rows" ] || { echo 'No matching events. Result unknown.'; exit 4; }
echo 'ms event'
printf '%s\n' "$rows"
