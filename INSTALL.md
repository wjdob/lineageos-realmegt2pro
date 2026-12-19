# Install and update Native28

Tested on an RMX3300 Chinese-market handset converted to RMX3301 TW .1410
firmware, project 21631. The RMX3301 checks below refer to the installed firmware
identity. Use matching firmware and partition layouts when selecting packages. Read the [release limits](RELEASE_NOTES.md).
I tested [Local update from Native27](#updates-and-app-data). A clean install and a direct upgrade from Native25 or Android 16 still need testing.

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

1. Download `lineage-24.0-RMX3301-native28.zip` and
   `recovery-support-RMX3301-native28.zip` from [Native28](https://github.com/wjdob/lineageos-realmegt2pro/releases/tag/lineage-24.0-rmx3301-native28-20261219).
   Verify `SHA256SUMS`, extract the support ZIP and compare the seven image hashes with `support_images` in `release.json`. The ZIP already includes `recovery.img`.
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
   adb sideload lineage-24.0-RMX3301-native28.zip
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

1. Back up your data. Download [Native28](https://github.com/wjdob/lineageos-realmegt2pro/releases/tag/lineage-24.0-rmx3301-native28-20261219) and compare the ROM ZIP's SHA-256 with `SHA256SUMS`.
2. Open **Settings > System > Updater > Local update** and select `lineage-24.0-RMX3301-native28.zip`. Install the update. Leave data intact.
3. Wait for the reboot prompt. Finalizing took about 11 minutes on my phone, mostly at 0%. Reboot and let Android finish merging the update before using recovery.

I updated from Native27 and kept my Google session, Camera alpha7 and Photos alpha8. I haven't tested this update from Native25 with the public alpha6 packages. If you rely on those apps, wait for that check. See [issue #5](https://github.com/wjdob/lineageos-realmegt2pro/issues/5).

Keep a matching OS and data backup for rollback. A downgrade can require a wipe. Adding Google apps to a Google-free setup requires a clean install.

## Optional Realme apps

Camera and Photos are separate from the ROM. The [Native25 packages](https://github.com/wjdob/lineageos-realmegt2pro/releases/tag/lineage-24.0-rmx3301-native25-20261107) and [their instructions](https://github.com/wjdob/lineageos-realmegt2pro/blob/36b7b78fde107a29f65bb6e512ef15a16592b855/INSTALL.md) are for that release. If the installer stops at a recovery identity check, leave the check in place and [report the error](https://github.com/wjdob/lineageos-realmegt2pro/issues/26).

[Clock alpha5](https://github.com/wjdob/lineageos-realmegt2pro/releases/download/lineage-24.0-rmx3301-native25-20261107/realme-clock-15.10.13-alpha5-api36-api37.apk) installs as a normal APK. Allow notifications for alarm controls. On Native25 I also enabled **Display over other apps** for full-screen alarms. I haven't retested alarms on Native28.

## Returning to stock

Use complete stock firmware matching the phone and region, or your own verified
stock backup. Restore matching `super` and the seven slot support images using
the appropriate bootloader-fastboot/fastbootd instructions for that backup format.
A data wipe through stock recovery may be required.

Keep the bootloader unlocked. Preserve bootloader/TEE firmware, calibration, EFS,
FRP and unlock state. Avoid restoring protected-state images during a routine
return. Switching slots after a completed OTA does not restore stock firmware.
A Native28-to-stock return has not been tested.
