"""Build unsigned, ROM-specific Camera and Photos stability trials on a Linux host.

Use Python 3.12 with -IB. The OEM source is a local export of tools, configs
and the public release certificate from realmegt2pro-oem-apps ce066667.
All inputs are local. Never install, sign or communicate with a device.
"""
import argparse
from copy import deepcopy
import hashlib
from itertools import product
import json
from pathlib import Path
import shutil
import struct
import subprocess
import sys
import tempfile
from zipfile import ZipFile, ZipInfo

SOURCE = "105cda43cbb9fa09b41a9c09410315e7d64b20c1319348cfb95a6013a503bf51"
TARGET = "2e32db47d98c97b0d65457ad09740826ef0953d94e8fe25b6e5f2b8afe63314e"
RECOVERY = "af10e7e485b75ddaa3e2de7730cf7b1ef2aad9b06d17d1b309f3493744c3bf77"
POLICY = "96c2464627ca342b87777ec01c1a294bcfed21ab567f96a5f637d477a7e686fe"
SDK = "37c4adfda8e23379d2c6f9753a9b536769830f2cb4c7160f63ac917905058e3c"
PHOTOS = "39303504376522e0b25ff079d2e3ade662fd44e7c008ac34891a808582264afe"
SIGNED = {
    "camera": "e88a97db2812ff12a4f0563fcad324fb7f36f28d508fba6ad62c843d2e6d8383",
    "photos": "7a37538aca3a969ecfb68c3e6b94b1e87cbdb6af2b7c09f7725d12c4f95566c2",
}
RELEASE_CERT = "2f528df43e6efc314a4106cc7c81209e9ee10314795cf84774741934d1e183ec"
BUILD = "RMX3301.1797970603.a806750bc112"
CANDIDATE = "RMX3301.1798640141.c012e53b7ba4"
REVISED = "RMX3301.1798657998.4ec03b59e3fe"
REVISED_TARGET = "8d157e6a73cb1506d4b0aa8fb8f32296350ac7410febd0a66941e22667f38cc3"
TARGETS = {
    REVISED_TARGET: REVISED,
    TARGET: BUILD,
    "15d08c97aa62d2dc8201b892b2ca7a70473cc6bc93b2b3a7e8cf900a0b1feae8": CANDIDATE,
}
TRIAL = "alpha10-api37"
BIN = "META-INF/com/google/android/update-binary"


def require(ok, msg):
    if not ok:
        raise ValueError(msg)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def source_digest(source):
    rows = []
    for path in sorted(source.rglob("*"), key=lambda f: f.relative_to(source).as_posix()):
        require(not path.is_symlink(), "unexpected source link")
        if path.is_file():
            rows.append(digest(path) + "  " + path.relative_to(source).as_posix() + "\n")
    return sha("".join(rows).encode())


def build_for(target_hash):
    require(target_hash in TARGETS, "unreviewed target files")
    return TARGETS[target_hash]


def rebind(script, incremental):
    # The two original r2 checks must remain, in the same locations.
    require(incremental in TARGETS.values(), "unreviewed build")
    require(script.count(BUILD.encode()) == 2, "wrong target count")
    if incremental == BUILD:
        return script
    revised = script.replace(BUILD.encode(), incremental.encode())
    for name in (b"system", b"recovery"):
        old = b'Native29 ' + name + b' required'
        require(revised.count(old) == 1, "unexpected ROM message")
        revised = revised.replace(old, b'Matching candidate ' + name + b' required')
    require(revised.count(incremental.encode()) == 2, "mixed targets")
    return revised


def bind_build(script, incremental=BUILD):
    for marker, guard in (
        (b'[ "$(getprop ro.bootmode)" = recovery ]',
         b'[ "$(getprop ro.build.version.incremental)" = "' + BUILD.encode()
         + b'" ] || die "Native29 recovery required"'),
        (b"    grep -q '^ro.build.version.sdk=37$",
         b'    grep -Fxq "ro.build.version.incremental=' + BUILD.encode()
         + b'" "$SYSTEM/build.prop" || die "Native29 system required"'),
    ):
        require(script.count(b"\n" + marker) == 1, "unexpected generation guards")
        script = script.replace(b"\n" + marker, b"\n" + guard + b"\n" + marker)
    return rebind(script, incremental)


def verify_script(script, original, incremental=BUILD):
    # Allow generated variable values to change. Every executable line must
    # still match the corresponding published r2 installer's implementation.
    def body(blob):
        marker = b'\nFD="/proc/self/fd/$2"'
        header, sep, rest = blob.partition(marker)
        require(sep and header.startswith(b'#!/sbin/sh\n'), "unknown installer shape")
        return rest
    prior = b"c182f4691f3b8c67e12a1f595c5c8956e4cbd4f16a1d07bc84a666225dd5ed14"
    expected = rebind(body(original), incremental)
    require(body(script).replace(PHOTOS.encode(), prior) == expected, "installer logic changed")
    recovery = b"Native29" if incremental == BUILD else b"Matching candidate"
    require(script.count(incremental.encode()) == 2 and
            script.index(recovery + b" recovery required") < script.index(b"\nverify_rom\n")
            < script.index(b'mount -t ext4 -o rw "/dev/block/mapper/system$SLOT"'),
            "recovery/ROM checks must precede writable mounts")
    require(b'--prepare-missing' in script and b"setprop " not in script,
            "recovery helper guards differ")
    subprocess.run(["sh", "-n"], input=script, check=True)


def receipt_path(app):
    return "product/etc/realme-oem-addons/" + app + ".json"


def controls(n, root, target, incremental):
    from verify_signapk_ota import signer_cert
    files, helpers, scripts, proofs = {}, {}, {}, {}
    for part in ("SYSTEM/build.prop", "RECOVERY/RAMDISK/prop.default"):
        values = [x.partition(b"=")[2] for x in target.read(part).splitlines()
                  if x.startswith(b"ro.build.version.incremental=")]
        expected = [incremental.encode()] * (2 if part.startswith("RECOVERY/") else 1)
        require(values == expected, "wrong recovery or system version")
    for app, pin in SIGNED.items():
        path = root / ("realme-" + app + "-24.0-alpha9-api37-install-native29.zip")
        require(digest(path) == pin, "unexpected published " + app)
        with ZipFile(path) as archive, tempfile.TemporaryDirectory() as work:
            signature = signer_cert(path, archive, Path(work), "openssl")
            require(signature["cms_signer_sha256"] == RELEASE_CERT and
                    signature["signer_matches_otacert"], "wrong published signing identity")
            binding = n.preview.matrix.ota.bundle(archive, app)
            files[app] = {p: archive.read("payload/" + p) for p in binding["manifest"]}
            helpers[app] = archive.read("recovery/prepare-logical")
            scripts[app] = archive.read(BIN)
            require(sha(helpers[app]) == RECOVERY, "wrong mapper")
            libs = archive.read("recovery/libraries.sha256").decode().splitlines()
            require(len(libs) == 6, "incomplete recovery library set")
            for row in libs:
                expected, lib = row.split()
                require(sha(target.read("RECOVERY/RAMDISK" + lib)) == expected, "recovery ABI " + lib)
            proofs[app] = {"zip": pin, "signature": signature,
                           "manifest": sha(archive.read("manifest.sha256"))}
    return files, helpers, scripts, proofs


def profiles(n, files, bind):
    """Recover installed alpha9 receipts, independent of installer-only upgrade history."""
    b = n.base
    start = b.bound_json(dict(source="configs/oem-addons-lens20-24.0.json", sha256=b.audit.CONFIG))
    old = n.preview.advance(b.profiles(start, POLICY, bind), bind)
    old["release"] = n.RELEASE
    photo = old["profiles"]["photos"]
    runtime = b.bound_json(photo["runtime_contract"])
    runtime["sdk"]["sha256"] = n.sdk.PAIR
    photo["runtime_contract"] = bind("alpha9-runtime", runtime)
    for profile in old["profiles"].values():
        profile["formats_sdk_sha256"] = n.sdk.PAIR
        profile["recovery_helper"]["sha256"] = RECOVERY
    # Alpha9 shipped the alpha8 Photos identity. The alpha6 direct-upgrade
    # proof belonged to the old installer and is absent from the receipt.
    for app, profile in old["profiles"].items():
        r = json.loads(files[app][receipt_path(app)])
        require(r["addon_release"] == n.RELEASE and r["shared_sdk_sha256"] == n.sdk.PAIR
                and r["sha256"] == profile["sha256"] and r["policy_manifest_sha256"] == POLICY,
                "control receipt mismatch")
        if app == "photos":
            require(r["app_compatibility_contract_sha256"] == photo["app_compatibility"]["sha256"]
                    and r["runtime_contract_sha256"] == photo["runtime_contract"]["sha256"],
                    "alpha9 runtime or app binding mismatch")
    # The historical packager inherited labels for alpha6 extraction paths.
    # Record the real input references in the generated host contracts.
    old.pop("lens_key_patch")
    old["shared_sdk"].update(sha256=n.sdk.PAIR, source="alpha9/" + b.SDK)
    for app, profile in old["profiles"].items():
        profile["source"] = "alpha9/" + b.addons.app_path(dict(profile, id=app)) + "/base.apk"
    new = deepcopy(old)
    new["release"] = TRIAL
    new["shared_sdk"].update(sha256=SDK, source="trial/wide.jar")
    for profile in new["profiles"].values():
        profile["formats_sdk_sha256"] = SDK
    runtime["app"]["sha256"], runtime["sdk"]["sha256"] = PHOTOS, SDK
    new["profiles"]["photos"].update(source="trial/photos-watermark-test.apk",
                                     directory="RealmeStockPhotos-" + PHOTOS, sha256=PHOTOS,
                                     runtime_contract=bind("trial-runtime", runtime))
    transition(b, new, old, bind, "forward")
    return old, new


def transition(b, to_cfg, from_cfg, bind, name):
    """Bind the installer's historical app identity in the requested direction."""
    old = from_cfg["profiles"]["photos"]
    profile = to_cfg["profiles"]["photos"]
    keys = ("package", "version", "sha256", "certificate_sha256", "content_addressed_app",
            "directory", "app_compatibility")
    identity = {key: old[key] for key in keys}
    identity["platform"] = from_cfg["platform"]
    previous = from_cfg["release"]
    proof = dict(schema=1, release=previous, platform=from_cfg["platform"],
                 sdk=37, lineage="24.0", model="RMX3301", profiles=dict(photos=identity))
    compat = b.bound_json(profile["app_compatibility"])
    compat["prepared_app"]["sha256"] = profile["sha256"]
    compat["predecessors"] = {previous: b.bound_json(old["app_compatibility"])["prepared_app"]}
    compat["predecessor_profiles"] = {previous: bind(name + "-from", proof)}
    profile.update(app_compatibility=bind(name + "-compat", compat),
                   legacy_gallery_apk_sha256=old["sha256"])


def check_delta(b, app, original, revised, item):
    oldroot = b.peers.app_root(app, b.hashes(original))
    newroot = b.addons.app_path(item)
    move = {p: newroot + p[len(oldroot):] if p.startswith(oldroot + "/") else p for p in original}
    require(len(original) == len(revised) and set(move.values()) == revised.keys(),
            "unexpected app file inventory")
    changed = {move[p] for p in original if original[p] != revised[move[p]]}
    paths = {b.SDK, b.peers.HOOKS[app], receipt_path(app)}
    receipt = json.loads(original[receipt_path(app)])
    receipt.update(addon_release=TRIAL, shared_sdk_sha256=SDK)
    if app == "photos":
        paths.add(newroot + "/base.apk")
        receipt.update(sha256=PHOTOS, app_compatibility_contract_sha256=item["app_compatibility"]["sha256"],
                       runtime_contract_sha256=item["runtime_contract"]["sha256"])
    require(sum(p != q for p, q in move.items()) == (74 if app == "photos" else 0), "moved paths")
    require(changed == paths and revised[receipt_path(app)] == b.encode(receipt), "trial scope")
    require(sha(revised[b.SDK]) == SDK and sha(revised[newroot + "/base.apk"]) == item["sha256"],
            "trial bytes")


def assemble(n, old, new, sdk, apk, controls_data, bind, dest, certificate, incremental):
    b = n.base
    initial, helpers, scripts, _ = controls_data
    revised = {}
    for app in SIGNED:
        item = b.alpha.profile(new, app)
        revised[app] = b.patch_payload(item, initial[app], sdk, apk)
        check_delta(b, app, initial[app], revised[app], item)
    files = {"old": initial, "new": revised}
    manifests = {side: {k: b.hashes(v) for k, v in group.items()} for side, group in files.items()}
    for side, config in (("old", old), ("new", new)):
        for app in SIGNED:
            require(config["shared_sdk"]["sha256"] == manifests[side][app][b.SDK]
                    == config["profiles"][app]["formats_sdk_sha256"], "SDK references disagree")
        b.bind_peers(config, manifests[side], bind)
        for app, other in b.PEER.items():
            for peer in files:
                b.audit.verify_pair(app, manifests[side][app], manifests[peer][other],
                                    compatible=side == peer)
    # The return installer has its own predecessor proof. Keep every byte of
    # the published alpha9 payload, including its original installed receipt.
    reverse = deepcopy(old)
    transition(b, reverse, new, bind, "return")
    bind("forward-profile", new)
    bind("return-profile", reverse)
    bind("control-profile", old)
    rows = {}
    for side, app, action in product(("old", "new"), SIGNED, ("check", "install", "remove")):
        name = "-".join((side, app, action))
        cfg = new if side == "new" else old
        history = None
        if action == "install":
            previous, key = (old, "old") if side == "new" else (new, "new")
            history = {previous["release"]: manifests[key][app]}
            if side == "old" and app == "photos":
                cfg = reverse
        item = b.alpha.profile(cfg, app)
        if app == "photos":
            b.addons.checked_app_compatibility(item)
        path = dest / (name + ".zip")
        with path.open("xb") as stream:
            stream.write(b.addons.archive_bytes(item, files[side][app], action, certificate,
                                                history, helpers[app]))
        details = b.addons.inspect_archive(path, item)
        with ZipFile(path) as child:
            verify_script(child.read(BIN), scripts[app], incremental)
            require(child.read("manifest.sha256") == b.peers.manifest_bytes(manifests[side][app])
                    and child.read("recovery/prepare-logical") == helpers[app], "child binding")
            if history:
                require(child.read("upgrades/" + previous["release"] + ".sha256")
                        == b.peers.manifest_bytes(manifests[key][app]), "source history")
        rows[name] = dict(sha256=digest(path), size=path.stat().st_size, inspection=details)
        print("verified", name, flush=True)
    budget = max(sum((len(v)+1023)//1024 for v in group.values())
                 for table in files.values() for group in table.values())
    budget_by_part = {part: sum(b.addons.install_budget(g)[part] for g in revised.values())
                      for part in ("system", "product")}
    return manifests, rows, budget, budget_by_part


def coordinate(n, dest, rows, direction, budget, incremental):
    pair = n.pair
    nested = {k: rows[k] for k in pair.CHILDREN}
    metadata, scratch = pair.render(direction, nested, budget, incremental=incremental)
    metadata = {k: v.replace(b"Camera and USB", b"Camera and Photos stability") for k, v in metadata.items()}
    require(metadata[BIN].count(incremental.encode()) == 1, "wrong coordinator target")
    subprocess.run(["sh", "-n"], input=metadata[BIN], check=True)
    path = dest.parent / (direction + ".unsigned.zip")
    with ZipFile(path, "x") as archive:
        for name, data in sorted(metadata.items()):
            info = ZipInfo(name, (2009, 1, 1, 0, 0, 0))
            info.external_attr = (0o100755 if name == BIN else 0o100644) << 16
            archive.writestr(info, data)
        for key in sorted(nested):
            info = ZipInfo("packages/" + key + ".zip", (2009, 1, 1, 0, 0, 0))
            info.external_attr = 0o100644 << 16
            info.file_size = nested[key]["size"]
            with (dest/(key + ".zip")).open("rb") as src, archive.open(info, "w") as out:
                shutil.copyfileobj(src, out, 1048576)
    pair.inspect(path, metadata, nested)
    return dict(sha256=digest(path), size=path.stat().st_size, scratch_kib=scratch)


def space(target, need):
    amounts = {}
    for part, minimum in need.items():
        with target.open("IMAGES/" + part + ".img") as f:
            start = f.read(2048)
        require(struct.unpack_from("<I", start)[0] == 0xed26ff3a and
                struct.unpack_from("<HH", start, 8) == (28, 12) and
                struct.unpack_from("<H", start, 28)[0] == 0xcac1 and
                start[1120:1122] == b"\x53\xef" and struct.unpack_from("<I", start, 1088)[0] == 2,
                "unexpected sparse ext4 layout")
        reserved, free = struct.unpack_from("<II", start, 1072)
        available = (free - reserved) * 4
        require(0 < minimum < available, "insufficient bare image space")
        amounts[part] = dict(available_kib=available, both_full_budgets_kib=minimum)
    return amounts


def build(args, work):
    # Import the exact private packager in a temporary copy. Its contract
    # loader deliberately accepts only references below its configs directory.
    require(source_digest(args.source) == SOURCE, "unexpected OEM source export")
    repo = work / "oem"
    shutil.copytree(args.source, repo)
    require(source_digest(repo) == SOURCE, "OEM export changed")
    sys.path.insert(0, str(repo / "tools"))
    import oem_front_night37 as n
    b = n.base
    require(b.ROOT.resolve() == repo and digest(n.pair.PAIR) == n.verified.TEMPLATE, "OEM source")
    sdk, apk = args.sdk.read_bytes(), args.photos.read_bytes()
    require(sha(sdk) == SDK and sha(apk) == PHOTOS, "unverified SDK or signed Photos")
    target_hash = digest(args.target)
    incremental = build_for(target_hash)
    cert = b.dsp.checked((repo / "certs/rmx3301-releasekey.x509.pem").read_bytes(),
                         n.preview.matrix.CERT, "release certificate")
    with ZipFile(args.target) as target:
        original = controls(n, args.public, target, incremental)
    folder = repo / "configs/stability"
    folder.mkdir()

    def bind(name, value):
        path = folder / (name + ".json")
        data = b.encode(value)
        with path.open("xb") as f:
            f.write(data)
        return dict(source=path.relative_to(repo).as_posix(), sha256=sha(data))

    old, new = profiles(n, original[0], bind)
    generate = b.addons.installer_template
    b.addons.installer_template = lambda item: bind_build(generate(item), incremental)
    args.out.mkdir()
    dest = args.out / "children"
    dest.mkdir()
    try:
        manifests, rows, budget, needed = assemble(n, old, new, sdk, apk, original, bind, dest, cert, incremental)
    finally:
        b.addons.installer_template = generate
    selected = {}
    for side, name in product(("old", "new"), SIGNED):
        with ZipFile(dest / (side + "-" + name + "-install.zip")) as archive:
            selected[side, name] = n.preview.matrix.ota.bundle(archive, name)
            require(selected[side, name]["manifest"] == manifests[side][name], "inner manifest")
    with ZipFile(args.target) as target:
        matrix = n.preview.matrix.matrix(target, selected, cert)
        budgets = space(target, needed)
    shutil.copytree(folder, args.out / "contracts")
    record = dict(target=target_hash, incremental=incremental, sdk=SDK, photos=PHOTOS, controls=original[-1],
                  children=rows, before=manifests["old"], after=manifests["new"],
                  matrix=matrix, space=budgets, max_payload_kib=budget, source=SOURCE,
                  contracts={p.name: digest(p) for p in sorted(folder.glob("*.json"))})
    (dest / "children.json").write_bytes(b.encode(record))
    summary = dict(children=digest(dest/"children.json"), archives={},
                   limits="Unsigned host trials for " +
                   ("Native29 r2" if incremental == BUILD else incremental) +
                   " only. No signing, recovery or device test.")
    for direction in ("upgrade", "return"):
        summary["archives"][direction] = coordinate(n, dest, rows, direction, budget, incremental)
    (args.out / "report.json").write_bytes(b.encode(summary))
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for key in ("source", "public", "target", "sdk", "photos", "out"):
        cli.add_argument(key, type=Path)
    with tempfile.TemporaryDirectory() as tmp:
        build(cli.parse_args(), Path(tmp))
