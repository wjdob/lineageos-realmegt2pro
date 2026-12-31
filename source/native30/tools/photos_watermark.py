"""Prepare and compare the private Camera settings fallback for Photos alpha9."""

import argparse
import hashlib
import json
from pathlib import Path
import struct
import zipfile

from oem_gallery_app import ANDROID, string_pool, xml_chunks


APK = "c182f4691f3b8c67e12a1f595c5c8956e4cbd4f16a1d07bc84a666225dd5ed14"
MANIFEST = "AndroidManifest.xml"
BEFORE = "3e2cf35e990eec00a4b78277a09069addbf3e054cba2748740f0b6ed1eab81de"
AFTER = "c21e9645c67afcff8aee153c9aae3155ef25b9e6a9f06e93b6e1c29f96f945d8"
FLAG = "supportAiMasterWatermark"
SIGNATURES = {"META-INF/GALLERY.SF", "META-INF/GALLERY.RSA", "META-INF/MANIFEST.MF"}


def digest(path):
    with path.open("rb") as source:
        return hashlib.file_digest(source, "sha256").hexdigest()


def flag_offset(data, expected):
    """Find one direct application meta-data child with a literal integer value."""
    nodes = xml_chunks(data)
    pools = [chunk for kind, chunk in nodes if kind == 1]
    if len(pools) != 1:
        raise ValueError("Unexpected manifest string pools")
    strings = string_pool(pools[0])[0]
    stack, matches = [], []
    start = 8
    for kind, chunk in nodes:
        if kind == 0x102:
            tag = strings[struct.unpack_from("<I", chunk, 20)[0]]
            if stack == ["manifest", "application"] and tag == "meta-data":
                first, size, count = struct.unpack_from("<3H", chunk, 24)
                if size != 20 or first != 20 or len(chunk) != 36 + size * count:
                    raise ValueError("Unexpected metadata layout")
                attrs = {}
                for pos in range(36, len(chunk), size):
                    ns, name, raw, length, zero, kind_id, value = struct.unpack_from("<IIIHBBI", chunk, pos)
                    if ns == 0xffffffff or strings[ns] != ANDROID:
                        continue
                    if strings[name] in attrs or length != 8 or zero:
                        raise ValueError("Unexpected attribute")
                    attrs[strings[name]] = (kind_id, value, raw, start + pos + 16)
                name = attrs.get("name")
                if name and name[0] == 3 and strings[name[1]] == FLAG:
                    value = attrs.get("value")
                    if count != 2 or not value or value[:3] != (16, expected, 0xffffffff):
                        raise ValueError("Unexpected AI watermark capability")
                    matches.append(value[3])
            stack.append(tag)
        elif kind == 0x103:
            if not stack or stack.pop() != strings[struct.unpack_from("<I", chunk, 20)[0]]:
                raise ValueError("Unbalanced manifest")
        start += len(chunk)
    if stack or len(matches) != 1:
        raise ValueError("Expected one AI watermark capability")
    return matches[0]


def patch_manifest(data):
    if hashlib.sha256(data).hexdigest() != BEFORE:
        raise ValueError("Expected Photos alpha9 manifest")
    offset = flag_offset(data, 3)
    # Camera 5.020.849 delegates values 1 and 3 to the stock AI editor.
    # Value 0 selects Camera's own Watermark page (sub-setting 2).
    result = data[:offset] + b"\0" + data[offset + 1:]
    if flag_offset(result, 0) != offset or hashlib.sha256(result).hexdigest() != AFTER:
        raise ValueError("Watermark manifest readback failed")
    return result


def entries(archive):
    names = archive.namelist()
    if len(set(names)) != len(names):
        raise ValueError("Duplicate APK entries")
    return set(names) - SIGNATURES


def prepare(source, output):
    if digest(source) != APK:
        raise ValueError("Expected the published Photos alpha9 APK")
    with zipfile.ZipFile(source) as src:
        keep = entries(src)
        manifest = patch_manifest(src.read(MANIFEST))
        with zipfile.ZipFile(output, "x") as dst:
            for info in src.infolist():
                if info.filename in keep:
                    content = manifest if info.filename == MANIFEST else src.read(info)
                    dst.writestr(info, content)


def verify(source, output):
    """Compare every non-signature payload member. Verify the signer separately."""
    if digest(source) != APK:
        raise ValueError("Wrong baseline APK")
    with zipfile.ZipFile(source) as src, zipfile.ZipFile(output) as dst:
        keep = entries(src)
        if entries(dst) != keep:
            raise ValueError("Payload file list changed")
        for path in sorted(keep):
            before, after = src.getinfo(path), dst.getinfo(path)
            if before.compress_type != after.compress_type:
                raise ValueError("Member compression changed: " + path)
            expected = patch_manifest(src.read(path)) if path == MANIFEST else src.read(path)
            if dst.read(path) != expected:
                raise ValueError("Unexpected content: " + path)
    return {"source_sha256": APK, "output_sha256": digest(output), "unchanged_members": len(keep) - 1,
            "manifest_sha256": AFTER, "flag": FLAG, "before": 3, "after": 0,
            "scope": "Offline APK contents only. Signer, alignment and device behaviour checked separately."}


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("source", type=Path)
    cli.add_argument("output", type=Path)
    cli.add_argument("--verify-only", action="store_true")
    args = cli.parse_args()
    if not args.verify_only:
        prepare(args.source, args.output)
    print(json.dumps(verify(args.source, args.output), indent=2))
