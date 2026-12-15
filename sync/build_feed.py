"""Z výsledku check.py sestaví feed pro aktualizační import Shoptetu a zapíše historii.

feed/stock.xml – všechny produkty z VAPP v kategorii Náhradní díly:
  CODE, PRICE_VAT, AVAILABILITY_IN_STOCK, VISIBILITY
  Produkt, který VAPP nemá skladem, se skryje (VISIBILITY hidden); po naskladnění se zase zobrazí.
  Produkty z jiných feedů (Ahprofi, Alsap, …) ve feedu nejsou, takže se jich import nedotkne.
"""
import json, os
from xml.sax.saxutils import escape
from common import HIDDEN, ROOT, load, save

AVAIL_OUT = 'Na dotaz'   # skrytým produktům se dostupnost nastaví i tak, kdyby je někdo zobrazil ručně


def main():
    shop = load('shop.json', {})
    vapp = load('vapp.json', {})
    ch = load('changes.json', {})
    approved = load('approved_prices.json', {})   # ručně schválené ceny nad limit: {kód: cena}
    vmap = load('vapp_map.json', {'manual': []})

    guarded = {r['code'] for r in ch.get('price_guarded', [])}
    removed = {r['code'] for r in ch.get('removed', [])}
    new_av = {r['code']: r['new'] for r in ch.get('availability', [])}

    items = []
    for c in sorted(shop):
        if c in vmap['manual'] or c not in vapp:
            continue
        s, v = shop[c], vapp[c]
        price = s['price']
        if v.get('price'):
            if c not in guarded:
                price = v['price']
            elif str(approved.get(c)) == str(v['price']):
                price = v['price']
        avail = new_av.get(c, s['avail'] or 'Skladem')
        vis = 'hidden' if c in removed or avail == HIDDEN else 'visible'
        if avail == HIDDEN:
            avail = AVAIL_OUT
        cat = ''
        cf = os.path.join(ROOT, 'content', c + '.json')
        fixed = ''
        if os.path.exists(cf):   # produkty založené automatem: vždy jejich přesná kategorie (i skryté)
            fixed = json.load(open(cf, encoding='utf-8'))['category_path']
        elif s.get('category', '').startswith('Náhradní díly >'):   # duplicitní větev → přesun do správné
            fixed = 'Náhradní díly pro přívěsy > ' + s['category'][len('Náhradní díly > '):]
        if fixed:
            if fixed.startswith('Náhradní díly >'):
                fixed = 'Náhradní díly pro přívěsy > ' + fixed[len('Náhradní díly > '):]
            fixed = fixed.replace(' > Blaníky', ' > Blatníky')
            cat = (f'    <CATEGORIES>\n      <CATEGORY>{escape(fixed)}</CATEGORY>\n'
                   f'      <DEFAULT_CATEGORY>{escape(fixed)}</DEFAULT_CATEGORY>\n    </CATEGORIES>\n')
        items.append(f'  <SHOPITEM>\n    <NAME>{escape(s["name"])}</NAME>\n{cat}    <VISIBILITY>{vis}</VISIBILITY>\n'
                     f'    <CODE>{escape(c)}</CODE>\n    <PRICE_VAT>{price}</PRICE_VAT>\n'
                     f'    <AVAILABILITY_IN_STOCK>{escape(avail)}</AVAILABILITY_IN_STOCK>\n  </SHOPITEM>\n')
    os.makedirs(os.path.join(ROOT, 'feed'), exist_ok=True)
    with open(os.path.join(ROOT, 'feed', 'stock.xml'), 'w', encoding='utf-8') as f:
        f.write('<?xml version="1.0" encoding="UTF-8"?>\n<SHOP>\n' + ''.join(items) + '</SHOP>\n')
    save(os.path.join('history', ch.get('date', 'unknown') + '.json'), ch)
    print('feed/stock.xml:', len(items), 'produktů')


if __name__ == '__main__':
    main()
