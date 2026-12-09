"""Společné funkce: stahování s pauzami a opakováním, parsování stránek VAPP a w-trailers."""
import html, json, os, re, subprocess, time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STATE = os.path.join(ROOT, 'state')
UA = 'Mozilla/5.0 (compatible; w-trailers-sync)'
DELAY = float(os.environ.get('SYNC_DELAY', '2.5'))


def fetch(url, min_size=20000, tries=5):
    """Stáhne stránku. Malou/prázdnou odpověď (VAPP při zátěži vrací prázdné stránky) zkouší znovu."""
    for a in range(tries):
        p = subprocess.run(['curl', '-sS', '-L', '-m', '60', '-A', UA, '-w', '\n__HTTP__%{http_code}', url],
                           capture_output=True, text=True)
        time.sleep(DELAY)
        body, _, code = p.stdout.rpartition('\n__HTTP__')
        if code == '404':
            return None
        if code == '200' and len(body) >= min_size:
            return body
        time.sleep(10 * (a + 1))
    raise RuntimeError(f'nelze stáhnout {url}')


def load(name, default=None):
    path = os.path.join(STATE, name)
    if not os.path.exists(path):
        return default
    with open(path, encoding='utf-8') as f:
        return json.load(f)


def save(name, data):
    path = os.path.join(STATE, name)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=1, sort_keys=True)


def unesc(s):
    return html.unescape(s or '').strip()


# ---------- VAPP ----------

def vapp_product(page, code=None):
    """Data z detailu produktu VAPP pro zobrazenou variantu."""
    m = re.search(r'"product_id":"(\d+)","product_code":"([^"]+)".*?"product_price_with_vat":([\d.]+)', page, re.S)
    if not m:
        return None
    pid, pcode, price = m.groups()
    name = unesc((re.findall(r'"product_code":"%s","product_name":"([^"]*)"' % re.escape(pcode), page) or [''])[0])
    av = re.search(r'PDAvailabilityInfo".*?</div>', page, re.S)
    avail = ''
    if av:
        avail = re.sub(r'\s+', ' ', unesc(re.sub('<[^>]+>', ' ', av.group(0))))
        avail = avail.split('>', 1)[-1].replace('Kdy zboží dostanu', '').strip()
    bc = re.search(r'"@type":"BreadcrumbList","itemListElement":\[(.*?)\]\}', page, re.S)
    crumbs = [(unesc(u), unesc(n)) for u, n in re.findall(r'"@id":"([^"]+)","name":"([^"]+)"', bc.group(1))] if bc else []
    title = unesc((re.findall(r'<title>([^<]*)', page) or [''])[0])
    return dict(code=pcode, variant_id=pid, name=name, price=round(float(price)), avail=avail,
                category=crumbs[-2][0] if len(crumbs) > 1 else '', title=title)


def vapp_listing(page):
    """Produkty z výpisu kategorie VAPP: {obj: {name, href, avail, price}}."""
    out = {}
    for b in re.findall(r'(<div id="w\d+" class="ProductView[^"]*".*?Obj\.č\.:</span><span class="value">[^<]*</span>)', page, re.S):
        obj = re.search(r'Obj\.č\.:</span><span class="value">([^<]*)<', b).group(1).strip()
        if obj in out:
            continue
        href = (re.findall(r'href="(/[^"]*-p\d+/[^"]*)"', b) or [''])[0].replace('&amp;', '&')
        avail = unesc((re.findall(r'aria-label="Dostupnost: ([^"]*)"', b) or [''])[0]).split('">')[0]
        prices = re.findall(r'([\d ]+)\s*Kč', unesc(re.sub('<[^>]+>', ' ', b)))
        out[obj] = dict(name=unesc((re.findall(r'title="([^"]+)"', b) or [''])[0]), href=href, avail=avail,
                        price=int(prices[-1].replace(' ', '')) if prices else None)
    total = re.search(r'(\d+) produkt', page)
    return out, int(total.group(1)) if total else None


HIDDEN = 'Skryto'   # stav produktu na e-shopu, který VAPP nemá skladem (ve feedu VISIBILITY hidden)


def stock_class(avail):
    """'gt10' | 'low' (1–10 ks) | 'clearance' (posledních/doprodej) | 'out' (není skladem) | 'unknown'"""
    a = avail or ''
    if not a:
        return 'unknown'
    if 'posledních' in a or 'Doprodej' in a:
        return 'clearance'
    if a.startswith('Skladem'):
        return 'gt10' if re.search(r'>\s*10', a) else 'low'
    return 'out'


# ---------- w-trailers ----------

SHOP = 'https://www.w-trailers.cz'
SHOP_ROOT_CATEGORY = '/nahradni-dily-2/'


def shop_product(page):
    code = (re.findall(r'"code": "([^"]+)"', page) or [''])[0]
    avail = (re.findall(r'data-testid="labelAvailability"[^>]*>\s*([^<]*?)\s*<', page) or [''])[0]
    price = (re.findall(r'"priceWithVat": ([\d.]+)', page) or [''])[0]
    name = re.sub('<[^>]+>', '', unesc((re.findall(r'<h1[^>]*>\s*(.*?)\s*</h1>', page, re.S) or [''])[0])).strip()
    raw = (re.findall(r'"defaultCategory": "((?:[^"\\]|\\.)*)"', page) or [''])[0]
    cat = json.loads('"%s"' % raw)
    return dict(code=code, avail=unesc(avail), price=round(float(price)) if price else None, name=name, category=cat)


def shop_listing(page):
    """Produkty z výpisu kategorie w-trailers: {code: {name, url, price, avail}}."""
    out = {}
    for t in page.split('<div class="p" data-micro="product"')[1:]:
        code = (re.findall(r'data-micro="sku">([^<]+)<', t) or [''])[0].strip()
        if not code:
            continue
        name = unesc((re.findall(r'data-micro="name"[^>]*>\s*([^<]*?)\s*<', t) or [''])[0])
        url = (re.findall(r'<a href="(/[^"]+/)" class="name"', t) or [''])[0]
        price = (re.findall(r'data-micro-price="([\d.]+)"', t) or [''])[0]
        avail = unesc((re.findall(r'<div class="availability">\s*<span[^>]*>\s*([^<]*?)\s*<', t) or [''])[0])
        out[code] = dict(name=name, url=SHOP + url, price=round(float(price)) if price else None, avail=avail)
    return out
