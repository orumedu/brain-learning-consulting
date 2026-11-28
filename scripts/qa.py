#!/usr/bin/env python3
"""REA QA: python3 qa.py <index.html 경로 또는 URL> [--chrome /path/to/chrome] [--shots 폴더]
390/768/1440px에서 가로 넘침, 탭 영역, 이미지 로딩, 콘솔 오류, JSON-LD 파싱, FAQ-스키마 일치, 메타를 점검한다.
필요: pip install playwright (시스템 Chrome을 쓰거나 `playwright install chromium`)
Lighthouse는 포함하지 않는다. 별도로 측정할 것.
"""
import argparse, json, os, pathlib, shutil, sys
from playwright.sync_api import sync_playwright

ap = argparse.ArgumentParser()
ap.add_argument('target'); ap.add_argument('--chrome'); ap.add_argument('--shots')
a = ap.parse_args()
tp = pathlib.Path(a.target)
if not a.target.startswith('http') and tp.is_dir(): tp = tp / 'index.html'
url = a.target if a.target.startswith('http') else tp.resolve().as_uri()
chrome = a.chrome or next((p for p in ['/usr/bin/google-chrome', '/usr/bin/chromium', '/opt/pw-browsers/chromium', '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'] if os.path.exists(p)), None)

PAGE_JS = """() => {
  const q = s => [...document.querySelectorAll(s)];
  const m = n => document.querySelector(`meta[name="${n}"],meta[property="${n}"]`)?.content;
  const ld = q('script[type="application/ld+json"]').map(s => { try { return JSON.parse(s.textContent) } catch (e) { return null } });
  const nodes = ld.filter(Boolean).flatMap(j => j['@graph'] || [j]);
  const faqSchema = nodes.filter(n => n['@type'] === 'FAQPage').flatMap(n => n.mainEntity || []).map(x => [x.name, x.acceptedAnswer?.text]);
  const faqDom = q('details').map(d => [d.querySelector('summary')?.textContent.trim(), d.querySelector('p')?.textContent.trim()]);
  return {
    title: document.title, titleLen: document.title.length,
    desc: m('description'), descLen: (m('description') || '').length,
    canonical: document.querySelector('link[rel=canonical]')?.href || null, viewport: m('viewport'),
    h1: q('h1').length, ldParsed: ld.filter(Boolean).length, ldFailed: ld.filter(x => !x).length,
    ldTypes: nodes.map(n => n['@type']),
    faqMatch: faqSchema.length === faqDom.length && faqSchema.every((f, i) => f[0] === faqDom[i][0] && f[1] === faqDom[i][1]),
    faqCount: faqDom.length,
    imgNoAlt: q('img').filter(i => !i.hasAttribute('alt')).length,
    imgNoSize: q('img').filter(i => !i.getAttribute('width') || !i.getAttribute('height')).length,
    imgBroken: q('img').filter(i => i.complete && i.naturalWidth === 0).length,
    overflowX: document.documentElement.scrollWidth - window.innerWidth,
    smallTap: q('a,button,summary').filter(e => { const r = e.getBoundingClientRect(); const cs = getComputedStyle(e);
      return r.width > 0 && r.height > 0 && (r.height < 44 || r.width < 44) && cs.display !== 'none' && cs.visibility !== 'hidden' && !e.classList.contains('skip') }).map(e => e.innerText.trim().slice(0, 14)).slice(0, 8),
  };
}"""

report, fails = {}, []
with sync_playwright() as p:
    b = p.chromium.launch(executable_path=chrome, args=['--no-sandbox']) if chrome else p.chromium.launch()
    for name, w, h in [('mobile-390', 390, 844), ('tablet-768', 768, 1024), ('desktop-1440', 1440, 900)]:
        pg = b.new_page(viewport={'width': w, 'height': h}); errs = []
        pg.on('pageerror', lambda e: errs.append(str(e)))
        pg.on('console', lambda m: errs.append(m.text) if m.type == 'error' else None)
        pg.goto(url); pg.wait_for_timeout(500)
        pg.evaluate("document.querySelectorAll('.reveal').forEach(e=>{e.classList.add('in');e.style.transition='none'})")
        pg.evaluate("window.scrollTo(0, document.body.scrollHeight)"); pg.wait_for_timeout(300); pg.evaluate("window.scrollTo(0,0)")
        r = pg.evaluate(PAGE_JS); r['consoleErrors'] = errs; report[name] = r
        if a.shots:
            pathlib.Path(a.shots).mkdir(parents=True, exist_ok=True)
            pg.screenshot(path=f'{a.shots}/{name}.png', full_page=True)
        pg.close()
    b.close()

for name, r in report.items():
    if r['overflowX'] > 0: fails.append(f'{name}: 가로 넘침 {r["overflowX"]}px')
    if r['consoleErrors']: fails.append(f'{name}: 콘솔 오류 {len(r["consoleErrors"])}건')
    if r['smallTap']: fails.append(f'{name}: 탭 영역 44px 미만 {r["smallTap"]}')
m = report['mobile-390']
if m['h1'] != 1: fails.append(f'H1 개수 {m["h1"]}')
if m['ldFailed'] or not m['ldParsed']: fails.append('JSON-LD 파싱 실패 또는 없음')
if m['faqCount'] and not m['faqMatch']: fails.append('FAQ 본문과 FAQPage 스키마 불일치')
if m['imgNoAlt']: fails.append(f'alt 없는 이미지 {m["imgNoAlt"]}개')
if m['imgBroken']: fails.append(f'로딩 실패 이미지 {m["imgBroken"]}개')
if not m['canonical']: fails.append('canonical 없음')
if not (80 <= m['descLen'] <= 170): fails.append(f'description 길이 {m["descLen"]}자 (80~170자 기준)')

print(json.dumps({'report': report, 'fails': fails, 'note': 'Lighthouse 미포함'}, ensure_ascii=False, indent=2))
sys.exit(1 if fails else 0)
