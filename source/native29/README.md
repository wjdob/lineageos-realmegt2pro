# Native29 source changes

Native29 uses the [Native25 source kit](../lineage-24.0/README.md) and [Native28 changes](../native28/README.md). The [recipe](tools/build/recipe-24.0.json) records the source revisions and expected hashes. Its status and limits describe the inputs before testing. See the [release notes](../../RELEASE_NOTES.md) for phone results.

| Patch | Change |
| --- | --- |
| 0010 and 0013 | Fingerprint wake timing and overlay clearing in SystemUI |
| 0011 | Restrict OTA app backup to the system partition |
| 0012 | Include the optional L5 tool in recovery |

[Patch files](patches/experimental) · [L5 source](tools/gnss_l5_recovery) · [Credits and license](tools/gnss_l5_recovery/NOTICE.txt) · [Kernel](../../SOURCES.md#kernel)

## Verify the source

From the repository root on Linux, set `TREE` to the absolute path of a clean checkout at the [pinned revisions](../lineage-24.0/manifests/lineage-24.0-candidate.xml). Use Python 3 and GNU patch.

```sh
work=$(mktemp -d)
cp -R source/lineage-24.0/. "$work/"
cp -R source/native28/. "$work/"
cp -R source/native29/. "$work/"
cd "$work"
python3 tools/build/reconstruct_candidate.py --tree "$TREE" \
  --recipe tools/build/recipe-24.0.json --output tmp/verified
```

All 46 changed files and 23 additions matched their expected hashes. A full build also needs the stock inputs, Android build tools and your own signing keys.

## Selfie processing

Use [retouch_order.py](tools/retouch_order.py) with the stock .1410 `libop-ai-beauty-faceretouch-cn.so` and a new output path. It checks both file hashes and verifies the reverse conversion. Use the result for the corresponding ODM library when preparing the vendor tree.

## Optional apps

[rebind_alpha9.py](tools/rebind_alpha9.py) takes the seven Native28 alpha9 R2 ZIPs with their checksum list, the Native29 target-files archive and a new output directory. Set `PYTHONPATH` to the [OEM tools directory](https://github.com/wjdob/realmegt2pro-oem-apps/tree/a090c69373572a5648716292b7209964c9a73c61/tools). The script checks system, policy and recovery dependencies before creating unsigned packages. Use the [signed downloads](../../INSTALL.md#optional-realme-apps) for installation.
