# Native28 beta

I updated my Realme GT2 Pro from Native27 without wiping data. It's an RMX3300 running RMX3301 TW .1410 firmware.

## What changed since Native25

- **VoLTE**. The ROM now sets the Oplus modem property early enough for Android to find the Qualcomm IMS apps when the bootloader reports support. Thanks to the [China Unicom report](https://github.com/wjdob/lineageos-realmegt2pro/issues/25) for pointing out the property.
- **USB-C**. I changed how the kernel handles connectors that disconnect and reconnect in quick succession. My powered AUX splitter worked on a repeat test. I still need more reconnect tests.
- **Camera**. I added the stock image scaler and skin mask. Rear Night photos and ordinary shots with the low-light countdown had normal colours on Native26c and Native27. I haven't repeated those tests on Native28.

## What I tested on Native28

- IMS registered before the first unlock on Freedom Mobile in Canada. Incoming and outgoing calls stayed on LTE with audio both ways. My existing VoLTE override was already on. I left carrier settings unchanged.
- PIN, fingerprint, apps, media, Play Store sign-in, video with sound and a screen-off notification all worked.
- Google apps, Camera alpha7 and Photos alpha8 survived the update together. All 38 Camera and Photos settings I compared matched.

## Known issues and test limits

- I'm waiting for results on [China Unicom](https://github.com/wjdob/lineageos-realmegt2pro/issues/25) and [Jio](https://github.com/wjdob/lineageos-realmegt2pro/issues/27). Dual SIM, roaming and fallback still need testing.
- I haven't tested a clean install, a direct update from Native25 or Android 16, a downgrade, or [each app combination](https://github.com/wjdob/lineageos-realmegt2pro/issues/5). Native28 contains the ROM only. The [older app downloads](https://github.com/wjdob/lineageos-realmegt2pro/releases/tag/lineage-24.0-rmx3301-native25-20261107) stay with Native25. The [Camera installer check](https://github.com/wjdob/lineageos-realmegt2pro/issues/26) is still open.
- In Realme Camera, front Night can freeze the preview. I use ordinary Photo for selfies. Setting **Skin texture** to **0** avoided a white square around faces with screen flash on or off.
- Realme Photos needs the OEM privacy service for photo locking. Some share targets show duplicate or missing names.
- Peak SuperVOOC power, NFC and outdoor L5 reception remain unverified on this build. The ROM preserves existing GNSS settings. It doesn't apply the [L5 patch](https://github.com/wjdob/lineageos-realmegt2pro/issues/17).

## Security

This is a userdebug build with standard boot and recovery images. Recovery requires manual ADB activation. SELinux is enforcing globally with nine permissive domains. The AVB metadata uses a test key and disables verification and hash trees. **Keep the bootloader unlocked.**

Android security patch level is 2026-10-01. Vendor security patch level is 2025-05-01. Play Integrity, banking apps and DRM may vary.

[Install or update](INSTALL.md) · [Changes and credits](CHANGES.md) · [Sources](SOURCES.md) · [Report an issue](https://github.com/wjdob/lineageos-realmegt2pro/issues/new/choose)
