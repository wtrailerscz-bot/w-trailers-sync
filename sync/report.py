"""Vygeneruje přehledovou stránku work/report.html (publikuje se jako artefakt po každém běhu)."""
import base64, datetime, glob, html, io, json, os
from PIL import Image
from common import ROOT, load

E = lambda s: html.escape(str(s if s is not None else ''))


def thumb(path, w=180):
    try:
        im = Image.open(os.path.join(ROOT, path)).convert('RGB')
        im.thumbnail((w, w))
        b = io.BytesIO()
        im.save(b, 'JPEG', quality=72)
        return 'data:image/jpeg;base64,' + base64.b64encode(b.getvalue()).decode()
    except Exception:
        return ''


def table(rows, head, cls=''):
    if not rows:
        return '<p class="empty">Nic.</p>'
    h = ''.join(f'<th>{E(x)}</th>' for x in head)
    b = ''.join('<tr>' + ''.join(f'<td data-l="{E(head[i])}">{c}</td>' for i, c in enumerate(r)) + '</tr>' for r in rows)
    return f'<div class="scroll"><table class="stack {cls}"><thead><tr>{h}</tr></thead><tbody>{b}</tbody></table></div>'


def main():
    ch = load('changes.json', {})
    shop = load('shop.json', {})
    hist = []
    for f in sorted(glob.glob(os.path.join(ROOT, 'state', 'history', '*.json')))[-30:]:
        h = json.load(open(f, encoding='utf-8'))
        hist.append(dict(date=h.get('date'), price=len(h.get('price', [])), avail=len(h.get('availability', [])),
                         new=len(h.get('published', [])), removed=len(h.get('removed', []))))
    new = []
    for f in sorted(glob.glob(os.path.join(ROOT, 'content', '*.json'))):
        p = json.load(open(f, encoding='utf-8'))
        if p.get('prepared') == ch.get('date') or p.get('status') == 'review':
            new.append(p)
    price, guarded, av = ch.get('price', []), ch.get('price_guarded', []), ch.get('availability', [])
    removed, missing, low = ch.get('removed', []), ch.get('missing', []), ch.get('low', [])
    up = sum(1 for r in price if r['new'] > r['old'])
    date = ch.get('date', '')
    d = datetime.date.fromisoformat(date).strftime('%-d. %-m. %Y') if date else ''
    nhide = sum(1 for r in av if r['new'] == 'Skryto')
    nshow = len(av) - nhide
    finding = f'{len(price)} změn cen, {nhide} skryto, {nshow} znovu zobrazeno, {sum(1 for p in new if p.get("status") == "ready")} nových produktů'
    figs = [(len(shop), 'produktů v Náhradních dílech'), (len(price), f'změn cen ({up}× dráž)'),
            (nhide, 'skryto (není skladem)'), (nshow, 'znovu zobrazeno'), (sum(1 for p in new if p.get('status') == 'ready'), 'nových produktů'),
            (len(guarded), 'cen čeká na schválení'), (len(removed), 'stažených z VAPP')]
    pilot = load('pilot.json', {'enabled': False, 'codes': []})
    if pilot.get('enabled'):
        finding += f' (pilotní režim: do feedu jde jen {", ".join(pilot.get("codes", []))}, ostatní hotové čekají)'
    cards = ''
    for p in new:
        imgs = ''.join(f'<img src="{thumb(i)}" alt="">' for i in p.get('images', [])[:4])
        if p.get('status') == 'review':
            badge = '<span class="badge warn">ke kontrole</span>'
        elif pilot.get('enabled') and p['code'] not in pilot.get('codes', []):
            badge = '<span class="badge">čeká – pilotní režim</span>'
        else:
            badge = '<span class="badge">založí se</span>'
        cards += (f'<article class="card"><div class="imgs">{imgs}</div><h3>{E(p["name"])}</h3>'
                  f'<p class="meta">{E(p["code"])} · {E(p["category_path"].replace("Náhradní díly > ", ""))} · <b>{E(p["price"])} Kč</b></p>'
                  f'{badge}{"<p class=note>" + E(p.get("notes")) + "</p>" if p.get("notes") else ""}</article>')
    mx = max([h['price'] + h['avail'] + h['new'] + h['removed'] for h in hist] + [1])
    bars = ''.join(
        f'<div class="hb" title="{E(h["date"])}"><div class="seg s1" style="height:{h["price"] / mx * 100:.1f}%"></div>'
        f'<div class="seg s2" style="height:{h["avail"] / mx * 100:.1f}%"></div>'
        f'<div class="seg s3" style="height:{h["new"] / mx * 100:.1f}%"></div><span>{E(h["date"][8:10])}.{E(h["date"][5:7])}</span></div>'
        for h in hist)
    pr = lambda r: f'{r["old"]:,} → <b>{r["new"]:,}</b>'.replace(',', ' ')
    pct = lambda r: f'<span class="{"up" if r["pct"] > 0 else "down"}">{"+" if r["pct"] > 0 else ""}{r["pct"]} %</span>'
    page = TEMPLATE.format(
        date=E(d), finding=E(finding),
        figs=''.join(f'<div class="fig1"><b>{n}</b><span>{E(t)}</span></div>' for n, t in figs),
        cards=cards or '<p class="empty">Dnes nepřibyl žádný nový produkt.</p>',
        price=table([[E(r['code']), E(r['name']), pr(r), pct(r)] for r in sorted(price, key=lambda r: -abs(r['pct']))],
                    ['Kód', 'Produkt', 'Cena Kč', 'Změna']),
        guarded=table([[E(r['code']), E(r['name']), pr(r), pct(r)] for r in guarded], ['Kód', 'Produkt', 'Cena Kč', 'Změna']),
        avail=table([[E(r['code']), E(r['name']), f'{E(r["old"])} → <b>{E(r["new"])}</b>', E(r['vapp'])] for r in av],
                    ['Kód', 'Produkt', 'Na e-shopu', 'Stav u dodavatele']),
        removed=table([[E(r['code']), E(r['name']), 'skryto, ke smazání'] for r in removed] +
                      [[E(r['code']), E(r['name']), f'chybí {r["runs"]}. noc – zatím beze změny'] for r in missing],
                      ['Kód', 'Produkt', 'Stav']),
        low=table([[E(r['code']), E(r['name']), E(r['vapp'])] for r in low], ['Kód', 'Produkt', 'U dodavatele']),
        nlow=len(low), bars=bars or '<p class="empty">Historie se teprve plní.</p>')
    os.makedirs(os.path.join(ROOT, 'work'), exist_ok=True)
    open(os.path.join(ROOT, 'work', 'report.html'), 'w', encoding='utf-8').write(page)
    print('work/report.html hotovo')


TEMPLATE = '''<title>Synchronizace W trailers</title>
<meta name="claude:viewport-fit-sides" content="cover">
<link rel="preconnect" href="https://fonts.googleapis.com"><link href="https://fonts.googleapis.com/css2?family=Inter+Tight:wght@600;700&family=Inter:wght@400;500;600&display=swap" rel="stylesheet">
<style>
/* VOICE work – noční provozní hlášení e-shopu
   IDEA dispečerská tabule: co se přes noc změnilo, co čeká na mě
   PICTURE řada velkých čísel + karty nových produktů s fotkami, pod tím 30denní sloupcový graf změn
   COLOUR tmavě zelená #00463c hlavička, bílá, limetková #e6f5c8, korálová #ff6f59 pro pozor
   TYPE Inter Tight 700 + Inter
   LAYOUT laptop: hlavička s čísly přes celou šířku, karty v mřížce, tabulky; telefon: vše pod sebou */
:root{{color-scheme:light dark;--bg:light-dark(#ffffff,#0b1512);--ink:light-dark(#10201c,#e8f1ee);--mut:light-dark(#5b6b66,#9db0aa);--line:light-dark(#dfe7e4,#22332e);--head:#00463c;--lime:#e6f5c8;--coral:#ff6f59;--card:light-dark(#f4f8f6,#13211d)}}
:root[data-theme=light]{{color-scheme:light}}:root[data-theme=dark]{{color-scheme:dark}}
*{{box-sizing:border-box;min-width:0}}
body{{background:var(--bg);color:var(--ink);font:16px/1.55 Inter,system-ui,sans-serif;overflow-x:clip;margin:0}}
.band{{padding-block:clamp(24px,4vw,48px);padding-left:max(5vw,16px,env(safe-area-inset-left,0px));padding-right:max(5vw,16px,env(safe-area-inset-right,0px))}}
.wrap{{max-width:1240px;margin:0 auto}}
header.band{{background:var(--head);color:#fff;margin-top:calc(-1*env(safe-area-inset-top,0px));padding-top:calc(env(safe-area-inset-top,0px) + 2.5rem)}}
h1{{font:700 clamp(30px,4.4vw,48px)/1.05 "Inter Tight",sans-serif;letter-spacing:-.02em;margin:0 0 6px}}
header p{{margin:0;color:var(--lime);font-size:17px}}
.figs{{display:grid;grid-template-columns:repeat(auto-fit,minmax(9em,1fr));gap:1px;background:rgba(255,255,255,.18);margin-top:28px;border:1px solid rgba(255,255,255,.18)}}
.fig1{{background:var(--head);padding:14px 16px}}
.fig1 b{{display:block;font:700 clamp(28px,3.4vw,40px)/1 "Inter Tight",sans-serif;font-variant-numeric:tabular-nums}}
.fig1 span{{font-size:13px;color:#cfe3db}}
h2{{font:700 26px/1.15 "Inter Tight",sans-serif;letter-spacing:-.01em;margin:0 0 14px}}
.grid{{display:grid;grid-template-columns:repeat(auto-fill,minmax(min(100%,300px),1fr));gap:16px}}
.card{{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:12px}}
.imgs{{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:4px;margin-bottom:10px}}
.imgs img{{width:100%;aspect-ratio:1;object-fit:cover;border-radius:6px;background:#fff}}
.imgs img:first-child{{grid-column:span 2;grid-row:span 2}}
.card h3{{font:600 16px/1.3 Inter,sans-serif;margin:0 0 4px}}
.meta{{color:var(--mut);font-size:14px;margin:0 0 8px}}
.badge{{display:inline-block;font-size:13px;padding:2px 8px;border-radius:99px;background:var(--lime);color:#173d2e}}
.badge.warn{{background:var(--coral);color:#fff}}
.note{{font-size:14px;margin:8px 0 0}}
.two{{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,460px),1fr));gap:32px}}
.scroll{{overflow-x:auto}}
table{{width:100%;border-collapse:collapse;font-size:14px}}
th{{text-align:left;font-weight:600;color:var(--mut);border-bottom:1px solid var(--line);padding:6px 8px}}
td{{border-bottom:1px solid var(--line);padding:7px 8px;vertical-align:top}}
td:nth-child(3),td:nth-child(4){{white-space:nowrap;font-variant-numeric:tabular-nums}}
.up{{color:#c2412d}}.down{{color:#16804f}}
.empty{{color:var(--mut)}}
.hist{{display:flex;align-items:flex-end;gap:4px;height:160px;border-bottom:1px solid var(--line);padding-bottom:20px}}
.hb{{flex:1;position:relative;height:100%;display:flex;flex-direction:column-reverse}}
.hb span{{position:absolute;bottom:-20px;left:0;right:0;text-align:center;font-size:11px;color:var(--mut)}}
.seg{{width:100%}}.s1{{background:#00463c}}.s2{{background:#7fb69a}}.s3{{background:var(--coral)}}
.legend{{display:flex;gap:16px;flex-wrap:wrap;font-size:13px;color:var(--mut);margin-top:26px}}
.legend i{{display:inline-block;width:10px;height:10px;margin-right:6px;border-radius:2px}}
details summary{{cursor:pointer;font:700 20px "Inter Tight",sans-serif}}
@media(max-width:600px){{table{{font-size:13px}}.stack thead{{display:none}}.stack tr{{display:grid;padding-block:8px;border-bottom:1px solid var(--line)}}.stack td{{display:flex;justify-content:space-between;gap:12px;border:0;padding:2px 0;white-space:normal}}.stack td::before{{content:attr(data-l);color:var(--mut)}}}}
</style>
<header class="band"><div class="wrap"><h1>Noc {date}: {finding}</h1><p>Automatická kontrola náhradních dílů proti dodavateli a feed pro Shoptet</p><div class="figs">{figs}</div></div></header>
<section class="band"><div class="wrap"><h2>Nové produkty</h2><div class="grid">{cards}</div></div></section>
<section class="band"><div class="wrap two"><div><h2>Změny cen</h2>{price}</div><div><h2>Skryté a znovu zobrazené (podle skladu dodavatele)</h2>{avail}</div></div></section>
<section class="band"><div class="wrap two"><div><h2>Čeká na tvé schválení (změna nad 20 %)</h2>{guarded}</div><div><h2>Staženo u dodavatele</h2>{removed}</div></div></section>
<section class="band"><div class="wrap"><h2>Posledních 30 nocí</h2><div class="hist">{bars}</div><div class="legend"><span><i style="background:#00463c"></i>změny cen</span><span><i style="background:#7fb69a"></i>skryto / znovu zobrazeno</span><span><i style="background:#ff6f59"></i>nové produkty</span></div></div></section>
<section class="band"><div class="wrap"><details><summary>Nízký stav nebo doprodej u dodavatele ({nlow})</summary>{low}</details></div></section>
'''

if __name__ == '__main__':
    main()
