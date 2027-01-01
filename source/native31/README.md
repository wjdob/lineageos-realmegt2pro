# Native31 r2 source

[Android 17 beta, 31 December 2026](https://github.com/wjdob/lineageos-realmegt2pro/releases/tag/lineage-24.0-20261231-ferrari) · [Kernel and credits](../../SOURCES.md#kernel) · [File hashes](PROVENANCE.json)

## Verify the source

Use a clean Linux checkout at the [pinned revisions](../lineage-24.0/manifests/lineage-24.0-candidate.xml). Set `TREE` to its absolute path. From this repository’s root, run the following with Python 3 and GNU patch.

```sh
work=$(mktemp -d)
for version in lineage-24.0 native28 native29 native30 native31
do
  cp -R "source/$version/." "$work/"
done
cd "$work"
python3 tools/build/reconstruct_candidate.py --tree "$TREE" --recipe tools/build/recipe-24.0.json --output tmp/verified
```

The recipe adds Realme’s `libColorMark.so` to the device extraction list and links it to `libstdc++_vendor.so`. Use the same stock .1410 files as [Native30](../native30/README.md). The display script applies the same backlight setting to 216AC and 21631. Kernel sources and app versions are unchanged.
