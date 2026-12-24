"""App build checks. Standard library only. Run: python3 -m unittest discover -s tests

The full rebuild needs Rust 1.100.1 with the wasm target. Without it that one test is skipped.
The other tests need no compiler. They take the WebAssembly from the shipped pages.
The chat adapter tests need escript from Erlang/OTP 27 or later on PATH.
Without it they are skipped.
"""
import base64
import glob
import html.parser
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import unittest

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
NEEDS_RUST = 3  # the exit code of tools/build-apps.sh when the right Rust is missing


def read(*parts):
    with open(os.path.join(ROOT, *parts), 'rb') as f:
        return f.read()


class Build(unittest.TestCase):
    def test_rebuild_is_in_step(self):
        run = subprocess.run(['sh', os.path.join(ROOT, 'tools', 'build-apps.sh'), '--check'],
                             capture_output=True, text=True)
        if run.returncode == NEEDS_RUST:
            self.skipTest(run.stderr.strip())
        self.assertEqual(run.returncode, 0, run.stdout + run.stderr)
        self.assertIn('build-apps: in step', run.stdout)

    @unittest.skipIf(os.name == 'nt', 'needs a POSIX shell')
    def test_other_rust_stops(self):
        with tempfile.TemporaryDirectory() as t:
            fake = os.path.join(t, 'rustc')
            with open(fake, 'w', encoding='ascii') as f:
                f.write('#!/bin/sh\necho "rustc 1.99.0 (made up)"\n')
            os.chmod(fake, 0o755)
            env = dict(os.environ, PATH=t + os.pathsep + os.environ['PATH'])
            run = subprocess.run(['sh', os.path.join(ROOT, 'tools', 'build-apps.sh')],
                                 capture_output=True, text=True, env=env)
        self.assertEqual(run.returncode, NEEDS_RUST)
        self.assertEqual(run.stdout, '')
        self.assertIn('needs rustc 1.100.1, found 1.99.0', run.stderr)


# Calls that would reach the network or keep data in the browser.
CALLS = (r'\bfetch\s*\(', r'\bXMLHttpRequest\b', r'\bWebSocket\b', r'\bEventSource\b', r'\bsendBeacon\b',
         r'\blocalStorage\b', r'\bsessionStorage\b', r'\bindexedDB\b', r'\bdocument\s*\.\s*cookie\b',
         r'\bcookieStore\b', r'\bcaches\b', r'\bserviceWorker\b', r'\bimportScripts\b', r'\bimport\s*\(',
         r'\bRTCPeerConnection\b', r'\bwindow\s*\.\s*open\s*\(', r'\blocation\s*\.\s*(?:assign|replace)\s*\(',
         r'\blocation(?:\s*\.\s*href)?\s*=(?!=)')
# The only web addresses in any page. Neither is ever loaded.
ADDRESSES = {
    'http://www.w3.org/2000/svg',  # the name of the SVG format, on the Freedom Grants drawing
    'https://example.com/mira',  # made up card text, shown and exported by NODO for chat
}
LINKS = ('src', 'srcset', 'href', 'xlink:href', 'poster', 'data', 'action', 'formaction', 'ping', 'background')


class Reader(html.parser.HTMLParser):
    def __init__(self):
        super().__init__()
        self.links, self.scripts, self.styles, self.inside = [], '', '', ''

    def handle_starttag(self, tag, attrs):
        self.inside = tag
        self.links += [value or '' for name, value in attrs if name in LINKS]
        # A frame, an embedded page or a timed redirect could load something else.
        if tag in ('iframe', 'frame', 'object', 'embed') or any(name == 'srcdoc' for name, value in attrs):
            self.links.append('<%s>' % tag)
        if tag == 'meta' and any(name == 'http-equiv' and (value or '').lower() == 'refresh' for name, value in attrs):
            self.links.append('meta refresh')
        self.styles += ''.join(value or '' for name, value in attrs if name == 'style')
        self.scripts += ''.join('\n%s' % value for name, value in attrs if name.startswith('on'))

    def handle_endtag(self, tag):
        self.inside = ''

    def handle_data(self, data):
        if self.inside == 'script':
            self.scripts += data
        elif self.inside == 'style':
            self.styles += data


def reaches_out(page):
    """List every network or storage use in a page."""
    reader = Reader()
    reader.feed(page)
    reader.close()
    script = re.sub(r"atob\('[A-Za-z0-9+/=]*'\)", 'atob()', reader.scripts)
    found = [call for call in CALLS if re.search(call, script)]
    # Links may only jump within the page. Nothing else is loaded by address.
    found += [link for link in reader.links if not link.startswith('#')]
    # Scripts may only link to a file they made themselves, for a download.
    made = ('URL.createObjectURL(', 'url') if 'const url=URL.createObjectURL(' in script else ('URL.createObjectURL(',)
    found += [to for to in re.findall(r'\.(?:src|href)\s*=(?!=)\s*([^;,]+)', script)
              if not to.startswith(made)]
    # Styles may only use the fonts inside them.
    found += [use[:60] for use in re.findall(r'url\(\s*["\']?([^)"\']+)', reader.styles)
              if not use.startswith('data:font/ttf;base64,')]
    found += re.findall(r'@import[^;]*', reader.styles)
    found += [a for a in re.findall(r'\b(?:https?|wss?):[^\s"\'<>)]+', page) if a not in ADDRESSES]
    return found


class Offline(unittest.TestCase):
    """Backs the README claims: no network request, no stored data, nothing remote."""

    def test_pages_make_no_network_or_storage_call(self):
        pages = glob.glob(os.path.join(ROOT, 'apps', '*', 'index.html'))
        self.assertEqual(len(pages), 5)
        for path in pages:
            self.assertEqual(reaches_out(read(path).decode('utf-8')), [], path)

    def test_the_check_sees_each_kind(self):
        calls = ("fetch('x')", 'new XMLHttpRequest', 'new WebSocket(x)', 'new EventSource(x)', 'navigator.sendBeacon(x)',
                 'localStorage.x=1', 'sessionStorage.x=1', 'indexedDB.open(x)', 'document.cookie=1', 'cookieStore.set(x)',
                 'caches.open(x)', 'navigator.serviceWorker', 'importScripts(x)', 'import(x)', "a.src='x.png'",
                 'new RTCPeerConnection()', "window.open('x')", "location.assign('x')", "location.replace('x')",
                 "location.href='x'", "location='x'")
        bad = ['<script>%s</script>' % call for call in calls]
        bad += ['<button onclick="%s">x</button>' % calls[0], '<script src="x.js"></script>', '<img src="//example.com/x">',
                '<link href="http://example.com/x.css">', '<style>a{background:url(x.png)}</style>',
                '<style>@import "x.css"</style>', '<p>https://example.com/other</p>',
                '<meta http-equiv="refresh" content="0;url=x">', '<iframe srcdoc="x"></iframe>', '<embed>']
        for page in bad:
            self.assertNotEqual(reaches_out(page), [], page)
        self.assertEqual(reaches_out('<a href="#top">x</a><script>a.href=URL.createObjectURL(b)</script>'), [])


class Adapter(unittest.TestCase):
    """Runs apps/nodo-chat/nodo.escript."""

    @classmethod
    def setUpClass(cls):
        tool = shutil.which('escript')
        if not tool:
            raise unittest.SkipTest('no escript on PATH, needs Erlang/OTP 27 or later')
        with tempfile.TemporaryDirectory() as t:
            ask = os.path.join(t, 'ask.escript')
            with open(ask, 'w', encoding='ascii') as f:
                f.write('#!/usr/bin/env escript\nmain(_) -> io:format("~s",[erlang:system_info(otp_release)]).\n')
            release = subprocess.run([tool, ask], capture_output=True, text=True).stdout.strip()
        if not release.isdigit() or int(release) < 27:
            raise unittest.SkipTest('needs Erlang/OTP 27 or later, found %s' % (release or 'none'))
        cls.command = [tool, os.path.join(ROOT, 'apps', 'nodo-chat', 'nodo.escript')]

    def test_self_test(self):
        run = subprocess.run(self.command + ['--test'], capture_output=True, text=True)
        self.assertEqual((run.returncode, run.stdout), (0, 'Seven checks passed.\n'), run.stderr)

    def test_long_lines_are_refused(self):
        def ping(number, size=0):
            line = b'{"jsonrpc":"2.0","method":"ping","id":%d}' % number
            return line + b' ' * (size - len(line)) + b'\n'
        # A line may hold 65,535 bytes, or 65,536 with its line end.
        lines = ping(1) + ping(2, 65535) + ping(3, 65536) + b'x' * 1000000 + b'\n' + ping(4)
        run = subprocess.run(self.command, input=lines, capture_output=True)
        replies = [json.loads(line) for line in run.stdout.splitlines()]
        self.assertEqual([reply['id'] for reply in replies], [1, 2, None, None, 4])
        self.assertEqual([reply['error']['message'] for reply in replies[2:4]], ['Request too large'] * 2)
        self.assertEqual(run.returncode, 0)


class Backpressure(Adapter):
    """A client that never reads its replies must not fill the adapter's memory."""
    test_self_test = test_long_lines_are_refused = None

    @unittest.skipIf(os.name == 'nt', 'needs POSIX pipes')
    def test_a_stalled_client_is_held_back(self):
        ping, limit = b'{"jsonrpc":"2.0","method":"ping","id":1}\n' * 1500, 8 * 1024 * 1024
        run = subprocess.Popen(self.command, stdin=subprocess.PIPE, stdout=subprocess.PIPE)
        try:
            os.set_blocking(run.stdin.fileno(), False)
            sent, moved = 0, time.monotonic()
            while sent < limit and time.monotonic() - moved < 4:
                try:
                    sent += os.write(run.stdin.fileno(), ping)
                    moved = time.monotonic()
                except BlockingIOError:
                    time.sleep(0.05)
            self.assertIsNone(run.poll())
            self.assertGreater(sent, 0)
            self.assertLess(sent, limit)
        finally:
            run.kill()
            run.stdout.close()
            run.stdin.close()
            run.wait()


class Pages(unittest.TestCase):
    def test_nodo_sort_button_says_what_it_shows(self):
        page = read('apps', 'nodo', 'index.html').decode('utf-8')
        button = re.search(r'<button id="sort"([^>]*)>(.*?)</button>', page, re.S)
        shown = re.search(r'<span id="order">([^<]+)</span>', button.group(2)).group(1)
        self.assertIn(shown, re.search(r'aria-label="([^"]*)"', button.group(1)).group(1))
        self.assertIn("const shown=reverse?'Z to A':'A to Z';", page)
        self.assertIn("$('order').textContent=shown;", page)
        self.assertIn("$('sort').setAttribute('aria-label','Sort order: '+shown);", page)

    def test_nodo_card_view_has_its_own_main_heading(self):
        page = read('apps', 'nodo', 'index.html').decode('utf-8')
        # An open card hides the list heading, so the card needs one.
        book = re.search(r'<section class="book" id="book"[^>]*>(.*?)</section>', page, re.S).group(1)
        self.assertEqual(re.findall(r'<(h[1-6])', book), ['h1'])
        card = page[page.index("$('profile').innerHTML="):page.index("const boxes=")]
        self.assertEqual(re.findall(r'<(h[1-6])', card), ['h1', 'h2'])
        self.assertIn('<h1 id="name" tabindex="-1">', card)

    def test_founder_atlas_tabs_skip_no_heading_level(self):
        for name in ('index.template.html', 'index.html'):
            page = read('apps', 'founder-atlas', name).decode('utf-8')
            self.assertNotRegex(page, r'<h[3-6]')

    def test_founder_atlas_landmarks(self):
        page = read('apps', 'founder-atlas', 'index.html').decode('utf-8')
        self.assertRegex(page, r'<div class="tools" role="search">\s*<input id="find"')
        main = re.search(r'<main id="main"[^>]*>(.*?)</main>', page, re.S).group(1)
        for part in ('id="mode"', 'id="notice" role="status"', 'id="view"'):
            self.assertIn(part, main)
        # Drawing a view must not wipe the notices.
        self.assertNotRegex(page, r"el\('main'\)\.(innerHTML|textContent)")

    def test_founder_atlas_refuses_a_damaged_file(self):
        page = read('apps', 'founder-atlas', 'index.html').decode('utf-8')
        # f.text() would swap each bad byte for a filler letter and open the file.
        self.assertIn("new TextDecoder('utf-8',{fatal:true}).decode(await f.arrayBuffer())", page)
        self.assertNotIn('f.text()', page)


class Fill(unittest.TestCase):
    """Runs tools/build_apps.py on a copy of the tree."""

    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root, self.wasm = os.path.join(temp.name, 'tree'), os.path.join(temp.name, 'wasm')
        os.mkdir(self.root)
        os.mkdir(self.wasm)
        for name in ('apps', 'downloads', 'manifests', 'skills', 'tools'):
            shutil.copytree(os.path.join(ROOT, name), os.path.join(self.root, name))
        shutil.copy(os.path.join(ROOT, 'SHA256SUMS'), self.root)
        for core in glob.glob(os.path.join(ROOT, 'apps', '*', 'core.rs')):
            app = os.path.basename(os.path.dirname(core))
            text = re.search(rb"atob\('([A-Za-z0-9+/=]+)'\)", read('apps', app, 'index.html')).group(1)
            with open(os.path.join(self.wasm, app + '.wasm'), 'wb') as f:
                f.write(base64.b64decode(text))

    def run_tool(self, *flags):
        return subprocess.run([sys.executable, os.path.join(self.root, 'tools', 'build_apps.py'), self.wasm, *flags],
                              capture_output=True, text=True)

    def path(self, *parts):
        return os.path.join(self.root, *parts)

    def test_drift_is_found_then_mended(self):
        self.assertEqual(self.run_tool('--check').returncode, 0)
        for name in ('apps/nodo/index.html', 'apps/downloads/nodo.zip', 'apps/downloads/knotmemo.zip',
                     'apps/SHA256SUMS', 'SHA256SUMS'):
            with open(self.path(name), 'rb') as f:
                good = f.read()
            with open(self.path(name), 'ab') as f:
                f.write(b'x')
            check = self.run_tool('--check')
            self.assertEqual(check.returncode, 1, name)
            self.assertIn('out of step: %s\n' % name, check.stdout)
            self.assertEqual(self.run_tool().returncode, 0, name)
            self.assertEqual(self.run_tool('--check').returncode, 0, name)
            if not name.endswith('.zip'):  # zlib builds differ, so a new ZIP may too
                with open(self.path(name), 'rb') as f:
                    self.assertEqual(f.read(), good, name)

    def test_missing_zip_is_found(self):
        os.remove(self.path('apps', 'downloads', 'album-shelf.zip'))
        self.assertIn('out of step: apps/downloads/album-shelf.zip', self.run_tool('--check').stdout)

    def test_stray_file_stops(self):
        with open(self.path('apps', 'nodo', 'notes.txt'), 'w', encoding='ascii') as f:
            f.write('stray')
        run = self.run_tool()
        self.assertEqual(run.returncode, 1)
        self.assertIn('nodo: unexpected notes.txt', run.stderr)


if __name__ == '__main__':
    unittest.main()
