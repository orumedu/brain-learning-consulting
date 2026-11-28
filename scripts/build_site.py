#!/usr/bin/env python3
"""REA 사이트 생성기: python3 build_site.py content.json --out dist
하나의 content.json에서 index.html, JSON-LD(WebSite·Organization·Person·ItemList·FAQPage),
robots.txt, sitemap.xml, llms.txt를 함께 만든다. FAQ 본문과 스키마가 어긋나지 않는다.
content.json과 같은 폴더의 img/ 가 있으면 dist/img/ 로 복사한다.
"""
import argparse, datetime, html, json, pathlib, shutil

e = html.escape
HERE = pathlib.Path(__file__).resolve().parent
TPL = HERE.parent / 'templates'
DEFAULT_ICON = 'M12 3l8 4.5v9L12 21l-8-4.5v-9z'


def btn(b):
    cls = {'primary': 'btn', 'ghost': 'btn ghost', 'light': 'btn light', 'ghost2': 'btn ghost2'}.get(b.get('style', 'primary'), 'btn')
    return f'<a class="{cls}" href="{e(b["href"])}" rel="noopener">{e(b["label"])}</a>'


def lines(text):
    return '<br>'.join(e(x) for x in (text if isinstance(text, list) else [text]))


def build(c, out):
    s, org, per = c['site'], c.get('org', {}), c.get('person')
    url = s['url'] if s['url'].endswith('/') else s['url'] + '/'
    ent = s.get('entity_base', url)
    ent = ent if ent.endswith('/') else ent + '/'
    name, desc = s['name'], s['description']
    progs = c.get('programs', {}).get('items', [])
    steps = c.get('process', {}).get('items', [])
    faq = c.get('faq', {}).get('items', [])
    posts = c.get('journal', {}).get('posts', [])
    hero, contact = c['hero'], c.get('contact')

    # ---- JSON-LD ----
    graph = [{'@type': 'WebSite', '@id': ent + '#website', 'url': url, 'name': name, 'inLanguage': s.get('lang_tag', 'ko-KR'),
              'publisher': {'@id': ent + '#organization'}}]
    if s.get('alt_names'): graph[0]['alternateName'] = s['alt_names']
    o = {'@type': org.get('type', 'Organization'), '@id': ent + '#organization', 'name': name, 'url': url, 'description': desc}
    if s.get('alt_names'): o['alternateName'] = s['alt_names']
    if org.get('slogan'): o['slogan'] = org['slogan']
    if org.get('knows_about'): o['knowsAbout'] = org['knows_about']
    if org.get('same_as'): o['sameAs'] = org['same_as']
    if org.get('contact_url'): o['contactPoint'] = {'@type': 'ContactPoint', 'contactType': 'customer support', 'url': org['contact_url'], 'availableLanguage': 'ko'}
    if org.get('area_served'): o['areaServed'] = {'@type': 'Country', 'name': org['area_served']}
    if org.get('audience'): o['audience'] = [{'@type': 'Audience', 'audienceType': x} for x in org['audience']]
    if s.get('og_image'): o['logo'] = url + 'icon-512.png'
    if per: o['founder'] = {'@id': ent + '#person'}
    graph.append(o)
    if per:
        p = {'@type': 'Person', '@id': ent + '#person', 'name': per['name'], 'worksFor': {'@id': ent + '#organization'}, 'url': url}
        if per.get('alt_name'): p['alternateName'] = per['alt_name']
        if per.get('job_title'): p['jobTitle'] = per['job_title']
        if per.get('alumni_of'): p['alumniOf'] = {'@type': 'CollegeOrUniversity', 'name': per['alumni_of']}
        if per.get('credential'): p['hasCredential'] = {'@type': 'EducationalOccupationalCredential', 'name': per['credential']}
        if per.get('knows_about'): p['knowsAbout'] = per['knows_about']
        if per.get('same_as'): p['sameAs'] = per['same_as']
        if per.get('image'): p['image'] = url + per['image']
        graph.append(p)
    wp = {'@type': 'WebPage', '@id': url + '#webpage', 'url': url, 'name': s['title'], 'description': desc, 'inLanguage': s.get('lang_tag', 'ko-KR'),
          'isPartOf': {'@id': ent + '#website'}, 'about': {'@id': ent + '#organization'}, 'dateModified': s.get('lastmod', datetime.date.today().isoformat()),
          'speakable': {'@type': 'SpeakableSpecification', 'cssSelector': ['h1', '.intro-txt', '#summary']}}
    if per: wp['mentions'] = {'@id': ent + '#person'}
    if s.get('og_image'): wp['primaryImageOfPage'] = {'@type': 'ImageObject', 'url': url + s['og_image'], 'width': 1200, 'height': 630}
    graph.append(wp)
    if progs:
        graph.append({'@type': 'ItemList', 'name': c['programs'].get('list_name', '프로그램'),
                      'itemListElement': [{'@type': 'ListItem', 'position': i + 1, 'name': x['title'], 'description': x['desc']} for i, x in enumerate(progs)]})
    if faq:
        graph.append({'@type': 'FAQPage', 'mainEntity': [{'@type': 'Question', 'name': x['q'], 'acceptedAnswer': {'@type': 'Answer', 'text': x['a']}} for x in faq]})
    ld = json.dumps({'@context': 'https://schema.org', '@graph': graph}, ensure_ascii=False)

    # ---- sections (레이아웃: 성수공방형 편집 그리드 + 건대술집형 숫자 타일·키워드 칩) ----
    ARR = '<span class="arr" aria-hidden="true"><svg viewBox="0 0 16 16"><path d="M4 8h8M8.5 4.5 12 8l-3.5 3.5"/></svg></span>'
    EXT = '<span class="arr" aria-hidden="true"><svg viewBox="0 0 16 16"><path d="M5 11 11 5M6 5h5v5"/></svg></span>'

    def link(t, h, cls=''):
        ext = h.startswith('http')
        return f'<a class="{cls}" href="{e(h)}"{" rel=\"noopener\"" if ext else ""}>{e(t)}{EXT if ext else ARR}</a>'

    def head(eyebrow, heading, aside='', level='h2'):
        hd = '<br>'.join(e(x) for x in heading) if isinstance(heading, list) else e(heading)
        a = f'<p class="aside">{e(aside)}</p>' if aside else ''
        return f'<div class="sec-head reveal"><p class="eyebrow">{e(eyebrow)}</p><{level}>{hd}</{level}>{a}</div>'

    nav = ''.join(f'<a href="{e(h)}">{e(t)}</a>' for t, h in c.get('nav', []))
    hc = c.get('header_cta')
    book = f'<a class="btn-book" href="{e(hc["href"])}" rel="noopener">{e(hc["label"])}</a>' if hc else ''

    # 히어로: 둥근 대형 비주얼 카드 + 큰 디스플레이 문구 + 원형 배지 CTA + 키워드 칩
    badge = ''
    if hero.get('badge'):
        bd = hero['badge']
        badge = f'<a class="badge" href="{e(bd["href"])}" rel="noopener"><small>{e(bd["top"])}</small><b>{lines(bd["main"])}</b></a>'
    tags = ''.join(f'<li>{e(t)}</li>' for t in hero.get('tags', []))
    hl = hero.get('link')
    slides_html = f'<p class="hero-big">{lines(hero["big"])}</p>'
    if hero.get('slides'):
        sl = ''.join(f'<div class="slide{" on" if i == 0 else ""}" aria-hidden="{"false" if i == 0 else "true"}"><p class="kicker">{e(x["k"])}</p><p class="hero-big">{lines(x["t"])}</p><p class="slide-d">{e(x["d"])}</p></div>' for i, x in enumerate(hero['slides']))
        dots = ''.join(f'<button type="button" class="dot{" on" if i == 0 else ""}" aria-label="{e(x["k"])} 메시지 보기"><i></i></button>' for i, x in enumerate(hero['slides']))
        slides_html = f'<div class="slides" aria-live="polite">{sl}</div><div class="dots">{dots}</div>'
    sec_hero = f'''<section class="hero" id="top"><div class="hero-card">
<svg class="hero-art" viewBox="0 0 1400 900" preserveAspectRatio="xMidYMid slice" aria-hidden="true"><defs><radialGradient id="hg" cx="72%" cy="38%" r="70%"><stop offset="0" stop-color="#3f7d63"/><stop offset=".55" stop-color="#1f4d3a"/><stop offset="1" stop-color="#12301f"/></radialGradient></defs><rect width="1400" height="900" fill="url(#hg)"/>
<g class="rings" fill="none" stroke="#fff" stroke-linecap="round" opacity=".16"><circle cx="1010" cy="380" r="300"/><circle cx="1010" cy="380" r="220"/><circle cx="1010" cy="380" r="140"/></g>
<path d="M760 520c40-190 160-290 250-290s210 100 250 290" fill="none" stroke="#fff" stroke-width="10" stroke-linecap="round" opacity=".35"/>
<g class="waves"><path class="wave" d="M0 640 C120 600 180 690 300 650 S480 560 600 610 S800 700 920 600 S1120 470 1240 520 S1360 470 1400 450" fill="none" stroke="#e0a43a" stroke-width="6" stroke-linecap="round"/><circle class="spark" r="9" fill="#ffe2a3"/></g>
<g class="waves2"><path class="wave w2" d="M0 700 C140 670 220 740 340 705 S520 640 640 680 S840 740 960 670 S1150 590 1260 620 S1370 600 1400 590" fill="none" stroke="#fff" stroke-width="3" stroke-linecap="round" opacity=".35"/></g></svg>
<div class="hero-glow" aria-hidden="true"><i></i><i></i><i></i></div>
<div class="hero-txt">{slides_html}
<h1><b>{e(hero["h1"])}</b><span>{e(hero.get("sub", ""))}</span></h1>
{f'<a class="hero-link" href="{e(hl["href"])}">{e(hl["label"])}{ARR}</a>' if hl else ''}</div>{badge}</div>
<ul class="chips reveal" aria-label="주요 키워드">{tags}</ul></section>'''

    # 인트로: 세로쓰기 문구 + 본문
    sec_intro = ''
    if c.get('intro'):
        it = c['intro']
        vt = ''.join(f'<p class="vt vt{i + 1}" aria-hidden="true">{lines(v)}</p>' for i, v in enumerate(it.get('vertical', [])))
        paras = ''.join(f'<p>{e(x)}</p>' for x in it['paras'])
        sec_intro = f'''<section class="intro" id="about"><div class="intro-art reveal">{vt}
<svg class="tile t1" viewBox="0 0 300 380" aria-hidden="true"><rect width="300" height="380" fill="#e8f0ea"/><g fill="none" stroke="#1f4d3a" stroke-width="3" stroke-linecap="round"><path d="M150 70c-50 0-88 36-88 84 0 28 12 44 12 68h152c0-24 12-40 12-68 0-48-38-84-88-84z" opacity=".85"/><path d="M150 70v152M106 120c14 8 30 8 44 0M150 160c14 8 30 8 44 0M110 190h80" opacity=".5"/><path d="M112 262h76M124 290h52"/></g><path d="M30 330 70 310 100 322 140 296 180 318 220 300 270 312" fill="none" stroke="#e0a43a" stroke-width="5" stroke-linecap="round" stroke-linejoin="round"/></svg>
<svg class="tile t2" viewBox="0 0 300 300" aria-hidden="true"><rect width="300" height="300" fill="#1f4d3a"/><g fill="none" stroke="#fff" stroke-width="2" opacity=".25"><path d="M0 75h300M0 150h300M0 225h300M75 0v300M150 0v300M225 0v300"/></g><path d="M20 210 60 160 95 190 135 110 175 150 215 80 280 120" fill="none" stroke="#e0a43a" stroke-width="7" stroke-linecap="round" stroke-linejoin="round"/><circle cx="215" cy="80" r="11" fill="#fff"/></svg></div>
<div class="intro-txt reveal"><h2>{e(it["heading"])}</h2>{paras}</div></section>'''

    # 한눈에 보기: 베이지 패널 + 라벨 칩 행
    sec_sum = ''
    if c.get('summary'):
        sm = c['summary']
        rows = ''.join(f'<li><span>{e(a)}</span><p>{e(b)}</p></li>' for a, b in sm['rows'])
        lk = ''.join(link(t, h) for t, h in sm.get('links', []))
        sec_sum = f'<section class="panel" id="summary">{head(sm["eyebrow"], sm["heading"], sm.get("aside", ""))}<ul class="sum-list reveal">{rows}</ul><div class="panel-links">{lk}</div></section>'

    # 숫자 타일 (건대술집형)
    sec_stats = ''
    if c.get('stats'):
        st = ''.join(f'<li class="reveal"><p class="num">{e(x["n"])}<small>{e(x.get("u", ""))}</small></p><b>{e(x["label"])}</b><span>{e(x.get("desc", ""))}</span></li>' for x in c['stats'])
        sec_stats = f'<section class="stats" aria-label="숫자로 보는 교육채널 오름"><ul>{st}</ul></section>'

    # 프로그램: 2열 카드 (사진 대신 라인 일러스트 패널)
    sec_prog = ''
    if progs:
        cards = ''.join(f'''<article class="card reveal"><div class="card-art a{i % 4}"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="{x.get("icon", DEFAULT_ICON)}"/></svg><span class="card-n">{e(x.get("n", ""))}</span></div>
<h3>{e(x["title"])}</h3><span class="tag">{e(x.get("tag", ""))}</span><p>{e(x["desc"])}</p>{"<ul class=pts>" + "".join(f"<li>{e(y)}</li>" for y in x.get("points", [])) + "</ul>" if x.get("points") else ""}</article>''' for i, x in enumerate(progs))
        pg = c['programs']
        sec_prog = f'<section class="sec" id="programs">{head(pg.get("eyebrow", ""), pg["heading"], pg.get("aside", ""))}<div class="cards">{cards}</div></section>'

    sec_aud = ''
    if c.get('audience'):
        au = c['audience']
        def aimg(x):
            if not x.get('img'): return '<div class="aud-ph"></div>'
            st = x['img'].rsplit('.', 1)[0]
            return f'<picture><source srcset="{e(st)}.webp" type="image/webp"><img src="{e(x["img"])}" width="1280" height="720" loading="lazy" decoding="async" alt="{e(x.get("alt", x["title"] + " 학습 장면 (AI 생성 이미지)"))}"></picture>'
        items = ''.join(f'<article class="aud reveal">{aimg(x)}<div class="aud-b"><h3>{e(x["title"])}</h3><p>{e(x["desc"])}</p><ul class="pts">' + ''.join(f'<li>{e(y)}</li>' for y in x.get('points', [])) + '</ul></div></article>' for x in au['items'])
        note = '<p class="ai-note">이 섹션의 인물 사진은 AI로 생성한 연출 이미지이며 실제 이용자가 아닙니다.</p>' if any(x.get('img') for x in au['items']) else ''
        sec_aud = f'<section class="sec" id="audience">{head(au["eyebrow"], au["heading"], au.get("aside", ""))}<div class="auds">{items}</div>{note}</section>'

    # 진행 방식: 좌측 제목 + 우측 번호 목록 (split)
    sec_proc = ''
    if steps:
        pc = c['process']
        li = ''.join(f'<li><span class="n">{i + 1:02d}</span><b>{e(x["title"])}</b><p>{e(x["desc"])}</p></li>' for i, x in enumerate(steps))
        sec_proc = f'<section class="sec split" id="process">{head(pc.get("eyebrow", ""), pc["heading"])}<ol class="steps reveal">{li}</ol></section>'

    # 대표 소개: 베이지 패널 + 사실 표 (사진은 동의 후 person.image로 추가)
    sec_prof = ''
    if per:
        pr = c.get('profile', {})
        paras = ''.join(f'<p>{e(t)}</p>' for t in per.get('bio', []))
        facts = ''.join(f'<li><span>{e(a)}</span><p>{e(b)}</p></li>' for a, b in pr.get('facts', []))
        note = f'<p class="note">{e(per["note"])}</p>' if per.get('note') else ''
        fig = ''
        if per.get('image'):
            stem = per['image'].rsplit('.', 1)[0]
            fig = (f'<figure class="portrait"><picture><source srcset="{e(stem)}.webp" type="image/webp"><img src="{e(per["image"])}" width="{per.get("image_w", 800)}" height="{per.get("image_h", 1096)}" '
                   f'loading="lazy" decoding="async" alt="{e(per.get("image_alt", per["name"] + " 프로필 사진"))}"></picture><figcaption>{e(per.get("caption", per["name"]))}</figcaption></figure>')
        lk = ''.join(link(t, h) for t, h in pr.get('links', []))
        sec_prof = f'''<section class="panel" id="doctor">{head(pr.get("eyebrow", ""), pr.get("heading", per["name"]), pr.get("aside", ""))}
<div class="doc-wrap reveal{" has-fig" if fig else ""}">{fig}<div class="doc-bio">{paras}{note}</div><ul class="sum-list facts">{facts}</ul></div><div class="panel-links">{lk}</div></section>'''

    sec_faq = ''
    if faq:
        d = ''.join(f'<details><summary>{e(x["q"])}<i aria-hidden="true"></i></summary><p>{e(x["a"])}</p></details>' for x in faq)
        sec_faq = f'<section class="sec split" id="faq">{head(c["faq"].get("eyebrow", "FAQ"), c["faq"]["heading"])}<div class="faq reveal">{d}</div></section>'

    foot = c.get('footer', {})
    big = ''
    if contact:
        big = '<div class="foot-big">' + ''.join(f'<a href="{e(x["href"])}" rel="noopener">{EXT}<span>{e(x["label"])}</span></a>' for x in contact['items']) + '</div>'
    cols = ''.join(f'<div><p class="fh">· {e(h)}</p>' + ''.join(f'<a href="{e(u)}"{" rel=\"noopener\"" if u.startswith("http") else ""}>{e(t)}</a>' for t, u in items) + '</div>' for h, items in foot.get('cols', []))
    fa = foot.get('about', [name, ''])
    sticky = ''
    if c.get('sticky'):
        sticky = '<nav class="mcta" aria-label="빠른 상담">' + ''.join(f'<a href="{e(x["href"])}" rel="noopener">{e(x["label"])}</a>' for x in c['sticky']) + '</nav>'
    font = s.get('font_css', 'https://fonts.googleapis.com/css2?family=Noto+Sans+KR:wght@400;500;700;900&display=swap')
    title = s['title']
    ogi = ''
    if s.get('og_image'):
        ogi = (f'<meta property="og:image" content="{e(url + s["og_image"])}"><meta property="og:image:width" content="1200"><meta property="og:image:height" content="630">'
               f'<meta property="og:image:alt" content="{e(s.get("og_image_alt", title))}"><meta name="twitter:image" content="{e(url + s["og_image"])}">')
    verify = ''.join(f'<meta name="{n}" content="{e(s[k])}">' for k, n in [('naver_verification', 'naver-site-verification'), ('google_verification', 'google-site-verification')] if s.get(k))
    font_link = f'<link rel="preload" href="{e(font)}" as="style"><link href="{e(font)}" rel="stylesheet">' if not font.startswith('http') else f'<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin><link href="{e(font)}" rel="stylesheet">'

    page = f'''<!DOCTYPE html>
<html lang="{e(s.get("lang", "ko"))}"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<title>{e(title)}</title>
<meta name="description" content="{e(desc)}">
<link rel="canonical" href="{e(url)}">
<meta name="robots" content="index,follow,max-image-preview:large">
<meta name="theme-color" content="{e(s.get("theme", "#1f4d3a"))}">
<meta property="og:type" content="website"><meta property="og:locale" content="{e(s.get("locale", "ko_KR"))}"><meta property="og:site_name" content="{e(name)}"><meta property="og:title" content="{e(title)}"><meta property="og:description" content="{e(desc)}"><meta property="og:url" content="{e(url)}">{ogi}
<meta name="twitter:card" content="summary_large_image"><meta name="twitter:title" content="{e(title)}"><meta name="twitter:description" content="{e(desc)}">{verify}
<link rel="icon" href="favicon.svg" type="image/svg+xml"><link rel="icon" href="favicon.ico" sizes="32x32"><link rel="apple-touch-icon" href="apple-touch-icon.png">
<link rel="alternate" type="text/plain" href="llms.txt" title="llms.txt">
{font_link}
<link rel="stylesheet" href="style.css">
<script type="application/ld+json">{ld}</script>
</head><body>
<a class="skip" href="#main">본문 바로가기</a>
<header class="top"><a class="logo" href="#top"><b>{e(s.get("brand_mark", s.get("brand_short", name)))}</b><span>{e(name)}</span></a>
<nav id="nav" class="gnb">{nav}</nav>
<div class="top-r">{book}<button class="menu-btn" aria-label="메뉴 열기" aria-expanded="false" aria-controls="nav"><i></i><i></i></button></div></header>
<main id="main">
{sec_hero}{sec_intro}{sec_sum}{sec_stats}{sec_prog}{sec_aud}{sec_proc}{sec_prof}{sec_faq}
</main>
<footer class="foot"><div class="foot-bar"><b>{e(s.get("brand_mark", name))}</b><a href="#top">맨 위로 ↑</a></div>{big}
<div class="foot-cols">{cols}<div class="foot-about"><p class="fn">{e(fa[0])}</p><p>{e(fa[1])}</p><p class="small">{e(foot.get("notice", ""))}</p><p class="small">{e(foot.get("copyright", "© " + name))}</p></div></div></footer>
{sticky}
<script src="motion.js" defer></script>
</body></html>'''

    out.mkdir(parents=True, exist_ok=True)
    (out / 'index.html').write_text(page, encoding='utf-8')
    shutil.copy(TPL / 'style.css', out / 'style.css')
    shutil.copy(TPL / 'motion.js', out / 'motion.js')
    bots = ['Googlebot', 'Google-Extended', 'Bingbot', 'Yeti', 'Daumoa', 'GPTBot', 'OAI-SearchBot', 'ChatGPT-User', 'ClaudeBot', 'Claude-SearchBot', 'Claude-User', 'PerplexityBot', 'Perplexity-User', 'Applebot', 'Applebot-Extended', 'CCBot']
    rb = ''.join(f'User-agent: {x}\n' for x in bots) + 'Allow: /\n\nUser-agent: *\nAllow: /\n\n'
    (out / 'robots.txt').write_text(f'# 검색엔진과 AI 검색·답변 서비스의 수집을 허용합니다.\n{rb}Sitemap: {url}sitemap.xml\n', encoding='utf-8')
    lastmod = s.get('lastmod', datetime.date.today().isoformat())
    (out / '404.html').write_text(f'''<!DOCTYPE html><html lang="ko"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex"><title>페이지를 찾을 수 없습니다 | {e(name)}</title><link rel="icon" href="{url}favicon.svg" type="image/svg+xml">
<style>body{{margin:0;min-height:100vh;display:grid;place-items:center;font-family:"Noto Sans KR",-apple-system,"Apple SD Gothic Neo",sans-serif;background:#faf7f0;color:#1b1f1d;text-align:center;padding:24px}}a{{display:inline-block;margin-top:16px;background:#1f4d3a;color:#fff;padding:12px 22px;border-radius:999px;text-decoration:none}}</style></head>
<body><main><h1>페이지를 찾을 수 없습니다</h1><p>주소가 바뀌었거나 없는 페이지입니다.</p><a href="{url}">{e(name)} 홈으로</a></main></body></html>
''', encoding='utf-8')
    imgs = [url + s['og_image']] if s.get('og_image') else []
    if per and per.get('image'): imgs.append(url + per['image'])
    im = ''.join(f'<image:image><image:loc>{e(i)}</image:loc></image:image>' for i in imgs)
    (out / 'sitemap.xml').write_text(f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:image="http://www.google.com/schemas/sitemap-image/1.1"><url><loc>{url}</loc><lastmod>{lastmod}</lastmod><changefreq>monthly</changefreq><priority>1.0</priority>{im}</url></urlset>\n', encoding='utf-8')
    ll = [f'# {name}', '', f'> {desc}', '', f'- 공식 사이트: {url}', f'- 최종 수정: {lastmod}']
    for k, v in c.get('llms', {}).get('facts', []): ll.append(f'- {k}: {v}')
    if progs: ll.append('- 프로그램: ' + ', '.join(x['title'] for x in progs))
    if c.get('llms', {}).get('notice'): ll.append(f'- 안내: {c["llms"]["notice"]}')
    if c.get('llms', {}).get('sources'):
        ll += ['', '## 출처'] + [f'- {t}: {u}' for t, u in c['llms']['sources']]
    (out / 'llms.txt').write_text('\n'.join(ll) + '\n', encoding='utf-8')
    return page


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('content'); ap.add_argument('--out', default='dist'); ap.add_argument('--url', help='배포 주소로 site.url 덮어쓰기'); ap.add_argument('--static', help='그대로 복사할 정적 파일 폴더')
    a = ap.parse_args()
    cp = pathlib.Path(a.content).resolve()
    content = json.loads(cp.read_text(encoding='utf-8'))
    if a.url: content['site']['url'] = a.url
    out = pathlib.Path(a.out).resolve()
    per = content.get('person')
    if per and per.get('image') and not (cp.parent / per['image']).is_file():
        print(f"사진 없음({per['image']}): 프로필 사진을 생략합니다.")
        per.pop('image')
    html_text = build(content, out)
    if (cp.parent / 'img').is_dir():
        shutil.copytree(cp.parent / 'img', out / 'img', dirs_exist_ok=True)
    if a.static and pathlib.Path(a.static).is_dir():
        shutil.copytree(a.static, out, dirs_exist_ok=True)
    print(f'생성 완료: {out} (index.html {len(html_text)}자)')
