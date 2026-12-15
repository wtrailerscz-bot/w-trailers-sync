"""Denní kontrola: e-shop (Náhradní díly) vs. VAPP.

Výstupy:
  state/shop.json        – aktuální produkty e-shopu v kategorii Náhradní díly
  state/vapp.json        – aktuální stav těchto produktů na VAPP (+ počítadlo, kolikrát po sobě chyběl)
  state/candidates.json  – produkty z odpovídajících kategorií VAPP, které e-shop nemá
  state/changes.json     – navržené změny pro feed a report (zpracuje build_feed.py)
Spuštění: python3 sync/check.py   (běží cca 25–30 min kvůli šetrnému tempu vůči VAPP)
"""
import datetime, re, sys
from common import (unesc, HIDDEN, SHOP, SHOP_ROOT_CATEGORY, fetch, load, save, shop_listing, stock_class,
                    vapp_listing, vapp_product)

PRICE_GUARD = 0.20          # změna ceny nad ±20 % se neprovede sama, jen se nahlásí
MISSING_RUNS_TO_REMOVE = 3  # produkt musí na VAPP chybět 3 běhy po sobě
MIN_NEW_PRICE = 100         # nové produkty jen od 100 Kč s DPH
LIMIT = int(sys.argv[1]) if len(sys.argv) > 1 else None  # pro testy: zpracovat jen N produktů


def log(*a):
    print(datetime.datetime.now().strftime('%H:%M:%S'), *a, flush=True)




def crawl_shop():
    """Všechny produkty kategorie Náhradní díly pro přívěsy včetně všech podkategorií (rekurzivně).
    U produktu se uloží nejhlubší kategorie (cesta názvů)."""
    shop, queue, seen = {}, [SHOP_ROOT_CATEGORY], set()
    while queue:
        cat = queue.pop(0)
        if cat in seen:
            continue
        seen.add(cat)
        n, path, got = 1, '', set()
        while True:
            page = fetch(SHOP + cat + ('' if n == 1 else f'strana-{n}/'), min_size=5000) or ''
            if n == 1:
                bc = re.search(r'breadcrumbs.*?</div>', page, re.S)
                names = [unesc(x) for x in re.findall(r'href="[^"]+"[^>]*>\s*(?:<[^>]+>\s*)*([^<]+)', bc.group(0))][1:] if bc else []
                h1 = unesc(re.sub('<[^>]+>', '', (re.findall(r'<h1[^>]*>(.*?)</h1>', page, re.S) or [''])[0]))
                path = ' > '.join(names + [h1])
                sub = re.search(r'<ul class="subcategories[^"]*">(.*?)</ul>', page, re.S)
                if sub:
                    queue += [h for h in re.findall(r'href="(/[^"]+/)"', sub.group(1)) if h not in seen]
            items = shop_listing(page)
            new = {k: v for k, v in items.items() if k not in got}
            if not new:
                break
            got.update(new)
            for k, v in new.items():
                if k not in shop:
                    shop[k] = v
                if path.count(' > ') >= shop[k].get('category', '').count(' > '):
                    shop[k]['category'] = path
            n += 1
    log('kategorie e-shopu:', len(seen))
    log('e-shop:', len(shop), 'produktů')
    return shop


def find_vapp_url(code):
    page = fetch('https://www.vapp.cz/hledat/?q=' + code)
    for h in dict.fromkeys(h.replace('&amp;', '&') for h in re.findall(r'href="(/[^"]*-p\d+/[^"]*)"', page or '')):
        base = 'https://www.vapp.cz' + h.split('?')[0]
        vid = re.search(r'vid=(\d+)', h)
        cand = [base + (f'?vid={vid.group(1)}' if vid else '')]
        p = fetch(cand[0])
        if p and f'"product_code":"{code}"' in p:
            return cand[0], p
        for vh in sorted(set(re.findall(r'href="([^"]*\?vid=\d+)"', p or '')))[:15]:
            u = vh if vh.startswith('http') else 'https://www.vapp.cz' + vh
            u = u.replace('&amp;', '&').split('&')[0]
            pv = fetch(u)
            if pv and f'"product_code":"{code}"' in pv:
                return u, pv
    return None, None


def main():
    today = datetime.date.today().isoformat()
    vmap = load('vapp_map.json', {'urls': {}, 'manual': [], 'aliases': {}})
    prev = load('vapp.json', {})
    cat_map = load('category_map.json', {})

    shop = crawl_shop()
    # skryté produkty (VAPP je nemá skladem) ve výpisu e-shopu nejsou – doplnit je z hidden.json
    hidden = load('hidden.json', {})
    for c, h in hidden.items():
        if c not in shop:
            shop[c] = dict(h, avail=HIDDEN)
    save('shop.json', shop)

    codes = [c for c in sorted(shop) if c not in vmap['manual']]
    if LIMIT:
        codes = codes[:LIMIT]
    vapp = {}
    for i, c in enumerate(codes):
        expect = vmap['aliases'].get(c, c)
        url = vmap['urls'].get(c)
        page = fetch(url) if url else None
        if not page or f'"product_code":"{expect}"' not in page:
            url, page = find_vapp_url(expect)
            if url:
                vmap['urls'][c] = url
        info = vapp_product(page, expect) if page else None
        if info and info['code'] != expect:
            info = None
        streak = (prev.get(c, {}).get('missing_runs', 0) + 1) if not info else 0
        vapp[c] = dict(info or {}, url=url, missing_runs=streak, checked=today)
        if i % 50 == 0:
            log('VAPP', i, '/', len(codes))
    save('vapp_map.json', vmap)
    save('vapp.json', vapp)

    # kategorie VAPP -> kandidáti na nové produkty
    known = set(shop) | set(vmap['aliases'].values())
    rejected = set(load('rejected.json', []))
    candidates = {}
    for cu, info in cat_map.items():
        f, seen = 0, set()
        while f < 2000:
            page = fetch(cu + ('' if f == 0 else f'?f={f}'))
            items, total = vapp_listing(page or '')
            fresh = [o for o in items if o not in seen]
            if not fresh:          # za koncem výpisu vrací VAPP znovu první stránku
                break
            seen.update(fresh)
            for obj, it in items.items():
                if obj in known or obj in rejected:
                    continue
                if stock_class(it['avail']) != 'gt10':
                    continue
                if (it.get('price') or 0) < MIN_NEW_PRICE:   # levné drobnosti se nezakládají (pokyn majitele 15. 12.)
                    continue
                candidates[obj] = dict(it, vapp_category=cu, vapp_category_name=info['vapp_name'],
                                       shop_categories=info['shop_categories'])
            if len(items) < 36:
                break
            f += 36
    log('kandidáti na nové produkty:', len(candidates))
    save('candidates.json', candidates)

    # změny
    changes = dict(date=today, price=[], price_guarded=[], availability=[], code=[], removed=[], missing=[], low=[])
    for c in codes:
        s, v = shop[c], vapp[c]
        if not v.get('code'):
            (changes['removed'] if v['missing_runs'] >= MISSING_RUNS_TO_REMOVE else changes['missing']).append(
                dict(code=c, name=s['name'], runs=v['missing_runs']))
            continue
        cls = stock_class(v['avail'])
        if cls in ('low', 'clearance'):
            changes['low'].append(dict(code=c, name=s['name'], vapp=v['avail']))
        target_av = {'out': HIDDEN}.get(cls, 'Skladem' if cls != 'unknown' else s['avail'])
        if target_av != s['avail']:
            changes['availability'].append(dict(code=c, name=s['name'], old=s['avail'], new=target_av, vapp=v['avail']))
        if s['price'] and v['price'] != s['price']:
            rec = dict(code=c, name=s['name'], old=s['price'], new=v['price'],
                       pct=round((v['price'] - s['price']) / s['price'] * 100, 1))
            (changes['price_guarded'] if abs(rec['pct']) > PRICE_GUARD * 100 else changes['price']).append(rec)
    for c, a in vmap['aliases'].items():
        if c in shop:
            changes['code'].append(dict(code=c, name=shop[c]['name'], vapp_code=a))
    # seznam skrytých produktů pro příští běh
    target = {r['code']: r['new'] for r in changes['availability']}
    hidden = {c: {k: shop[c][k] for k in ('name', 'url', 'price') if k in shop[c]}
              for c in codes if target.get(c, shop[c]['avail']) == HIDDEN}
    save('hidden.json', hidden)
    save('vapp.json', vapp)
    save('changes.json', changes)
    log('hotovo:', {k: len(v) for k, v in changes.items() if isinstance(v, list)})


if __name__ == '__main__':
    main()
