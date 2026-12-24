"""Release checks. Standard library only. Run: python3 -m unittest discover -s tests

Every ZIP must equal its folder. Every checksum must be right.
Each app page must equal its template and stylesheet.
The embedded WebAssembly is checked by tests/test_apps.py, which rebuilds it.
Each page must keep its network shut.
"""
import base64
import glob
import hashlib
import os
import re
import unittest
import zipfile

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))


def read(*parts):
    with open(os.path.join(ROOT, *parts), 'rb') as f:
        return f.read()


def tree(folder):
    top = os.path.join(ROOT, folder)
    found = {}
    for base, dirs, names in os.walk(top):
        dirs[:] = [d for d in dirs if d != '__pycache__']
        for name in names:
            path = os.path.join(base, name)
            found[os.path.relpath(path, top).replace(os.sep, '/')] = read(path)
    return found


def inline_scripts(page):
    return re.findall(rb'<script\b[^>]*>(.*?)</script>', page, re.S)


def script_hash(script):
    return base64.b64encode(hashlib.sha256(script).digest())


class Release(unittest.TestCase):
    def test_zips_equal_folders(self):
        for kind, where in (('skills', 'downloads'), ('apps', 'apps/downloads')):
            zips = glob.glob(os.path.join(ROOT, where, '*.zip'))
            self.assertTrue(zips)
            for path in zips:
                with zipfile.ZipFile(path) as z:
                    self.assertEqual(len(z.namelist()), len(set(z.namelist())), path)
                    held = {n: z.read(n) for n in z.namelist()}
                folder = min(held).split('/')[0]
                want = {'%s/%s' % (folder, n): body for n, body in tree('%s/%s' % (kind, folder)).items()}
                self.assertEqual(sorted(held), sorted(want), path)
                stale = [n for n in held if held[n] != want[n]]
                self.assertEqual(stale, [], 'rebuild %s' % path)

    def test_checksums(self):
        for base in ('.', 'apps'):
            lines = read(base, 'SHA256SUMS').decode('ascii').splitlines()
            listed = {name: digest for digest, name in (line.split('  ', 1) for line in lines)}
            on_disk = {'downloads/' + os.path.basename(p) for p in glob.glob(os.path.join(ROOT, base, 'downloads', '*.zip'))}
            self.assertEqual(set(listed), on_disk)
            for name, digest in listed.items():
                self.assertEqual(hashlib.sha256(read(base, name)).hexdigest(), digest, name)

    def test_manifests_match_folders(self):
        skills = {os.path.basename(os.path.dirname(p)) for p in glob.glob(os.path.join(ROOT, 'skills', '*', 'LICENSE'))}
        listed = {os.path.basename(p)[:-4] for p in glob.glob(os.path.join(ROOT, 'manifests', '*.txt'))}
        zips = {os.path.basename(p)[:-4] for p in glob.glob(os.path.join(ROOT, 'downloads', '*.zip'))}
        self.assertEqual(listed, skills)
        self.assertEqual(zips - {'knotmemo'}, skills)
        for path in glob.glob(os.path.join(ROOT, 'manifests', '*.txt')):
            name = os.path.basename(path)[:-4]
            self.assertEqual(sorted(read(path).decode('ascii').split()), sorted(tree('skills/' + name)), name)

    def test_pages_match_templates(self):
        for path in glob.glob(os.path.join(ROOT, 'apps', '*', 'index.template.html')):
            app = os.path.dirname(path)
            page, want = read(app, 'index.html'), read(path)
            if b'__WASM_BASE64__' in want:
                wasm = re.search(rb"atob\('([A-Za-z0-9+/=]+)'\)", page).group(1)
                want = want.replace(b'__WASM_BASE64__', wasm, 1)
            want = want.replace(b'/*FOREVER*/', read(app, 'forever.css'), 1)
            for script in inline_scripts(want):
                want = want.replace(b'__SCRIPT_SHA256__', script_hash(script), 1)
            self.assertTrue(page == want, 'rebuild %s' % os.path.basename(app))

    def test_pages_keep_the_network_shut(self):
        pages = glob.glob(os.path.join(ROOT, 'apps', '*', 'index.html'))
        pages.append(os.path.join(ROOT, 'design', 'catalogue.html'))
        for path in pages:
            text = read(path).decode('utf-8')
            policy = re.search(r'http-equiv="Content-Security-Policy" content="([^"]+)"', text).group(1)
            rules = {r.split()[0]: r.split()[1:] for r in policy.split(';') if r.strip()}
            self.assertEqual(rules['default-src'], ["'none'"], path)
            self.assertEqual(rules.get('connect-src', ["'none'"]), ["'none'"], path)
            self.assertEqual(rules['base-uri'], ["'none'"], path)
            self.assertEqual(rules['form-action'], ["'none'"], path)
            self.assertNotRegex(policy, r'https?:|\*')

    def test_policy_names_each_script(self):
        scripted = 0
        for path in glob.glob(os.path.join(ROOT, 'apps', '*', 'index.html')):
            page = read(path)
            policy = re.search(rb'http-equiv="Content-Security-Policy" content="([^"]+)"', page).group(1).decode('ascii')
            rules = {r.split()[0]: r.split()[1:] for r in policy.split(';') if r.strip()}
            want = ["'sha256-%s'" % script_hash(s).decode('ascii') for s in inline_scripts(page)]
            allowed = [v for v in rules.get('script-src', []) if v != "'wasm-unsafe-eval'"]
            self.assertEqual(allowed, want, path)
            self.assertEqual("'wasm-unsafe-eval'" in rules.get('script-src', []), b'WebAssembly.' in page, path)
            scripted += len(want)
        self.assertEqual(scripted, 4)


if __name__ == '__main__':
    unittest.main()
