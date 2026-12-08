#!/usr/bin/env python3
"""src.html + img/ -> self-contained index.html. Fails on a wrong phone, a link to the old site, a broken anchor or a missing logo."""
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

MIME = {'.png': 'image/png', '.jpg': 'image/jpeg'}
def inline(m):
    f = here / 'img' / m.group(2)
    return f'{m.group(1)}="data:{MIME[f.suffix]};base64,{base64.b64encode(f.read_bytes()).decode()}"'
out = re.sub(r'\b(src|href)="img/([^"]+)"', inline, h)
assert '"img/' not in out
(here / 'index.html').write_text(out, encoding='utf8')
print('index.html', round(len(out) / 1024), 'KB')
