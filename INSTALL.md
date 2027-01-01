# Install or update LineageOS 24.0

This guide covers the **31 December 2026 Android 17 beta** (Native31 r2). [Find the guide for another build](releases/README.md).

- [First install](#first-installation) erases apps and internal storage. Read the backup and account steps first.
- [Update an existing installation](#updates-and-app-data) with the ROM ZIP. The [test phone](RELEASE_NOTES.md#updating) kept its data when updating from Native30.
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

1. Download the [ROM ZIP](https://github.com/wjdob/lineageos-realmegt2pro/releases/download/lineage-24.0-20261231-ferrari/lineage-24.0-20261231-UNOFFICIAL-ferrari.zip) and [recovery support ZIP](https://github.com/wjdob/lineageos-realmegt2pro/releases/download/lineage-24.0-20261231-ferrari/recovery-support-24.0-20261231-ferrari.zip).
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

   The test phone reports RMX3301 / 21631. If you have 216AC, review the [known issues](RELEASE_NOTES.md#known-issues) first. Use normal bootloader fastboot with `is-userspace: no`.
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
   adb sideload lineage-24.0-20261231-UNOFFICIAL-ferrari.zip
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

1. Back up your data. Download the [ROM ZIP](https://github.com/wjdob/lineageos-realmegt2pro/releases/download/lineage-24.0-20261231-ferrari/lineage-24.0-20261231-UNOFFICIAL-ferrari.zip) and compare its hash with [SHA256SUMS](SHA256SUMS).
2. Open **Settings > System > Updater > Local update** and select `lineage-24.0-20261231-UNOFFICIAL-ferrari.zip`. Install the update. Leave data intact.
3. Wait for the reboot prompt. Finalizing can stay at 0% for several minutes while Android backs up optional apps. Reboot and let Android finish merging the update before using recovery.

On the test phone, the update from Native30 kept apps, media, the Google session and Camera and Photos alpha10. If your build number is `RMX3301.1798755896.d9033ad6f049`, you already have Native31 r2.

Other starting versions and app combinations still need [testing](https://github.com/wjdob/lineageos-realmegt2pro/issues/5). If the update fails, save the error before restarting. Check that the old build and both apps still work.

Keep a matching OS and data backup for rollback. A downgrade can require a wipe. Adding Google apps to a Google-free setup requires a clean install.

## Optional Realme apps

[Match Camera and Photos to your installed ROM](releases/README.md#camera-and-photos) · [Clock](#clock)

Use the 31 December ZIPs with Native31 r2 and its recovery. The [paired upgrade](https://github.com/wjdob/lineageos-realmegt2pro/releases/download/lineage-24.0-20261231-ferrari/realme-camera-photos-24.0-alpha9-to-alpha10-20261231.zip) is for phones with **both** alpha9 apps. The single-app ZIPs are for fresh installs and phones with one matching app.

If recovery reports an identity error, restart into standard recovery and leave the boot properties unchanged. For a fresh install, try the [read-only check](#app-checks-and-removal) for your app first. Continue only if it passes.

| Installed on Native31 r2 | What to sideload |
| --- | --- |
| Neither app | [Camera](https://github.com/wjdob/lineageos-realmegt2pro/releases/download/lineage-24.0-20261231-ferrari/realme-camera-24.0-alpha10-20261231-install.zip) or [Photos](https://github.com/wjdob/lineageos-realmegt2pro/releases/download/lineage-24.0-20261231-ferrari/realme-photos-24.0-alpha10-20261231-install.zip), or both separately |
| Only Camera alpha9 | [Camera alpha10](https://github.com/wjdob/lineageos-realmegt2pro/releases/download/lineage-24.0-20261231-ferrari/realme-camera-24.0-alpha10-20261231-install.zip) |
| Only Photos alpha9 | [Photos alpha10](https://github.com/wjdob/lineageos-realmegt2pro/releases/download/lineage-24.0-20261231-ferrari/realme-photos-24.0-alpha10-20261231-install.zip) |
| Both alpha9 apps | [Paired alpha9 to alpha10 upgrade](https://github.com/wjdob/lineageos-realmegt2pro/releases/download/lineage-24.0-20261231-ferrari/realme-camera-photos-24.0-alpha9-to-alpha10-20261231.zip) once |
| One alpha10 app | Keep it. Use the other app’s install ZIP if you want both. |
| Both alpha10 apps | No action needed |

Camera and Photos share files. If you have just one alpha9 app, upgrade it before adding the other. For alpha6, mixed or unknown versions, [ask for help](https://github.com/wjdob/lineageos-realmegt2pro/issues/new/choose) before installing.

1. [Back up first](#backups-and-bootloader). Let Android finish merging the ROM update. Check your ZIP against [the app checksums](SHA256SUMS-alpha10-20261231).
2. Reboot to Native31 r2 recovery. Leave system unmounted and keep your data. Choose **Apply update > Apply from ADB**.
3. Run `adb sideload filename.zip` with your chosen ZIP. Wait for recovery to report success. If asked about additional packages, choose **No**. For a second ZIP, select **Apply from ADB** again and repeat this step.
4. Choose **Reboot system now**. Open the app you installed. In Camera, select **Night** and switch to the front camera to check the preview.

If verification or installation fails, stop and save the recovery log. Leave recovery open if it reports an incomplete rollback.

### App checks and removal

Use the same sideload steps. A check verifies the requirements for a fresh install or checks an existing alpha10 installation. Each remover targets one alpha10 app and keeps files the other app needs. Back up app data before removal.

| App | Read-only check | Remove |
| --- | --- | --- |
| Camera | [Check Camera](https://github.com/wjdob/lineageos-realmegt2pro/releases/download/lineage-24.0-20261231-ferrari/realme-camera-24.0-alpha10-20261231-check.zip) | [Remove Camera](https://github.com/wjdob/lineageos-realmegt2pro/releases/download/lineage-24.0-20261231-ferrari/realme-camera-24.0-alpha10-20261231-remove.zip) |
| Photos | [Check Photos](https://github.com/wjdob/lineageos-realmegt2pro/releases/download/lineage-24.0-20261231-ferrari/realme-photos-24.0-alpha10-20261231-check.zip) | [Remove Photos](https://github.com/wjdob/lineageos-realmegt2pro/releases/download/lineage-24.0-20261231-ferrari/realme-photos-24.0-alpha10-20261231-remove.zip) |

### Clock

[Clock alpha5](https://github.com/wjdob/lineageos-realmegt2pro/releases/download/lineage-24.0-rmx3301-native25-20261107/realme-clock-15.10.13-alpha5-api36-api37.apk) installs as a normal APK. Allow notifications for alarm controls. Full-screen alarms worked on Native25 with **Display over other apps** enabled. Alarms on this build still need testing.

## Returning to stock

Use complete stock firmware matching the phone and region, or your own verified
stock backup. Restore matching `super` and the seven slot support images using
the appropriate bootloader-fastboot/fastbootd instructions for that backup format.
A data wipe through stock recovery may be required.

Keep the bootloader unlocked. Preserve bootloader/TEE firmware, calibration, EFS,
FRP and unlock state. Avoid restoring protected-state images during a routine
return. Switching slots after a completed OTA does not restore stock firmware.
Returning to stock from this build remains untested.
