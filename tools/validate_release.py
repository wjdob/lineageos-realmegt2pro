"""Check public release metadata, source hashes, links and artifact boundaries."""
from pathlib import Path, PurePosixPath
import hashlib
import json
import re
import sys

if sys.flags.isolated:
    sys.path.insert(0, str(Path(__file__).resolve().parent))
from release_names import release_names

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
    manifests = ['release.json']
    if apps:
        app_list, = [name for name in checksums if name.startswith('SHA256SUMS-')]
        assert read_checksums(ROOT/app_list) == {a['name']: a['sha256'] for a in apps}
        manifests.append(app_list)
    for name in manifests:
        expected[name] = hashlib.sha256((ROOT/name).read_bytes()).hexdigest()
    assert checksums == expected
    recovery, = [a for a in core if a['name'].endswith('.img')]
    assert metadata['support_images']['recovery.img'] == {
        key: recovery[key] for key in ('bytes', 'sha256')
    }
    release = metadata['rom'].lower()
    assert re.fullmatch(r'[a-z0-9][a-z0-9_-]*', release)
    if metadata['tag'] == 'lineage-24.0-rmx3301-native29-20261222':
        assert (release, metadata['release_date']) == ('native29', '2026-12-22')
        assert all(a['name'].endswith('-native29.zip') for a in apps)
    else:
        names = release_names(metadata['lineageos'], metadata['release_date'],
                              metadata.get('revision', 1), **metadata.get('app_versions', {}))
        assert names.pop('tag') == metadata['tag']
        assert {names.pop(k) for k in ('rom', 'support', 'recovery', 'kernel')} == {a['name'] for a in core}
        assert set(names.values()) == {a['name'] for a in apps}
    for page in ('README.md', 'releases/README.md'):
        assert f"/releases/tag/{metadata['tag']})" in (ROOT/page).read_text(encoding='utf-8'), page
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
            if re.match(r'^(https?://|mailto:)', link):
                continue
            path, _, anchor = link.partition('#')
            target = (document.parent/path).resolve() if path else document
            assert target.is_relative_to(ROOT) and target.exists(), (document.relative_to(ROOT), link)
            if anchor and target.suffix == '.md':
                headings = re.findall(r'^#{1,6} (.+)$', target.read_text(encoding='utf-8'), re.M)
                slugs = {re.sub(r'[^\w -]', '', line.lower()).replace(' ', '-') for line in headings}
                assert anchor in slugs, (document.relative_to(ROOT), link)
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
