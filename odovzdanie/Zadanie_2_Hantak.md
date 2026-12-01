# Kontroling

## Zadanie II

### Aproximácia nelineárnej funkcie pomocou fuzzy modelu typu Sugeno

**Autor:** Alex Hanták  
**Akademický rok:** ZS 2025/2026

<div style="page-break-after: always;"></div>

## Zadanie

Úlohou je pre zadanú nelineárnu funkciu $y = (x+2)^2$ navrhnúť fuzzy model typu Sugeno,
ktorý ju aproximuje pomocou fuzzy množín. V úlohe 1 majú pravidlá konštantný výstup
(singleton), v úlohe 2 lineárny výstup. V úlohe 3 porovnáme kvalitu modelov pri rôznom
počte a tvare funkcií príslušnosti a pri rôznych defuzzifikačných metódach a vyberieme
z nich najlepší.

Pridelená funkcia: $y = (x+2)^2$.

Funkciu aproximujeme na intervale $x \in [-4, 0]$. Interval je súmerný okolo vrcholu
paraboly v bode $x = -2$, takže výstup sa mení v rozsahu $y \in [0, 4]$.

Stredy funkcií príslušnosti $c_k$ rozložíme rovnomerne po celom intervale vrátane oboch
krajných bodov, vzdialenosť susedných stredov je $d = 4/(N-1)$, kde $N$ je počet funkcií
príslušnosti. Trojuholníková funkcia `trimf` má parametre $[c-d,\ c,\ c+d]$. Gaussovská
funkcia `gaussmf` má $\sigma = d/2{,}3548$, takže sa susedné funkcie pretínajú vo výške 0,5.
Každej funkcii príslušnosti zodpovedá práve jedno pravidlo s váhou 1.

Kvalitu modelu meriame pomocou RMSE a maximálnej absolútnej chyby voči presnej funkcii
v 201 rovnomerne rozložených bodoch intervalu.

## Úloha 1: Sugeno model s konštantným výstupom

Najprv potrebujeme vstupné údaje na aproximáciu. Pre $N = 5$ funkcií príslušnosti sú
stredy $c_k$ a hodnoty funkcie v nich uvedené v tabuľke nižšie. Vytvoríme nový FIS typu
Sugeno s jedným vstupom `x` a jedným výstupom `y` a pre vstup zvolíme 5 gaussovských
funkcií príslušnosti `mf1` až `mf5` s centrami v bodoch $c_k$ (rovnako ako vo vzorovom
riešení). Defuzzifikácia je `wtaver`.

*Tab. 1: Vstupné údaje pre aproximáciu (N = 5).*

| k | c_k | f(c_k) |
| :--- | ---: | ---: |
| 1 | −4 | 4 |
| 2 | −3 | 1 |
| 3 | −2 | 0 |
| 4 | −1 | 1 |
| 5 | 0 | 4 |

![Obr. 1: Membership Function Editor: vstup `x` s piatimi gaussovskými funkciami príslušnosti](img/z2/gui_uloha1_mf_x.png)

*Obr. 1: Membership Function Editor: vstup `x` s piatimi gaussovskými funkciami príslušnosti*

![Obr. 2: Vstupné funkcie príslušnosti `x` (úloha 1)](img/z2/uloha1_mf.png)

*Obr. 2: Vstupné funkcie príslušnosti `x` (úloha 1)*

Výstup každého pravidla je konštanta, teda hodnota funkcie v strede príslušnej funkcie
príslušnosti, $f(c_k)$. Pravidlá majú tvar:

1. Ak x je `mf1`, potom y = 4.
2. Ak x je `mf2`, potom y = 1.
3. Ak x je `mf3`, potom y = 0.
4. Ak x je `mf4`, potom y = 1.
5. Ak x je `mf5`, potom y = 4.

![Obr. 3: Rule Editor: pravidlá modelu s konštantným výstupom](img/z2/gui_uloha1_rules.png)

*Obr. 3: Rule Editor: pravidlá modelu s konštantným výstupom*

![Obr. 4: Výstupná premenná `y` s konštantnými funkciami príslušnosti](img/z2/gui_uloha1_output.png)

*Obr. 4: Výstupná premenná `y` s konštantnými funkciami príslušnosti*

![Obr. 5: Surface Viewer: výstup modelu s konštantnými konzekventmi](img/z2/gui_uloha1_surface.png)

*Obr. 5: Surface Viewer: výstup modelu s konštantnými konzekventmi*

![Obr. 6: Aproximácia funkcie $y = (x+2)^2$ modelom s konštantným výstupom (úloha 1)](img/z2/uloha1_fit.png)

*Obr. 6: Aproximácia funkcie $y = (x+2)^2$ modelom s konštantným výstupom (úloha 1)*

Výsledný model aproximuje parabolu s chybou RMSE = 0,21 a maximálnou chybou 0,3684.
Konštantné výstupy dávajú hladkú krivku, ktorá sa však od presnej paraboly viditeľne odchyľuje.

## Úloha 2: Sugeno model s lineárnym výstupom

V druhom modeli ponecháme vstupné funkcie príslušnosti z úlohy 1 a zmeníme len výstupy
pravidiel: namiesto konštanty použijeme lineárnu funkciu $y = a\,x + b$. Ako lineárnu
náhradu zvolíme dotyčnicu funkcie v strede $c_k$:

$$y = f(c_k) + f'(c_k)\,(x - c_k) = 2\,(c_k + 2)\,x + 4 - c_k^2 .$$

Parametre $[a,\ b]$ všetkých pravidiel sú v tabuľke:

*Tab. 2: Parametre lineárnych výstupov $y = ax + b$ (dotyčnice v stredoch).*

| k | c_k | a | b |
| :--- | ---: | ---: | ---: |
| 1 | −4 | −4 | −12 |
| 2 | −3 | −2 | −5 |
| 3 | −2 | 0 | 0 |
| 4 | −1 | 2 | 3 |
| 5 | 0 | 4 | 4 |

Pravidlá:

1. Ak x je `mf1`, potom y = −4·x − 12.
2. Ak x je `mf2`, potom y = −2·x − 5.
3. Ak x je `mf3`, potom y = 0·x + 0.
4. Ak x je `mf4`, potom y = 2·x + 3.
5. Ak x je `mf5`, potom y = 4·x + 4.

![Obr. 7: Výstupná premenná `y` s lineárnymi funkciami príslušnosti](img/z2/gui_uloha2_output.png)

*Obr. 7: Výstupná premenná `y` s lineárnymi funkciami príslušnosti*

![Obr. 8: Surface Viewer: výstup modelu s lineárnymi konzekventmi](img/z2/gui_uloha2_surface.png)

*Obr. 8: Surface Viewer: výstup modelu s lineárnymi konzekventmi*

![Obr. 9: Aproximácia funkcie $y = (x+2)^2$ modelom s lineárnym výstupom (úloha 2)](img/z2/uloha2_fit.png)

*Obr. 9: Aproximácia funkcie $y = (x+2)^2$ modelom s lineárnym výstupom (úloha 2)*

Model s lineárnymi výstupmi dosiahol RMSE = 0,1852 a maximálnu chybu 0,2578, čo je
oproti konštantným výstupom z úlohy 1 (RMSE = 0,21) menšia chyba. Lineárne výstupy
sledujú sklon funkcie v okolí každého stredu, preto sa krivka modelu viac drží presnej
paraboly.

## Úloha 3: Porovnanie modelov a výber najlepšieho

Pre porovnanie sme vyhodnotili všetky kombinácie počtu funkcií príslušnosti
$N \in \{3, 5, 7\}$, tvaru funkcií príslušnosti (`trimf`, `gaussmf`), typu výstupu
(konštantný, lineárny) a defuzzifikačnej metódy (`wtaver`, `wtsum`), spolu 24 modelov.
Modely sú v tabuľke zoradené podľa RMSE od najlepšieho. Pri rovnakom RMSE sa rozhoduje
podľa maximálnej chyby, potom podľa jednoduchšieho typu výstupu (konštantný pred
lineárnym), podľa metódy (`wtaver` pred `wtsum`) a podľa tvaru (`trimf` pred `gaussmf`).

*Tab. 3: Výsledky všetkých modelov zoradené podľa RMSE.*

| N | Tvar MF | Výstup | Defuzzifikácia | RMSE | Max. chyba |
| ---: | :--- | :--- | :--- | ---: | ---: |
| 7 | `trimf` | konštantný | `wtaver` | 0,08094 | 0,1111 |
| 7 | `trimf` | konštantný | `wtsum` | 0,08094 | 0,1111 |
| 7 | `trimf` | lineárny | `wtaver` | 0,08094 | 0,1111 |
| 7 | `trimf` | lineárny | `wtsum` | 0,08094 | 0,1111 |
| 7 | `gaussmf` | lineárny | `wtaver` | 0,0829 | 0,1146 |
| 7 | `gaussmf` | lineárny | `wtsum` | 0,1046 | 0,258 |
| 7 | `gaussmf` | konštantný | `wtaver` | 0,1062 | 0,2078 |
| 5 | `gaussmf` | lineárny | `wtsum` | 0,1698 | 0,2578 |
| 5 | `trimf` | konštantný | `wtaver` | 0,1821 | 0,25 |
| 5 | `trimf` | konštantný | `wtsum` | 0,1821 | 0,25 |
| 5 | `trimf` | lineárny | `wtaver` | 0,1821 | 0,25 |
| 5 | `trimf` | lineárny | `wtsum` | 0,1821 | 0,25 |
| 5 | `gaussmf` | lineárny | `wtaver` | 0,1852 | 0,2578 |
| 7 | `gaussmf` | konštantný | `wtsum` | 0,1866 | 0,3976 |
| 5 | `gaussmf` | konštantný | `wtaver` | 0,21 | 0,3684 |
| 5 | `gaussmf` | konštantný | `wtsum` | 0,2818 | 0,5144 |
| 3 | `gaussmf` | lineárny | `wtsum` | 0,7124 | 1,016 |
| 3 | `gaussmf` | lineárny | `wtaver` | 0,7241 | 1,016 |
| 3 | `trimf` | konštantný | `wtaver` | 0,7285 | 1 |
| 3 | `trimf` | konštantný | `wtsum` | 0,7285 | 1 |
| 3 | `trimf` | lineárny | `wtaver` | 0,7285 | 1 |
| 3 | `trimf` | lineárny | `wtsum` | 0,7285 | 1 |
| 3 | `gaussmf` | konštantný | `wtaver` | 0,7616 | 1,105 |
| 3 | `gaussmf` | konštantný | `wtsum` | 0,8389 | 1,164 |

![Obr. 10: RMSE modelov podľa počtu funkcií príslušnosti (defuzzifikácia `wtaver`)](img/z2/compare_rmse.png)

*Obr. 10: RMSE modelov podľa počtu funkcií príslušnosti (defuzzifikácia `wtaver`)*

Chyba prudko klesá so zvyšujúcim sa počtom funkcií príslušnosti: najlepšie RMSE zo všetkých modelov je pri $N = 3$ rovné 0,7124, pri $N = 5$ je 0,1698 a pri $N = 7$ je 0,08094.

**Konštantný a lineárny výstup pri `trimf`.** V tabuľke vidno, že pri funkciách `trimf`
majú modely s konštantnými aj lineárnymi výstupmi presne rovnakú chybu (pre každé $N$).
Nie je to náhoda. Medzi dvoma susednými stredmi $a$ a $b = a + d$ je pre
$x = a + t\,d$, $t \in [0, 1]$, sú váhy pravidiel $a$ a $b$ rovné $1-t$ a $t$.
Konštantné výstupy dávajú lineárnu interpoláciu medzi $f(a)$ a $f(b)$, ktorá leží nad
konvexnou parabolou o $+d^2\,t(1-t)$. Dotyčnica $T_c(x)$ v strede $c$ sa od paraboly líši o
$(x-c)^2$, teda $T_c(x) = f(x) - (x-c)^2$, a preto je výstup modelu s lineárnymi konzekventmi
$$(1-t)\,T_a(x) + t\,T_b(x) = f(x) - \big[(1-t)\,t^2 d^2 + t\,(1-t)^2 d^2\big] = f(x) - d^2\,t(1-t),$$
teda chyba má rovnakú veľkosť, len opačné znamienko. RMSE aj maximálna chyba sú preto
rovnaké. Keďže ide o rovnako presné modely, v zhode s pravidlom o jednoduchšom modeli
uprednostňujeme konštantné výstupy: majú menej parametrov.

![Obr. 11: Porovnanie defuzzifikácie `wtaver` a `wtsum` pre `gaussmf`](img/z2/compare_defuzz.png)

*Obr. 11: Porovnanie defuzzifikácie `wtaver` a `wtsum` pre `gaussmf`*

**Defuzzifikačné metódy.** Zadanie spomína metódy `centroid`, `mom` a `bisector`. Tie patria
k fuzzy modelom typu Mamdani, v ktorých je výstup fuzzy množina. Systém typu Sugeno má
výstup v tvare singletonov alebo lineárnych funkcií a v Matlabe pre neho existujú len dve
metódy: vážený priemer `wtaver` a vážený súčet `wtsum`. Preto porovnávame práve tieto dve.

Pre funkcie `trimf` dávajú obe metódy rovnaký výsledok, lebo súčet váh susedných
trojuholníkov je v každom bode intervalu rovný 1 a delenie súčtom váh v `wtaver` nič
nezmení. Pri `gaussmf` sa váhy v súčet 1 nedopĺňajú: v strede funkcie príslušnosti je
súčet váh približne 1,13 (príspevok vlastnej funkcie plus príspevky dvoch susedov). Metóda `wtsum`
ho nenormuje, a preto je výstup skreslený. Pri konštantných výstupoch je `wtsum` horší než `wtaver` pre každé $N$. Pri lineárnych výstupoch je skreslenie menej jednoznačné: pre $N = 3, 5$ vyšiel `wtsum` náhodou o niečo lepšie, pre ostatné $N$ je horší.

### Najlepší model

Najlepším modelom je podľa tabuľky model s 7 funkciami príslušnosti tvaru `trimf`,
konštantnými výstupmi a defuzzifikáciou `wtaver`: RMSE = 0,08094, maximálna chyba 0,1111.
Rovnako dobré sú ešte 3 ďalšie modely (rovnaké RMSE aj maximálna chyba, tabuľka vyššie),
vybrali sme prvý z nich podľa pravidla uvedeného v úvode úlohy 3.

![Obr. 12: Membership Function Editor: vstup `x` najlepšieho modelu](img/z2/gui_best_mf_x.png)

*Obr. 12: Membership Function Editor: vstup `x` najlepšieho modelu*

![Obr. 13: Funkcie príslušnosti najlepšieho modelu](img/z2/best_mf.png)

*Obr. 13: Funkcie príslušnosti najlepšieho modelu*

Pravidlá najlepšieho modelu:

1. Ak x je `mf1`, potom y = 4.
2. Ak x je `mf2`, potom y = 1,778.
3. Ak x je `mf3`, potom y = 0,4444.
4. Ak x je `mf4`, potom y = 0.
5. Ak x je `mf5`, potom y = 0,4444.
6. Ak x je `mf6`, potom y = 1,778.
7. Ak x je `mf7`, potom y = 4.

![Obr. 14: Rule Editor: pravidlá najlepšieho modelu](img/z2/gui_best_rules.png)

*Obr. 14: Rule Editor: pravidlá najlepšieho modelu*

![Obr. 15: Surface Viewer: výstup najlepšieho modelu](img/z2/gui_best_surface.png)

*Obr. 15: Surface Viewer: výstup najlepšieho modelu*

![Obr. 16: Aproximácia funkcie $y = (x+2)^2$ najlepším modelom](img/z2/best_fit.png)

*Obr. 16: Aproximácia funkcie $y = (x+2)^2$ najlepším modelom*

## Záver

Aproximovali sme funkciu $y = (x+2)^2$ na intervale $[-4, 0]$ fuzzy modelmi typu Sugeno
s konštantnými aj lineárnymi výstupmi pravidiel. Z 24 vyhodnotených modelov je
najlepší model s 7 funkciami príslušnosti tvaru `trimf` a konštantnými výstupmi
(`wtaver`), ktorého chyba je RMSE = 0,08094 a maximálna chyba 0,1111 (hodnoty funkcie
sa pohybujú v rozsahu 0 až 4). Zvyšovanie počtu funkcií príslušnosti znižuje chybu vo všetkých
sledovaných kombináciách (najlepšie RMSE: 0,7124 pri $N = 3$, 0,1698 pri $N = 5$, 0,08094 pri $N = 7$). Pri `trimf` majú konštantné a lineárne výstupy rovnakú
chybu, pri `gaussmf` s metódou `wtaver` sú lineárne výstupy presnejšie než konštantné pre každé $N$. Metóda `wtsum` pri
gaussovských funkciách nenormuje váhy, a preto je pri konštantných výstupoch horšia než `wtaver`.

<div style="page-break-after: always;"></div>

## Príloha: odovzdané súbory

Súčasťou odovzdania sú tieto súbory (cesty sú relatívne ku koreňu projektu).

**Matlab skripty**

- `zadanie_2/buildSugeno.m` – skript projektu
- `zadanie_2/evalModel.m` – skript projektu
- `zadanie_2/run_zadanie2.m` – skript projektu

**Fuzzy modely**

- `zadanie_2/out/best.fis` – model vo formáte FIS
- `zadanie_2/out/uloha1_constant.fis` – model vo formáte FIS
- `zadanie_2/out/uloha2_linear.fis` – model vo formáte FIS

**Tabuľky**

- `zadanie_2/out/data_table.csv` – výsledky vo formáte CSV
- `zadanie_2/out/results.csv` – výsledky vo formáte CSV

**Obrázky**

- `odovzdanie/img/z2/gui_uloha1_mf_x.png` – obrázok použitý v správe
- `odovzdanie/img/z2/uloha1_mf.png` – obrázok použitý v správe
- `odovzdanie/img/z2/gui_uloha1_rules.png` – obrázok použitý v správe
- `odovzdanie/img/z2/gui_uloha1_output.png` – obrázok použitý v správe
- `odovzdanie/img/z2/gui_uloha1_surface.png` – obrázok použitý v správe
- `odovzdanie/img/z2/uloha1_fit.png` – obrázok použitý v správe
- `odovzdanie/img/z2/gui_uloha2_output.png` – obrázok použitý v správe
- `odovzdanie/img/z2/gui_uloha2_surface.png` – obrázok použitý v správe
- `odovzdanie/img/z2/uloha2_fit.png` – obrázok použitý v správe
- `odovzdanie/img/z2/compare_rmse.png` – obrázok použitý v správe
- `odovzdanie/img/z2/compare_defuzz.png` – obrázok použitý v správe
- `odovzdanie/img/z2/gui_best_mf_x.png` – obrázok použitý v správe
- `odovzdanie/img/z2/best_mf.png` – obrázok použitý v správe
- `odovzdanie/img/z2/gui_best_rules.png` – obrázok použitý v správe
- `odovzdanie/img/z2/gui_best_surface.png` – obrázok použitý v správe
- `odovzdanie/img/z2/best_fit.png` – obrázok použitý v správe
