# LineageOS 24.0 for Realme GT2 Pro

**Android 17 · Beta · 30 December 2026**

[Download the ROM and recovery](https://github.com/wjdob/lineageos-realmegt2pro/releases/tag/lineage-24.0-20261230-ferrari) · [Install or update](INSTALL.md) · [Release notes](RELEASE_NOTES.md) · [Kernel source](https://github.com/wjdob/lineageos-realmegt2pro/releases/download/lineage-24.0-20261230-ferrari/kernel-source-24.0-20261230-ferrari.tar.gz)

This unofficial LineageOS port brings Android 17 to the Realme GT2 Pro (`ferrari`). You can use the built-in apps or add [Realme Camera, Photos and Clock](INSTALL.md#optional-realme-apps). Google apps are optional too.

Double tap to wake works on both tested phones. Camera and Photos alpha10 fix off-centre selfies in Full and 16:9 and let you open Watermark settings. [All changes](CHANGES.md#native30-since-native29)

[Android 16 and earlier Android 17 releases](releases/README.md) · [Match apps to your ROM](releases/README.md#camera-and-photos)

## Quick start

| Starting point | What to do |
| --- | --- |
| First install | [Back up your phone](INSTALL.md#backups-and-bootloader), check [FRP](INSTALL.md#frp-and-accounts) and follow the [installation steps](INSTALL.md#first-installation). **Formatting data erases internal storage.** |
| Updating from Native29 | Back up first, then use [Local update](INSTALL.md#updates-and-app-data). Once the update finishes, follow the [alpha10 guide](INSTALL.md#optional-realme-apps). |
| Already on Native30 | Check for build `RMX3301.1798657998.4ec03b59e3fe`. If you already have alpha10, keep it. |

**Keep the bootloader unlocked.** Relocking with custom or mismatched images can brick the phone. Read the [security notes](RELEASE_NOTES.md#security) before installing.

## Device and firmware

| Item | Version |
| --- | --- |
| Release | Native30, API 37 |
| Kernel | Linux 5.10.246 |
| Android / vendor security patch | 2026-10-01 / 2025-05-01 |
| Development handset | RMX3300, Chinese-market model |
| Firmware baseline | RMX3301, project 21631, TW `RMX3301_15.0.0.1410(EX01)` |

The test phone shipped as an RMX3300 and later ran Taiwanese RMX3301 firmware. Other regions may work. A [clean install on 216AC](https://github.com/wjdob/lineageos-realmegt2pro/issues/29#issuecomment-8266083943) also passed fingerprint setup and unlock. See [known issues](RELEASE_NOTES.md#known-issues).

## Sources and support

This port builds on LineageOS, AOSP and [pjgowtham's device work](https://github.com/pjgowtham). See [what changed](CHANGES.md) or [browse the source and build instructions](SOURCES.md).

Use the [issue forms](https://github.com/wjdob/lineageos-realmegt2pro/issues/new/choose) to report a problem.
For a problem in one third-party app, choose **Third-party app compatibility**. See [how to compare apps](CONTRIBUTING.md#if-one-app-is-affected).

## Returning to stock

Use matching stock firmware or your own verified stock backup. A data wipe may
be needed. Keep the bootloader unlocked and preserve calibration, EFS and FRP.
See [return instructions and limits](INSTALL.md#returning-to-stock).
