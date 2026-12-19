# Native28 source changes

I used the [Native25 source kit](../lineage-24.0/README.md) with the same [pinned manifest](../lineage-24.0/manifests/lineage-24.0-candidate.xml). This directory contains the files that changed for Native28.

| Patches | Change |
| --- | --- |
| 0001, 0002, 0005 | USB-C connector events in the UCSI driver |
| 0003, 0004 | Stock camera scaler and skin mask |
| 0008, 0009 | Oplus modem property label and IMS startup timing |

The [recipe](tools/build/recipe-24.0.json) lists the patch order. The [patches](patches/experimental) keep their original filenames. The [stock input](configs/lineage-24.0-vendor-inputs.json) and [output](configs/lineage-24.0-vendor-output.json) lists contain file hashes. Status fields in those files date from before the build. See [release notes](../../RELEASE_NOTES.md) for test results.

## Check the changes

From the repository root on Linux, use a clean source tree at the pinned revisions. Set `TREE` to its absolute path. The commands below use a fresh temporary directory, Python 3 and GNU patch.

```sh
work=$(mktemp -d)
cp -R source/lineage-24.0/. "$work/"
cp -R source/native28/. "$work/"
cd "$work"
python3 tools/build/reconstruct_candidate.py --tree "$TREE" \
  --recipe tools/build/recipe-24.0.json --output tmp/verified
```

I verified the hashes of the 39 modified and 12 added files this way. A full build also needs the stock files, Android build tools and your own signing keys. See [kernel source and credits](../../SOURCES.md#kernel).
