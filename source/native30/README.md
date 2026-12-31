# Native30 source

[Android 17 beta, 30 December 2026](https://github.com/wjdob/lineageos-realmegt2pro/releases/tag/lineage-24.0-20261230-ferrari) · [Kernel and credits](../../SOURCES.md#kernel) · [File hashes](PROVENANCE.json)

## Verify the source

Use a clean Linux checkout at the [pinned revisions](../lineage-24.0/manifests/lineage-24.0-candidate.xml). Set `TREE` to its absolute path. From this repository’s root, run the following with Python 3 and GNU patch.

```sh
work=$(mktemp -d)
for version in lineage-24.0 native28 native29 native30
do
  cp -R "source/$version/." "$work/"
done
cd "$work"
python3 tools/build/reconstruct_candidate.py --tree "$TREE" --recipe tools/build/recipe-24.0.json --output tmp/verified
```

All 52 changed files and 23 additions matched the [recipe](tools/build/recipe-24.0.json). The [five patches](patches/experimental) cover the double-tap key, 216AC boot state, brightness and two updater changes. A full build also needs the stock files, Android build tools and your own signing keys.

## Camera and Photos alpha10

- [Front camera size selection](tools/front_framing/FrontFraming.java) keeps Full and 16:9 selfies centred. [Build the SDK](tools/front_framing/build.py) with the alpha9 SDK, Android source tree, JDK 17 and dexlib2 2.5.2. Use the `wide.jar` output.
- [Photos manifest change](tools/photos_watermark.py) lets Camera open its own Watermark settings. The Camera APK is unchanged.
- [Installer source](tools/prepare_stability_apps37.py) checks the original alpha9 packages and the Native30 system and recovery. The [OEM tools](https://github.com/wjdob/realmegt2pro-oem-apps) handle packaging. The released apps require the matching signing identity.
