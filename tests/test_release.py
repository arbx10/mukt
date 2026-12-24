"""Release checks. Standard library only. Run: python3 -m unittest discover -s tests

Every ZIP must equal its folder. Every checksum must be right.
Each app page must equal its template and stylesheet.
The embedded WebAssembly is checked by tests/test_apps.py, which rebuilds it.
Each page must keep its network shut.
"""
import base64
import glob
import hashlib
import html.parser
import os
import re
import shutil
import sys
import tempfile
import unittest
import zipfile

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
import build_apps  # noqa: E402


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


# The most each page rule may allow. A script hash is checked on its own.
ALLOWED = {
    'default-src': set(), 'connect-src': set(), 'base-uri': set(), 'form-action': set(),
    'script-src': {"'wasm-unsafe-eval'"}, 'style-src': {"'unsafe-inline'"}, 'font-src': {'data:'}, 'img-src': {'data:'},
}


class Policy(html.parser.HTMLParser):
    """Collect the page policies a browser would obey. Comments do not count."""

    def __init__(self):
        super().__init__()
        self.found, self.early, self.title = [], [], False

    def handle_starttag(self, tag, attrs):
        names = [name for name, _ in attrs]
        attrs = dict(attrs)
        if tag == 'meta' and len(names) != len(set(names)):
            self.early.append('meta with a repeated attribute')
        elif tag == 'meta' and (attrs.get('http-equiv') or '').lower() == 'content-security-policy':
            self.found.append(attrs.get('content') or '')
        elif not self.found and tag not in ('html', 'head', 'meta', 'title'):
            self.early.append(tag)
        self.title = tag == 'title'

    # Loose text or a stray end tag closes the head. A browser then ignores the policy.
    def handle_data(self, data):
        if not self.found and data.strip(' \t\n\f\r') and not self.title:
            self.early.append(data)

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)
        if tag == 'title':  # a browser reads on, as the title is still open
            self.early.append(tag)

    def handle_endtag(self, tag):
        if not self.found and tag != 'title':
            self.early.append(tag)
        self.title = False


def policy(page):
    """Return the rules of a page as {name: values}. Raise ValueError when any rule is loose."""
    reader = Policy()
    reader.feed(page)
    reader.close()
    if len(reader.found) != 1 or reader.early:
        raise ValueError('needs one policy, ahead of all content')
    rules = {}
    for rule in reader.found[0].split(';'):
        name, *values = rule.split() or ['']
        if not name:
            continue
        # A browser obeys the first of two equal names, so a second one only misleads.
        if name in rules or name not in ALLOWED:
            raise ValueError('repeated or unknown rule: %s' % name)
        values = [v for v in values if v != "'none'"]
        extra = [v for v in values if v not in ALLOWED[name]
                 and not (name == 'script-src' and re.fullmatch(r"'sha256-[A-Za-z0-9+/]{43}='", v))]
        if extra:
            raise ValueError('%s allows %s' % (name, extra))
        rules[name] = values
    if not {'default-src', 'base-uri', 'form-action'} <= set(rules):
        raise ValueError('a needed rule is missing')
    return rules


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
            with self.subTest(path):
                policy(read(path).decode('utf-8'))

    def test_the_policy_check_sees_each_gap(self):
        good = "default-src 'none'; font-src data:; base-uri 'none'; form-action 'none'"
        page = '<html><head><meta http-equiv="Content-Security-Policy" content="%s"></head></html>'
        self.assertEqual(policy(page % good)['font-src'], ['data:'])
        bad = [page % (good + '; ' + more) for more in (
            'img-src evil.test', 'img-src *', 'frame-src data:', "connect-src 'self'", 'style-src https:',
            "script-src 'unsafe-inline'", "font-src 'none'", 'default-src *')]
        bad += [page % good.replace("; base-uri 'none'", ''), '<!--' + page % good + '-->', page % good + page % good,
                '<script>x</script>' + page % good, 'x' + page % good, page.replace('<head>', '<head>x') % good,
                page.replace('<head>', '<head></head><body></body>') % good, page.replace('<head>', '<head></br>') % good,
                page.replace('<head>', '<head>&nbsp;') % good, page.replace('<head>', '<head><title/>') % good,
                page.replace('content=', 'content="" content=') % good,
                page.replace('http-equiv=', 'http-equiv="x" http-equiv=') % good]
        for text in bad:
            with self.subTest(text):
                self.assertRaises(ValueError, policy, text)

    def test_skill_zips_are_byte_exact(self):
        zips = build_apps.skill_zips(ROOT)
        self.assertEqual(len(zips), 7)
        with tempfile.TemporaryDirectory() as t:
            for part in ('skills', 'manifests', 'downloads'):
                shutil.copytree(os.path.join(ROOT, part), os.path.join(t, part))
            path = os.path.join(t, 'downloads', 'nodo.zip')
            for changed in (b'x' + zips['nodo.zip'], zips['nodo.zip'] + b'x', zips['flight-hunter.zip']):
                with open(path, 'wb') as f:
                    f.write(changed)
                self.assertRaises(build_apps.Stop, build_apps.skill_zips, t)
            os.remove(path)
            self.assertRaises(build_apps.Stop, build_apps.skill_zips, t)
            with open(path, 'wb') as f:
                f.write(zips['nodo.zip'])
            self.assertEqual(build_apps.skill_zips(t), zips)
            with open(os.path.join(t, 'skills', 'nodo', 'references', 'new.md'), 'w') as f:
                f.write('x')
            self.assertRaises(build_apps.Stop, build_apps.skill_zips, t)

    def test_policy_names_each_script(self):
        scripted = 0
        for path in glob.glob(os.path.join(ROOT, 'apps', '*', 'index.html')):
            page = read(path)
            rules = policy(page.decode('utf-8'))
            want = ["'sha256-%s'" % script_hash(s).decode('ascii') for s in inline_scripts(page)]
            allowed = [v for v in rules.get('script-src', []) if v != "'wasm-unsafe-eval'"]
            self.assertEqual(allowed, want, path)
            self.assertEqual("'wasm-unsafe-eval'" in rules.get('script-src', []), b'WebAssembly.' in page, path)
            scripted += len(want)
        self.assertEqual(scripted, 4)


if __name__ == '__main__':
    unittest.main()
