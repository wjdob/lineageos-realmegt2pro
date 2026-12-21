# LineageOS for Realme GT2 Pro

Unofficial **LineageOS 24.0 (Android 17)** port for the Realme GT2 Pro (`ferrari`).

**[Download Native28 beta](https://github.com/wjdob/lineageos-realmegt2pro/releases/tag/lineage-24.0-rmx3301-native28-20261219)** · [Install or update](INSTALL.md) · [Release notes](RELEASE_NOTES.md) · [Kernel source](https://github.com/wjdob/lineageos-realmegt2pro/releases/download/lineage-24.0-rmx3301-native28-20261219/kernel-source-RMX3301-native28.tar.gz)

Native28 fixes IMS startup and updates USB-C reconnect handling. Incoming and outgoing VoLTE calls worked on Freedom Mobile in Canada. The ROM also includes the stock camera image scaler and skin mask.

[Android 16 downloads and guide](https://github.com/wjdob/lineageos-realmegt2pro/tree/lineage-23.2)

## Device and firmware

| Item | Version |
| --- | --- |
| ROM | LineageOS 24.0, Android 17, API 37 |
| Kernel | Linux 5.10.246 |
| Android / vendor security patch | 2026-10-01 / 2025-05-01 |
| Development handset | RMX3300, Chinese-market model |
| Firmware baseline | RMX3301, project 21631, TW `RMX3301_15.0.0.1410(EX01)` |

The RMX3301 filenames refer to the firmware on the RMX3300 test phone. Other regions may work. Check that your firmware and partition layout match before flashing.

## Quick start

- If you use **Native27**, back up first and use [Local update](INSTALL.md#updates-and-app-data) with the ROM ZIP. The tested upgrade kept apps and data. Direct upgrades from Native25 remain untested.
- For a **first install**, read the [backup and FRP steps](INSTALL.md#backups-and-bootloader). Flash the matching support images, enter recovery, format data and sideload the ROM. **Formatting erases internal storage.**
- For **Google apps**, install Android 17 ARM64 MindTheGapps in recovery before the first Android boot.
- [**Realme Camera and Photos alpha9 R2**](INSTALL.md#optional-realme-apps) include the front Night fix and a revised installer for the recovery identity error. Existing alpha9 users can keep their apps. Clock is optional too.

**Keep the bootloader unlocked.** Relocking with custom or mismatched images can brick the phone. Read the [security notes](RELEASE_NOTES.md#security) before installing.

## Sources and support

[Sources and credits](SOURCES.md) lists the device repositories, exact release
versions, kernel source and build instructions. This port builds on
[pjgowtham](https://github.com/pjgowtham)'s work and LineageOS/AOSP.
[Changes](CHANGES.md) identifies upstream contributions and project fixes.

Use the [issue forms](https://github.com/wjdob/lineageos-realmegt2pro/issues/new/choose) to report a problem.
Include the ROM/app versions and steps to reproduce it. See [reporting tips](CONTRIBUTING.md).

## Returning to stock

Use matching stock firmware or your own verified stock backup. A data wipe may
be needed. Keep the bootloader unlocked and preserve calibration, EFS and FRP.
See [return instructions and limits](INSTALL.md#returning-to-stock).
