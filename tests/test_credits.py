"""Credits tests. Standard library only. Run: python3 -m unittest discover -s tests

credits.json is the one source. CREDITS.md, its folder copies and the README block must match it.
Each app page and template footer must show the places notice and name.
Every shipped ZIP must carry CREDITS.md and LICENSE, equal to the repo root copies.
"""
import glob
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
import zipfile

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
import credits as C   # noqa: E402

HOLDER = 'Copyright (c) 2026 Aparajit Basu'
# Old KnotMemo links must keep working. Each old ZIP is a copy of its NODO ZIP.
OLD_ZIPS = {
    os.path.join('downloads', 'knotmemo.zip'): os.path.join('downloads', 'nodo.zip'),
    os.path.join('apps', 'downloads', 'knotmemo.zip'): os.path.join('apps', 'downloads', 'nodo.zip'),
    os.path.join('apps', 'downloads', 'knotmemo-chat.zip'): os.path.join('apps', 'downloads', 'nodo-chat.zip'),
}
# Old folder pages stay too. Each one links to its NODO folder.
OLD_PAGES = {
    os.path.join('skills', 'knotmemo', 'SKILL.md'): '../nodo/SKILL.md',
    os.path.join('apps', 'knotmemo', 'README.md'): '../nodo/',
    os.path.join('apps', 'knotmemo-chat', 'README.md'): '../nodo-chat/',
}


def read(path):
    with open(path, encoding='utf-8') as f:
        return f.read()


def run_check(root):
    return subprocess.run([sys.executable, os.path.join(root, 'tools', 'credits.py'), '--check'],
                          capture_output=True, text=True).returncode


def copy_min(dst):
    """Copy just what credits.py needs into dst."""
    os.makedirs(os.path.join(dst, 'tools'))
    shutil.copy(os.path.join(ROOT, 'tools', 'credits.py'), os.path.join(dst, 'tools'))
    for name in ('credits.json', 'README.md', 'CREDITS.md'):
        shutil.copy(os.path.join(ROOT, name), dst)


class Credits(unittest.TestCase):
    def test_in_step(self):
        self.assertEqual(run_check(ROOT), 0, 'run python3 tools/credits.py')

    def test_files_show_every_value(self):
        c = C.load()
        credits, readme = read(os.path.join(ROOT, 'CREDITS.md')), read(os.path.join(ROOT, 'README.md'))
        for k in C.FIELDS:
            if c[k]:
                self.assertIn(c[k], credits, k)
                self.assertIn(c[k], readme, k)
        self.assertEqual(readme.count(C.START), 1)
        self.assertEqual(readme.count(C.END), 1)

    def test_says_free_and_mit(self):
        for name in ('CREDITS.md', 'README.md'):
            self.assertIn('free and open source, under the mit licence', read(os.path.join(ROOT, name)).lower())

    def test_json_drift_fails(self):
        with tempfile.TemporaryDirectory() as t:
            copy_min(t)
            p = os.path.join(t, 'credits.json')
            data = json.loads(read(p))
            data['name'] = 'Someone Else'
            with open(p, 'w', encoding='utf-8') as f:
                json.dump(data, f)
            self.assertEqual(run_check(t), 1)

    def test_hand_edit_fails(self):
        for name in ('CREDITS.md', 'README.md'):
            with tempfile.TemporaryDirectory() as t:
                copy_min(t)
                p = os.path.join(t, name)
                text = read(p).replace('## Credits', '## Credit', 1) if name == 'README.md' else read(p) + 'A hand edit.\n'
                with open(p, 'w', encoding='utf-8') as f:
                    f.write(text)
                self.assertEqual(run_check(t), 1, name)

    def test_empty_phone_drops(self):
        c = dict(C.load(), phone='')
        for text in (C.render_credits(c), C.render_block(c)):
            self.assertNotIn('phone', text.lower())

    def test_places_notice(self):
        """The places notice names the six places and never touches a licence text."""
        c = C.load()
        self.assertTrue(c['places'])
        for place in ('India', 'USA', 'UK', 'EU', 'Singapore', 'Canada'):
            self.assertIn(place, c['places'], place)
        self.assertIn('We do not offer it for use in Quebec.', c['places'])
        self.assertIn('does not change the MIT licence', c['places'])
        licence = read(os.path.join(ROOT, 'LICENSE'))
        self.assertNotIn(c['places'], licence)
        self.assertIn('free of charge, to any person', licence)

    def test_app_footers(self):
        """Each app footer, and the catalogue's, is written by hand. It must still match credits.json."""
        c = C.load()
        apps = [d for d in C.folders() if d.split(os.sep)[0] == 'apps']
        self.assertTrue(apps)
        lines = (c['places'], 'Made by %s.' % c['name'])
        pages = [os.path.join(d, page) for d in apps for page in ('index.template.html', 'index.html')]
        pages.append(os.path.join('design', 'catalogue.html'))
        stale = [p for p in pages if not all(line in read(os.path.join(ROOT, p)) for line in lines)]
        self.assertEqual(stale, [], 'edit these footers to match credits.json, then rebuild each page')

    def test_readme_notices(self):
        """Each README notice near the top is written by hand too."""
        line = '\n> %s\n' % C.load()['places']
        paths = ['README.md', os.path.join('apps', 'README.md'), os.path.join('design', 'README.md')]
        paths += [os.path.join(d, 'README.md') for d in C.folders() if d.split(os.sep)[0] == 'apps']
        self.assertEqual(len(paths), 8)
        for path in paths:
            text = read(os.path.join(ROOT, path))
            self.assertIn(line, text[:1500], path)
            self.assertEqual(text.count('Made for India'), text.count(C.load()['places']), path)

    def test_empty_places_drops(self):
        c = dict(C.load(), places='')
        for text in (C.render_credits(c), C.render_block(c)):
            self.assertNotIn('Singapore', text)
            self.assertNotIn('Canada', text)

    def test_about_line(self):
        """A filled about line sits once in README.md, right under "Made by". CREDITS.md never carries it."""
        c, readme = C.load(), read(os.path.join(ROOT, 'README.md'))
        about = c['about'] + '\n\n' if c['about'] else ''
        self.assertEqual(readme.count('Made by %s.\n\n%s- ' % (C.who(c), about)), 1)
        if about:
            self.assertEqual(readme.count(c['about']), 1)
            self.assertNotIn(c['about'], read(os.path.join(ROOT, 'CREDITS.md')))

    def test_empty_about_drops(self):
        c = dict(C.load(), about='A test line.')
        self.assertIn('Made by %s.\n\nA test line.\n\n- ' % C.who(c), C.render_block(c))
        self.assertIn('Made by %s.\n\n- ' % C.who(c), C.render_block(dict(c, about='')))

    def test_licence_holder_everywhere(self):
        licences = [os.path.join(ROOT, 'LICENSE')] + glob.glob(os.path.join(ROOT, '*', '*', 'LICENSE'))
        self.assertGreater(len(licences), 1)
        for p in licences:
            self.assertIn(HOLDER, read(p), p)
            self.assertEqual(read(p), read(os.path.join(ROOT, 'LICENSE')), p)

    def test_every_folder_has_credits(self):
        for d in C.folders():
            self.assertEqual(read(os.path.join(ROOT, d, 'CREDITS.md')), read(os.path.join(ROOT, 'CREDITS.md')), d)

    def test_manifests_list_credits(self):
        for m in glob.glob(os.path.join(ROOT, 'manifests', '*.txt')):
            self.assertIn('CREDITS.md', read(m).split('\n'), m)


class Packs(unittest.TestCase):
    def test_zips_carry_credits(self):
        zips = glob.glob(os.path.join(ROOT, 'downloads', '*.zip')) + glob.glob(os.path.join(ROOT, 'apps', 'downloads', '*.zip'))
        self.assertTrue(zips)
        for z in zips:
            rel = os.path.relpath(z, ROOT)
            name = os.path.basename(OLD_ZIPS.get(rel, rel))[:-4]
            with zipfile.ZipFile(z) as f:
                for extra in ('CREDITS.md', 'LICENSE'):
                    member = '%s/%s' % (name, extra)
                    self.assertIn(member, f.namelist(), z)
                    self.assertEqual(f.read(member).decode('utf-8'), read(os.path.join(ROOT, extra)), member)

    def test_old_zips_match(self):
        for old, new in OLD_ZIPS.items():
            with open(os.path.join(ROOT, old), 'rb') as a, open(os.path.join(ROOT, new), 'rb') as b:
                self.assertEqual(a.read(), b.read(), 'copy %s over %s' % (new, old))

    def test_old_pages_point_to_nodo(self):
        for old, link in OLD_PAGES.items():
            page = os.path.join(ROOT, old)
            self.assertIn('](%s)' % link, read(page), old)
            self.assertTrue(os.path.exists(os.path.join(os.path.dirname(page), link)), old)


if __name__ == '__main__':
    unittest.main()
