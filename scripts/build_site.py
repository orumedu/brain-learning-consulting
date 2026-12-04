#!/usr/bin/env python3
"""REA 사이트 생성기 (v1.1 레이아웃): python3 build_site.py content.json --out dist
하나의 content.json에서 index.html, JSON-LD(WebSite·Organization·Person·ItemList·FAQPage),
robots.txt, sitemap.xml, llms.txt를 함께 만든다. FAQ 본문과 스키마가 어긋나지 않는다.
content.json과 같은 폴더의 img/ 가 있으면 dist/img/ 로 복사한다.
"""
import argparse, datetime, html, json, pathlib, shutil

e = html.escape
HERE = pathlib.Path(__file__).resolve().parent
TPL = HERE.parent / 'templates'
DEFAULT_ICON = 'M12 3l8 4.5v9L12 21l-8-4.5v-9z'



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
          'speakable': {'@type': 'SpeakableSpecification', 'cssSelector': ['h1', '.hero-lead', '.intro-txt', '#summary']}}
    if per: wp['mentions'] = {'@id': ent + '#person'}
    if s.get('og_image'): wp['primaryImageOfPage'] = {'@type': 'ImageObject', 'url': url + s['og_image'], 'width': 1200, 'height': 630}
    graph.append(wp)
    if progs:
        graph.append({'@type': 'ItemList', 'name': c['programs'].get('list_name', '프로그램'),
                      'itemListElement': [{'@type': 'ListItem', 'position': i + 1, 'name': x['title'], 'description': x['desc']} for i, x in enumerate(progs)]})
    if faq:
        graph.append({'@type': 'FAQPage', 'mainEntity': [{'@type': 'Question', 'name': x['q'], 'acceptedAnswer': {'@type': 'Answer', 'text': x['a']}} for x in faq]})
    ld = json.dumps({'@context': 'https://schema.org', '@graph': graph}, ensure_ascii=False)

    # ---- sections (v1.1: 마스터 프롬프트 v1.1 A안 — 질문 → 범위 → 프로그램 → 과정 → 해석하는 사람 → 대상 → FAQ → 행동) ----
    NEW = '<span class="sr">(새 창)</span>'

    def a_ext(h):
        return ' target="_blank" rel="noopener"' if h.startswith('http') else ''

    def cta_btn(b, cls='btn-primary'):
        return f'<a class="{cls}" href="{e(b["href"])}"{a_ext(b["href"])}>{e(b["label"])}{NEW if b["href"].startswith("http") else ""}</a>'

    def sub_link(b):
        return f'<a class="link-sub" href="{e(b["href"])}"{a_ext(b["href"])}>{e(b["label"])}{NEW if b["href"].startswith("http") else ""}</a>'

    main_cta = c.get('cta', {})

    def cta_row(extra=''):
        if not main_cta: return ''
        sl = sub_link(main_cta['sub']) if main_cta.get('sub') else ''
        return f'<div class="cta-row">{extra}{cta_btn(main_cta["primary"])}{sl}</div>'

    def head(heading, lead='', label=''):
        hd = '<br>'.join(e(x) for x in heading) if isinstance(heading, list) else e(heading)
        lb = f'<p class="label">{e(label)}</p>' if label else ''
        ld_ = f'<p class="sec-lead">{e(lead)}</p>' if lead else ''
        return f'<div class="sec-head">{lb}<h2>{hd}</h2>{ld_}</div>'

    def picture(src, alt, w, h, cls='', eager=False):
        if not src:
            return ''
        base = src.rsplit('.', 1)[0]
        ld2 = 'fetchpriority="high"' if eager else 'loading="lazy" decoding="async"'
        a = f'alt="{e(alt)}"' if alt else 'alt=""'
        return f'<picture class="{cls}"><source srcset="{e(base)}.webp" type="image/webp"><img src="{e(src)}" {a} width="{w}" height="{h}" {ld2}></picture>'

    nav = ''.join(f'<a href="{e(h)}">{e(t)}</a>' for t, h in c.get('nav', []))
    hc = c.get('header_cta')
    book = f'<a class="btn-book" href="{e(hc["href"])}"{a_ext(hc["href"])}>{e(hc["label"])}{NEW}</a>' if hc else ''

    # 1. 첫 화면: 질문 → 제목 → 설명 → 주 버튼 → 해석하는 사람 → 보조 링크 → 고지 → 이미지
    pl = hero.get('person_line')
    person_line = ''
    if pl and per:
        thumb = picture(per.get('image'), '', 96, 132, 'pl-img') if per.get('image') else ''
        person_line = f'<p class="person-line">{thumb}<span>{e(pl)}</span></p>'
    hero_img = ''
    if hero.get('img'):
        hero_img = f'<figure class="hero-fig">{picture(hero["img"], hero.get("img_alt", ""), 1600, 900, "", True)}<figcaption>AI 생성 연출 이미지</figcaption></figure>'
    sec_hero = f'''<section class="hero" id="top"><div class="hero-txt">
<p class="hero-q">{e(hero["question"])}</p>
<h1>{lines(hero["h1"])}</h1>
<p class="hero-lead">{e(hero["lead"])}</p>
{cta_row()}{person_line}
<p class="notice-short">{e(hero["notice_short"])}</p></div>{hero_img}</section>'''

    # 2. 이런 고민이 있다면 + 오름 소개
    sec_intro = ''
    if c.get('intro'):
        it = c['intro']
        chk = ''.join(f'<li>{e(x)}</li>' for x in it.get('concerns', []))
        paras = ''.join(f'<p>{e(x)}</p>' for x in it['paras'])
        sec_intro = f'''<section class="sec" id="about">{head(it["heading"])}<ul class="checks">{chk}</ul>
<div class="intro-txt"><h3>{e(it["about_heading"])}</h3>{paras}</div></section>'''

    # 3. 검사로 알 수 있는 것과 아닌 것 (배경 띠 1개)
    sec_scope = ''
    if c.get('scope'):
        sc = c['scope']
        col = lambda t, xs, cls: f'<div class="scope-col {cls}"><h3>{e(t)}</h3><ul>' + ''.join(f'<li>{e(x)}</li>' for x in xs) + '</ul></div>'
        sec_scope = f'''<section class="band" id="summary"><div class="band-in">{head(sc["heading"], sc.get("lead", ""))}
<div class="scope">{col(sc["can_title"], sc["can"], "can")}{col(sc["cannot_title"], sc["cannot"], "cannot")}</div></div></section>'''

    # 4. 프로그램: 선택지 카드 + 기관 협업은 한 줄
    sec_prog = ''
    if progs:
        pg = c['programs']
        main_p = [x for x in progs if not x.get('compact')]
        comp = [x for x in progs if x.get('compact')]
        cards = ''.join(f'''<article class="card">{picture(x.get("img"), x.get("img_alt", ""), 1280, 800, "card-img")}<div class="card-b"><h3>{e(x["title"])}</h3><p>{e(x["desc"])}</p>{"<ul class=pts>" + "".join(f"<li>{e(y)}</li>" for y in x.get("points", [])) + "</ul>" if x.get("points") else ""}</div></article>''' for i, x in enumerate(main_p))
        extra = ''.join(f'<p class="prog-extra"><b>{e(x["title"])}</b> {e(x["desc"])} <a class="link-sub" href="{e(x["link"]["href"])}"{a_ext(x["link"]["href"])}>{e(x["link"]["label"])}</a></p>' for x in comp if x.get('link'))
        sec_prog = f'<section class="sec" id="programs">{head(pg["heading"], pg.get("lead", ""))}<div class="cards">{cards}</div>{extra}<p class="ai-note">인물 사진(대표 소개 제외)은 AI로 생성한 연출 이미지이며 실제 이용자가 아닙니다.</p></section>'

    # 5. 진행 과정 + CTA
    sec_proc = ''
    if steps:
        pc = c['process']
        li = ''.join(f'<li><span class="n" aria-hidden="true">{i + 1}</span><div><b>{e(x["title"])}</b><p>{e(x["desc"])}</p></div></li>' for i, x in enumerate(steps))
        sec_proc = f'<section class="sec split" id="process">{head(pc["heading"], pc.get("lead", ""))}<div><ol class="steps">{li}</ol>{cta_row()}</div></section>'

    # 6. 해석하는 사람
    sec_prof = ''
    if per:
        pr = c.get('profile', {})
        paras = ''.join(f'<p>{e(t)}</p>' for t in per.get('bio', []))
        facts = ''.join(f'<div><dt>{e(a)}</dt><dd>{e(b)}</dd></div>' for a, b in pr.get('facts', []))
        fig = ''
        if per.get('image'):
            fig = f'<figure class="portrait">{picture(per["image"], per.get("image_alt", per["name"] + " 프로필 사진"), per.get("image_w", 800), per.get("image_h", 1096))}<figcaption>{e(per.get("caption", per["name"]))}</figcaption></figure>'
        lk = ''.join(sub_link({'label': t, 'href': h}) for t, h in pr.get('links', []))
        sec_prof = f'''<section class="sec" id="doctor">{head(pr.get("heading", per["name"]), pr.get("lead", ""))}
<div class="doc">{fig}<div class="doc-txt"><div class="doc-bio">{paras}</div><dl class="facts">{facts}</dl><div class="links">{lk}</div></div></div></section>'''

    # 7. 대상
    sec_aud = ''
    if c.get('audience'):
        au = c['audience']
        items = ''.join(f'<article class="aud">{picture(x.get("img"), x.get("alt", x["title"] + " 학습 장면 (AI 생성 연출 이미지)"), 1280, 720, "aud-img")}<div class="aud-b"><h3>{e(x["title"])}</h3><p>{e(x["desc"])}</p><ul class="pts">' + ''.join(f'<li>{e(y)}</li>' for y in x.get('points', [])) + '</ul></div></article>' for x in au['items'])
        sec_aud = f'<section class="sec" id="audience">{head(au["heading"], au.get("lead", ""))}<div class="auds">{items}</div></section>'

    # 8. FAQ + CTA
    sec_faq = ''
    if faq:
        d = ''.join(f'<details><summary><span>{e(x["q"])}</span><i aria-hidden="true"></i></summary><p>{e(x["a"])}</p></details>' for x in faq)
        sec_faq = f'<section class="sec split" id="faq">{head(c["faq"]["heading"])}<div class="faq">{d}</div></section>'

    # 9. 마지막 행동 띠
    sec_end = ''
    if c.get('closing'):
        cl = c['closing']
        sec_end = f'<section class="closing" aria-labelledby="closing-h"><div class="closing-in"><h2 id="closing-h">{e(cl["heading"])}</h2><p>{e(cl["text"])}</p>{cta_row()}</div></section>'

    foot = c.get('footer', {})
    cols = ''.join(f'<div><p class="fh">{e(h)}</p>' + ''.join(f'<a href="{e(u)}"{a_ext(u)}>{e(t)}</a>' for t, u in items) + '</div>' for h, items in foot.get('cols', []))
    fa = foot.get('about', [name, ''])
    sticky = ''
    if c.get('sticky'):
        sk = c['sticky']
        sticky = f'<nav class="mbar" aria-label="빠른 상담">{cta_btn(sk["primary"], "btn-primary")}{sub_link(sk["sub"])}</nav>'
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
<nav id="nav" class="gnb" aria-label="주요 메뉴">{nav}</nav>
<div class="top-r">{book}<button class="menu-btn" type="button" aria-label="메뉴 열기" aria-expanded="false" aria-controls="nav"><i></i><i></i></button></div></header>
<main id="main">
{sec_hero}{sec_intro}{sec_scope}{sec_prog}{sec_proc}{sec_prof}{sec_aud}{sec_faq}{sec_end}
</main>
<footer class="foot"><div class="foot-cols">{cols}<div class="foot-about"><p class="fn">{e(fa[0])}</p><p>{e(fa[1])}</p><p class="small">{e(foot.get("notice", ""))}</p><p class="small">{e(foot.get("copyright", "© " + name))}</p></div></div></footer>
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
