# Android 17 beta · 31 December 2026

[LineageOS 24.0 for Realme GT2 Pro](https://github.com/wjdob/lineageos-realmegt2pro/releases/tag/lineage-24.0-20261231-ferrari) · Native31 r2 · `RMX3301.1798755896.d9033ad6f049`

## Changes since Native30

- Custom watermark frames now appear in the preview and saved photo on 21631. [#37](https://github.com/wjdob/lineageos-realmegt2pro/issues/37)
- On 216AC, adaptive brightness now uses the same backlight setting as 21631. Please report how it looks in [#34](https://github.com/wjdob/lineageos-realmegt2pro/issues/34).

## Updating

[Back up and use Local update](INSTALL.md#updates-and-app-data) with `lineage-24.0-20261231-UNOFFICIAL-ferrari.zip`. The update from Native30 kept apps, media, the Google session and both alpha10 apps. PIN, fingerprint unlock and video playback with sound worked afterward.

On a [clean Native30 install on 216AC](https://github.com/wjdob/lineageos-realmegt2pro/issues/29#issuecomment-8266083943), the owner confirmed first-time fingerprint setup, adding another fingerprint, unlock, double tap to wake and opening Watermark settings.

## Optional apps

Wait for the ROM update to finish. If both alpha9 apps are installed, use the [paired upgrade](https://github.com/wjdob/lineageos-realmegt2pro/releases/download/lineage-24.0-20261231-ferrari/realme-camera-photos-24.0-alpha9-to-alpha10-20261231.zip). For one app or a fresh install, follow the [alpha10 guide](INSTALL.md#optional-realme-apps).

Already using alpha10? Keep it. Full and 16:9 selfies, Markup and Custom watermarks passed after the update on 21631. Fresh app installs and removals still need testing on this build.

## Known issues

- The 216AC owner reported [abrupt brightness changes on Native30](https://github.com/wjdob/lineageos-realmegt2pro/issues/34). A [freeze on wake](https://github.com/wjdob/lineageos-realmegt2pro/issues/31) reported on Native29 r2 remains unexplained.
- Dim photos can still look purple in Photo mode. Try Night at 1×. A crash when taking a 0.6× Night photo has been reported.
- A [white frame in the selfie preview](https://github.com/wjdob/lineageos-realmegt2pro/issues/30) persists on 216AC. [Optional Camera check](CONTRIBUTING.md#if-a-white-frame-appears-in-the-selfie-preview)
- [Speaker switching in Wire](https://github.com/wjdob/lineageos-realmegt2pro/issues/36) was reported on Native29 r2. A Native30 result is pending. Photo locking needs Realme’s privacy service.

## Security

This is a userdebug build with standard boot and recovery images. Recovery requires manual ADB activation. SELinux is enforcing globally with nine permissive domains. The AVB metadata uses a test key and disables verification and hash trees. **Keep the bootloader unlocked.**

Android security patch level is 2026-10-01. Vendor security patch level is 2025-05-01. Play Integrity, banking apps and DRM may vary.

[Install or update](INSTALL.md) · [Changes and credits](CHANGES.md) · [Sources](SOURCES.md) · [Report an issue](https://github.com/wjdob/lineageos-realmegt2pro/issues/new/choose)
