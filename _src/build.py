#!/usr/bin/env python3
"""사이트 페이지 생성기 (2026-11-13 페이지 분할).
원본 = _src/beark.html · _src/world.html (한글, 전체 구역). 여기서만 고친다 — beark/*.html · world/*.html은 생성물.
  <!--@home--> … <!--@/-->          그 페이지에만 들어가는 덩어리 (쉼표로 여러 페이지: @home,formats). 표시 없는 곳은 모든 페이지 공통.
영문 = _src/en-<site>.json {한글: 영어}. 번역이 빠진 한글이 있으면 실패한다.
쓰기: python3 _src/build.py   (저장소 루트 어디서든)
주소: 한글 /ko · /ko/<page>, 영문 / · /<page>  (vercel.json rewrites가 <site>/ko-<page>.html · <site>/<page>.html로 연결)
"""
import re, json, sys, os
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITES = {
    'beark': {'host': 'https://be.ark.works', 'pages': ['home', 'formats', 'why', 'tutorial', 'pricing', 'news']},
    'world': {'host': 'https://www.re-be.world', 'pages': ['home', 'tutorial']},
}
RAW = {'world': [('<h1 class="d1">창작 바깥의 일은<br><span class="grad">에이전트</span>에게 맡겨요</h1>',
                  '<h1 class="d1">Leave everything outside your craft<br>to your <span class="grad">agent</span></h1>')],
       # 12-04 빠불로: 영문 쪽 Pro 스킬 그림이 한글 화면 → 스토리보드·전략 리서치는 영어 구동 영상으로. 창작 ERP도 12-04에 영어 화면·다른 통화가 들어가 영어 영상(달러 장부)으로.
       'beark': [('<figure><img src="/beark/media/beark-storyboard.jpg" width="1800" height="1180" loading="lazy" alt=""><figcaption class="l5">스토리보드</figcaption></figure><figure><img src="/beark/media/beark-strategy.jpg" width="1800" height="1180" loading="lazy" alt=""><figcaption class="l5">전략 리서치 스튜디오</figcaption></figure><figure><img src="/beark/media/beark-erp.jpg" width="1800" height="1180" loading="lazy" alt=""><figcaption class="l5">1인 창작자 전용 ERP</figcaption></figure>',
                  '<figure><video autoplay muted loop playsinline preload="none" poster="/beark/media/beark-storyboard-en-poster.jpg" width="1440" height="900"><source src="/beark/media/beark-storyboard-en.webm" type="video/webm"><source src="/beark/media/beark-storyboard-en.mp4" type="video/mp4"></video><figcaption class="l5">Storyboard</figcaption></figure><figure><video autoplay muted loop playsinline preload="none" poster="/beark/media/beark-strategy-en-poster.jpg" width="1440" height="900"><source src="/beark/media/beark-strategy-en.webm" type="video/webm"><source src="/beark/media/beark-strategy-en.mp4" type="video/mp4"></video><figcaption class="l5">Strategy Research Studio</figcaption></figure><figure><video autoplay muted loop playsinline preload="none" poster="/beark/media/beark-erp-en-poster.jpg" width="1440" height="900"><source src="/beark/media/beark-erp-en.webm" type="video/webm"><source src="/beark/media/beark-erp-en.mp4" type="video/mp4"></video><figcaption class="l5">ERP for solo creators</figcaption></figure>')]}
STRIP = r'<style[\s\S]*?</style>|<script[\s\S]*?</script>|<!--[\s\S]*?-->'


def strings(h):
    body = re.sub(STRIP, '', h); seen = []
    for m in re.finditer(r'>([^<>]+)<', body):
        t = m.group(1).strip()
        if re.search('[가-힣]', t) and t not in seen: seen.append(t)
    for m in re.finditer(r'content="([^"]*[가-힣][^"]*)"', body):
        if m.group(1) not in seen: seen.append(m.group(1))
    return seen


def select(src, page):
    def blk(m):
        return m.group(2) if page in m.group(1).split(',') else ''
    out = src
    while True:   # 안쪽 덩어리부터 (겹친 표시 허용)
        nxt = re.sub(r'<!--@([a-z,]+)-->\n?((?:(?!<!--@)[\s\S])*?)<!--@/-->\n?', blk, out)
        if nxt == out: break
        out = nxt
    assert '<!--@' not in out, '닫히지 않은 표시'
    return out


def path(page, ko):
    if page == 'home': return '/ko' if ko else '/'
    return ('/ko/' if ko else '/') + page


def localize(h, site, page, pages, where=None):
    """한글 페이지 기준: 이 페이지에 없는 #구역 링크를 그 구역이 있는 페이지로 돌리고, 머리 정보·언어 전환을 이 페이지 주소로."""
    ids = set(re.findall(r'\bid="([A-Za-z0-9_-]+)"', h))
    def anchor(m):
        a = m.group(1)
        if a == '': return m.group(0) if page == 'home' else 'href="/ko"'
        if a in ids: return m.group(0)
        if a in pages: return 'href="/ko/%s"' % a
        pg = (where or {}).get(a, 'home')   # 11-23: 그 구역이 있는 페이지로 (전에는 무조건 첫 화면)
        return 'href="/ko#%s"' % a if pg == 'home' else 'href="/ko/%s#%s"' % (pg, a)
    h = re.sub(r'href="#([A-Za-z0-9_-]*)"', anchor, h)
    host = SITES[site]['host']
    head, rest = h.split('</head>', 1)
    head = head.replace('href="%s/ko"' % host, 'href="%s%s"' % (host, path(page, True))).replace('href="%s/"' % host, 'href="%s%s"' % (host, path(page, False)))
    h = head + '</head>' + rest
    tg = '<a href="/ko" class="on" aria-current="true">KO</a><a href="/">EN</a>'
    assert tg in h
    return h.replace(tg, '<a href="%s" class="on" aria-current="true">KO</a><a href="%s">EN</a>' % (path(page, True), path(page, False)))


def to_en(h, site, page, d):
    for a, b in RAW[site]:
        if a in h: h = h.replace(a, b)
    for k in sorted(strings(h), key=lambda x: -len(x)):
        if k not in d: continue
        e = d[k]; e = e.replace('&', '&amp;') if '&' in e and '&amp;' not in e else e
        h = re.sub(r'(>\s*)' + re.escape(k) + r'(\s*<)', lambda m: m.group(1) + e + m.group(2), h)
        h = h.replace('content="' + k + '"', 'content="' + e.replace('"', '&quot;') + '"')
    h = h.replace('<html lang="ko">', '<html lang="en">')
    tg = '<a href="%s" class="on" aria-current="true">KO</a><a href="%s">EN</a>' % (path(page, True), path(page, False))
    assert tg in h; h = h.replace(tg, '%%TG%%')
    # 내부 링크: /ko… → 영문 주소
    h = re.sub(r'href="/ko(/[a-z-]+)?(#[A-Za-z0-9_-]+)?"', lambda m: 'href="%s%s"' % (m.group(1) or '/', m.group(2) or ''), h)
    h = h.replace('%%TG%%', '<a href="%s">KO</a><a href="%s" class="on" aria-current="true">EN</a>' % (path(page, True), path(page, False)))
    def vid(m):
        return m.group(1) + m.group(2) + '-en' + m.group(3) if os.path.exists('%s/%s/media/%s-en%s' % (R, site, m.group(2), m.group(3))) else m.group(0)
    h = re.sub(r'(/' + site + r'/media/)([a-z-]+?)(-poster\.jpg|\.webm|\.mp4|\.jpg)', vid, h)
    h = h.replace('poster="/beark/media/beark-estimate-en-poster.jpg" width="1440" height="1220"', 'poster="/beark/media/beark-estimate-en-poster.jpg" width="1440" height="900"')  # 영문 엑셀 영상은 1440×900
    h = h.replace("filter(function(a){return hasKo(a.title)||hasKo(a.body)})", "filter(function(a){return !hasKo(a.title)&&!hasKo(a.body)})")  # 소식: 영문 공지만
    body = re.sub(STRIP, '', h)
    left = [m.group(0) for m in re.finditer(r'[^<>"\n]*[가-힣][^<>"\n]*', body) if m.group(0).strip() != '한국어']
    return h, left


# ── 검색 노출 기본기 (2026-11-30 점검 → canonical · og:url · 하위 쪽 h1 · 구조화 데이터 · 사이트별 사이트맵) ──
APP = {
    'beark': {'name': 'Be.Ark', 'category': 'BusinessApplication', 'os': 'macOS, Windows', 'org': 'Paulus Co.,Ltd.', 'free': True},
    'world': {'name': 'Re-Be World', 'category': 'ProductivityApplication', 'os': 'Android', 'org': 'REBE WORLD FZCO', 'free': False},
}
ICONS = ('<link rel="icon" href="/favicon.ico" sizes="48x48">\n<link rel="icon" type="image/png" sizes="192x192" href="/icon-192.png">\n'
         '<link rel="apple-touch-icon" href="/apple-touch-icon.png">\n<meta name="robots" content="index,follow,max-image-preview:large,max-snippet:-1,max-video-preview:-1">\n')
_dates = {}


def first_date(rel):
    """파일이 저장소에 처음 올라간 날 (영상의 올린 날짜로 쓴다)."""
    if rel not in _dates:
        import subprocess
        o = subprocess.run(['git', '-C', R, 'log', '--diff-filter=A', '--follow', '--format=%aI', '--', rel], capture_output=True, text=True).stdout.split()
        _dates[rel] = o[-1] if o else None
    return _dates[rel]


def plain(t):
    return re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', ' ', t)).replace('&amp;', '&').replace('&quot;', '"').strip()


def videos(h, site, page, host, title, desc):
    """화면의 글에서 이름·설명을 가져와 영상 정보를 만든다 (지원하는 문서 쪽 = 줄마다, 튜토리얼 = 그 쪽의 영상 하나). 새 문구는 쓰지 않는다."""
    out = []
    def one(v, name, d):
        poster = re.search(r'poster="([^"]+)"', v); mp4 = re.search(r'<source src="([^"]+\.mp4)"', v)
        if not (poster and mp4 and name): return
        day = first_date(mp4.group(1).lstrip('/'))
        if not day: return
        out.append({'@type': 'VideoObject', 'name': name, 'description': d or name, 'thumbnailUrl': host + poster.group(1), 'contentUrl': host + mp4.group(1), 'uploadDate': day})
    if page == 'formats':
        for row in re.findall(r'<div class="fmt-row">([\s\S]*?</video>)', h):
            n = re.search(r'<div class="l1">([\s\S]*?)</div>', row); d = re.search(r'<p class="l4"[^>]*>([\s\S]*?)</p>', row)
            f = re.search(r'<div class="fmt-name"><b>([\s\S]*?)</b>', row)
            one(re.search(r'<video[\s\S]*</video>', row).group(0), ('%s: %s' % (plain(f.group(1)), plain(n.group(1)))) if n and f else None, plain(d.group(1)) if d else None)
    elif page == 'tutorial':
        v = re.search(r'<video[\s\S]*?</video>', h)
        if v: one(v.group(0), title, desc)
    return out


def seo(h, site, page, ko):
    """생성된 한 쪽에 대표 주소·공유 주소·사이트 아이콘을 넣고, 하위 쪽의 첫 큰 제목을 h1로, 쪽마다 구조화 데이터를 넣는다. 문구는 그 쪽에 이미 있는 것만 쓴다."""
    host = SITES[site]['host']; url = host + path(page, ko); home = host + path('home', ko)
    assert 'rel="canonical"' not in h and 'og:url' not in h
    mark = '<meta name="viewport"'
    assert h.count(mark) == 1
    h = h.replace(mark, '<link rel="canonical" href="%s">\n<meta property="og:url" content="%s">\n<meta property="og:site_name" content="%s">\n<meta property="og:locale" content="%s">\n%s%s' % (
        url, url, APP[site]['name'], 'ko_KR' if ko else 'en_US', ICONS, mark))
    if not ko:   # 영문 쪽은 한글 글꼴(2MB)을 미리 받지 않는다 — 한글 글자가 나올 때만 받는다
        h = h.replace('<link rel="preload" href="/beark/fonts/PretendardVariable.woff2" as="font" type="font/woff2" crossorigin>\n', '')
    un = lambda t: t.replace('&quot;', '"').replace('&amp;', '&')
    title = un(re.search(r'<title>([^<]*)</title>', h).group(1))
    desc = un(re.search(r'<meta name="description" content="([^"]*)"', h).group(1))
    img = re.search(r'<meta property="og:image" content="([^"]*)"', h).group(1)
    a = APP[site]; lang = 'ko' if ko else 'en'
    org = {'@type': 'Organization', '@id': host + '/#org', 'name': a['org'], 'url': host + '/', 'logo': host + '/icon-512.png'}
    web = {'@type': 'WebSite', '@id': host + '/#site', 'name': a['name'], 'url': host + '/', 'inLanguage': ['en', 'ko'], 'publisher': {'@id': host + '/#org'}}
    if page != 'home':
        assert '<h1' not in h, '하위 쪽에 이미 h1이 있음'
        m = re.search(r'<h2 class="d2">([\s\S]*?)</h2>', h)
        assert m, '첫 큰 제목(h2.d2)을 못 찾음: %s %s' % (site, page)
        h1 = plain(m.group(1))
        h = h[:m.start()] + '<h1 class="d2">' + m.group(1) + '</h1>' + h[m.end():]
        graph = [org, web,
                 {'@type': 'WebPage', '@id': url, 'url': url, 'name': title, 'description': desc, 'inLanguage': lang, 'isPartOf': {'@id': host + '/#site'}, 'primaryImageOfPage': img},
                 {'@type': 'BreadcrumbList', 'itemListElement': [
                     {'@type': 'ListItem', 'position': 1, 'name': a['name'], 'item': home},
                     {'@type': 'ListItem', 'position': 2, 'name': h1, 'item': url}]}]
    else:
        app = {'@type': 'SoftwareApplication', 'name': a['name'], 'url': url, 'description': desc, 'applicationCategory': a['category'], 'operatingSystem': a['os'],
               'image': img, 'inLanguage': lang, 'publisher': {'@id': host + '/#org'}}
        if a['free']: app['offers'] = {'@type': 'Offer', 'price': '0', 'priceCurrency': 'USD'}
        graph = [org, web, app]
    graph += videos(h, site, page, host, title, desc)
    ld = {'@context': 'https://schema.org', '@graph': graph}
    h = h.replace('</head>', '<script type="application/ld+json">%s</script>\n</head>' % json.dumps(ld, ensure_ascii=False).replace('</', '<\\/'), 1)
    return h


def write_maps(site, cfg, extra=(), info=None):
    """사이트별 sitemap.xml · robots.txt · llms.txt → <site>/ 아래 (vercel.json이 호스트에 따라 /sitemap.xml 등으로 연결)."""
    import subprocess
    host = cfg['host']
    day = subprocess.run(['git', '-C', R, 'log', '-1', '--format=%as', '--', '_src/%s.html' % site, '_src/en-%s.json' % site, '%s/media' % site], capture_output=True, text=True).stdout.strip()
    import datetime
    changed = subprocess.run(['git', '-C', R, 'status', '--porcelain', '--', '_src', '%s/media' % site], capture_output=True, text=True).stdout.strip()
    if changed or not day: day = datetime.date.today().isoformat()
    rows = []
    for pg in list(cfg['pages']) + [e for e in extra]:
        en, ko = (host + path(pg, False), host + path(pg, True)) if pg in cfg['pages'] else (host + pg, host + '/ko' + pg)
        pr = ('1.0', '0.9') if pg == 'home' else ('0.6', '0.6') if pg in cfg['pages'] else ('0.3', '0.3')
        alt = '<xhtml:link rel="alternate" hreflang="en" href="%s"/><xhtml:link rel="alternate" hreflang="ko" href="%s"/><xhtml:link rel="alternate" hreflang="x-default" href="%s"/>' % (en, ko, en)
        for u, p in ((en, pr[0]), (ko, pr[1])):
            rows.append('  <url><loc>%s</loc><lastmod>%s</lastmod><priority>%s</priority>%s</url>\n' % (u, day, p, alt))
    xml = ('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:xhtml="http://www.w3.org/1999/xhtml">\n' + ''.join(rows) + '</urlset>\n')
    open('%s/%s/sitemap.xml' % (R, site), 'w').write(xml)
    open('%s/%s/robots.txt' % (R, site), 'w').write('User-agent: *\nAllow: /\n\nSitemap: %s/sitemap.xml\n' % host)
    # llms.txt — 그 쪽의 제목·설명을 그대로 옮긴 목록 (AI 검색용)
    name = APP[site]['name']; L = ['# %s' % name, '', '> %s' % info[('home', False)][1], '', '## Pages', '']
    for pg in cfg['pages']: L.append('- [%s](%s): %s' % (info[(pg, False)][0], host + path(pg, False), info[(pg, False)][1]))
    L += ['', '## 한국어', '']
    for pg in cfg['pages']: L.append('- [%s](%s): %s' % (info[(pg, True)][0], host + path(pg, True), info[(pg, True)][1]))
    open('%s/%s/llms.txt' % (R, site), 'w').write('\n'.join(L) + '\n')
    print(site, 'sitemap', len(rows))


bad = 0
for site, cfg in SITES.items():
    src = open('%s/_src/%s.html' % (R, site)).read()
    d = json.load(open('%s/_src/en-%s.json' % (R, site)))
    miss = [k for k in strings(src) if k not in d]
    if miss: bad += 1; print(site, '번역 없음:', miss)
    where = {}; info = {}
    for pg in cfg['pages']:
        for i in re.findall(r'\bid="([A-Za-z0-9_-]+)"', select(src, pg)): where.setdefault(i, pg)
    for page in cfg['pages']:
        ko = localize(select(src, page), site, page, cfg['pages'], where)
        en, left = to_en(ko, site, page, d)
        if left: bad += 1; print(site, page, '남은 한글:', left[:10])
        ko, en = seo(ko, site, page, True), seo(en, site, page, False)
        for k, t in ((True, ko), (False, en)):
            info[(page, k)] = (re.search(r'<title>([^<]*)</title>', t).group(1).replace('&amp;', '&'), re.search(r'<meta name="description" content="([^"]*)"', t).group(1).replace('&quot;', '"').replace('&amp;', '&'))
        kf = 'ko.html' if page == 'home' else 'ko-%s.html' % page
        ef = 'index.html' if page == 'home' else '%s.html' % page
        open('%s/%s/%s' % (R, site, kf), 'w').write(ko); open('%s/%s/%s' % (R, site, ef), 'w').write(en)
        print(site, page, 'ok', len(ko), len(en))
    write_maps(site, cfg, extra=('/privacy',) if site == 'world' else (), info=info)
sys.exit(1 if bad else 0)
