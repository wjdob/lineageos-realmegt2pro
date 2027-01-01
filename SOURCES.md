# Sources and credits

## Native31 r2

[Build instructions](source/native31/README.md) · [Camera patch](source/native31/patches/experimental/0020-ferrari-custom-frame-colour.patch) · [Display setting](source/native31/overlays/lineage-24.0/ferrari/init/init.ferrari.display.rc)

This build adds Realme’s stock colour library to the extraction list and applies the 21631 backlight setting to 216AC. The kernel and alpha10 app code come from Native30.

## Native30

[Build instructions](source/native30/README.md) · [Five ROM patches](source/native30/patches/experimental) · [Alpha10 sources](source/native30/README.md#camera-and-photos-alpha10) · [Release tag](https://github.com/wjdob/lineageos-realmegt2pro/tree/lineage-24.0-20261230-ferrari)

Native30 keeps Native29’s pinned upstream revisions. This port adds the double-tap wake fix to pjgowtham’s kernel, adjusts the 216AC boot state report, restores Android’s brightness adjustment range and checks app backups during updates.

## Native29

The [component repositories](#native25-source-repositories) provide the base device trees, manifest and app tools. The [Native29 instructions](source/native29/README.md#verify-the-source) cover the changes through Native29.

[Source changes and build checks](source/native29/README.md) · [Release tag](https://github.com/wjdob/lineageos-realmegt2pro/tree/lineage-24.0-rmx3301-native29-20261222) · [Kernel source](https://github.com/wjdob/lineageos-realmegt2pro/releases/download/lineage-24.0-rmx3301-native29-20261222/kernel-source-RMX3301-native29.tar.gz) · [Checksums](SHA256SUMS)

Native29 uses the same pinned trees as Native28. The [four new patches](source/native29/patches/experimental) cover SystemUI, the updater and the recovery L5 tool. The [camera library change](source/native29/tools/retouch_order.py) uses the .1410 retouch library.

The [Native29 installer recipe](source/native29/tools/rebind_alpha9.py) updates the system and recovery checks in the [Native28 alpha9 R2 packages](https://github.com/wjdob/lineageos-realmegt2pro/releases/tag/lineage-24.0-rmx3301-native28-20261219). The [installer checksums](SHA256SUMS-alpha9-native29) cover the new ZIPs.

## Native28

The [Native28 source changes](source/native28/README.md) apply to the [Native25 source kit](source/lineage-24.0/README.md). The [release tag](https://github.com/wjdob/lineageos-realmegt2pro/tree/lineage-24.0-rmx3301-native28-20261219) includes both. Native28 keeps the same manifest pins and adds seven patches and an updated stock file list.

[Native28 Camera and Photos alpha9](https://github.com/wjdob/lineageos-realmegt2pro/blob/83d5a3ea30dcf308fb6ceb71c9f236284c6c5602/INSTALL.md#optional-realme-apps) include the [front Night SDK change and build steps](https://github.com/wjdob/realmegt2pro-oem-apps/blob/lineage-24.0/FRONT_NIGHT.md). The [R2 recovery helper](https://github.com/wjdob/realmegt2pro-oem-apps/blob/a090c69373572a5648716292b7209964c9a73c61/tools/oem_addons/map_logical.cpp) and [package recipe](https://github.com/wjdob/realmegt2pro-oem-apps/blob/a090c69373572a5648716292b7209964c9a73c61/tools/revise_recovery_mapper37.py) cover the installer update. See the [R2 checksums](SHA256SUMS-alpha9-r2) or [original alpha9 checksums](SHA256SUMS-alpha9). [Native28 ROM checksums](https://github.com/wjdob/lineageos-realmegt2pro/blob/lineage-24.0-rmx3301-native28-20261219/SHA256SUMS) cover the original release.

## Native25 source repositories

| Repository | Contents |
| --- | --- |
| [Realme GT2 Pro device tree](https://github.com/wjdob/android_device_realme_ferrari/tree/lineage-24.0) | Device configuration, overlays and extraction scripts |
| [SM8450 common](https://github.com/wjdob/android_device_oneplus_sm8450-common/tree/lineage-24.0) | Shared platform configuration and extraction support |
| [Build manifests](https://github.com/wjdob/lineageos-realmegt2pro-manifests/tree/lineage-24.0) | Pinned source versions, remaining patches and build preparation |
| [Optional Realme apps](https://github.com/wjdob/realmegt2pro-oem-apps/tree/lineage-24.0) | Camera, Photos/editor and Clock compatibility tools |

Use matching version branches. For Native25, the source tag is **`source-native25-20261107`**.

| Repository | Commit |
| --- | --- |
| [android_device_realme_ferrari](https://github.com/wjdob/android_device_realme_ferrari/tree/source-native25-20261107) | `7b6186c70a9370884f156df15b07827d90467fb1` |
| [android_device_oneplus_sm8450-common](https://github.com/wjdob/android_device_oneplus_sm8450-common/tree/source-native25-20261107) | `19a47fb1b97dd06be6d73f21cfc547ede1b79f74` |
| [lineageos-realmegt2pro-manifests](https://github.com/wjdob/lineageos-realmegt2pro-manifests/tree/source-native25-20261107) | `c11b0b4a50e61e2da3f139de5834f2f6b700f338` |
| [realmegt2pro-oem-apps](https://github.com/wjdob/realmegt2pro-oem-apps/tree/source-native25-20261107) | `120ee630a3054077e14ddc9bb3224e347f83f29f` |

Build prerequisites and source commands are in the manifest repository's README.
Rebuilding requires matching stock files and your own signing keys. A complete
rebuild using the new component manifests has not yet been tested.

The original [release source kit](source/lineage-24.0/README.md)
contains the original manifests, patches and file hashes. The source-tag versions
remain available for inspecting the release.

## Kernel

Native31 r2, Native30, Native29 and Native28 use **Linux 5.10.246-gki-g914935583f0c-dirty**, based on pjgowtham's SM8450 work.

| Tree | Revision |
| --- | --- |
| [Kernel](https://github.com/pjgowtham/android_kernel_oneplus_sm8450/tree/914935583f0ce199114a4a1f31178ab25a3a052d) | `914935583f0ce199114a4a1f31178ab25a3a052d` |
| [Device trees](https://github.com/pjgowtham/android_kernel_oneplus_sm8450-devicetrees/tree/d8f3eb3fe8f98facd9669aa97d1247f6580e1e58) | `d8f3eb3fe8f98facd9669aa97d1247f6580e1e58` |
| [Modules](https://github.com/pjgowtham/android_kernel_oneplus_sm8450-modules/tree/ca1104519fcb7e769129e75458a9da4833bcc751) | `ca1104519fcb7e769129e75458a9da4833bcc751` |

Download the [complete Native31 r2 kernel source archive](https://github.com/wjdob/lineageos-realmegt2pro/releases/download/lineage-24.0-20261231-ferrari/kernel-source-24.0-20261231-ferrari.tar.gz).
It includes all three trees, license texts, the applied trusted-app memory change,
the USB-C and double-tap changes, and the build configuration. See `release/kernel_configs.txt`,
`release/kernel_version.txt` and `release/kernel-pins.json` inside the archive.
The `-dirty` suffix reflects local changes on top of the kernel revision above.

To inspect the base revision, run these commands.

```sh
git clone https://github.com/pjgowtham/android_kernel_oneplus_sm8450.git
cd android_kernel_oneplus_sm8450
git checkout --detach 914935583f0ce199114a4a1f31178ab25a3a052d
git show --stat HEAD
```

## Credits and licensing

This port builds on **pjgowtham's** device, SM8450 common, Oplus and kernel work,
with **LineageOS, AOSP, Qualcomm/Oplus** and other upstream contributors.
Common vendor inputs also use [Arman-ATI](https://github.com/Arman-ATI/proprietary_vendor_oneplus_sm8450-common)'s work.
[Changes and credits](CHANGES.md) identifies upstream fixes and project additions.

Original licenses and copyright notices remain in place. OEM apps, libraries,
models and assets retain their owners' rights. Extract proprietary inputs from
your own matching firmware. Use your own signing keys.

## Contributions

Report phone problems through this repository's [issue forms](https://github.com/wjdob/lineageos-realmegt2pro/issues/new/choose).
Submit code changes to the relevant source repository and include the LineageOS version.

## Lens package source

The Lens app-package revision uses [this source commit](https://github.com/wjdob/realmegt2pro-oem-apps/tree/eab3eebc6b4eba86764a114ed6c51ecd0d7bea8e)
and tag `camera-lens16-api37-20261107`.
Its recipe is `configs/oem-addons-lens16-24.0.json` in that repository.
This tag covers the earlier Lens update for Native25.
