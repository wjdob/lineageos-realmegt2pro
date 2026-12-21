# Native28 beta

Unofficial LineageOS 24.0 / Android 17 for Realme GT2 Pro. Tested with a no-wipe update from Native27 on a Chinese-market RMX3300 running RMX3301 TW .1410 firmware.

## What changed since Native25

- The **VoLTE** fix sets the Oplus modem property early enough for Android to find the Qualcomm IMS apps when the bootloader reports support. Thanks to the [China Unicom report](https://github.com/wjdob/lineageos-realmegt2pro/issues/25) for pointing out the property.
- The kernel now rechecks **USB-C** connections after rapid reconnects. A powered AUX splitter worked on a repeat test. Intermittent failures need more testing.
- The ROM includes the stock **camera** image scaler and skin mask. Rear Night photos and ordinary shots with the low-light countdown had normal colours on Native26c and Native27. The same rear camera checks are pending on Native28.

## Native28 test results

- IMS registered before the first unlock on Freedom Mobile in Canada. Incoming and outgoing calls stayed on LTE with audio both ways. The existing VoLTE override was on. Carrier settings stayed unchanged.
- The [Jio reporter](https://github.com/wjdob/lineageos-realmegt2pro/issues/27) confirmed IMS registration on Native28.
- PIN, fingerprint, apps, media, Play Store sign-in, video with sound and a screen-off notification all worked.
- Google apps, Camera alpha7 and Photos alpha8 survived the update together. All 38 checked app settings matched.

## Optional Camera and Photos alpha9

[Alpha9 R2](INSTALL.md#optional-realme-apps) addresses the [recovery identity error](https://github.com/wjdob/lineageos-realmegt2pro/issues/26) on phones that report an unlocked bootloader through the orange boot state alone. The installer passed offline tests. Confirmation on an affected phone is pending. The ROM, recovery and installed alpha9 apps are unchanged.

On Native28, upgrading Camera alpha7 and Photos alpha8 to alpha9 kept all 38 checked settings. Front Night worked after repeated switches and reopening Camera. A selfie saved and opened with normal colours. Rear Photo, the newest thumbnail and Markup **Save copy** also worked.

Fresh installs, upgrades from public alpha6, removal and rollback have only been tested offline. The **Open Photo** fallback still needs a phone test.

## Known issues and test limits

- Outgoing calls after a clean install on [China Unicom](https://github.com/wjdob/lineageos-realmegt2pro/issues/25) still need confirmation. Jio calls, dual SIM calling, roaming and fallback remain unverified.
- Clean installs, direct updates from Native25 or Android 16, downgrades and [other app combinations](https://github.com/wjdob/lineageos-realmegt2pro/issues/5) remain untested.
- Setting **Skin texture** to **0** avoided a white square around faces with screen flash on or off.
- Realme Photos needs the OEM privacy service for photo locking. Some share targets show duplicate or missing names.
- Peak SuperVOOC power, NFC and outdoor L5 reception remain unverified on this build. The ROM preserves existing GNSS settings. It doesn't apply the [L5 patch](https://github.com/wjdob/lineageos-realmegt2pro/issues/17).

## Security

This is a userdebug build with standard boot and recovery images. Recovery requires manual ADB activation. SELinux is enforcing globally with nine permissive domains. The AVB metadata uses a test key and disables verification and hash trees. **Keep the bootloader unlocked.**

Android security patch level is 2026-10-01. Vendor security patch level is 2025-05-01. Play Integrity, banking apps and DRM may vary.

[Install or update](INSTALL.md) · [Changes and credits](CHANGES.md) · [Sources](SOURCES.md) · [Report an issue](https://github.com/wjdob/lineageos-realmegt2pro/issues/new/choose)
