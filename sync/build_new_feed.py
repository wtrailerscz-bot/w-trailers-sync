"""Sestaví feed/new.xml z hotových produktů v content/<kód>.json (import „jen nové produkty“).

Produkt zůstává ve feedu 14 dní od přípravy (Shoptet je založí při prvním importu, další importy
je díky volbě „jen nové“ ignorují). Pak se z feedu vypustí.
"""
import datetime, glob, json, os
from xml.sax.saxutils import escape
from common import ROOT, load

OLD_ROOT = 'Náhradní díly > '
NEW_ROOT = 'Náhradní díly pro přívěsy > '


def fix_path(path):
    """Stará jména kategorií → současná (Shoptet páruje podle názvu, jiný název založí duplicitní kategorii)."""
    if path.startswith(OLD_ROOT):
        path = NEW_ROOT + path[len(OLD_ROOT):]
    return path.replace(' > Blaníky', ' > Blatníky')

RAW = 'https://raw.githubusercontent.com/wtrailerscz-bot/w-trailers-sync/main/'
KEEP_DAYS = 30


def item(p):
    """Pořadí prvků odpovídá exportu Shoptetu (validátor ho kontroluje)."""
    x = ['  <SHOPITEM>', f'    <NAME>{escape(p["name"])}</NAME>',
         f'    <DESCRIPTION><![CDATA[{p["description_html"]}]]></DESCRIPTION>',
         f'    <MANUFACTURER>{escape(p.get("brand") or "W trailers")}</MANUFACTURER>',
         '    <SUPPLIER>W trailers</SUPPLIER>',
         '    <CATEGORIES>',
         f'      <CATEGORY>{escape(p["category_path"])}</CATEGORY>',
         f'      <DEFAULT_CATEGORY>{escape(p["category_path"])}</DEFAULT_CATEGORY>',
         '    </CATEGORIES>', '    <IMAGES>']
    for i, f in enumerate(p['images'], 1):
        x.append(f'      <IMAGE description="{escape(p["name"], {chr(34): "&quot;"})} {i}">{RAW}{f}</IMAGE>')
    x.append('    </IMAGES>')
    if p.get('params'):
        x.append('    <TEXT_PROPERTIES>')
        for k, v in p['params']:
            x.append(f'      <TEXT_PROPERTY><NAME>{escape(k)}</NAME><VALUE>{escape(str(v))}</VALUE></TEXT_PROPERTY>')
        x.append('    </TEXT_PROPERTIES>')
    x += ['    <VISIBILITY>visible</VISIBILITY>', '    <UNIT>ks</UNIT>', f'    <CODE>{escape(p["code"])}</CODE>']
    if p.get('ean'):
        x.append(f'    <EAN>{p["ean"]}</EAN>')
    if p.get('weight_kg'):
        x.append(f'    <LOGISTIC><WEIGHT>{p["weight_kg"]}</WEIGHT></LOGISTIC>')
    x += ['    <CURRENCY>CZK</CURRENCY>', '    <VAT>21</VAT>', f'    <PRICE_VAT>{int(p["price"])}</PRICE_VAT>',
          '    <AVAILABILITY_IN_STOCK>Skladem</AVAILABILITY_IN_STOCK>']
    if p.get('manufacturer_code'):
        x.append(f'    <EXTERNAL_CODE>{escape(p["manufacturer_code"])}</EXTERNAL_CODE>')
    x.append('  </SHOPITEM>')
    return '\n'.join(x) + '\n'


def main():
    today = datetime.date.today()
    shop = load('shop.json', {})
    valid = set(load('shop_tree.json', {}).values())
    bad = []
    pilot = load('pilot.json', {'enabled': False, 'codes': []})
    items, n = [], 0
    for f in sorted(glob.glob(os.path.join(ROOT, 'content', '*.json'))):
        p = json.load(open(f, encoding='utf-8'))
        if p.get('status') != 'ready':
            continue
        age = (today - datetime.date.fromisoformat(p.get('prepared', today.isoformat()))).days
        if p['code'] in shop or age > KEEP_DAYS:
            continue
        if pilot.get('enabled') and p['code'] not in pilot.get('codes', []):
            continue   # pilotní režim: do feedu jen pilotní produkt, ostatní čekají na schválení
        p['category_path'] = fix_path(p['category_path'])
        if valid and p['category_path'] not in valid:
            bad.append(f"{p['code']}: {p['category_path']}")
            continue   # neznámá kategorie by v Shoptetu založila duplicitní větev – produkt počká na opravu
        items.append(item(p))
        n += 1
    with open(os.path.join(ROOT, 'feed', 'new.xml'), 'w', encoding='utf-8') as fo:
        fo.write('<?xml version="1.0" encoding="UTF-8"?>\n<SHOP>\n' + ''.join(items) + '</SHOP>\n')
    print('feed/new.xml:', n, 'nových produktů')
    if bad:
        print('VYNECHÁNO – kategorie není v state/shop_tree.json (oprav category_path v content/<kód>.json):')
        for b in bad:
            print('  ', b)


if __name__ == '__main__':
    main()
