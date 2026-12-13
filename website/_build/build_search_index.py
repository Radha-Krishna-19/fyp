#!/usr/bin/env python3
"""Writes assets/search-index.js: one entry per section of every built page, for the site search.

Each entry: page file, page title, section id, section title, and the section's plain text (code listings
and scripts left out, capped at 4000 characters). The index is loaded only when a reader opens the search,
so pages stay as light as before. build_site.py runs this after it has written the pages.
"""
import html, json, os, re

HERE = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.abspath(os.path.join(HERE, '..'))
OUT = os.path.join(SITE, 'assets', 'search-index.js')
SKIP = {'code.html'}          # the source browser: its text is program code, searched better on GitHub


def text(fragment):
    fragment = re.sub(r'<(script|style|pre|svg)\b.*?</\1>', ' ', fragment, flags=re.S)
    fragment = re.sub(r'<details class="xp-code">.*?</details>', ' ', fragment, flags=re.S)
    fragment = re.sub(r'<[^>]+>', ' ', fragment)
    return re.sub(r'\s+', ' ', html.unescape(fragment)).strip()


def write(pages):
    entries = []
    for pg in pages:
        if pg['file'] in SKIP:
            continue
        s = open(os.path.join(SITE, pg['file']), encoding='utf-8').read()
        main = s[s.find('<main'):s.find('</main>')]
        main = re.sub(r'<nav class="page-nav".*?</nav>', ' ', main, flags=re.S)
        heads = list(re.finditer(r'<h2[^>]*\bid="([^"]+)"[^>]*>(.*?)</h2>', main, flags=re.S))
        entries.append(dict(p=pg['file'], pt=pg['title'], id='', t=pg['title'], x=pg['desc']))
        if not heads:
            entries[-1]['x'] = (pg['desc'] + ' ' + text(main))[:4000]
            continue
        for k, m in enumerate(heads):
            end = heads[k + 1].start() if k + 1 < len(heads) else len(main)
            title = re.sub(r'<span class="stitle-num">\d+</span>', '', m.group(2))
            entries.append(dict(p=pg['file'], pt=pg['title'], id=m.group(1), t=text(title), x=text(main[m.end():end])[:4000]))
    js = ('/* written by website/_build/build_search_index.py; do not edit by hand */\n'
          'window.SEARCH_INDEX = ' + json.dumps(entries, ensure_ascii=False, separators=(',', ':')) + ';\n')
    open(OUT, 'w', encoding='utf-8').write(js)
    print(f'search index: {len(entries)} sections, {len(js) // 1024} KB')
