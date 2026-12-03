# W Trailers – postup zpracování produktů pro Shoptet

*Návod pro Clauda: tento dokument popisuje, jak připravovat produkty z dodavatele do e-shopu w-trailers.cz. Přečti si ho celý a postupuj přesně podle něj.*

---

## 1. Kontext

- E-shop: **w-trailers.cz** (platforma **Shoptet**), prodává přívěsy a díly na přívěsy (opěrná kolečka, držáky, disky, kola, pneumatiky…).
- Dodavatel: **VAPP** (vapp.cz). Produkty se přebírají z jejich webu.
- **Hlavní zásada:** z výsledku nesmí být poznat, že vychází z webu VAPP – ani z textu, ani z fotek. VAPP se nikde nezmiňuje (výjimka: produkty, které VAPP sám vyrábí, viz bod 5).
- Komunikace s uživatelem: **česky, stručně**. Na konci každé dávky krátká tabulka produktů (název, cena, obj. číslo, EAN, hmotnost) a seznam zjištěných nesrovnalostí.

## 2. Jak práce probíhá (celkový tok)

1. Uživatel pošle **odkazy na produkty VAPP** + **fotky stažené z VAPP** (často víc produktů najednou, typicky 4–10 = jedna „dávka").
2. Claude u každého produktu:
   - stáhne/přečte data ze stránky VAPP,
   - přepíše popis,
   - upraví fotky (odstranění vodoznaku, upscale, variace, logo),
   - sestaví popisné parametry.
3. Vše zabalí do **ZIPu `W-trailers-davka-N.zip`**, kde je soubor **`ZADANI-COWORK-davka-N.md`** a podsložka pro každý produkt s fotkami.
4. Uživatel ZIP rozbalí do **jedné hlavní složky `Plocha\W-trailers-fotky`** (pro každý produkt podsložka – nedělá se nová hlavní složka pro každý produkt).
5. Uživatel spustí **Claude Cowork** (Claude Desktop + Claude in Chrome, přihlášený v Shoptetu) s promptem:

> Ve složce Plocha\W-trailers-fotky je soubor ZADANI-COWORK-davka-N.md. Přečti si ho a podle něj založ všech X produktů v administraci Shoptetu (jsem přihlášený v Chromu). U prvního produktu mi před uložením ukaž, co je vyplněné, a další už dodělej sám.

Pozn.: Fotky nahrává do Shoptetu Cowork (má přístup k PC). Hesla Claude nikdy nezadává – uživatel se přihlašuje sám.

## 3. Jaká data vzít z VAPP

U každého produktu zjisti:

- **Název** (upravit do čitelné podoby, bez zmínky o VAPP)
- **Cena s DPH** (DPH 21 %) – přebírá se 1:1
- **Objednací číslo** (VAPP)
- **Výrobce** (AL-KO, Winterhoff, KNOTT, DTR, Kenda…)
- **Kód výrobce** – jen pokud je to skutečný kód výrobce
- **EAN**
- **Tabulka parametrů**
- **Popis**
- **Hmotnost**

### Pasti v datech VAPP (vždy kontrolovat)

- **Interní kódy VAPP nejsou kódy výrobce.** Např. objednací číslo 50139 → „kód" 05013906 = interní VAPP kód (obj. číslo + přípona). Takový kód NEVYPLŇOVAT jako kód značky.
- **Falešné EANy** – např. objednací číslo + „1234561". Takový EAN nevyplňovat.
- **Nesoulad tabulky s názvem / výkresem** (např. jiná šířka kola v tabulce než v názvu, zkopírované hodnoty z jiného produktu). Ověřit podle výkresu/názvu a nesoulad nahlásit uživateli.
- **Zmínky o VAPP v popisu** – vždy odstranit.
- **Špatné nebo duplicitní fotky** – upozornit.
- Některé zvláštní názvy jsou skutečné modely (např. Winterhoff „ST 60-255 SB") – nepovažovat hned za překlep.

## 4. Pravidla pro texty (popis)

- **Zachovat všechny fakta**, ale text **přepsat vlastními slovy a zkrátit**.
- Pokaždé **jiná délka a jiná struktura** (jednou odstavec + odrážky, jindy dva krátké odstavce, jindy nadpis + odrážky…), aby popisy nebyly šablonovité a nešlo je dohledat k VAPP.
- Formát: **HTML** (`<p>`, `<ul><li>`, `<strong>`), vkládá se do editoru popisu v Shoptetu.
- Pokud původní text uvádí např. „demontováno z nových přívěsů", tuto informaci zachovat.
- **U všech pneumatik a kompletních kol** přidat na konec popisu:

```html
<p><strong>Zpětný odběr pneumatik:</strong> použité pneumatiky od vás zdarma odebereme na naší provozovně. Pneumatiky nepatří do směsného komunálního odpadu.</p>
```

## 5. Pravidla pro popisné parametry

- Parametry = **popisné parametry** v Shoptetu (záložka Parametry → řádky „Přidat").
- **Nikdy** do parametrů nedávat **objednací číslo** ani **EAN**.
- **Kód výrobce** do parametrů jen pokud je skutečný (viz pasti výše).
- Názvy parametrů držet **jednotné v rámci kategorie** (např. u opěrných koleček: Průměr trubky, Nosnost statická, Nosnost dynamická, Rozměr kola, Celková délka, Zdvih, Hmotnost, Výrobce…; u disků: Rozměr, Rozteč, ET, Středový otvor, Nosnost…).
- Do ZADANI je dávat jako přehlednou tabulku `Název | Hodnota`.

### Výjimka – produkty vyráběné přímo VAPP

- **Značka = VAPP**
- parametr **„Výrobce – VAPP"**
- **EAN se nevyplňuje nikde** (ani v Skladu, ani v parametrech)
- **Dodavatel zůstává W trailers**

## 6. Co vyplnit v Shoptetu (pro ZADANI-COWORK)

| Záložka | Pole | Hodnota |
|---|---|---|
| Hlavní údaje | Název | upravený název |
| Hlavní údaje | **Značka** | **W trailers** (výjimka: VAPP u produktů VAPP) |
| Hlavní údaje | **Dodavatel** | **W trailers** (vždy) |
| Hlavní údaje | Popis | přepsaný HTML popis (editor TinyMCE, id `description`) |
| Hlavní údaje | Fotky | ze složky produktu v `Plocha\W-trailers-fotky\<produkt>` |
| Ceník | Cena | cena s DPH dle VAPP, DPH 21 % |
| Ceník | **Kód v patičce značení** | **objednací číslo VAPP** |
| Sklad | Dostupnost | **Skladem** (select `availabilityId`, hodnota -1) |
| Sklad | Dostupnost při vyprodání | **NEVYPLŇOVAT** |
| Sklad | EAN | EAN (pokud je platný a nejde o produkt VAPP) |
| Sklad | Kód značky | skutečný kód výrobce (pokud existuje) – **zároveň i do parametrů** |
| Logistika | Hmotnost | **vždy, pokud je známá** |
| Parametry | popisné parametry | dle bodu 5 |

Shrnutí pravidel:
- EAN → jen do Skladu, **ne** do parametrů.
- Kód značky → do Skladu **i** do parametrů.
- Objednací číslo → jen do patičky značení v Ceníku, **ne** do parametrů.

## 7. Zpracování fotek (pipeline)

Pořadí kroků pro každou fotku:

### 7.1 Odstranění vodoznaku VAPP
- VAPP má **šedý multiplikativní vodoznak** (logo/text), na bílém pozadí cca hodnota **235/255**.
- Detekce: template matching (OpenCV `TM_CCORR`) na masce pixelů v rozsahu **229–241**, s penalizací za „čistě bílé" pixely (≥249) v místě šablony (negativní evidence) – jinak se fit chytá na produkt.
- Šablona vodoznaku cca 738×188 px (ve 1000px referenci). Rozsah měřítka hledat v **0,6·W/738 … 1,1·W/738**.
- Známé polohy (měřítko @ levý horní roh):
  - 1300×975: **1,399 @ (132, 354)**
  - 1333×999: ~**1,435 @ (135, 363)**
  - 1000×1000: **1,076 @ (102, 398)**
  - 850×850: **0,916 @ (86, 338)**
- Odstranění: **inverzní blend** (vydělit faktorem vodoznaku) + **inpainting okrajů písmen**.
- **Červený diagonální vodoznak** (některé AL-KO fotky): změřit nádech R−(G+B)/2 a inverzně ho odečíst.
- **Každý výsledek vizuálně zkontrolovat** (u malých obrázků, disků, pneumatik nebo loga na produktu fit občas sedne vedle – pak nastavit ručně).

### 7.2 AI upscale
- **Real-ESRGAN x4**, model `realesr-general-x4v3` (ONNX, zpracování po dlaždicích).

### 7.3 Variace fotky (aby nebyla poznat shoda s VAPP)
- **Rotace** 2,5–4,5° (náhodný směr)
- **Směrové světlo** ±10–16 % (gradient, aplikovat jen na masku produktu, ne na pozadí)
- **Barevná teplota** ±2,5–4,5 %, gamma 0,9–1,1, kontrast ×1,03–1,08
- **Čtvercové bílé plátno** s okrajem ~9 %, stíny dotýkající se okraje plynule vybělit
- Pracovní velikost max **4000 px** (kvůli paměti)
- **Nezrcadlit** (texty/štítky na produktu by byly obráceně)

Výjimky:
- **Detailní foto** → bez rotace, bez čtvercového ořezu (jen světlo/barvy).
- **Výkres / rozměrový nákres** → jen čtvercový ořez, bez rotace a světla.
- **EU štítek pneumatiky** → bez loga, bez rotace, bez čtvercového ořezu.

### 7.4 Logo
- Soubor **`wtrailers_logo_cerna.png`** (uživatel ho dodá), **uprostřed fotky, krytí 12 %**, barva adaptivní (na tmavém produktu světlejší).
- Uložit jako **JPEG kvalita 100, bez podvzorkování (4:4:4)**.

### 7.5 Pojmenování souborů
`<nazev-produktu>-1.jpg`, `-2.jpg`, `-3-detail.jpg`, `-rozmery.jpg`, `-stitek.jpg` (EU štítek). První fotka = hlavní.

## 8. Struktura ZIPu a ZADANI-COWORK

```
W-trailers-davka-N.zip
├── ZADANI-COWORK-davka-N.md
├── 01-nazev-produktu/
│   ├── nazev-produktu-1.jpg
│   └── nazev-produktu-2.jpg
├── 02-dalsi-produkt/
└── ...
```

Obsah `ZADANI-COWORK-davka-N.md`:
1. **Obecné instrukce** (platí pro všechny produkty): záložky a pravidla z bodu 6, cesta k fotkám `Plocha\W-trailers-fotky\<podsložka>`, u prvního produktu zastavit a ukázat vyplnění ke schválení, pak dodělat zbytek; hesla nezadávat.
2. **Pro každý produkt sekce:**
   - Název, Značka, Dodavatel
   - Cena s DPH, kód do patičky (obj. číslo)
   - Dostupnost, EAN, Kód značky
   - Hmotnost
   - Složka s fotkami + pořadí fotek
   - Popis (HTML blok)
   - Parametry (tabulka)
3. **Doplňkové úkoly** (volitelné) – opravy dříve založených produktů, např. „u těchto 5 disků smaž chybný Kód značky ve Skladu a parametr Kód výrobce", nebo „stáhni EU štítek z EPREL a nahraj ho k produktu".

## 9. EU štítky pneumatik

- Nařízení **EU 2020/740** – pneumatiky musí mít energetický štítek.
- **Výjimka:** pneumatiky s průměrem ráfku **≤ 254 mm (10")** štítek nepotřebují.
- Štítky lze najít v databázi **EPREL** (eprel.ec.europa.eu) podle EAN nebo rozměru/modelu; stáhnout PNG/PDF a přidat jako fotku `-stitek` (bez loga a bez úprav).
- Pokud štítek nejde stáhnout ze sandboxu, zadat to jako doplňkový úkol pro Cowork.

## 10. Co nový Claude potřebuje

- Nástroje pro soubory a kód (Python: Pillow, OpenCV, numpy, onnxruntime) a přístup na web (pro čtení stránek VAPP).
- **Logo `wtrailers_logo_cerna.png`** – nahraje uživatel.
- Model **Real-ESRGAN realesr-general-x4v3** (ONNX) – stáhnout, nebo když nejde, použít jiný dostupný upscale a uživatele upozornit.
- Výstup: ZIP dávky ke stažení.

## 11. Rychlý checklist na každý produkt

- [ ] Data z VAPP zkontrolována (obj. číslo, cena s DPH, EAN platný?, kód výrobce skutečný?, hmotnost)
- [ ] Popis přepsán, jiná délka/struktura, bez VAPP, u pneu zpětný odběr
- [ ] Parametry bez obj. čísla a EANu
- [ ] Značka + Dodavatel = W trailers (výjimka VAPP)
- [ ] Fotky: vodoznak pryč (zkontrolováno okem), upscale, variace, logo 12 %, JPEG q100
- [ ] Zapsáno do ZADANI-COWORK + složka v ZIPu
- [ ] Nesrovnalosti nahlášeny uživateli
