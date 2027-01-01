# Changes and credits

LineageOS/AOSP and pjgowtham's Realme GT2 Pro, SM8450, Oplus and kernel work provide
the foundation. Original authors retain credit. [Sources](SOURCES.md) lists exact versions.

## Native31 r2 since Native30

- **Custom watermarks** · The ROM includes Realme’s colour selection library and links it to the vendor C++ runtime. General, Custom and Off passed on 21631 with Camera and Photos alpha10. [#37](https://github.com/wjdob/lineageos-realmegt2pro/issues/37)
- **Adaptive brightness** · 216AC now uses the 21631 backlight setting while awake. The sensor curve and thermal limits stay the same. A 216AC test is still needed. [#34](https://github.com/wjdob/lineageos-realmegt2pro/issues/34)

[Source changes](source/native31/README.md) · [Test results](RELEASE_NOTES.md#updating)

## Native30 since Native29

- **Double tap to wake** · The touch driver now sends Android’s wake key for a double tap. Other gestures keep their existing keys. [#33](https://github.com/wjdob/lineageos-realmegt2pro/issues/33)
- **Adaptive brightness** · Native30 uses Android’s default adjustment range. The 1.5-second light sensor delay stays the same. One [216AC owner](https://github.com/wjdob/lineageos-realmegt2pro/issues/29#issuecomment-8266083943) still sees jumps in low light. [#34](https://github.com/wjdob/lineageos-realmegt2pro/issues/34)
- **Fingerprint enrolment** · On matching RMX3301 phones, Android now recognises the full `216AC` project name. If the bootloader omits the lock state, Android can use the orange verified boot state to identify an unlocked device. An explicit lock report takes priority. Calibration is unchanged. [#29](https://github.com/wjdob/lineageos-realmegt2pro/issues/29)
- **Local updates** · The updater now reports a failed Camera or Photos restore and starts over on retry after an interrupted app restore. The updater on the running ROM controls retries. [#5](https://github.com/wjdob/lineageos-realmegt2pro/issues/5)
- **Camera and Photos alpha10** · Front Photo uses sizes advertised by the camera for Full and 16:9. Photos lets Camera use its built-in Watermark settings. General works. Native31 r2 fixes missing Custom frames. [#32](https://github.com/wjdob/lineageos-realmegt2pro/issues/32) · [#35](https://github.com/wjdob/lineageos-realmegt2pro/issues/35)

[Native30 source and credits](source/native30/README.md) · [Test results](RELEASE_NOTES.md)

## Native29 since Native28

- **Fingerprint unlock** · Two changes to LineageOS SystemUI address [the white flash](https://github.com/wjdob/lineageos-realmegt2pro/issues/28). A fingerprint wake can finish while the pickup pulse ends. SystemUI also clears the sensor overlay before drawing it. Quick pickup remains available.
- **Selfies** · The Realme .1410 processing library now matches skin colours before blending the retouched area into the photo. The change keeps the selected Skin texture strength.
- **Updates** · The updater runs LineageOS app backup scripts on the system partition only. This avoids an extra backup attempt on the read-only vendor partition.
- **GNSS** · Recovery includes an optional L5 tool based on [Rapper_skull's work](https://github.com/rapperskull/realme_gps_l5_enabler) and [libnvbk](https://github.com/rapperskull/libnvbk). This port adds backup checks for both slots. Installing the ROM leaves GNSS settings unchanged. [Testing status](https://github.com/wjdob/lineageos-realmegt2pro/issues/17)
- **Camera and Photos** · The alpha9 ZIPs check the Native29 system and recovery versions. The app files and the R2 recovery identity checks are unchanged.

[Native29 patches and source](source/native29/README.md) · [Native29 results](https://github.com/wjdob/lineageos-realmegt2pro/blob/lineage-24.0-rmx3301-native29-20261222/RELEASE_NOTES.md)

## Native28 since Native25

- The **IMS** fix labels `persist.oplus.qspa.modem` in SELinux and moves the Oplus startup action to `post-fs-data`. It still depends on `ro.boot.vendor.qspa.modem=enabled`. [Issue #25](https://github.com/wjdob/lineageos-realmegt2pro/issues/25) identified the missing property.
- The UCSI driver in pjgowtham's kernel now handles **USB-C** reconnects during a previous event and rechecks the port after acknowledging it.
- The vendor file list now includes two **camera** files from Realme's .1410 firmware, `libyuvwrapper.so` and `snapSkinmask.bin`. The selfie square remained on Native28.

[Native28 patches](source/native28/README.md) · [Native28 results](https://github.com/wjdob/lineageos-realmegt2pro/blob/lineage-24.0-rmx3301-native28-20261219/RELEASE_NOTES.md)

## Optional Camera and Photos alpha9

**Alpha9 R2** updated the recovery installer. Thanks to the [issue #26 report](https://github.com/wjdob/lineageos-realmegt2pro/issues/26) for identifying the missing vbmeta state. The installer accepts Android’s [orange boot state](https://source.android.com/docs/security/features/verifiedboot/boot-flow) on compatible Native28 and Native29 installations when that property is absent. It still stops on conflicting reports.

Realme supplies the front Night profiles. The [Camera SDK patch](https://github.com/wjdob/realmegt2pro-oem-apps/blob/lineage-24.0/FRONT_NIGHT.md) selects the four-stream profile and clears the request for the extra noise-reduction stream. Android keeps its normal buffer checks. Photos shares the updated library and adds previews for Camera images in Recently deleted.

## Earlier work

| Area | Upstream work | Project changes |
| --- | --- | --- |
| Device and kernel | [pjgowtham's device tree](https://github.com/pjgowtham/android_device_realme_ferrari), [SM8450 common](https://github.com/pjgowtham/android_device_oneplus_sm8450-common), Oplus and kernel sources | .1410 firmware integration, trusted-app memory, module/subsystem startup and SIM1/SIM2/eSE1 declarations |
| Fingerprint | OEM HAL/trusted apps and Lineage HIDL-to-AIDL support | Trusted-app memory and boot-state fixes, cleanup after service failure and OEM provider restart handling |
| Media and audio | Qualcomm Codec2 and Oplus audio components | Codec2 allocation/ABI fixes, crash-report syscall handling and device audio-calibration paths |
| Battery | Qualcomm health HAL and Oplus dual-cell gauge | Corrected current units and sign in getters and callbacks |
| Display | OEM panel, Lineage SystemUI and Contacts | Smooth backlight updates, resolution-aware status-bar alignment and Contacts scrolling fixes |
| Sensors | [pjgowtham e7432ff](https://github.com/pjgowtham/android_device_oneplus_sm8450-common/commit/e7432ffb3533aa41bd46ab5c6e97f361c49d0f9e) changes the AOD sensor request mode | Additional handling for sensor error events, tested during rapid screen-off/wake |
| Camera | OEM Camera/APS/HEIF and AOSP camera/native-window code | Camera lifecycle and vendor-interface compatibility, recording profiles, HEIF/P010 and filter support |
| Photos/editor | OEM Photos, editor and native algorithms | Android compatibility for editing, Markup and Remover; media permissions, album moves, sharing and latest-photo viewing |
| Clock | OEM Clock 15.10.13 | Android API fallbacks, alarm handling and navigation-bar spacing |
| Updates | Lineage addon.d/backuptool and Android update_engine | Optional-app retention, shared-file ownership checks and error handling |
| GNSS | [Rapper_skull L5 module](https://github.com/rapperskull/realme_gps_l5_enabler) and [libnvbk](https://github.com/rapperskull/libnvbk) | Earlier Android 16 migration work. Native28 leaves GNSS NV unchanged. |

Camera retains its OEM APK signature. Patched Photos and Clock use separate project app keys.
Google apps come from MindTheGapps. These apps remain optional.

Camera/Photos alpha6 opens the installed Google Lens app through its standard
launcher, fixes the HEVC menu setting and adds optional compatible JPEG export
for 10-bit HEIC sharing. These project changes retain the Camera OEM signature
and Photos signing identity. The installer coordinates shared-library updates
and verifies small files after writing them.
