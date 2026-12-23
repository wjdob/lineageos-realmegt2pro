"""Print filenames for a dated Realme GT2 Pro release. Never rename existing downloads."""
import argparse
from datetime import date
import json
import re


def release_names(lineageos, release_date, revision=1, camera=None, photos=None, upgrade_from=None):
    if not re.fullmatch(r"[0-9]+\.[0-9]+", lineageos):
        raise ValueError("Expected a LineageOS version such as 24.0")
    day = date.fromisoformat(release_date)
    if type(revision) is not int or revision < 1:
        raise ValueError("Use a positive integer revision")
    stamp = day.strftime("%Y%m%d")
    if revision > 1:
        stamp += f"-r{revision}"
    build = f"{lineageos}-{stamp}"
    names = {
        "tag": f"lineage-{build}-ferrari",
        "rom": f"lineage-{build}-UNOFFICIAL-ferrari.zip",
        "recovery": f"recovery-{build}-ferrari.img",
        "support": f"recovery-support-{build}-ferrari.zip",
        "kernel": f"kernel-source-{build}-ferrari.tar.gz",
    }
    for version in (camera, photos, upgrade_from):
        if version is not None and not re.fullmatch(r"(?:alpha|beta)[0-9]+|v[0-9]+(?:\.[0-9]+)+", version):
            raise ValueError("Use an app version such as alpha9, beta16 or v1.0")
    for app, version in (("camera", camera), ("photos", photos)):
        if version:
            for action in ("install", "check", "remove"):
                names[f"{app}_{action}"] = f"realme-{app}-{lineageos}-{version}-{stamp}-{action}.zip"
    if upgrade_from:
        if not (camera and photos) or upgrade_from in (camera, photos):
            raise ValueError("A paired upgrade requires two target versions and a different source")
        target = camera if camera == photos else f"camera-{camera}-photos-{photos}"
        names["paired_upgrade"] = f"realme-camera-photos-{lineageos}-{upgrade_from}-to-{target}-{stamp}.zip"
    return names


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("lineageos")
    parser.add_argument("release_date", help="YYYY-MM-DD")
    parser.add_argument("--revision", type=int, default=1)
    parser.add_argument("--camera")
    parser.add_argument("--photos")
    parser.add_argument("--upgrade-from")
    print(json.dumps(release_names(**vars(parser.parse_args())), indent=2))
