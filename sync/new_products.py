"""Příprava nových produktů z VAPP (kandidáti z check.py).

  python3 sync/new_products.py prepare N   – stáhne data a fotky N kandidátů, vyretušuje fotky
                                           – výsledek: work/new/<kód>/source.json + images/<kód>/*.jpg
Pak Claude ke každému připravenému produktu napíše content/<kód>.json (popis, parametry, kategorie…)
podle docs/postup-zpracovani-produktu.md a build_new_feed.py z nich sestaví feed/new.xml.
"""
import json, os, re, sys
import cv2
import numpy as np
from common import ROOT, fetch, load, save, unesc, vapp_product

sys.path.insert(0, os.path.join(ROOT, 'photos'))
import wm, finish  # noqa: E402

WORK = os.path.join(ROOT, 'work', 'new')
IMAGES = os.path.join(ROOT, 'images')
CONTENT = os.path.join(ROOT, 'content')
MAX_PHOTOS = 4
RESIDUAL_LIMIT = 25.0   # nad touto hodnotou se fotka považuje za nedočištěnou → kontrola v reportu


def ean_ok(e):
    if not re.fullmatch(r'\d{13}', e or ''):
        return False
    d = [int(x) for x in e]
    return (10 - sum(d[i] * (3 if i % 2 else 1) for i in range(12)) % 10) % 10 == d[12]


def slugify(s):
    import unicodedata
    s = unicodedata.normalize('NFKD', s).encode('ascii', 'ignore').decode().lower()
    return re.sub(r'[^a-z0-9]+', '-', s).strip('-')[:80]


def scrape(url, code):
    page = fetch(url)
    info = vapp_product(page, code)
    rows = re.findall(r'<tr class="attribute[^"]*"><td class="caption">(.*?)</td><td class="value">(.*?)</td></tr>', page, re.S)
    params = []
    for a, b in rows:
        k, v = unesc(re.sub('<[^>]+>', '', a)), unesc(re.sub('<[^>]+>', '', b))
        if (k, v) not in params:
            params.append((k, v))
    maker = next((v for k, v in params if k.lower() == 'výrobce'), '')
    weight = next((v for k, v in params if re.match(r'(hmotnost|váha)', k.lower())), '')
    kw = (re.findall(r'"keywords":"([^"]*)"', page) or [''])[0]
    eans = [x for x in kw.split(',') if ean_ok(x.strip())]
    title_mid = info['title'].split('|')[1].strip() if info and info['title'].count('|') >= 2 else ''
    desc = ''
    m = re.search(r'PDDescription"[^>]*>(.*?)(?:ROZSAH|Související produkty|<div id="PD)', page, re.S)
    if m:
        desc = re.sub(r'\s+', ' ', unesc(re.sub('<[^>]+>', ' ', m.group(1)))).strip()
    slug_name = url.split('/')[3].rsplit('-p', 1)[0]
    imgs = []
    for h, idx, fn in re.findall(r'https://cdn\.vapp\.cz/images/0/([0-9a-f]+)/(\d+)/([^"?\\]+\.(?:jpe?g|JPE?G|png|PNG))', page):
        if fn.startswith(slug_name[:25]) or fn.rsplit('.', 1)[0] == slugify(info['name'] if info else '')[:len(fn) - 4]:
            u = f'https://cdn.vapp.cz/images/0/{h}/2/{fn}'
            if u not in imgs:
                imgs.append(u)
    return dict(code=code, url=url, name=info['name'] if info else '', price=info['price'] if info else None,
                avail=info['avail'] if info else '', vapp_category=info['category'] if info else '',
                maker=maker, manufacturer_code=title_mid if title_mid and not ean_ok(title_mid) else '',
                ean=eans[0].strip() if eans else (title_mid if ean_ok(title_mid) else ''),
                weight=weight, params=params, source_description=desc, images=imgs[:MAX_PHOTOS])


def process_photos(src, slug):
    out_dir = os.path.join(IMAGES, src['code'])
    os.makedirs(out_dir, exist_ok=True)
    results = []
    for i, u in enumerate(src['images'], 1):
        raw = os.path.join(WORK, src['code'], f'raw-{i}.jpg')
        import subprocess
        subprocess.run(['curl', '-sS', '-m', '60', '-o', raw, u], check=False)
        img = cv2.imread(raw, cv2.IMREAD_COLOR)
        if img is None:
            continue
        cleaned_path = os.path.join(WORK, src['code'], f'clean-{i}.png')
        cleaned, info = wm.clean(raw, cleaned_path)
        drawing = finish.is_drawing(cleaned)
        im = finish.finish(cleaned, seed=int(re.sub(r'\D', '', src['code']) or 0) * 10 + i, drawing=drawing)
        name = f'{slug}-rozmery.jpg' if drawing else f'{slug}-{i}.jpg'
        if drawing and os.path.exists(os.path.join(out_dir, name)):
            name = f'{slug}-rozmery-{i}.jpg'
        finish.save_jpg(im, os.path.join(out_dir, name))
        results.append(dict(file=f'images/{src["code"]}/{name}', drawing=drawing, **info,
                            suspicious=info['residual'] > RESIDUAL_LIMIT))
    return results


def prepare(n):
    cands = load('candidates.json', {})
    done = set(os.listdir(CONTENT)) if os.path.isdir(CONTENT) else set()
    queue = [c for c in sorted(cands, key=lambda c: (cands[c]['vapp_category_name'], c))
             if f'{c}.json' not in done and not os.path.exists(os.path.join(WORK, c, 'source.json'))]
    for code in queue[:n]:
        c = cands[code]
        os.makedirs(os.path.join(WORK, code), exist_ok=True)
        url = 'https://www.vapp.cz' + c['href'].split('?')[0] + (('?vid=' + re.search(r'vid=(\d+)', c['href']).group(1)) if 'vid=' in c['href'] else '')
        src = scrape(url, code)
        src['shop_categories'] = c['shop_categories']
        src['slug'] = slugify(src['name'])
        src['photos'] = process_photos(src, src['slug'])
        with open(os.path.join(WORK, code, 'source.json'), 'w', encoding='utf-8') as f:
            json.dump(src, f, ensure_ascii=False, indent=1)
        print('připraveno', code, src['name'], len(src['photos']), 'fotek', flush=True)


if __name__ == '__main__':
    if len(sys.argv) >= 3 and sys.argv[1] == 'prepare':
        prepare(int(sys.argv[2]))
    else:
        print(__doc__)
