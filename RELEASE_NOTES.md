# Android 17 beta · 30 December 2026

[LineageOS 24.0 for Realme GT2 Pro](https://github.com/wjdob/lineageos-realmegt2pro/releases/tag/lineage-24.0-20261230-ferrari) · Native30 · `RMX3301.1798657998.4ec03b59e3fe`

## Changes since Native29

- Double tap to wake worked on the test phone with the screen off and the phone lying flat.
- Full and 16:9 selfies now match the centre of the preview with Camera and Photos alpha10.
- Watermark settings open again. General watermarks appear on saved photos.
- Native30 also changes adaptive brightness, the 216AC boot state report and how Local update handles an interrupted app restore. [Details](CHANGES.md#native30-since-native29)

## Updating

[Back up and use Local update](INSTALL.md#updates-and-app-data) with `lineage-24.0-20261230-UNOFFICIAL-ferrari.zip`. The update from Native29 r2 kept apps, media, the Google session and both alpha9 apps. PIN, fingerprint unlock and video playback with sound worked afterward.

## Optional apps

Wait for the ROM update to finish. If both alpha9 apps are installed, use the [paired upgrade](https://github.com/wjdob/lineageos-realmegt2pro/releases/download/lineage-24.0-20261230-ferrari/realme-camera-photos-24.0-alpha9-to-alpha10-20261230.zip). For one app or a fresh install, follow the [alpha10 guide](INSTALL.md#optional-realme-apps).

The paired upgrade kept Camera and Photos settings. Front Night, Lens, the latest photo thumbnail and Markup → Save copy worked. Fresh installs, individual upgrades and removal still need phone tests.

## Known issues

- On project 216AC, [fingerprint enrolment](https://github.com/wjdob/lineageos-realmegt2pro/issues/29), [a freeze on wake](https://github.com/wjdob/lineageos-realmegt2pro/issues/31), [double tap](https://github.com/wjdob/lineageos-realmegt2pro/issues/33) and [abrupt brightness changes](https://github.com/wjdob/lineageos-realmegt2pro/issues/34) still need confirmation. The test phone uses 21631.
- [Custom watermark frames](https://github.com/wjdob/lineageos-realmegt2pro/issues/35) can disappear on save. Use General for now.
- Dim photos can still look purple in Photo mode. Try Night at 1×. A crash when taking a 0.6× Night photo has been reported.
- A [white frame in the selfie preview](https://github.com/wjdob/lineageos-realmegt2pro/issues/30) and [speaker switching in Wire](https://github.com/wjdob/lineageos-realmegt2pro/issues/36) remain under investigation. Photo locking needs Realme’s privacy service.

## Security

This is a userdebug build with standard boot and recovery images. Recovery requires manual ADB activation. SELinux is enforcing globally with nine permissive domains. The AVB metadata uses a test key and disables verification and hash trees. **Keep the bootloader unlocked.**

Android security patch level is 2026-10-01. Vendor security patch level is 2025-05-01. Play Integrity, banking apps and DRM may vary.

[Install or update](INSTALL.md) · [Changes and credits](CHANGES.md) · [Sources](SOURCES.md) · [Report an issue](https://github.com/wjdob/lineageos-realmegt2pro/issues/new/choose)
