"""Guard the single submission entry point and lossless reference rendering."""
import argparse
from html.parser import HTMLParser
import json
from pathlib import Path
import re
from urllib.parse import urlsplit

parser = argparse.ArgumentParser()
parser.add_argument('public', type=Path)
parser.add_argument('--base-path', default='')
args = parser.parse_args()
base = args.base_path.rstrip('/')

class Page(HTMLParser):
    def __init__(self, source):
        super().__init__()
        self.text, self.links, self.ids, self.codes = [], [], [], []
        self.code = None
        self.feed(source)
    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if 'id' in attrs: self.ids.append(attrs['id'])
        if tag == 'a': self.links.append(attrs.get('href', ''))
        if tag == 'code': self.code = []
    def handle_data(self, data):
        self.text.append(data)
        if self.code is not None: self.code.append(data)
    def handle_endtag(self, tag):
        if tag == 'code' and self.code is not None:
            self.codes.append(''.join(self.code))
            self.code = None

def normalized(text):
    return re.sub(r'\s+', ' ', text).strip()

expectations = json.loads(Path(__file__).with_name('browser-routes.json').read_text())
canonical = {route for route, expectation in expectations.items() if 'redirectsTo' not in expectation}
assert len(canonical) == 10
home = Page((args.public / 'index.html').read_text())
for route in canonical - {'/'}:
    assert base + route in home.links, f'Home cannot reach {route}'
for route in canonical:
    source = (args.public / route.lstrip('/') / 'index.html').read_text()
    page = Page(source)
    assert len(page.ids) == len(set(page.ids)), f'Duplicate IDs: {route}'
    assert 'DocC 원문' not in source
    assert 'reader.css' in source and '전체 목차' in source, f'Separate interface: {route}'
    assert base + '/#chapters' in page.links
    for link in page.links:
        path = urlsplit(link).path
        if not path.startswith(base + '/'): continue
        relative = path[len(base):]
        assert not relative.startswith(('/documentation/', '/tutorials/', '/guide/tutorials/')), f'Old interface link: {route} -> {link}'

articles = {'scenegraphdeepdive': 'scenekit', 'realitykitecs': 'realitykit',
            'migrationworksheet': 'migration', 'devicecameradiagnostics': 'device-check'}
for slug, route in articles.items():
    data = json.loads((args.public / f'data/documentation/scenekittorealitykit/{slug}.json').read_text())
    page = Page((args.public / f'learn/{route}/index.html').read_text())
    text = normalized(''.join(page.text))
    counts = {'headings': 0, 'code': 0, 'text': 0}
    def check(value):
        if isinstance(value, list):
            for item in value: check(item)
        elif isinstance(value, dict):
            if value.get('type') == 'heading':
                assert value['anchor'] in page.ids, f'Lost heading: {slug} {value}'
                counts['headings'] += 1
            if value.get('type') == 'codeListing':
                assert '\n'.join(value['code']) + '\n' in page.codes, f'Changed code: {slug}'
                counts['code'] += 1
            if value.get('type') == 'text' and value.get('text', '').strip():
                assert normalized(value['text']) in text, f'Lost source text: {slug} {value}'
                counts['text'] += 1
            for child in value.values():
                if isinstance(child, (dict, list)): check(child)
    check(data.get('abstract', []))
    check(data['primaryContentSections'])
    print(f'Original reference {slug}: {counts} preserved')
print(f'Unified site: {len(canonical)} pages share one home, navigation and reader; no alternate DocC entry links')
