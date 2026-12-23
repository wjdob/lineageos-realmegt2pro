"""Check public release metadata, source hashes, links and artifact boundaries."""
from pathlib import Path, PurePosixPath
import hashlib
import json
import re

ROOT = Path(__file__).resolve().parents[1]


def read_checksums(path):
    checksums = {}
    for line in path.read_text(encoding='utf-8').splitlines():
        digest, name = line.split('  ', 1)
        assert re.fullmatch('[0-9a-f]{64}', digest)
        assert re.fullmatch('[A-Za-z0-9][A-Za-z0-9._-]*', name)
        assert name not in checksums
        checksums[name] = digest
    return checksums


def main():
    metadata = json.loads((ROOT/'release.json').read_bytes())
    checksums = read_checksums(ROOT/'SHA256SUMS')
    core = metadata['assets']
    apps = metadata['optional_assets']
    assets = core + apps
    expected = {a['name']: a['sha256'] for a in assets}
    assert len(expected) == len(assets) and all(a['bytes'] > 0 for a in assets)
    app_list, = [name for name in checksums if name.startswith('SHA256SUMS-')]
    assert read_checksums(ROOT/app_list) == {a['name']: a['sha256'] for a in apps}
    for name in ('release.json', app_list):
        expected[name] = hashlib.sha256((ROOT/name).read_bytes()).hexdigest()
    assert checksums == expected
    recovery, = [a for a in core if a['name'].endswith('.img')]
    assert metadata['support_images']['recovery.img'] == {
        key: recovery[key] for key in ('bytes', 'sha256')
    }
    release = metadata['rom'].lower()
    assert metadata['tag'].endswith(f"-{release}-{metadata['release_date'].replace('-', '')}")
    assert all(a['name'].endswith(f'-{release}.zip') for a in apps)
    recipe = ROOT/'source'/release/f"tools/build/recipe-{metadata['lineageos']}.json"
    assert hashlib.sha256(recipe.read_bytes()).hexdigest() == metadata['recipe_sha256']
    exported = 0
    for manifest in (ROOT/'source').rglob('PROVENANCE.json'):
        provenance = json.loads(manifest.read_bytes())
        for row in provenance['files']:
            path = PurePosixPath(row['path'])
            assert not path.is_absolute() and '..' not in path.parts
            local = manifest.parent/Path(*path.parts)
            assert local.is_file() and hashlib.sha256(local.read_bytes()).hexdigest() == row['sha256'], row['path']
            exported += 1
    documents = [p for p in ROOT.rglob('*.md') if '.git' not in p.parts]
    for document in documents:
        text = document.read_text(encoding='utf-8')
        for link in re.findall(r'\[[^\]]*\]\(([^)]+)\)', text):
            if f"/releases/download/{metadata['tag']}/" in link:
                name = link.rsplit('/', 1)[-1]
                assert name == 'SHA256SUMS' or name in checksums, (document, name)
            if re.match(r'^(https?://|#|mailto:)', link):
                continue
            target = link.split('#')[0]
            assert (document.parent/target).exists(), (document.relative_to(ROOT), link)
    forbidden = {'.apk', '.zip', '.img', '.pk8', '.p12', '.jks', '.vhdx'}
    for path in ROOT.rglob('*'):
        if '.git' in path.parts or not path.is_file():
            continue
        assert path.suffix not in forbidden, path.relative_to(ROOT)
        data = path.read_bytes()
        assert not re.search(rb'(?m)^-----BEGIN (?:RSA |EC |OPENSSH |ENCRYPTED )?PRIVATE KEY-----|gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{22,}', data), path.relative_to(ROOT)
    print(f"PASS: {len(checksums)} checksums, {exported} source files and {len(documents)} public guides")


if __name__ == '__main__':
    main()
