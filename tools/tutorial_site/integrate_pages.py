"""Keep shared URLs working, with one canonical interface for every article."""
import html
import json
from pathlib import Path
import sys

public = Path(sys.argv[1])
base = '/2026TechMap_tutorial'
legacy = 'tutorials/scenekittorealitykit'
destinations = {
    legacy: '/',
    'guide': '/',
    f'guide/{legacy}': '/',
    f'guide/{legacy}/01-closedworld-details': '/learn/room-code/',
    'documentation/scenekittorealitykit': '/#further-reading',
}
for number, slug in enumerate(['01-closedworld', '02-openingthedoor', '03-realhideandseek', '04-comparison'], 1):
    for prefix in ['', 'guide/']:
        destinations[f'{prefix}{legacy}/{slug}'] = f'/chapters/{number}/'
for slug, route in [('scenegraphdeepdive', 'scenekit'), ('realitykitecs', 'realitykit'),
                    ('migrationworksheet', 'migration'), ('devicecameradiagnostics', 'device-check')]:
    destinations[f'documentation/scenekittorealitykit/{slug}'] = f'/learn/{route}/'

for route, target in destinations.items():
    url = base + target
    page = public / route / 'index.html'
    page.parent.mkdir(parents=True, exist_ok=True)
    page.write_text(f'''<!doctype html>
<html lang="ko-KR"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>학습 페이지로 이동</title><link rel="canonical" href="{html.escape(url)}">
<meta http-equiv="refresh" content="0; url={html.escape(url)}">
</head><body><main><p><a href="{html.escape(url)}">학습 페이지 계속 읽기</a></p></main>
<script>const target = new URL({json.dumps(url)}, location.origin);
if (!target.hash) target.hash = location.hash;
target.search = location.search;
location.replace(target.href);</script></body></html>''')
print(f'Unified {len(destinations)} previously shared routes')
