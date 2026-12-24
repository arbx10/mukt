#!/usr/bin/env python3
"""Write CREDITS.md, its folder copies and the README Credits block from credits.json.

Python 3 standard library only. credits.json at the repo root is the one source.
Every skill and app folder with a LICENSE gets the same CREDITS.md, so each ZIP carries it.
An empty "email" or "phone" drops that line everywhere.
An empty "places" drops the places notice everywhere.
An empty "about" drops the line under "Made by" in README.md.

Usage: python3 tools/credits.py          write every file
       python3 tools/credits.py --check  exit 1 when any file is out of step
"""
import glob
import json
import os
import sys

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
START = '<!-- credits:start (made by tools/credits.py from credits.json, do not edit) -->'
END = '<!-- credits:end -->'
FIELDS = ('name', 'full_name', 'linkedin', 'email', 'phone', 'places')
README_FIELDS = ('about',)  # shown in the README block only


def load(root=ROOT):
    with open(os.path.join(root, 'credits.json'), encoding='utf-8') as f:
        data = json.load(f)
    for k in FIELDS + README_FIELDS:
        data.setdefault(k, '')
        if not isinstance(data[k], str):
            raise ValueError('credits.json: %s must be text' % k)
    if not data['name']:
        raise ValueError('credits.json: name is required')
    return data


def contact_lines(c):
    lines = []
    if c['linkedin']:
        lines.append('- Contact: DM Raj on LinkedIn: <%s>' % c['linkedin'])
    if c['email']:
        lines.append('- Email: <%s>' % c['email'])
    if c['phone']:
        lines.append('- Business phone: %s' % c['phone'])
    return lines


def who(c):
    if c['full_name'] and c['full_name'] != c['name']:
        return '%s (%s)' % (c['name'], c['full_name'])
    return c['name']


def render_credits(c):
    out = ['# Credits', '',
           'This project is free and open source, under the MIT licence.', '',
           '## Author', '',
           '- Name: %s' % c['name']]
    if c['full_name']:
        out.append('- Full name: %s' % c['full_name'])
    out += contact_lines(c)
    if c['places']:
        out += ['', '## Places', '', c['places']]
    out += ['', 'The copyright holder is named in [LICENSE](LICENSE).', '',
            'This file is made by `tools/credits.py` from `credits.json` at the repository root.',
            'Edit those, not this file.', '']
    return '\n'.join(out)


def render_block(c):
    out = [START, '## Credits', '',
           'Made by %s.' % who(c), '']
    if c['about']:
        out += [c['about'], '']
    out += contact_lines(c)
    out += ['', 'Free and open source, under the MIT licence. See [CREDITS.md](CREDITS.md).']
    if c['places']:
        out += ['', c['places']]
    out.append(END)
    return '\n'.join(out)


def put_block(readme, block):
    if START in readme and END in readme:
        head, rest = readme.split(START, 1)
        tail = rest.split(END, 1)[1]
        return head + block + tail
    # First run: place the block just above the notice or licence section, or at the end.
    for marker in ('\n## Notice', '\n## Licence'):
        if marker in readme:
            i = readme.index(marker) + 1
            return readme[:i] + block + '\n\n' + readme[i:]
    return readme.rstrip('\n') + '\n\n' + block + '\n'


def read(path):
    if not os.path.isfile(path):
        return None
    with open(path, encoding='utf-8') as f:
        return f.read()


def folders(root=ROOT):
    """Skill and app folders that ship a LICENSE, so they also ship CREDITS.md."""
    found = []
    for pattern in ('skills/*/LICENSE', 'apps/*/LICENSE'):
        found += [os.path.relpath(os.path.dirname(p), root) for p in glob.glob(os.path.join(root, pattern))]
    return sorted(found)


def wanted(root=ROOT):
    c = load(root)
    readme = read(os.path.join(root, 'README.md')) or ''
    credits = render_credits(c)
    out = {'CREDITS.md': credits, 'README.md': put_block(readme, render_block(c))}
    for d in folders(root):
        out[os.path.join(d, 'CREDITS.md')] = credits
    return out


def main(argv):
    check = '--check' in argv
    stale = []
    for name, text in wanted().items():
        path = os.path.join(ROOT, name)
        if read(path) == text:
            continue
        if check:
            stale.append(name)
        else:
            with open(path, 'w', encoding='utf-8', newline='\n') as f:
                f.write(text)
            print('credits: wrote %s' % name)
    if stale:
        print('credits: out of step with credits.json: %s. Run python3 tools/credits.py' % ', '.join(stale))
        return 1
    print('credits: in step')
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
