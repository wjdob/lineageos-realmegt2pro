# Install or update LineageOS 24.0

This guide covers the **22 December 2026 Android 17 beta** (Native29 r2). [Find the guide for another build](releases/README.md).

- [First install](#first-installation) erases apps and internal storage. Read the backup and account steps first.
- [Update an existing installation](#updates-and-app-data) with the ROM ZIP. The [test phone](RELEASE_NOTES.md#updating) kept its data across two updates.
- [Add Camera, Photos or Clock](#optional-realme-apps) after Android finishes installing.

The test phone was an RMX3300 converted to RMX3301 TW .1410 firmware, project 21631. The checks below use the firmware identity. Check your firmware and partition layout before flashing.

## Backups and bootloader

- Use current [Android platform-tools](https://developer.android.com/tools/releases/platform-tools).
- The bootloader must already be unlocked. **Keep it unlocked while using this ROM and when returning to stock. Relocking custom or mismatched images can brick the phone.**
- Export personal files, contacts, app data and authenticator recovery codes. The first installation erases apps and internal storage.
- Save off-device images of `super` and both slots' `boot`, `vendor_boot`, `dtbo`, `recovery`, `vbmeta`, `vbmeta_system` and `vbmeta_vendor`.
- Also back up `persist`, `modemst1`, `modemst2`, `fsg`, `fsc`, both `oplusstanvbk` partitions, `frp` and `devinfo`. Record partition names/sizes and verify each file's SHA-256. Read them through trusted recovery or rooted Android before flashing.
- Keep backups private. Restoring old FRP/EFS images during a routine installation can damage account pairing or radio state.

Complete these backups before proceeding. Partition backups and personal-data
exports protect different parts of the installation. Keep both.

## FRP and accounts

Confirm that you know the current screen lock and can sign into the Google account.
Save working two-factor recovery codes. Before a clean installation, remove Google
accounts and the screen lock through Android Settings.

A recovery wipe can trigger Factory Reset Protection and request the previous
credentials. Resolve account access before wiping. Recovery provides no FRP bypass.

## First installation

1. Download the [ROM ZIP](https://github.com/wjdob/lineageos-realmegt2pro/releases/download/lineage-24.0-rmx3301-native29-20261222/lineage-24.0-RMX3301-native29.zip) and [recovery support ZIP](https://github.com/wjdob/lineageos-realmegt2pro/releases/download/lineage-24.0-rmx3301-native29-20261222/recovery-support-RMX3301-native29.zip).
   Compare both files with [SHA256SUMS](SHA256SUMS). Extract the support ZIP and compare the seven image hashes with `support_images` in [release.json](release.json). The ZIP already includes `recovery.img`.
2. Authorize USB debugging in Android, then check the phone and slot.

   ```sh
   adb shell getprop ro.product.model
   adb shell getprop ro.boot.prjname
   adb reboot bootloader
   fastboot devices
   fastboot getvar current-slot
   fastboot getvar is-userspace
   ```

   Expect RMX3301 / 21631. Use normal bootloader fastboot with `is-userspace: no`.
   Connect only the intended phone.
3. Flash all seven matching support images to the **current slot**. This example
   uses A. If the current slot is B, replace **every `_a` with `_b`**.

   ```sh
   fastboot flash boot_a boot.img
   fastboot flash vendor_boot_a vendor_boot.img
   fastboot flash dtbo_a dtbo.img
   fastboot flash vbmeta_a vbmeta.img
   fastboot flash vbmeta_system_a vbmeta_system.img
   fastboot flash vbmeta_vendor_a vbmeta_vendor.img
   fastboot flash recovery_a recovery.img
   fastboot reboot recovery
   ```

   Stop if a write fails. Keep the images from one release together.
4. In Lineage Recovery, choose **Factory reset > Format data** once. This erases
   apps and internal storage. Then choose **Apply update > Apply from ADB**.

   ```sh
   adb sideload lineage-24.0-RMX3301-native29.zip
   ```

   Leave system unmounted before a ROM sideload. If recovery reports mapped logical
   partitions, reboot recovery and retry without mounting. Wait for recovery's
   success message. The PC progress stopping near 47% can be normal.
5. If adding Google apps, choose **Yes** when asked to reboot recovery for additional
   packages. In the new recovery, sideload the matching
   [MindTheGapps Android 17 ARM64 package](https://github.com/MindTheGapps/17.0.0-arm64/releases/tag/MindTheGapps-17.0.0-arm64-20261022_132445)
   before the first Android boot. Verify its publisher's checksum before accepting
   the different-signature prompt. See the [LineageOS Google-apps guide](https://wiki.lineageos.org/gapps/).
6. Boot Android and finish setup. Let the background update finish before returning to recovery.

The ROM updates 13 OS partitions. It leaves bootloader firmware, radio firmware and GNSS NV configuration in place.

## Updates and app data

1. Back up your data. Download the [ROM ZIP](https://github.com/wjdob/lineageos-realmegt2pro/releases/download/lineage-24.0-rmx3301-native29-20261222/lineage-24.0-RMX3301-native29.zip) and compare its SHA-256 with [SHA256SUMS](SHA256SUMS).
2. Open **Settings > System > Updater > Local update** and select `lineage-24.0-RMX3301-native29.zip`. Install the update. Leave data intact.
3. Wait for the reboot prompt. Finalizing can stay at 0% for several minutes while Android backs up optional apps. Reboot and let Android finish merging the update before using recovery.

The tested phone went from Native28 to the first Native29 build, then to this revision. It kept Google apps, Camera alpha9 and Photos alpha9. If your phone already runs `RMX3301.1797970603.a806750bc112`, you have this release.

Direct updates from Native28, Native25 or Android 16 still need testing, as do updates with alpha6 installed. See [issue #5](https://github.com/wjdob/lineageos-realmegt2pro/issues/5).

Keep a matching OS and data backup for rollback. A downgrade can require a wipe. Adding Google apps to a Google-free setup requires a clean install.

## Optional Realme apps

[Match Camera and Photos to your installed ROM](releases/README.md#camera-and-photos) · [Clock](#clock)

Use the ZIPs ending in `-native29.zip` with Native29 and its matching recovery. They include the [recovery identity fix](https://github.com/wjdob/lineageos-realmegt2pro/issues/26) from alpha9 R2. The earlier ZIPs check for Native28. Keep any alpha9 app you already have. The new installer ZIPs passed offline checks. A fresh install on a phone still needs testing.

If recovery reports an identity error, restart into standard recovery and leave the boot properties unchanged. For a fresh install, try the [read-only check](#app-checks-and-removal) for your app first. Continue only if it passes.

| Already on Native29 | Download |
| --- | --- |
| Neither Realme app | [Camera](https://github.com/wjdob/lineageos-realmegt2pro/releases/download/lineage-24.0-rmx3301-native29-20261222/realme-camera-24.0-alpha9-api37-install-native29.zip), [Photos](https://github.com/wjdob/lineageos-realmegt2pro/releases/download/lineage-24.0-rmx3301-native29-20261222/realme-photos-24.0-alpha9-api37-install-native29.zip) or both, one ZIP at a time |
| Only Camera alpha6 | [Camera upgrade](https://github.com/wjdob/lineageos-realmegt2pro/releases/download/lineage-24.0-rmx3301-native29-20261222/realme-camera-24.0-alpha9-api37-install-native29.zip) |
| Only Photos alpha6 | [Photos upgrade](https://github.com/wjdob/lineageos-realmegt2pro/releases/download/lineage-24.0-rmx3301-native29-20261222/realme-photos-24.0-alpha9-api37-install-native29.zip) |
| Both alpha6 apps | [Camera + Photos upgrade](https://github.com/wjdob/lineageos-realmegt2pro/releases/download/lineage-24.0-rmx3301-native29-20261222/realme-camera-photos-24.0-alpha6-to-alpha9-api37-native29.zip) only |
| One alpha9 app | Add the other app with its standalone ZIP if wanted |
| Both alpha9 apps | Up to date |

Camera and Photos share files. Upgrade an existing alpha6 app before adding a second app. For any other version or an unknown combination, stop and [ask for help](https://github.com/wjdob/lineageos-realmegt2pro/issues/new/choose).

1. [Back up first](#backups-and-bootloader). Let Android finish any OTA merge. Compare each ZIP’s SHA-256 with [SHA256SUMS-alpha9-native29](https://github.com/wjdob/lineageos-realmegt2pro/releases/download/lineage-24.0-rmx3301-native29-20261222/SHA256SUMS-alpha9-native29).
2. Reboot to Native29 recovery. Leave system unmounted and keep your data. Choose **Apply update > Apply from ADB**.
3. Run `adb sideload filename.zip` with your chosen ZIP. Wait for recovery to report success. If asked about additional packages, choose **No**. For a second ZIP, select **Apply from ADB** again and repeat this step.
4. Choose **Reboot system now**. Open the app you installed. In Camera, select **Night** and switch to the front camera to check the preview.

If verification or installation fails, stop and save the recovery log. Leave recovery open if it reports an incomplete rollback.

### App checks and removal

Use the same sideload steps. A check verifies the requirements for a fresh install or checks an existing alpha9 installation. Each remover targets one alpha9 app and keeps files the other app needs. Back up app data before removal.

| App | Read-only check | Remove |
| --- | --- | --- |
| Camera | [Check Camera](https://github.com/wjdob/lineageos-realmegt2pro/releases/download/lineage-24.0-rmx3301-native29-20261222/realme-camera-24.0-alpha9-api37-check-native29.zip) | [Remove Camera](https://github.com/wjdob/lineageos-realmegt2pro/releases/download/lineage-24.0-rmx3301-native29-20261222/realme-camera-24.0-alpha9-api37-remove-native29.zip) |
| Photos | [Check Photos](https://github.com/wjdob/lineageos-realmegt2pro/releases/download/lineage-24.0-rmx3301-native29-20261222/realme-photos-24.0-alpha9-api37-check-native29.zip) | [Remove Photos](https://github.com/wjdob/lineageos-realmegt2pro/releases/download/lineage-24.0-rmx3301-native29-20261222/realme-photos-24.0-alpha9-api37-remove-native29.zip) |

### Clock

[Clock alpha5](https://github.com/wjdob/lineageos-realmegt2pro/releases/download/lineage-24.0-rmx3301-native25-20261107/realme-clock-15.10.13-alpha5-api36-api37.apk) installs as a normal APK. Allow notifications for alarm controls. Full-screen alarms worked on Native25 with **Display over other apps** enabled. Alarms on Native29 still need testing.

## Returning to stock

Use complete stock firmware matching the phone and region, or your own verified
stock backup. Restore matching `super` and the seven slot support images using
the appropriate bootloader-fastboot/fastbootd instructions for that backup format.
A data wipe through stock recovery may be required.

Keep the bootloader unlocked. Preserve bootloader/TEE firmware, calibration, EFS,
FRP and unlock state. Avoid restoring protected-state images during a routine
return. Switching slots after a completed OTA does not restore stock firmware.
A Native29-to-stock return has not been tested.
