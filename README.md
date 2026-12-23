# LineageOS for Realme GT2 Pro

Unofficial **LineageOS 24.0 (Android 17)** port for the Realme GT2 Pro (`ferrari`).

**[Download Native29 beta](https://github.com/wjdob/lineageos-realmegt2pro/releases/tag/lineage-24.0-rmx3301-native29-20261222)** · [Install or update](INSTALL.md) · [Release notes](RELEASE_NOTES.md) · [Kernel source](https://github.com/wjdob/lineageos-realmegt2pro/releases/download/lineage-24.0-rmx3301-native29-20261222/kernel-source-RMX3301-native29.tar.gz)

Native29 fixes the white flash during fingerprint unlock and the white square in retouched selfies. It also corrects how the updater backs up optional apps. [What changed](CHANGES.md#native29-since-native28)

GitHub labels [Android 16 (Package-23b)](https://github.com/wjdob/lineageos-realmegt2pro/tree/lineage-23.2) as Latest. For Android 17, use Native29 above.

## Device and firmware

| Item | Version |
| --- | --- |
| ROM | LineageOS 24.0, Android 17, API 37 |
| Kernel | Linux 5.10.246 |
| Android / vendor security patch | 2026-10-01 / 2025-05-01 |
| Development handset | RMX3300, Chinese-market model |
| Firmware baseline | RMX3301, project 21631, TW `RMX3301_15.0.0.1410(EX01)` |

The downloads use the firmware name (RMX3301). The test phone shipped as an RMX3300 and was later converted to Taiwanese firmware. Other regions may work. Check your firmware and partition layout before flashing.

## Quick start

| Starting point | What to do |
| --- | --- |
| Running Native28 | Back up first. Select the ROM ZIP in [Local update](INSTALL.md#updates-and-app-data). The [tested update path](RELEASE_NOTES.md#updating) included an intermediate build. |
| First install | Read [backups and FRP](INSTALL.md#backups-and-bootloader), then follow the [installation steps](INSTALL.md#first-installation). **Formatting data erases internal storage.** |
| Adding Google apps | On a fresh install, sideload Android 17 ARM64 MindTheGapps before the first Android boot. |
| Adding Realme apps | Choose the [Camera and Photos ZIPs](INSTALL.md#optional-realme-apps) ending in `-native29.zip`. If you already have alpha9, keep it. Clock installs separately. |

**Keep the bootloader unlocked.** Relocking with custom or mismatched images can brick the phone. Read the [security notes](RELEASE_NOTES.md#security) before installing.

## Sources and support

This port builds on LineageOS, AOSP and [pjgowtham's device work](https://github.com/pjgowtham). See [what changed](CHANGES.md) or [browse the source and build instructions](SOURCES.md).

Use the [issue forms](https://github.com/wjdob/lineageos-realmegt2pro/issues/new/choose) to report a problem.
Include the ROM/app versions and steps to reproduce it. See [reporting tips](CONTRIBUTING.md).

## Returning to stock

Use matching stock firmware or your own verified stock backup. A data wipe may
be needed. Keep the bootloader unlocked and preserve calibration, EFS and FRP.
See [return instructions and limits](INSTALL.md#returning-to-stock).
