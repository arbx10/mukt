"""Fill the app pages, then make the app ZIPs and both SHA256SUMS files.

Python 3 standard library only. tools/build-apps.sh compiles the cores, then runs this.
Each ZIP holds one app folder in name order, with fixed times and modes.
Compressed bytes depend on the zlib inside Python, so they can differ between machines.
So a ZIP that already holds the right files is kept as it is.
Skill ZIPs come from the Rust packager. This tool never makes them.
It signs one only when every byte matches its folder and manifest.
The packager alone checks the text inside.

Usage: python3 tools/build_apps.py WASM_DIR [--check]
"""
import base64
import glob
import hashlib
import io
import os
import re
import struct
import sys
import zipfile
import zlib

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
CSS, WASM, HASH = b'/*FOREVER*/', b'__WASM_BASE64__', b'__SCRIPT_SHA256__'
MUST = {'CREDITS.md', 'LICENSE', 'README.md', 'UBUNTU-LICENCE.txt', 'forever.css', 'index.html', 'index.template.html'}
MAY = {'core.rs', 'nodo.escript'}
# Old links must keep working. Each old ZIP is a copy of its NODO ZIP.
OLD = {'knotmemo': 'nodo', 'knotmemo-chat': 'nodo-chat'}


class Stop(Exception):
    pass


def need(ok, message):
    if not ok:
        raise Stop(message)


def read(path):
    if not os.path.isfile(path):
        return None
    with open(path, 'rb') as f:
        return f.read()


def fill(app, template, css, wasm):
    """Put in the stylesheet, then the WebAssembly, then the hash of the finished script."""
    need(template.count(CSS) == 1, '%s: the template needs one stylesheet mark' % app)
    need(template.count(WASM) == (wasm is not None), '%s: core.rs and the WebAssembly mark must go together' % app)
    page = template.replace(CSS, css)
    if wasm is not None:
        page = page.replace(WASM, base64.b64encode(wasm))
    scripts = re.findall(rb'<script>(.*?)</script>', page, re.S)
    need(len(scripts) == page.count(b'<script') == page.count(HASH) <= 1, '%s: each page takes one plain script and one hash mark' % app)
    if scripts:
        page = page.replace(HASH, base64.b64encode(hashlib.sha256(scripts[0]).digest()))
    return page


def container(items):
    """Return a ZIP for (name, body, deflated body) items: 1 January 1980, mode 644, no extras."""
    data, index = b'', b''
    for name, body, packed in items:
        name = name.encode('ascii')
        common = struct.pack('<HHHHHIIIHH', 20, 0, 8, 0, 33, zlib.crc32(body), len(packed), len(body), len(name), 0)
        index += b'PK\1\2' + bytes((20, 3)) + common + struct.pack('<HHHII', 0, 0, 0, 0o100644 << 16, len(data)) + name
        data += b'PK\3\4' + common + name + packed
    return data + index + b'PK\5\6' + struct.pack('<HHHHIIH', 0, 0, len(items), len(items), len(index), len(data), 0)


def deflate(body):
    squeeze = zlib.compressobj(9, zlib.DEFLATED, -15)
    return squeeze.compress(body) + squeeze.flush()


def holds(raw, files):
    """True when raw is the ZIP we would build, whichever zlib packed it."""
    items, at = [], 0
    try:
        with zipfile.ZipFile(io.BytesIO(raw)) as z:
            sizes = [(i.filename, i.compress_size) for i in z.infolist()]
        if [name for name, _ in sizes] != [name for name, _ in files]:
            return False
        for (name, size), (_, body) in zip(sizes, files):
            at += 30 + len(name)
            packed = raw[at:at + size]
            at += size
            stream = zlib.decompressobj(-15)
            if stream.decompress(packed) != body or not stream.eof or stream.unused_data:
                return False
            items.append((name, body, packed))
    except (zipfile.BadZipFile, zlib.error):
        return False
    return container(items) == raw


def stored(files):
    """Return the ZIP that skills/maintain-open-core/scripts/package.rs makes: stored, no host details."""
    data, index = b'', b''
    for name, body in files:
        name = name.encode('ascii')
        common = struct.pack('<HHHHHIIIHH', 20, 0, 0, 0, 33, zlib.crc32(body), len(body), len(body), len(name), 0)
        index += b'PK\1\2' + struct.pack('<H', 20) + common + bytes(10) + struct.pack('<I', len(data)) + name
        data += b'PK\3\4' + common + name + body
    return data + index + b'PK\5\6' + struct.pack('<HHHHIIH', 0, 0, len(files), len(files), len(index), len(data), 0)


def skill_zips(root):
    """Return the skill ZIPs as {name: bytes}. Stop at any that is missing or differs from its folder."""
    zips, skills = {}, {}
    for path in sorted(glob.glob(os.path.join(root, 'manifests', '*.txt'))):
        skill = os.path.basename(path)[:-4]
        folder = os.path.join(root, 'skills', skill)
        listed = sorted(read(path).decode('ascii').split())
        found = [os.path.join(base, n) for base, _, names in os.walk(folder) for n in names]
        need(not any(os.path.islink(f) for f in found), 'skills/%s: symlink forbidden' % skill)
        need(sorted(os.path.relpath(f, folder).replace(os.sep, '/') for f in found) == listed,
             'skills/%s differs from its manifest' % skill)
        skills[skill] = stored([('%s/%s' % (skill, n), read(os.path.join(folder, n))) for n in listed])
    on_disk = {os.path.basename(p)[:-4] for p in glob.glob(os.path.join(root, 'downloads', '*.zip'))}
    need(on_disk <= set(skills) | set(OLD), 'no skill for %s' % ', '.join(sorted(on_disk - set(skills) - set(OLD))))
    for name in sorted(skills) + [old for old, new in OLD.items() if new in skills]:
        zips[name + '.zip'] = read(os.path.join(root, 'downloads', name + '.zip'))
        need(zips[name + '.zip'] == skills[OLD.get(name, name)],
             'downloads/%s.zip is missing or differs from its folder' % name)
    return zips


def sums(zips):
    return ''.join('%s  downloads/%s\n' % (hashlib.sha256(zips[n]).hexdigest(), n) for n in sorted(zips)).encode('ascii')


def build(root, wasm_dir):
    """Return every built file as {path: bytes}."""
    out, zips = {}, {}
    for path in sorted(glob.glob(os.path.join(root, 'apps', '*', 'index.template.html'))):
        folder = os.path.dirname(path)
        app = os.path.basename(folder)
        names = set(os.listdir(folder)) | {'index.html'}
        need(MUST <= names, '%s: missing %s' % (app, ', '.join(sorted(MUST - names))))
        need(names <= MUST | MAY, '%s: unexpected %s' % (app, ', '.join(sorted(names - MUST - MAY))))
        body = {n: read(os.path.join(folder, n)) for n in names}
        wasm = read(os.path.join(wasm_dir, app + '.wasm')) if 'core.rs' in names else None
        need('core.rs' not in names or wasm, '%s: no compiled WebAssembly' % app)
        body['index.html'] = fill(app, body['index.template.html'], body['forever.css'], wasm)
        out['apps/%s/index.html' % app] = body['index.html']
        files = [('%s/%s' % (app, n), body[n]) for n in sorted(names)]
        now = read(os.path.join(root, 'apps', 'downloads', app + '.zip'))
        keep = now is not None and holds(now, files)
        zips[app + '.zip'] = now if keep else container([(n, b, deflate(b)) for n, b in files])
    need(zips, 'no apps found')
    on_disk = {os.path.basename(p) for p in glob.glob(os.path.join(root, 'apps', 'downloads', '*.zip'))}
    for old, new in OLD.items():
        zips[old + '.zip'] = zips[new + '.zip']
    need(on_disk <= set(zips), 'no app folder for %s' % ', '.join(sorted(on_disk - set(zips))))
    for name in zips:
        out['apps/downloads/' + name] = zips[name]
    out['apps/SHA256SUMS'] = sums(zips)
    out['SHA256SUMS'] = sums(skill_zips(root))
    return out


def main(argv):
    if len(argv) not in (1, 2) or argv[1:] not in ([], ['--check']):
        print('Usage: python3 tools/build_apps.py WASM_DIR [--check]', file=sys.stderr)
        return 2
    try:
        out = build(ROOT, argv[0])
    except Stop as e:
        print('build-apps: %s' % e, file=sys.stderr)
        return 1
    stale = [name for name in out if read(os.path.join(ROOT, name)) != out[name]]
    if argv[1:]:
        for name in stale:
            print('build-apps: out of step: %s' % name)
        if stale:
            print('build-apps: run sh tools/build-apps.sh')
            return 1
    else:
        for name in stale:
            with open(os.path.join(ROOT, name), 'wb') as f:
                f.write(out[name])
            print('build-apps: wrote %s' % name)
    print('build-apps: in step')
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
