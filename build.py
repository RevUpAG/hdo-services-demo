#!/usr/bin/env python3
"""proposal.html -> index.html (Spanish, default) + en/index.html; src.html + img/ -> self-contained site/index.html (English) + site/es/index.html. Fails on a wrong phone, a link to the old site, a broken anchor or a missing logo."""
import base64, json, pathlib, re
here = pathlib.Path(__file__).parent
h = (here / 'src.html').read_text(encoding='utf8')

tels = set(re.findall(r'tel:(\+\d+)', h)) | {re.search(r"TEL = '(\+\d+)'", h).group(1)}
assert tels == {'+19546874520'}, tels
assert '307' not in re.sub(r'data:[^"]+', '', h).replace('3075', ''), 'the Wyoming number must not appear'
assert 'wa.me' not in h and 'mailto:' not in h, 'no WhatsApp or email confirmed'
assert not re.search(r'<a [^>]*href="https?://(www\.)?hdoservices\.com', h), 'demo must not send visitors to the old site'
assert h.count('src="img/logo.png"') == 2, 'their own logo must be in header and footer'
json.loads(re.search(r'ld\+json">(.*?)</script>', h, re.S).group(1))
ids = set(re.findall(r'\bid="([^"]+)"', h))
bad = [a for a in re.findall(r'href="#([^"]+)"', h) if a not in ids]
assert not bad, bad
svc = set(re.findall(r'name="svc" value="([^"]+)"', h)); cards = set(re.findall(r'data-svc="([^"]+)"', h))
assert cards and cards <= svc, cards - svc

import html
from es import ES, KEEP, FIX
MIME = {'.png': 'image/png', '.jpg': 'image/jpeg'}
def inline(m):
    f = here / 'img' / m.group(2)
    return f'{m.group(1)}="data:{MIME[f.suffix]};base64,{base64.b64encode(f.read_bytes()).decode()}"'

# ---- Spanish: every visible text, alt, label, placeholder and description needs an entry in es.py
missing = {}
def tr(t):
    k = re.sub(r'\s+', ' ', html.unescape(t)).strip()
    if not re.search(r'[A-Za-z]', k) or k in KEEP: return t
    out = ES.get(k)
    if out is None: missing[k] = ''; return t
    lead, tail = re.match(r'^\s*', t).group(0), re.search(r'\s*$', t).group(0)
    return lead + html.escape(out, quote=False) + tail
ATTR = r'\b(alt|aria-label|placeholder|title)="([^"]*)"'
def spanish(pg):
    for a, b in FIX.items():
        if a in pg: pg = pg.replace(a, b)
    parts = re.split(r'(<script\b.*?</script>|<style\b.*?</style>|<[^>]+>)', pg, flags=re.S)
    for i, p in enumerate(parts):
        if not p or p.startswith('<script') or p.startswith('<style'): continue
        if p.startswith('<'):
            if 'lang="es"' in p and p.startswith('<blockquote'): continue
            p = re.sub(ATTR, lambda m: f'{m.group(1)}="{html.escape(html.unescape(tr(m.group(2))))}"', p)
            if re.match(r'<meta\b', p) and re.search(r'(name="description"|property="og:(title|description|image:alt)"|name="twitter:(title|description)")', p):
                p = re.sub(r'content="([^"]*)"', lambda m: f'content="{html.escape(html.unescape(tr(m.group(1))))}"', p)
            parts[i] = p
        elif not (i > 0 and parts[i - 1].startswith('<blockquote lang="es"')):
            parts[i] = tr(p)
    return ''.join(parts).replace('<html lang="en">', '<html lang="es">').replace('content="en_US"', 'content="es_US"')
SW_ES = '<a class="lang" href="es/" hreflang="es" lang="es" aria-label="Ver en español">ES</a>'   # as written in the English sources
TO_EN = lambda href: f'<a class="lang" href="{href}" hreflang="en" lang="en" aria-label="View in English">EN</a>'

pages = {}
# ---- the website: English at /site/, Spanish at /site/es/
assert h.count(SW_ES) == 1
pages['site/index.html'] = h
pages['site/es/index.html'] = spanish(h).replace(SW_ES, TO_EN('../'))

# ---- the proposal: Spanish at the root (default), English at /en/. Each "before" was checked on hdoservices.com on a phone, December 8, 2026
ROWS = [('Google reviews', 'Not shown', 'Your 5.0★ and all 4 reviews, in English and Spanish'),
        ('Service pages', 'The 4 service links lead to “page not found”', 'Every service leads to a request'),
        ('Contact form', 'Opens the visitor’s email app, with “preview mode” notes on the page', 'Becomes a text to your phone, or a call'),
        ('Where you work', '“Hollywood, Florida”', 'Broward and Miami-Dade, 8 towns and your address on the map'),
        ('Languages', 'English only', 'English and Spanish')]
X = '<svg viewBox="0 0 18 18" aria-hidden="true"><path d="m4 4 10 10M14 4 4 14"/></svg>'
V = '<svg viewBox="0 0 18 18" aria-hidden="true"><path d="m3.5 9.5 3.5 3.5 7.5-8"/></svg>'
rows = '\n          '.join(f'<div class="row"><h3>{f}</h3><div class="was">{X}<span><span class="sr">Before: </span>{a}</span></div><div class="now">{V}<span><span class="sr">Now: </span>{n}</span></div></div>' for f, a, n in ROWS)
prop = (here / 'proposal.html').read_text(encoding='utf8').replace('{{rows}}', rows)
assert '{{' not in prop and 'href="site/"' in prop and prop.count(SW_ES) == 1
for a in re.findall(r'href="#([^"]+)"', prop): assert f'id="{a}"' in prop, a
for f in re.findall(r'(?:src|href)="((?:p/|img/)[^"]+)"', prop) + re.findall(r'url\((p/[^)]+)\)', prop): assert (here / f).exists(), f
assert '$750/mo' in prop and '$0' in prop, 'price: first month free, then $750'
pages['index.html'] = spanish(prop).replace(SW_ES, TO_EN('en/')).replace('href="site/"', 'href="site/es/"')
en = prop.replace(SW_ES, SW_ES.replace('href="es/"', 'href="../"'))
en = re.sub(r'((?:src|href)=")((?:p|img|site)/)', r'\1../\2', en); en = re.sub(r'url\((p/)', r'url(../\1', en)
pages['en/index.html'] = en

if missing:
    (here / 'es-missing.txt').write_text('\n'.join(missing), encoding='utf8')
    raise SystemExit(f'{len(missing)} texts have no Spanish yet (listed in es-missing.txt, add them to es.py)')
(here / 'es-missing.txt').unlink(missing_ok=True)
for f, pg in pages.items():
    if f.startswith('site/'): pg = re.sub(r'\b(src|href)="img/([^"]+)"', inline, pg); assert '"img/' not in pg, 'image left outside the file'
    (here / f).parent.mkdir(parents=True, exist_ok=True); (here / f).write_text(pg, encoding='utf8')
    print(f, round(len(pg) / 1024), 'KB')
