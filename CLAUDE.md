# w-trailers-sync – noční běh

Automatická synchronizace e-shopu **w-trailers.cz** (Shoptet, kategorie *Náhradní díly* a podkategorie)
s dodavatelem VAPP (vapp.cz). Majitel: Dzejby. Komunikace česky, stručně.

## Pevná pravidla
- Na produkty z jiných feedů (Ahprofi, Alsap, vyzbroj-vystroj) se nikdy nesahá. Feedy obsahují jen produkty z VAPP.
- V textech ani na fotkách nesmí být poznat VAPP (výjimka: výrobky VAPP – viz docs/postup-zpracovani-produktu.md bod 5).
- Do Shoptetu se nikdy nepřihlašuj, hesla nezadávej. Vše jde přes XML feedy, které si Shoptet stahuje sám.
- Dostupnost: VAPP skladem → „Skladem“ (viditelný). VAPP nemá skladem → produkt se ve feedu **skryje** (VISIBILITY hidden,
  pokyn majitele 9. 12. – „Na dotaz“ se na web nepropisovalo); po naskladnění u VAPP se sám znovu zobrazí.
  Skryté produkty nejsou ve výpisu e-shopu, proto se vedou ve state/hidden.json.
- Nové produkty zakládej jen ty, které má VAPP skladem **nad 10 ks** (ne doprodej / „posledních“).
- Cena = cena VAPP s DPH. Změna nad ±20 % se neprovede sama (čeká na schválení v state/approved_prices.json).
- Produkt, který na VAPP chybí 3 noci po sobě, se ve feedu skryje a v reportu označí ke smazání.

## Postup každé noci
1. `git pull` (repo je zdroj pravdy pro stav i fotky).
2. `cd sync && nohup python3 check.py > ../work/check.log 2>&1 &` – trvá cca 30 min (šetrné tempo vůči VAPP).
   Čekej, dokud v logu není `hotovo:`. Pokud skončí chybou, zkus jednou znovu; pak to uveď v reportu a skonči.
3. `python3 build_feed.py` → feed/stock.xml (ceny, dostupnost, viditelnost existujících produktů).
4. Nové produkty – zpracuj **všechny** kandidáty ze state/candidates.json, a to po dávkách po 20:
   `python3 new_products.py prepare 20` → work/new/<kód>/source.json + images/<kód>/*.jpg, pak pro každý z nich
   napiš content (viz níže), `git add -A && git commit -m "Nové produkty – dávka" && git push` a pokračuj další dávkou,
   dokud `prepare` nic nepřipraví. Díky průběžným commitům další běh naváže, kdyby se tento přerušil.
   Pro každý připravený produkt:
   - Prohlédni si fotky (jedna koláž všech fotek produktu stačí). Když je na fotce zbytek vodoznaku, nápis
     VAPP nebo je fotka zjevně špatně (useknutý produkt, prázdná), nastav `"status": "review"` a do `notes` napiš proč.
   - Napiš `content/<kód>.json` (vzor: content/100932.json) přesně podle docs/postup-zpracovani-produktu.md:
     přepsaný HTML popis (pokaždé jiná struktura a délka, bez VAPP; u pneu a kol odstavec o zpětném odběru),
     parametry s názvy jednotnými v kategorii (state/category_params.json), bez obj. čísla a EANu v parametrech,
     EAN jen platný 13místný (ne falešný obj.č.+„1234567“, ne interní „200…“), kód výrobce jen skutečný,
     hmotnost jen známá a nenulová, značka W trailers (výrobky VAPP: značka VAPP, parametr Výrobce = VAPP, bez EAN).
   - Kategorii vyber z `shop_categories` v source.json (u svítilen, blatníků, spojek, pneu… podle názvu produktu).
     `category_path` musí být PŘESNĚ jedna z cest ve state/shop_tree.json (začíná „Náhradní díly pro přívěsy > …“).
     Shoptet páruje kategorie podle názvu – jiný název (např. starý „Náhradní díly > …“) založí duplicitní kategorii.
   - `"prepared"`: dnešní datum, `"status": "ready"` (nebo `review`).
   - Když produkt nedává smysl (díl jiné kategorie, duplikát, chybná data), dej jeho kód do state/rejected.json a vynech ho.
5. `python3 build_new_feed.py` → feed/new.xml. Dokud je v state/pilot.json `"enabled": true`, jde do feedu jen pilotní
   produkt a ostatní hotové produkty čekají (v reportu je to uvedeno). Pilotní režim vypíná jen majitel.
6. Do state/changes.json doplň klíč `"published"`: seznam kódů ze dneška se statusem ready (pro historii), pak
   `python3 build_feed.py` znovu (uloží historii) a `python3 report.py` → work/report.html.
7. Publikuj work/report.html jako artefakt na stejnou adresu (URL je v state/report_url.txt; pokud soubor chybí,
   publikuj nový artefakt s titulkem „Synchronizace W trailers“ a URL ulož).
8. `git add -A && git commit -m "Noční synchronizace <datum>" && git push` (feedy a fotky musí být na GitHubu,
   Shoptet si je stahuje z raw.githubusercontent.com).

## Kategorie
- Správná větev e-shopu je **Náhradní díly pro přívěsy** (/nahradni-dily-2/). Duplicitní větev „Náhradní díly“
  (vzniklá importem v 12/2026) je 15. 12. 2026 smazaná, všech 244 produktů z ní je přesunutých do správných podkategorií.
- build_new_feed.py starou cestu „Náhradní díly > …“ a „Blaníky“ sám opraví a produkt s kategorií, která není
  ve state/shop_tree.json, do feedu nepustí (vypíše ho jako VYNECHÁNO) – takový produkt oprav a uveď v reportu.

## Soubory
- sync/common.py – stahování a parsování obou webů
- sync/check.py – kontrola e-shop vs. VAPP, kandidáti na nové produkty
- sync/build_feed.py – feed/stock.xml (aktualizační import, jen existující produkty)
- sync/new_products.py – data a fotky nových produktů
- sync/build_new_feed.py – feed/new.xml (import jen nových produktů)
- sync/report.py – přehledová stránka
- photos/wm.py – odstranění vodoznaku, photos/finish.py – finální úprava fotky (plátno, variace, stín, logo 12 %)
- state/ – vapp_map.json (URL produktů na VAPP, ruční výjimky, změněné kódy), category_map.json (kategorie VAPP → e-shop),
  approved_prices.json, rejected.json, hidden.json (skryté – VAPP nemá skladem), history/
