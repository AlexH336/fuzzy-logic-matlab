# Kontroling

## Zadanie II

### Aproximácia nelineárnej funkcie pomocou fuzzy modelu typu Sugeno

**Autor:** Alex Hanták  
**Akademický rok:** ZS 2026/2027

<div style="page-break-after: always;"></div>

## Zadanie

Úlohou bolo aproximovať funkciu $y = (x+2)^2$ fuzzy modelom typu Sugeno, v úlohe 1
s konštantným výstupom pravidiel (singleton) a v úlohe 2 s lineárnym. V úlohe 3 sme rôzne
modely porovnali a vybrali najlepší.

Funkciu sme aproximovali na intervale $x \in [-4, 0]$, ktorý je súmerný okolo vrcholu
$x = -2$, takže $y \in [0, 4]$. Stredy funkcií príslušnosti $c_k$ sú rozložené rovnomerne
vrátane krajných bodov, vo vzdialenosti $d = 4/(N-1)$, kde $N$ je počet funkcií. Trojuholník `trimf` má parametre
$[c-d,\ c,\ c+d]$ a `gaussmf` má $\sigma = d/2{,}355$, aby sa susedné funkcie pretínali vo výške 0,5.
Každá funkcia má jedno pravidlo s váhou 1. RMSE a maximálnu absolútnu chybu sme merali
v 201 rovnomerne rozložených bodoch.

## Úloha 1: Sugeno model s konštantným výstupom

Najprv sme si určili vstupné údaje pre $N = 5$. V MATLABe sme potom vytvorili FIS typu
Sugeno so vstupom `x` a výstupom `y` a pre vstup sme nastavili 5 gaussovských funkcií
`mf1` až `mf5` so stredmi v bodoch $c_k$ (defuzzifikácia `wtaver`).

*Tab. 1: Vstupné údaje pre aproximáciu (N = 5).*

| k | c_k | f(c_k) |
| :--- | ---: | ---: |
| 1 | −4 | 4 |
| 2 | −3 | 1 |
| 3 | −2 | 0 |
| 4 | −1 | 1 |
| 5 | 0 | 4 |

![Obr. 1: Membership Function (MF) Editor: vstup `x` s 5 gaussovskými funkciami príslušnosti](img/z2/gui_uloha1_mf_x.png)

*Obr. 1: Membership Function (MF) Editor: vstup `x` s 5 gaussovskými funkciami príslušnosti*

![Obr. 2: Vstupné funkcie príslušnosti `x` (úloha 1)](img/z2/uloha1_mf.png)

*Obr. 2: Vstupné funkcie príslušnosti `x` (úloha 1)*

Výstupom každého pravidla je konštanta $f(c_k)$:

1. Ak x je `mf1`, potom y = 4.
2. Ak x je `mf2`, potom y = 1.
3. Ak x je `mf3`, potom y = 0.
4. Ak x je `mf4`, potom y = 1.
5. Ak x je `mf5`, potom y = 4.

![Obr. 3: Rule Editor: pravidlá modelu s konštantným výstupom](img/z2/gui_uloha1_rules.png)

*Obr. 3: Rule Editor: pravidlá modelu s konštantným výstupom*

![Obr. 4: Membership Function (MF) Editor: výstup `y` s konštantnými výstupmi pravidiel (singletony)](img/z2/gui_uloha1_output.png)

*Obr. 4: Membership Function (MF) Editor: výstup `y` s konštantnými výstupmi pravidiel (singletony)*

![Obr. 5: Control Surface: výstup modelu s konštantnými konzekventmi](img/z2/gui_uloha1_surface.png)

*Obr. 5: Control Surface: výstup modelu s konštantnými konzekventmi*

![Obr. 6: Aproximácia funkcie $y = (x+2)^2$ modelom s konštantným výstupom (úloha 1)](img/z2/uloha1_fit.png)

*Obr. 6: Aproximácia funkcie $y = (x+2)^2$ modelom s konštantným výstupom (úloha 1)*

Model má RMSE = 0,2100 a maximálnu chybu 0,3684. Krivka je hladká, ale od paraboly
sa viditeľne odchyľuje.

## Úloha 2: Sugeno model s lineárnym výstupom

V úlohe 2 sme vstupné funkcie nechali a výstupy pravidiel sme zmenili na dotyčnice funkcie
v strede $c_k$:

$$y = f(c_k) + f'(c_k)\,(x - c_k) = 2\,(c_k + 2)\,x + 4 - c_k^2 .$$

Parametre pravidiel vyšli takto:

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

![Obr. 7: Membership Function (MF) Editor: výstup `y` s lineárnymi výstupnými funkciami](img/z2/gui_uloha2_output.png)

*Obr. 7: Membership Function (MF) Editor: výstup `y` s lineárnymi výstupnými funkciami*

![Obr. 8: Control Surface: výstup modelu s lineárnymi konzekventmi](img/z2/gui_uloha2_surface.png)

*Obr. 8: Control Surface: výstup modelu s lineárnymi konzekventmi*

![Obr. 9: Aproximácia funkcie $y = (x+2)^2$ modelom s lineárnym výstupom (úloha 2)](img/z2/uloha2_fit.png)

*Obr. 9: Aproximácia funkcie $y = (x+2)^2$ modelom s lineárnym výstupom (úloha 2)*

Model s lineárnymi výstupmi má RMSE = 0,1852 a maximálnu chybu 0,2578, teda menšiu chybu
než v úlohe 1 (RMSE = 0,2100). Lineárne výstupy sledujú sklon funkcie okolo každého stredu,
preto sa krivka viac drží paraboly.

## Úloha 3: Porovnanie modelov a výber najlepšieho

V úlohe 3 sme vyhodnotili všetky kombinácie $N \in \{3, 5, 7\}$, tvaru (`trimf`, `gaussmf`),
výstupu (konštantný, lineárny) a defuzzifikácie (`wtaver`, `wtsum`), spolu 24 modelov
zoradených podľa RMSE. Pri rovnakom RMSE rozhodla maximálna chyba, potom sme dali prednosť
konštantnému výstupu pred lineárnym, `wtaver` pred `wtsum` a `trimf` pred `gaussmf`.

*Tab. 3: Výsledky všetkých modelov zoradené podľa RMSE.*

| N | Tvar MF | Výstup | Defuzzifikácia | RMSE | Max. chyba |
| ---: | :--- | :--- | :--- | ---: | ---: |
| 7 | `trimf` | konštantný | `wtaver` | 0,0809 | 0,1111 |
| 7 | `trimf` | konštantný | `wtsum` | 0,0809 | 0,1111 |
| 7 | `trimf` | lineárny | `wtaver` | 0,0809 | 0,1111 |
| 7 | `trimf` | lineárny | `wtsum` | 0,0809 | 0,1111 |
| 7 | `gaussmf` | lineárny | `wtaver` | 0,0829 | 0,1146 |
| 7 | `gaussmf` | lineárny | `wtsum` | 0,1046 | 0,2580 |
| 7 | `gaussmf` | konštantný | `wtaver` | 0,1062 | 0,2078 |
| 5 | `gaussmf` | lineárny | `wtsum` | 0,1698 | 0,2578 |
| 5 | `trimf` | konštantný | `wtaver` | 0,1821 | 0,2500 |
| 5 | `trimf` | konštantný | `wtsum` | 0,1821 | 0,2500 |
| 5 | `trimf` | lineárny | `wtaver` | 0,1821 | 0,2500 |
| 5 | `trimf` | lineárny | `wtsum` | 0,1821 | 0,2500 |
| 5 | `gaussmf` | lineárny | `wtaver` | 0,1852 | 0,2578 |
| 7 | `gaussmf` | konštantný | `wtsum` | 0,1866 | 0,3976 |
| 5 | `gaussmf` | konštantný | `wtaver` | 0,2100 | 0,3684 |
| 5 | `gaussmf` | konštantný | `wtsum` | 0,2818 | 0,5144 |
| 3 | `gaussmf` | lineárny | `wtsum` | 0,7124 | 1,0161 |
| 3 | `gaussmf` | lineárny | `wtaver` | 0,7241 | 1,0160 |
| 3 | `trimf` | konštantný | `wtaver` | 0,7285 | 1,0000 |
| 3 | `trimf` | konštantný | `wtsum` | 0,7285 | 1,0000 |
| 3 | `trimf` | lineárny | `wtaver` | 0,7285 | 1,0000 |
| 3 | `trimf` | lineárny | `wtsum` | 0,7285 | 1,0000 |
| 3 | `gaussmf` | konštantný | `wtaver` | 0,7616 | 1,1052 |
| 3 | `gaussmf` | konštantný | `wtsum` | 0,8389 | 1,1637 |

![Obr. 10: RMSE modelov podľa počtu funkcií príslušnosti (defuzzifikácia `wtaver`)](img/z2/compare_rmse.png)

*Obr. 10: RMSE modelov podľa počtu funkcií príslušnosti (defuzzifikácia `wtaver`)*

S väčším počtom funkcií chyba prudko klesá, najlepšie RMSE je 0,7124 pri $N = 3$, 0,1698 pri $N = 5$ a 0,0809 pri $N = 7$.

Pri `trimf` majú konštantné aj lineárne výstupy presne rovnakú chybu pre každé $N$. S trojuholníkmi
je konštantný model medzi susednými stredmi priamka medzi bodmi paraboly a leží nad ňou, model
s dotyčnicami leží o rovnaký kúsok pod ňou. Chyba je teda rovnako veľká, len s opačným znamienkom,
a vybrali sme jednoduchší konštantný výstup, ktorý má menej parametrov.

![Obr. 11: Porovnanie defuzzifikácie `wtaver` a `wtsum` pre `gaussmf`](img/z2/compare_defuzz.png)

*Obr. 11: Porovnanie defuzzifikácie `wtaver` a `wtsum` pre `gaussmf`*

Metódy `centroid`, `mom` a `bisector` zo zadania patria k modelom typu Mamdani, kde je výstupom
fuzzy množina. Pre Sugeno má MATLAB len vážený priemer `wtaver` a vážený súčet `wtsum`, preto
sme porovnali tieto dve. Pri `trimf` dávajú rovnaký výsledok, lebo váhy susedných trojuholníkov
majú v každom bode súčet 1. Gaussovské váhy majú v strede funkcie súčet asi 1,13 (vlastná
funkcia a dvaja susedia) a `wtsum` ho nenormuje, takže výstup je skreslený. Pri konštantných výstupoch je `wtsum` horší pre každé $N$. Pri lineárnych vyšiel pre $N = 3$ a 5 o niečo lepší, lebo väčšie váhy čiastočne vyrovnajú to, že dotyčnice ležia pod parabolou, pre $N = 7$ je horší.

### Najlepší model

Najlepší je model, ktorý má 7 funkcií príslušnosti `trimf`, konštantné výstupy a defuzzifikáciu
`wtaver`. Jeho RMSE je 0,0809 a maximálna chyba 0,1111. Rovnakú chybu majú ešte
3 ďalšie modely, vybrali sme prvý podľa poradia z úvodu úlohy 3.

![Obr. 12: Membership Function (MF) Editor: vstup `x` najlepšieho modelu](img/z2/gui_best_mf_x.png)

*Obr. 12: Membership Function (MF) Editor: vstup `x` najlepšieho modelu*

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

![Obr. 15: Control Surface: výstup najlepšieho modelu](img/z2/gui_best_surface.png)

*Obr. 15: Control Surface: výstup najlepšieho modelu*

![Obr. 16: Aproximácia funkcie $y = (x+2)^2$ najlepším modelom](img/z2/best_fit.png)

*Obr. 16: Aproximácia funkcie $y = (x+2)^2$ najlepším modelom*

## Záver

Funkciu $y = (x+2)^2$ sme aproximovali modelmi typu Sugeno s konštantnými aj lineárnymi výstupmi
a chyba klesala s počtom funkcií príslušnosti vo všetkých kombináciách. Pri `trimf` mali oba typy
výstupov rovnakú chybu, pri `gaussmf` s `wtaver` boli lineárne presnejšie pre každé $N$ a `wtsum`
bol pri gaussovských funkciách s konštantnými výstupmi horší. Z 24 modelov vyšiel najlepší
model s 7 funkciami `trimf` a konštantnými výstupmi (`wtaver`), ktorý má RMSE = 0,0809
a maximálnu chybu 0,1111 pri hodnotách funkcie od 0 do 4.

<div style="page-break-after: always;"></div>

## Príloha: odovzdané súbory

Celý výpočet spustíme v MATLABe (R2026b, Fuzzy Logic Toolbox) z koreňa projektu príkazom `run('zadanie_2/run_zadanie2.m')`, testy príkazom `runtests('zadanie_2/tests')`.

- `zadanie_2/buildSugeno.m`: zostaví model typu Sugeno
- `zadanie_2/evalModel.m`: porovná model s presnou funkciou (RMSE, maximálna chyba)
- `zadanie_2/run_zadanie2.m`: hlavný skript, vytvorí a porovná všetky modely

Modely (`.fis`) a tabuľky (`.csv`) sa zapíšu do `zadanie_2/out/`. Obrázky z tejto správy sú v `odovzdanie/img/z2/`, snímky z GUI v `zadanie_2/gui/`.
