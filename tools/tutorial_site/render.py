"""Build a readable, progressively enhanced page from DocC's render JSON.

Usage: python3 tools/tutorial_site/render.py ARCHIVE PUBLIC_DIRECTORY
DocC remains the single content source. No Markdown is duplicated here.
"""
import argparse
import difflib
import html
import json
import re
import shutil
from pathlib import Path

parser = argparse.ArgumentParser()
parser.add_argument('archive', type=Path)
parser.add_argument('public', type=Path)
parser.add_argument('--base-path', default='', help='Project path, such as /2026TechMap_tutorial')
parser.add_argument('--docc-subdirectory', default='', help='Keep the guide archive apart from existing reference documentation')
args = parser.parse_args()
base_path = args.base_path.rstrip('/')
docc_subdirectory = args.docc_subdirectory.strip('/')
if base_path and (not base_path.startswith('/') or '..' in base_path.split('/')):
    parser.error('--base-path must be an absolute URL path without parent traversal')
if docc_subdirectory and (len(Path(docc_subdirectory).parts) != 1 or docc_subdirectory in ('.', '..')):
    parser.error('--docc-subdirectory must be one directory name')
esc = html.escape
SITE_NAME = 'scenkit to realitykit'
CHAPTERS = (
    (1, '01-closedworld.json', '/chapters/1/', '갇힌 세계', 'SCENEKIT · 따라 하며 배우기', '시뮬레이터'),
    (2, '02-openingthedoor.json', '/chapters/2/', '문 열기', 'REALITYKIT · 현실의 바닥 읽기', 'AR 지원 실기기'),
    (3, '03-realhideandseek.json', '/chapters/3/', '현실 숨바꼭질', 'REALITYKIT · 메시 가려짐', 'LiDAR 지원 실기기'),
    (4, '04-comparison.json', '/chapters/4/', '두 세계 비교', 'SCENEKIT × REALITYKIT · ECS', '시뮬레이터'),
)
ROUTES = {name.removesuffix('.json'): route for _, name, route, *_ in CHAPTERS}
ARTICLES = (
    ('scenegraphdeepdive', '/learn/scenekit/', 'SceneKit의 장면 구조', '물체와 카메라를 노드로 연결하는 방법을 읽습니다.'),
    ('realitykitecs', '/learn/realitykit/', 'RealityKit의 역할 나누기', '현실을 관찰하는 코드와 화면에 그리는 코드를 구분합니다.'),
    ('migrationworksheet', '/learn/migration/', '두 프레임워크 비교하기', '좌표, 가림, 수명 관리의 차이를 표로 정리합니다.'),
    ('devicecameradiagnostics', '/learn/device-check/', '카메라가 안 보일 때', '실기기에서 확인할 순서와 검증 기록을 살펴봅니다.'),
)
ROUTES.update({slug: route for slug, route, *_ in ARTICLES})
ROUTES.update({'01-closedworld-details': '/learn/room-code/', 'scenekittorealitykit': '/#further-reading'})
refs = {}
asset_prefix = docc_subdirectory


def docc_url(url):
    return ('/' + asset_prefix + url) if asset_prefix and url.startswith('/') else url


def site_header(number=None):
    links = ''.join(f'<a href="{path}"' + (' aria-current="page"' if n == number else '') + f'>0{n} <span>{esc(name)}</span></a>' for n, _, path, name, *_ in CHAPTERS)
    return f'''<header class="site-header"><a class="brand" href="/">{SITE_NAME}<span>돼지와 함께 만드는 첫 공간 앱</span></a><a class="contents-link" href="/#chapters">전체 목차</a></header>
<nav class="chapter-nav" aria-label="전체 장">{links}</nav>'''


def write_page(route, page):
    # Only URL attributes are prefixed; copied Swift stays exact.
    page = re.sub(r'((?:href|src)=")/(?!/)', lambda match: match[1] + base_path + '/', page)
    destination = args.public / route.lstrip('/') / 'index.html'
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(page)


def inline(items):
    result = []
    for item in items:
        kind = item['type']
        if kind == 'text': result.append(esc(item['text']))
        elif kind == 'codeVoice': result.append('<code>' + esc(item['code']) + '</code>')
        elif kind in ('strong', 'emphasis'):
            tag = 'strong' if kind == 'strong' else 'em'
            result.append(f'<{tag}>' + inline(item['inlineContent']) + f'</{tag}>')
        elif kind == 'reference':
            ref = refs.get(item['identifier'], {})
            url = ref.get('url', '#')
            slug = url.split('#', 1)[0].rstrip('/').rsplit('/', 1)[-1]
            if url.startswith('/') and slug in ROUTES:
                target = ROUTES[slug]
                url = target.split('#', 1)[0] + '#' + url.split('#', 1)[1] if '#' in url else target
            else: url = docc_url(url)
            result.append(f'<a href="{esc(url, quote=True)}">' + inline(item.get('overridingTitleInlineContent', [{'type': 'text', 'text': ref.get('title', item['identifier'])}])) + '</a>')
        else: raise ValueError(f'Unsupported inline content: {kind}')
    return ''.join(result)


def paragraphs(blocks, instruction=False):
    result = []
    for block in blocks:
        if block['type'] != 'paragraph': raise ValueError(f'Unsupported block: {block["type"]}')
        # DocC can merge separate caption lines into one paragraph. Only known
        # caption labels begin a new callout; ordinary bold text stays inline.
        groups = []
        for item in block['inlineContent']:
            label = ''.join(part.get('text', '') for part in item.get('inlineContent', [])) if item['type'] == 'strong' else ''
            is_caption_label = label.startswith(('실행 확인', '완료 확인', '확인', '막혔나요', '실행 대상', '검증 범위', '더 알고 싶다면'))
            if not groups or (item['type'] == 'strong' and is_caption_label): groups.append([])
            groups[-1].append(item)
        for group in groups:
            leading_strong = group[0]['type'] == 'strong'
            leading_text = ''.join(part.get('text', '') for part in group[0].get('inlineContent', [])) if leading_strong else ''
            labeled = leading_strong and (instruction or leading_text.startswith(('실행 확인', '완료 확인', '확인', '막혔나요', '실행 대상', '검증 범위', '더 알고 싶다면')))
            label = inline(group[:1]) if labeled else ''
            content = inline(group[1:] if label else group).strip()
            plain = re.sub('<[^>]+>', '', label)
            if label and instruction:
                result.append(f'<h3>{label}</h3><p>{content}</p>')
            elif label:
                tone = 'check' if plain.startswith(('실행 확인', '확인', '완료 확인')) else 'help' if plain.startswith('막혔나요') else 'note'
                if tone == 'help':
                    result.append(f'<details class="help-disclosure"><summary>잘 안 되면 확인하세요</summary><div><p>{content}</p></div></details>')
                else:
                    result.append(f'<div class="callout {tone}"><p class="callout-label">{label}</p><p>{content}</p></div>')
            else: result.append(f'<p>{content}</p>')
    return ''.join(result)


def content_blocks(blocks, instruction=False):
    rendered = []
    for block in blocks:
        if block['type'] == 'paragraph':
            rendered.append(paragraphs([block], instruction=instruction))
        elif block['type'] == 'heading':
            level = block['level']
            rendered.append(f'<h{level} id="{esc(block["anchor"], quote=True)}">{esc(block["text"])}</h{level}>')
        elif block['type'] in ('orderedList', 'unorderedList'):
            tag = 'ol' if block['type'] == 'orderedList' else 'ul'
            items = ''.join('<li>' + content_blocks(item['content']) + '</li>' for item in block['items'])
            rendered.append(f'<{tag}>{items}</{tag}>')
        elif block['type'] == 'codeListing':
            code = '\n'.join(block['code']) + '\n'
            rendered.append(f'<div class="code-block"><pre tabindex="0" aria-label="참고 코드"><code>{highlighted(code)}</code></pre></div>')
        elif block['type'] == 'table':
            if block.get('header') != 'row':
                raise ValueError(f'Unsupported table header: {block.get("header")}')
            rows = block['rows']
            if not rows: continue
            width = len(rows[0])
            if any(len(row) != width for row in rows):
                raise ValueError('Table rows have different column counts')

            def cell_content(cell):
                if any(part['type'] != 'paragraph' for part in cell):
                    raise ValueError('Unsupported table cell content')
                return ''.join(f'<p>{inline(part["inlineContent"])}</p>' for part in cell)

            header = ''.join(f'<th scope="col">{cell_content(cell)}</th>' for cell in rows[0])
            body = ''.join('<tr>' + ''.join(
                f'<th scope="row">{cell_content(cell)}</th>' if index == 0 else f'<td>{cell_content(cell)}</td>'
                for index, cell in enumerate(row)) + '</tr>' for row in rows[1:])
            rendered.append(f'<div class="table-scroll columns-{width}" role="region" aria-label="{width}열 표" tabindex="0"><table><thead><tr>{header}</tr></thead><tbody>{body}</tbody></table></div>')
            if width > 2:
                rendered.append('<p class="table-hint">표가 잘리면 좌우로 밀어 보세요.</p>')
        else:
            raise ValueError(f'Unsupported block: {block["type"]}')
    return ''.join(rendered)


def highlighted(code):
    pattern = r'//[^\n]*|"(?:\\.|[^"\\])*"|\b(?:import|struct|class|final|enum|let|var|func|static|private|return|guard|else|if|for|in|nil|true|false|init|some)\b|@[A-Za-z]+'
    parts, last = [], 0
    for match in re.finditer(pattern, code):
        parts.append(esc(code[last:match.start()]))
        token = match.group()
        kind = 'comment' if token.startswith('//') else 'string' if token.startswith('"') else 'keyword'
        parts.append(f'<span class="syntax-{kind}">{esc(token)}</span>')
        last = match.end()
    parts.append(esc(code[last:]))
    return ''.join(parts)


previous_codes = {}

def codeblock(identifier, index):
    ref = refs[identifier]
    lines = len(ref['content'])
    opened = ' open' if lines <= 35 else ''
    changed = set()
    previous = previous_codes.get(ref['fileName'])
    if previous is not None:
        matcher = difflib.SequenceMatcher(a=previous, b=ref['content'])
        for kind, _, _, start, end in matcher.get_opcodes():
            if kind in ('replace', 'insert'): changed.update(range(start, end))
    previous_codes[ref['fileName']] = ref['content']
    rendered_code = ''.join(f'<span class="code-line{chr(32) + "changed-line" if i in changed else ""}">{highlighted(line)}</span>\n' for i, line in enumerate(ref['content']))
    change_note = '<p class="code-change-note">파란 배경은 이전 단계에서 바뀐 줄입니다.</p>' if changed else ''
    copy_button = '' if '읽기 전용' in ref['fileName'] else f'<button type="button" class="copy-button" data-copy="code-{index}" aria-label="{esc(ref["fileName"])} 전체 코드 복사">전체 복사</button>'
    return f'''<div class="code-block">
    <div class="code-toolbar"><span>{esc(ref['fileName'])}</span>{copy_button}</div>
    <details{opened}><summary>전체 코드 <span>{lines}줄 · Swift</span></summary><pre tabindex="0" aria-label="{esc(ref['fileName'])} 코드"><code id="code-{index}">{rendered_code}</code></pre></details>{change_note}
    </div>'''


def media(identifier):
    ref = refs[identifier]
    url = esc(docc_url(ref['variants'][0]['url']), quote=True)
    caption = esc(ref.get('alt', ''))
    wide = identifier.startswith('field-') or identifier == 'box-placement-example.jpg'
    layout = 'instruction-figure' if wide else 'screen-figure'
    return f'<figure class="{layout}"><a href="{url}" target="_blank" rel="noopener" aria-label="이미지 크게 보기: {caption}"><img src="{url}" alt="{caption}" loading="lazy" ></a><figcaption>{caption}<a class="image-link" href="{url}" target="_blank" rel="noopener">이미지 크게 보기 ↗</a></figcaption></figure>'

def chapter_cover(data, hero, css_class):
    ref = data['references'][hero['image']]
    url = esc(docc_url(ref['variants'][0]['url']), quote=True)
    return f'<img class="{css_class}" src="{url}" alt="{esc(ref["alt"], quote=True)}" width="180" height="180">'


def render_page(chapter, source, optional=False):
    global refs, previous_codes
    number, _, route, label, eyebrow, device = chapter
    data = json.loads(source.read_text())
    refs = data['references']
    previous_codes = {}
    hero = next(section for section in data['sections'] if section['kind'] == 'hero')
    tasks = next(section['tasks'] for section in data['sections'] if section['kind'] == 'tasks')
    download = docc_url(refs[hero['projectFiles']]['url'])
    download_link = f'<a class="download-link" href="{esc(download, quote=True)}" download>실습 자료 내려받기 <span aria-hidden="true">↙</span></a>'
    cover = '' if optional else chapter_cover(data, hero, 'lesson-cover')
    nav, sections = [], []
    step_count = 0
    for i, task in enumerate(tasks):
        anchor = task['anchor']
        title = task['title']
        short = title.split(' · ', 1)[-1] if ' · ' in title else re.sub(r'^\d+\. ', '', title)
        phase = re.match(r'^(\d+)\.', title)
        section_label = f'실습 {phase[1]}' if phase else title.split(' · ', 1)[0]
        nav_index = f'{int(phase[1]):02}' if phase else ('읽기' if title.startswith('선택') else title.split(' · ', 1)[0])
        nav.append(f'<li><a href="#{esc(anchor)}"><span class="nav-index">{esc(nav_index)}</span><span>{esc(short)}</span></a></li>')
        contents = [download_link] if i == 0 else []
        for block in task['contentSection']:
            contents.append(content_blocks(block.get('content', [])))
            if block.get('media'): contents.append(media(block['media']))
        steps = []
        for j, step in enumerate(task['stepsSection'], 1):
            step_count += 1
            steps.append(f'<article class="step" id="step-{step_count}"><div class="step-number" aria-label="{step_count}번째 단계">{step_count:02}</div><div class="step-body">{paragraphs(step["content"], instruction=True)}')
            if step.get('media'): steps.append(media(step['media']))
            if step.get('code'): steps.append(codeblock(step['code'], step_count))
            steps.append(paragraphs(step.get('caption', [])))
            steps.append('</div></article>')
        next_link = f'<a class="next-section" href="#{esc(tasks[i+1]["anchor"])}">다음: {esc(tasks[i+1]["title"])} <span aria-hidden="true">→</span></a>' if i+1 < len(tasks) else ''
        sections.append(f'<section class="chapter-section" id="{esc(anchor)}" aria-labelledby="heading-{i}"><header class="section-heading"><p class="eyebrow">{esc(section_label)}</p><h2 id="heading-{i}">{esc(short)}</h2></header><div class="section-intro">{"".join(contents)}</div>{"".join(steps)}{next_link}</section>')

    previous = f'<a href="{CHAPTERS[number-2][2]}">← 이전 장 · {esc(CHAPTERS[number-2][3])}</a>' if number > 1 else ''
    following = f'<a href="{CHAPTERS[number][2]}">다음 장 · {esc(CHAPTERS[number][3])} →</a>' if 0 < number < len(CHAPTERS) else '<a href="/#further-reading">더 읽어 보기 →</a>'
    if optional: previous = '<a href="/chapters/1/">← 1장으로 돌아가기</a>'
    description = ''.join(item.get('text', '') for item in hero['content'][0].get('inlineContent', []))
    phases = [re.sub(r'^\d+\.\s*', '', task['title']) for task in tasks if re.match(r'^\d+\.', task['title'])]
    learning_path = '<ol class="learning-path" aria-label="만들어 볼 순서">' + ''.join(f'<li><span>{i:02}</span>{esc(phase)}</li>' for i, phase in enumerate(phases, 1)) + '</ol>' if phases else ''
    files = '단계마다 새 Swift 파일 만들기' if optional else 'ContentView.swift 하나'
    facts = f'<dl class="lesson-facts"><div><dt>실행할 곳</dt><dd>{esc(device)}</dd></div><div><dt>고칠 파일</dt><dd>{files}</dd></div></dl>'
    project_note = '준비 파일과 단계별 정답이 함께 들어 있습니다.'
    if not optional:
        project_note += f' 마지막 단계와 비교하려면 <a href="/downloads/finished-projects.zip" download>완성 프로젝트 ZIP</a>의 <code>chapter-{number}</code> 폴더를 여세요.'
    chapter_label = '선택 학습' if optional else f'{number}장 · {label}'
    page = f'''<!doctype html>
<html lang="ko-KR"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(hero['title'])} — {SITE_NAME}</title>
<meta name="description" content="{esc(description, quote=True)}">
<link rel="icon" href="{docc_url('/favicon.svg')}"><link rel="stylesheet" href="/reader.css"><script defer src="/reader.js"></script></head>
<body id="top" class="chapter-{number}"><a class="skip-link" href="#lesson">본문으로 건너뛰기</a>
{site_header(number)}
<div class="layout"><aside class="sidebar"><details class="toc-disclosure" open><summary>이 장의 순서 보기</summary><nav aria-label="이번 장 목차"><p class="nav-title">{esc(chapter_label)} <span>{esc(label)}</span></p><ol>{''.join(nav)}</ol></nav></details></aside>
<main id="lesson"><header class="lesson-header">{cover}<p class="eyebrow">{esc(chapter_label)}</p><h1>{esc(hero['title'])}</h1>{paragraphs(hero['content'])}{facts}<div class="lesson-actions"><a class="primary-link" href="#{esc(tasks[0]['anchor'])}">처음부터 따라 하기 <span aria-hidden="true">↓</span></a>{download_link}</div><p class="download-note">{project_note}</p>{learning_path}</header>
{''.join(sections)}<nav class="chapter-pagination" aria-label="장 이동">{previous}{following}</nav><footer class="lesson-footer"><a href="/#chapters">전체 목차로 돌아가기</a></footer></main></div><div id="copy-status" role="status" aria-live="polite"></div></body></html>'''
    write_page(route, page)
    print(f'Chapter {number}: {len(tasks)} sections, {step_count} steps')


def render_article(article):
    global refs, asset_prefix
    slug, route, label, _ = article
    data = json.loads((args.public / f'data/documentation/scenekittorealitykit/{slug}.json').read_text())
    refs, asset_prefix = data['references'], ''
    blocks = [block for section in data['primaryContentSections'] for block in section['content']]
    nav = ''.join(f'<li><a href="#{esc(block["anchor"], quote=True)}">{esc(block["text"])}</a></li>' for block in blocks if block['type'] == 'heading' and block['level'] == 2)
    sections = []
    for block in blocks:
        if block['type'] == 'heading' and block['level'] == 2:
            if sections: sections.append('</section>')
            sections.append(f'<section class="chapter-section" aria-labelledby="{esc(block["anchor"], quote=True)}">')
        elif not sections: sections.append('<section class="chapter-section">')
        sections.append(content_blocks([block]))
    if sections: sections.append('</section>')
    related = ''.join(f'<li><a href="{path}">{esc(name)}</a></li>' for _, path, name, _ in ARTICLES if path != route)
    page = f'''<!doctype html><html lang="ko-KR"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(label)} — {SITE_NAME}</title><link rel="icon" href="/guide/favicon.svg"><link rel="stylesheet" href="/reader.css"><script defer src="/reader.js"></script></head>
<body id="top" class="reference-page"><a class="skip-link" href="#lesson">본문으로 건너뛰기</a>{site_header()}
<div class="layout"><aside class="sidebar"><details class="toc-disclosure" open><summary>이 글의 목차 보기</summary><nav aria-label="이 글의 목차"><p class="nav-title">더 읽어 보기<span>{esc(label)}</span></p><ol>{nav}</ol></nav></details></aside>
<main id="lesson"><header class="lesson-header"><p class="eyebrow">선택 학습 · 본편 앱 해설</p><h1>{esc(data['metadata']['title'])}</h1><p>{inline(data.get('abstract', []))}</p>
<div class="callout note"><p>이 글은 네 장의 작은 실습을 확장한 본편 앱의 구현을 설명합니다. 실습 중이라면 필요한 부분만 읽고 돌아가세요. 처음 시작한다면 <a href="/chapters/1/">1장 따라 하기</a>부터 진행하면 됩니다.</p></div></header>
{''.join(sections)}<section class="chapter-section" aria-labelledby="related"><h2 id="related">함께 읽기</h2><ul>{related}</ul></section><footer class="lesson-footer"><a href="/#further-reading">전체 목차로 돌아가기</a></footer></main></div></body></html>'''
    write_page(route, page)
    print(f'Reference: {slug}, {len(blocks)} source blocks')


def render_home():
    global refs, asset_prefix
    asset_prefix = docc_subdirectory
    descriptions = (
        '준비된 방을 띄우고, 화면을 누르면 돼지가 소파 뒤로 움직이게 만듭니다.',
        '카메라로 바닥을 찾고, 원하는 위치에 돼지를 놓습니다.',
        '상자 뒤에 돼지를 놓고, 가려짐을 켰을 때와 껐을 때를 비교합니다.',
        '돼지의 움직임을 컴포넌트로 조절하고, SceneKit 코드와 비교합니다.',
    )
    gallery = []
    for chapter_number, filename, caption in [
        (1, 'quickstart-02-position.jpg', '1장 · 왼쪽에서 출발'),
        (1, 'quickstart-03-move.jpg', '1장 · 탭하면 소파 뒤에 도착'),
    ]:
        data = json.loads(next((args.archive / 'data/tutorials').rglob(CHAPTERS[chapter_number - 1][1])).read_text())
        ref = data['references'][filename]
        url = esc(docc_url(ref['variants'][0]['url']), quote=True)
        tasks = next(section['tasks'] for section in data['sections'] if section['kind'] == 'tasks')
        anchor = next(task['anchor'] for task in tasks
                      if any(block.get('media') == filename for block in task['contentSection']))
        gallery.append(f'<figure><a href="/chapters/{chapter_number}/#{esc(anchor, quote=True)}"><img src="{url}" alt="{esc(caption)}"><figcaption>{esc(caption)} →</figcaption></a></figure>')
    cards = []
    for chapter, description in zip(CHAPTERS, descriptions):
        number, name, route, label, _, device = chapter
        data = json.loads(next((args.archive / 'data/tutorials').rglob(name)).read_text())
        hero = next(section for section in data['sections'] if section['kind'] == 'hero')
        cards.append(f'<li><a class="chapter-card" href="{route}">{chapter_cover(data, hero, "card-cover")}<div><p class="eyebrow">{number}장 · {esc(label)}</p><h3>{esc(hero["title"])}</h3><p>{description}</p><span class="chapter-device">{esc(device)}</span></div><span class="card-arrow" aria-hidden="true">→</span></a></li>')
    reading = '<li><a href="/learn/room-code/"><strong>방을 만드는 코드 읽기</strong><span>1장에서 쓴 준비 코드를 직접 만들어 보고 싶을 때</span></a></li>'
    reading += ''.join(f'<li><a href="{route}"><strong>{esc(label)}</strong><span>{esc(description)}</span></a></li>' for _, route, label, description in ARTICLES)
    # Retain the original catalog introduction alongside its articles.
    overview = json.loads((args.public / 'data/documentation/scenekittorealitykit.json').read_text())
    refs = overview['references']
    original_intro = ''.join(content_blocks([block]) for section in overview['primaryContentSections'] for block in section['content'] if block['type'] != 'heading')
    page = f'''<!doctype html><html lang="ko-KR"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{SITE_NAME} — 돼지와 함께 만드는 첫 공간 앱</title><meta name="description" content="작은 방에서 현실 공간까지. 네 장의 따라 하기, 실습 파일, 코드 해설을 한곳에서 읽고 직접 만들어 보세요.">
<link rel="icon" href="{docc_url('/favicon.svg')}"><link rel="stylesheet" href="/reader.css"><script defer src="/reader.js"></script></head>
<body id="top" class="home-page"><a class="skip-link" href="#lesson">본문으로 건너뛰기</a>{site_header()}
<main class="home-content" id="lesson"><header class="lesson-header home-intro">
<h1>작은 방에서 시작해, <br>현실 공간까지</h1><p>화면을 누르면 돼지가 소파 뒤로 달려갑니다. 이번에는 그 돼지를 내 방 바닥에 놓아 볼까요? 가상의 방에서는 숫자로 목적지를 정하고, 실제 방에서는 카메라로 바닥을 찾습니다.</p>
<div class="lesson-actions"><a class="primary-link" id="start-course" href="/chapters/1/">1장부터 시작하기 <span aria-hidden="true">→</span></a><a class="download-link" href="#chapters">네 장의 순서 살펴보기 ↓</a></div>
<div class="course-preview">{"".join(gallery)}</div>
<dl class="lesson-facts"><div><dt>준비물</dt><dd>Mac과 Xcode 26</dd></div><div><dt>미리 알면 좋은 것</dt><dd>Swift 변수·함수, SwiftUI 화면</dd></div><div><dt>3D·AR 경험</dt><dd>없어도 괜찮아요</dd></div></dl></header>
<section class="chapter-section" id="chapters" aria-labelledby="chapters-heading"><h2 id="chapters-heading">네 장의 실습</h2><p>각 장에서 준비 파일을 내려받고, 안내된 코드를 고친 뒤 실행 결과를 확인합니다. 기본 실습에서 고칠 파일은 <code>ContentView.swift</code> 하나입니다.</p><ol class="chapter-list">{''.join(cards)}</ol>
<div class="example-download"><h3>내 코드와 완성본 비교하기</h3><p>ZIP을 풀고 해당 장 폴더의 <code>.xcodeproj</code>를 여세요. 1장과 4장은 iPhone 시뮬레이터를 골라 ⌘R을 누르면 마지막 단계가 실행됩니다. 2장과 3장은 실습에 쓸 기기를 연결하고 본인 계정으로 서명하세요.</p><a class="download-link" href="/downloads/finished-projects.zip" download>네 장의 완성 프로젝트 받기 (ZIP) ↓</a></div>
<div class="callout note"><p class="callout-label">iPhone이 없어도 시작할 수 있어요</p><p>1장과 4장은 Mac의 시뮬레이터에서 진행합니다. 2장은 AR 지원 iPhone·iPad, 3장은 LiDAR 지원 기기가 필요합니다. 기기가 없다면 1장 다음에 4장을 진행해도 됩니다.</p></div></section>
<section class="chapter-section" id="further-reading" aria-labelledby="reading-heading"><h2 id="reading-heading">코드 해설과 실기기 도움말</h2><p>아래 글을 모두 읽고 시작할 필요는 없습니다. 실습을 마쳤거나, 동작 원리가 궁금할 때 찾아보세요.</p><ul class="reading-list">{reading}</ul><details class="help-disclosure"><summary>본편 앱 해설은 어떤 내용인가요?</summary><div>{original_intro}</div></details></section>
<footer class="lesson-footer">{SITE_NAME} · 돼지와 함께 만드는 첫 공간 앱</footer></main></body></html>'''
    first_page = (args.public / 'chapters/1/index.html').read_text()
    anchors = re.findall(r'id="([^"]+)"', first_page)
    legacy = json.dumps(anchors, ensure_ascii=False).replace('<', '\\u003c')
    page = page.replace('</body>', f'<script type="application/json" id="legacy-chapter-anchors">{legacy}</script></body>')
    write_page('/', page)


shutil.copytree(args.archive, args.public / docc_subdirectory, dirs_exist_ok=True)
for chapter in CHAPTERS:
    source = next((args.archive / 'data/tutorials').rglob(chapter[1]), None)
    if source is None: raise FileNotFoundError(f'Missing DocC tutorial render JSON: {chapter[1]}')
    render_page(chapter, source)
render_page((0, '01-closedworld-details.json', '/learn/room-code/', '방을 만드는 코드', '', '시뮬레이터'),
            next((args.archive / 'data/tutorials').rglob('01-closedworld-details.json')), optional=True)
for article in ARTICLES:
    render_article(article)
render_home()
for name in ['reader.css', 'reader.js']:
    shutil.copy2(Path(__file__).with_name(name), args.public/name)

example_dir = args.public / 'downloads'
example_dir.mkdir(exist_ok=True)
shutil.copy2(Path(__file__).with_name('downloads') / 'finished-projects.zip', example_dir)
