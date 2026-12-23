# Native29 beta

Unofficial LineageOS 24.0 (Android 17) for the Realme GT2 Pro. This release uses the second Native29 build (r2), `RMX3301.1797970603.a806750bc112`.

## Changes since Native28

- **Fingerprint unlock.** Android now clears the overlay before drawing the sensor indicator. Touching the sensor just after turning the display off unlocked the test phone without [the white flash](https://github.com/wjdob/lineageos-realmegt2pro/issues/28). Quick pickup still works.
- **Realme Camera** now matches skin colours before blending a retouched selfie. This addresses the white square around faces without reducing Skin texture.
- **Local updates** back up optional apps from the system partition once. This avoids the failed second attempt on the vendor partition.
- **Recovery** includes an optional [L5 GNSS tool](https://github.com/wjdob/lineageos-realmegt2pro/issues/17). Installing the ROM leaves both slots' GNSS settings unchanged.

## Updating

[Back up and use Local update](INSTALL.md#updates-and-app-data) with `lineage-24.0-RMX3301-native29.zip`. If your phone already reports the build number above, you're up to date.

The test phone went from Native28 to the first Native29 build, then to r2. Both updates kept data, Google apps, Camera alpha9 and Photos alpha9. PIN, fingerprint unlock, apps and media worked after the update. IMS registered for voice on Freedom Mobile in Canada.

Skin texture at 0, Default and 100 produced normal selfies in dim light on the first Native29 build. The same processing library ships in r2.

## Optional apps

Keep existing alpha9 apps. For a new installation or an upgrade from alpha6, use the [Camera and Photos packages for Native29](INSTALL.md#optional-realme-apps). These ZIPs keep the [alpha9 R2 recovery identity checks](https://github.com/wjdob/lineageos-realmegt2pro/issues/26) and check for the new ROM and recovery. The apps themselves are unchanged.

## Test limits and known issues

- A direct update from Native28 to r2, a clean install, [other app combinations](https://github.com/wjdob/lineageos-realmegt2pro/issues/5) and rollback still need device tests. The new app installers and removers passed offline checks only.
- The fingerprint flash was intermittent. Please [report any recurrence](https://github.com/wjdob/lineageos-realmegt2pro/issues/28) with the build number and wake sequence.
- Outgoing calls after a clean install on [China Unicom](https://github.com/wjdob/lineageos-realmegt2pro/issues/25), dual SIM calling and roaming remain unverified. Incoming and outgoing VoLTE worked on Freedom Mobile on Native28.
- USB-C audio after reconnecting a powered splitter needs more testing. Peak SuperVOOC power and outdoor L5 reception remain unverified on this build.
- NFC worked on the test phone. Google Wallet payments remain a separate limitation.
- Realme Photos needs the OEM privacy service for photo locking. Some share targets show duplicate or missing names.

## Security

This is a userdebug build with standard boot and recovery images. Recovery requires manual ADB activation. SELinux is enforcing globally with nine permissive domains. The AVB metadata uses a test key and disables verification and hash trees. **Keep the bootloader unlocked.**

Android security patch level is 2026-10-01. Vendor security patch level is 2025-05-01. Play Integrity, banking apps and DRM may vary.

[Install or update](INSTALL.md) · [Changes and credits](CHANGES.md) · [Sources](SOURCES.md) · [Report an issue](https://github.com/wjdob/lineageos-realmegt2pro/issues/new/choose)
