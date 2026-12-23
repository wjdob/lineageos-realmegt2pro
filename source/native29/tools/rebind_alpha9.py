"""Build unsigned Native29 alpha9 packages from the seven Native28 R2 ZIPs.

Use Python 3.12 and OpenSSL on Linux. Add the OEM apps repository's tools
directory to PYTHONPATH. Inputs are the Native28 R2 directory with checksums,
the signed Native29 target-files ZIP and a new directory for the results.
"""
import argparse
import io
import json
import re
import struct
import tempfile
from pathlib import Path
from zipfile import ZipFile

import revise_recovery_mapper37 as mapper

SOURCE = b'RMX3301.1797682510.c4d4caf22d17'
TARGET = b'RMX3301.1797970603.a806750bc112'
SUMS = '308e75a0fb25b60c01c43ded812d03f3f76295e0cb1302c8d7d41f4a293c6f8c'
TARGET_FILES = '2e32db47d98c97b0d65457ad09740826ef0953d94e8fe25b6e5f2b8afe63314e'
BIN = mapper.BINARY


def retarget(script, count):
    assert script.count(SOURCE) == script.count(b'Native28') == count
    assert TARGET not in script
    return script.replace(SOURCE, TARGET).replace(b'Native28', b'Native29')


def single(files, target):
    assert mapper.digest(files[mapper.HELPER]) == mapper.REVISED
    for name in ('recovery/libraries.sha256', 'policy/inputs.sha256',
                 'native-requirements.sha256', 'policy/patches.tsv'):
        for line in files[name].decode().splitlines():
            pin, path = line.split()[-2:]
            if name.startswith('recovery/'):
                key = 'RECOVERY/RAMDISK' + path
            else:
                part, rest = path.split('/', 1)
                key = part.upper() + '/' + rest
            assert mapper.digest(target.read(key)) == pin, key
    assert len(files['recovery/libraries.sha256'].splitlines()) == 6
    script = retarget(files[BIN], 2)
    assert script.index(b'Native29 system required') < script.index(b'Native29 recovery required')
    assert script.index(b'Native29 recovery required') < script.index(b'\nverify_rom\n')
    assert script.index(b'\nverify_rom\n') < script.index(b'mount -t ext4 -o rw "/dev/block/mapper/system$SLOT"')
    return {**files, BIN: script}


def pair(files, target):
    assert {k for k in files if k.startswith('packages/')} == mapper.NESTED
    assert files['children.sha256'] == mapper.index(files)
    result = dict(files)
    for k in sorted(mapper.NESTED):
        with ZipFile(io.BytesIO(files[k])) as child:
            changed = single(mapper.read_zip(child), target)
        buf = io.BytesIO()
        mapper.emit(changed, buf)
        result[k] = buf.getvalue()
    result['children.sha256'] = mapper.index(result)
    script = mapper.replace_once(retarget(files[BIN], 1),
                                 mapper.digest(files['children.sha256']).encode(),
                                 mapper.digest(result['children.sha256']).encode())

    def largest(group):
        return (max(len(group[k]) for k in mapper.NESTED) + 1023) // 1024

    required = 1161052 + max(0, largest(result) - largest(files))
    assert required < 3608380
    result[BIN] = mapper.replace_once(script, b'-ge 1161052 ]', f'-ge {required} ]'.encode())
    return result


def build(archives, target_files, output):
    if not __debug__:
        raise RuntimeError('Run with assertions enabled')
    assert mapper.sha(target_files) == TARGET_FILES
    checks = archives / 'SHA256SUMS-alpha9-r2'
    assert mapper.sha(checks) == SUMS
    pins = {k: v for v, k in (s.split() for s in checks.read_text().splitlines())}
    assert set(pins) == {s[:-4] + '-r2.zip' for s in mapper.SINGLE | {mapper.PAIR}}
    output.mkdir()
    report = {}
    needed = {'system': 0, 'product': 0}
    with ZipFile(target_files) as target:
        for path in ('RECOVERY/RAMDISK/prop.default', 'SYSTEM/build.prop'):
            ids = {x for x in target.read(path).splitlines() if x.startswith(b'ro.build.version.incremental=')}
            assert ids == {b'ro.build.version.incremental=' + TARGET}
        for name, pin in sorted(pins.items()):
            original = archives / name
            assert mapper.sha(original) == pin
            with ZipFile(original) as z, tempfile.TemporaryDirectory() as work:
                proof = mapper.signer_cert(original, z, Path(work), 'openssl')
                assert proof['cms_signer_sha256'] == mapper.CERT and proof['signer_matches_otacert']
                files = mapper.read_zip(z)
            del files[mapper.OTACERT]
            combined = 'alpha6-to-alpha9' in name
            changed = (pair if combined else single)(files, target)
            if '-install-' in name:
                for part in needed:
                    needed[part] += int(re.search(part.upper() + r"_KIB='(\d+)'", changed[BIN].decode())[1])
            new = name.removesuffix('-r2.zip') + '-native29.zip'
            mapper.emit(changed, output / new, pair=combined)
            report[new] = dict(source=name, input=pin, unsigned=mapper.sha(output / new))
            print('Prepared', new, flush=True)
            del changed, files
        for part, size in needed.items():
            with target.open('IMAGES/' + part + '.img') as f:
                head = f.read(2048)
            assert struct.unpack_from('<I', head)[0] == 0xed26ff3a and head[1120:1122] == b'\x53\xef'
            assert struct.unpack_from('<HH', head, 8) == (28, 12)
            assert struct.unpack_from('<H', head, 28)[0] == 0xcac1
            reserved, free = struct.unpack_from('<II', head, 1072)
            assert struct.unpack_from('<I', head, 1088)[0] == 2 and 0 < size < (free - reserved) * 4
    (output / 'archives.json').write_text(json.dumps(report, indent=2) + '\n')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ('archives', 'target_files', 'output'):
        parser.add_argument(key, type=Path)
    build(**vars(parser.parse_args()))
