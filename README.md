# LineageOS 24.0 for Realme GT2 Pro

**Android 17 · Beta · 22 December 2026**

[Download the ROM and recovery](https://github.com/wjdob/lineageos-realmegt2pro/releases/tag/lineage-24.0-rmx3301-native29-20261222) · [Install or update](INSTALL.md) · [Release notes](RELEASE_NOTES.md) · [Kernel source](https://github.com/wjdob/lineageos-realmegt2pro/releases/download/lineage-24.0-rmx3301-native29-20261222/kernel-source-RMX3301-native29.tar.gz)

This unofficial LineageOS port brings Android 17 to the Realme GT2 Pro (`ferrari`). You can use the built-in apps or add [Realme Camera, Photos and Clock](INSTALL.md#optional-realme-apps). Google apps are optional too.

This build fixes the brief white flash during fingerprint unlock, the white square in retouched selfies and a backup error during updates. [All changes](CHANGES.md#native29-since-native28)

[Android 16 and earlier Android 17 releases](releases/README.md) · [Match apps to your ROM](releases/README.md#camera-and-photos)

## Quick start

| Starting point | What to do |
| --- | --- |
| First install | [Back up your phone](INSTALL.md#backups-and-bootloader), check [FRP](INSTALL.md#frp-and-accounts) and follow the [installation steps](INSTALL.md#first-installation). **Formatting data erases internal storage.** |
| Updating from Native28 | Back up first. Select the ROM ZIP in [Local update](INSTALL.md#updates-and-app-data). The [test phone](RELEASE_NOTES.md#updating) updated through an intermediate build. |
| Already on Native29 r2 | You're up to date if the build number is `RMX3301.1797970603.a806750bc112`. Keep any installed alpha9 apps. |

**Keep the bootloader unlocked.** Relocking with custom or mismatched images can brick the phone. Read the [security notes](RELEASE_NOTES.md#security) before installing.

## Device and firmware

| Item | Version |
| --- | --- |
| Release | Native29 r2, API 37 |
| Kernel | Linux 5.10.246 |
| Android / vendor security patch | 2026-10-01 / 2025-05-01 |
| Development handset | RMX3300, Chinese-market model |
| Firmware baseline | RMX3301, project 21631, TW `RMX3301_15.0.0.1410(EX01)` |

The downloads use the firmware name (RMX3301). The test phone shipped as an RMX3300 and was later converted to Taiwanese firmware. Other regions may work. Check your firmware and partition layout before flashing.

## Sources and support

This port builds on LineageOS, AOSP and [pjgowtham's device work](https://github.com/pjgowtham). See [what changed](CHANGES.md) or [browse the source and build instructions](SOURCES.md).

Use the [issue forms](https://github.com/wjdob/lineageos-realmegt2pro/issues/new/choose) to report a problem.
For a problem in one third-party app, choose **Third-party app compatibility**. See [how to compare apps](CONTRIBUTING.md#if-one-app-is-affected).

## Returning to stock

Use matching stock firmware or your own verified stock backup. A data wipe may
be needed. Keep the bootloader unlocked and preserve calibration, EFS and FRP.
See [return instructions and limits](INSTALL.md#returning-to-stock).
