# Kontroling

## Zadanie I

### Fuzzy model práčky: tvorba, testovanie a výber optimálneho variantu

**Autor:** Alex Hanták  
**Akademický rok:** ZS 2026/2027

<div style="page-break-after: always;"></div>

## Zadanie

Úlohou bolo vytvoriť „optimálny“ fuzzy model zvoleného procesu a otestovať ho pri rôznych
(a) funkciách príslušnosti a ich počte, (b) rozsahoch premenných, (c) pravidlách a
(d) defuzzifikačných metódach. Vybrali sme si práčku so vstupmi hmotnosť bielizne $M$
a zašpinenie $ZB$ a výstupom čas prania $CP$.

## Proces a premenné

V MATLABe sme si vytvorili fuzzy model typu Mamdani. Základná verzia má tri funkcie `trimf`
na premennú, 9 pravidiel a defuzzifikáciu `centroid` (AND minimum, OR a agregácia maximum). Implikáciu
sme vo všetkých variantoch zmenili z minima na súčin (`prod`), ktorý výstupnú funkciu pravidla len
zmenší a jej ťažisko neposunie.
Pri minime sa posúvalo ťažisko orezaných krajných funkcií výstupu a čas prania pri najmenšom
zašpinení s rastúcou hmotnosťou najprv stúpol a potom klesol.

Výstup pravidla má index $\operatorname{round}(0{,}4\,i + 0{,}6\,j)$, kde $i$ a $j$ sú indexy
funkcií hmotnosti a zašpinenia (od 0, od najmenšej hodnoty), takže zašpinenie má väčšiu váhu.

Modely zostavuje skript `buildWasher.m` a nastavenie vybraného modelu sme skontrolovali v aplikácii Fuzzy Logic Designer (obr. 11).

*Tab. 1: Premenné základného modelu.*

| Premenná | Význam | Typ | Rozsah | Funkcie príslušnosti |
| :--- | :--- | :--- | :--- | :--- |
| `M` | hmotnosť bielizne | vstup | [1; 8] kg | `mala`, `stredna`, `velka` |
| `ZB` | zašpinenie bielizne | vstup | [20; 100] % | `nizke`, `stredne`, `vysoke` |
| `CP` | čas prania (cyklus) | výstup | [0; 120] min | `kratky`, `stredny`, `dlhy` |

## Referencia a kritérium výberu

Namerané údaje o praní nemáme, preto sme si zvolili vlastnú referenciu:

$$CP_{ref} = 20 + 100\,(0{,}4\,m + 0{,}6\,z),\qquad m = \frac{M - 1}{7},\quad z = \frac{ZB - 20}{80}.$$

Je to náš vlastný odhad, v ktorom čas prania rastie s hmotnosťou aj so zašpinením a zašpinenie
má väčší vplyv. Modely sme s ňou porovnali na sieti 5 × 5 bodov v menovitých rozsahoch vstupov
a počítali RMSE a maximálnu chybu. Čas prania nesmie klesnúť, keď pridáme bielizeň alebo keď je
bielizeň špinavšia. Model, ktorý to v týchto 25 bodoch spĺňa, nazývame monotónny, a za „optimálny“
berieme monotónny model s najnižším RMSE.

![Obr. 1: Referenčná závislosť $CP_{ref}(M, ZB)$ (náš vlastný odhad)](img/z1/reference_surface.png)

*Obr. 1: Referenčná závislosť $CP_{ref}(M, ZB)$ (náš vlastný odhad)*

## Základný model

Funkcie príslušnosti základného modelu vyzerajú nasledovne:

![Obr. 2: Funkcie príslušnosti vstupu `M` (základný model)](img/z1/baseline_mf_M.png)

*Obr. 2: Funkcie príslušnosti vstupu `M` (základný model)*

![Obr. 3: Funkcie príslušnosti vstupu `ZB` (základný model)](img/z1/baseline_mf_ZB.png)

*Obr. 3: Funkcie príslušnosti vstupu `ZB` (základný model)*

![Obr. 4: Funkcie príslušnosti výstupu `CP` (základný model)](img/z1/baseline_mf_CP.png)

*Obr. 4: Funkcie príslušnosti výstupu `CP` (základný model)*

Pravidlá a plocha výstupu:

*Tab. 2: Báza pravidiel základného modelu (riadky: hmotnosť `M`, stĺpce: zašpinenie `ZB`, bunky: čas prania `CP`).*

| M / ZB | nizke | stredne | vysoke |
| :--- | :---: | :---: | :---: |
| `mala` | `kratky` | `stredny` | `stredny` |
| `stredna` | `kratky` | `stredny` | `dlhy` |
| `velka` | `stredny` | `stredny` | `dlhy` |

![Obr. 5: Plocha výstupu (vstupno-výstupná závislosť) základného modelu](img/z1/baseline_surface.png)

*Obr. 5: Plocha výstupu (vstupno-výstupná závislosť) základného modelu*

Základný model mal voči referencii RMSE 15,59 min a maximálnu chybu 34,60 min a jeho výstup je monotónny.

## Varianty podľa zadania

### a) Funkcie príslušnosti a ich počet

Najprv sme skúšali iné funkcie príslušnosti: tri `gaussmf`, tri `trapmf` a päť `trimf`
(25 pravidiel, pribudli krajné `velmi_*`). Ostatné nastavenia zostali ako v základnom modeli.

*Tab. 3: Varianty a): zmena funkcií príslušnosti (prvý riadok je základný model).*

| Variant | MF | Tvar | Rozsahy | Pravidlá | Defuzz. | RMSE [min] | Max. chyba [min] | Monotónny |
| :--- | ---: | :--- | :--- | :--- | :--- | ---: | ---: | :---: |
| `baseline` | 3 | `trimf` | menovité | úplná (9) | `centroid` | 15,59 | 34,60 | áno |
| `mf_gauss3` | 3 | `gaussmf` | menovité | úplná (9) | `centroid` | 15,58 | 34,04 | nie |
| `mf_trap3` | 3 | `trapmf` | menovité | úplná (9) | `centroid` | 15,78 | 35,35 | áno |
| `mf_tri5` | 5 | `trimf` | menovité | úplná (25) | `centroid` | 12,91 | 25,00 | áno |

![Obr. 6: Plocha výstupu variantu `mf_gauss3` (gaussovské funkcie, 3 na premennú)](img/z1/mf_gauss3_surface.png)

*Obr. 6: Plocha výstupu variantu `mf_gauss3` (gaussovské funkcie, 3 na premennú)*

### b) Rozsahy premenných

Potom sme rozšírili rozsahy z $M \in [1, 8]$ kg, $ZB \in [20, 100]$ %,
$CP \in [0, 120]$ min na $M \in [0, 10]$ kg, $ZB \in [0, 100]$ %,
$CP \in [0, 150]$ min. Funkcie príslušnosti sme roztiahli, testovacie body zostali
v menovitých rozsahoch.

*Tab. 4: Variant b): rozšírené rozsahy (prvý riadok je základný model).*

| Variant | MF | Tvar | Rozsahy | Pravidlá | Defuzz. | RMSE [min] | Max. chyba [min] | Monotónny |
| :--- | ---: | :--- | :--- | :--- | :--- | ---: | ---: | :---: |
| `baseline` | 3 | `trimf` | menovité | úplná (9) | `centroid` | 15,59 | 34,60 | áno |
| `range_wide` | 3 | `trimf` | rozšírené | úplná (9) | `centroid` | 17,20 | 38,11 | nie |

![Obr. 7: Plocha výstupu variantu `range_wide` (rozšírené rozsahy)](img/z1/range_wide_surface.png)

*Obr. 7: Plocha výstupu variantu `range_wide` (rozšírené rozsahy)*

S rozšírenými rozsahmi sa RMSE zhoršilo a výstup prestal byť monotónny.

### c) Počet a podoba pravidiel

Pri troch funkciách `trimf` sme potom zmenšili bázu pravidiel. Zredukovaná báza má 5 pravidiel:

1. Ak ZB je `nizke`, potom CP je `kratky`.
2. Ak ZB je `stredne`, potom CP je `stredny`.
3. Ak ZB je `vysoke`, potom CP je `dlhy`.
4. Ak M je `velka` a ZB je `nizke`, potom CP je `stredny`.
5. Ak M je `mala` a ZB je `vysoke`, potom CP je `stredny`.

Minimálna báza má 3 pravidlá a závisí len od zašpinenia:

1. Ak ZB je `nizke`, potom CP je `kratky`.
2. Ak ZB je `stredne`, potom CP je `stredny`.
3. Ak ZB je `vysoke`, potom CP je `dlhy`.

*Tab. 5: Varianty c): zmena počtu pravidiel (prvý riadok je základný model).*

| Variant | MF | Tvar | Rozsahy | Pravidlá | Defuzz. | RMSE [min] | Max. chyba [min] | Monotónny |
| :--- | ---: | :--- | :--- | :--- | :--- | ---: | ---: | :---: |
| `baseline` | 3 | `trimf` | menovité | úplná (9) | `centroid` | 15,59 | 34,60 | áno |
| `rules_reduced` | 3 | `trimf` | menovité | zredukovaná (5) | `centroid` | 15,64 | 34,60 | áno |
| `rules_minimal` | 3 | `trimf` | menovité | minimálna (3) | `centroid` | 18,75 | 40,40 | áno |

![Obr. 8: Plocha výstupu variantu `rules_minimal`](img/z1/rules_minimal_surface.png)

*Obr. 8: Plocha výstupu variantu `rules_minimal`*

### d) Defuzzifikačná metóda

Nakoniec sme menili defuzzifikáciu. Metóda `bisector` delí plochu pod agregovanou funkciou
na dve rovnaké časti, `mom`, `som` a `lom` berú stred, najmenšiu a najväčšiu hodnotu tam, kde
má agregovaná funkcia maximum. Tieto tri dávajú len niekoľko hodnôt: na sieti 5 × 5 bodov má `mom` iba 5 rôznych hodnôt (0, 30, 60, 90, 120 min) a `som` a `lom` majú iba 3 rôzne hodnoty (0, 60, 120 min). Čas prania sa mení
po skokoch (pri malej a čistej bielizni dokonca 0 min), takže na plynulé riadenie sa nehodia, aj keď sú formálne monotónne. Na obrázku
je čas prania pozdĺž uhlopriečky od $(1\ \text{kg}, 20\ \%)$ po $(8\ \text{kg}, 100\ \%)$.

*Tab. 6: Varianty d): zmena defuzzifikácie (prvý riadok je základný model).*

| Variant | MF | Tvar | Rozsahy | Pravidlá | Defuzz. | RMSE [min] | Max. chyba [min] | Monotónny |
| :--- | ---: | :--- | :--- | :--- | :--- | ---: | ---: | :---: |
| `baseline` | 3 | `trimf` | menovité | úplná (9) | `centroid` | 15,59 | 34,60 | áno |
| `defuzz_bisector` | 3 | `trimf` | menovité | úplná (9) | `bisector` | 16,20 | 36,60 | áno |
| `defuzz_mom` | 3 | `trimf` | menovité | úplná (9) | `mom` | 18,49 | 40,00 | áno |
| `defuzz_som` | 3 | `trimf` | menovité | úplná (9) | `som` | 30,69 | 65,00 | áno |
| `defuzz_lom` | 3 | `trimf` | menovité | úplná (9) | `lom` | 21,49 | 45,00 | áno |

![Obr. 9: Čas prania pozdĺž uhlopriečky pre päť defuzzifikačných metód](img/z1/compare_defuzz.png)

*Obr. 9: Čas prania pozdĺž uhlopriečky pre päť defuzzifikačných metód*

## Súhrn výsledkov

![Obr. 10: RMSE všetkých variantov voči referencii](img/z1/compare_rmse.png)

*Obr. 10: RMSE všetkých variantov voči referencii*

Najnižšie RMSE zo všetkých variantov má `mf_tri5` (12,91 min). Nemonotónne sú dva
varianty, `mf_gauss3` a `range_wide`. Výstup v nich niekde klesá, hoci vstup rastie:

- `mf_gauss3`: pri $ZB = 20$ % klesne $CP$ z 25,89 na 22,54 min, keď hmotnosť vzrastie z 2,75 na 4,5 kg.
- `range_wide`: pri $ZB = 20$ % klesne $CP$ z 57,20 na 55,80 min, keď hmotnosť vzrastie z 2,75 na 4,5 kg.

Takáto práčka by po pridaní bielizne alebo pri väčšom zašpinení prala kratšie, preto sme tieto
varianty nevybrali, hoci `mf_gauss3` má chybu porovnateľnú so základným modelom.

Monotónnosť sme kontrolovali len v bodoch siete 5 × 5. Na jemnejšej sieti 57 × 65 bodov
sa ukázalo, že medzi nimi výstup miestami klesne aj pri variantoch, ktoré v bodoch siete monotónne sú:
`baseline` (najviac o 5,52 min), `mf_trap3` (najviac o 5,16 min), `mf_tri5` (najviac o 2,75 min) a `defuzz_bisector` (najviac o 9,60 min). Bez poklesu sú len `rules_reduced`, `rules_minimal`, `defuzz_mom`, `defuzz_som` a `defuzz_lom`.

Varianty sme porovnali aj v piatich pomenovaných bodoch vnútri menovitých rozsahov:

*Tab. 7: Testovacie body: čas prania $CP$ [min] podľa referencie a jednotlivých variantov.*

| Variant | `mala_cista` (M = 1,5, ZB = 30) | `mala_spinava` (M = 2, ZB = 90) | `stredna` (M = 4,5, ZB = 60) | `velka_cista` (M = 7,5, ZB = 25) | `velka_spinava` (M = 7, ZB = 95) |
| :--- | ---: | ---: | ---: | ---: | ---: |
| referencia | 30,36 | 78,21 | 70,00 | 60,89 | 110,54 |
| `baseline` | 35,67 | 63,15 | 60,00 | 59,23 | 90,94 |
| `mf_gauss3` | 31,91 | 62,18 | 60,00 | 59,63 | 92,81 |
| `mf_trap3` | 36,48 | 62,64 | 60,00 | 59,29 | 90,05 |
| `mf_tri5` | 24,60 | 75,00 | 60,00 | 52,40 | 100,71 |
| `range_wide` | 66,96 | 83,04 | 76,89 | 62,00 | 114,18 |
| `rules_reduced` | 35,67 | 70,95 | 60,00 | 49,37 | 92,52 |
| `rules_minimal` | 35,67 | 84,33 | 60,00 | 27,48 | 92,52 |
| `defuzz_bisector` | 27,60 | 62,40 | 60,00 | 60,00 | 98,40 |
| `defuzz_mom` | 0,00 | 60,00 | 60,00 | 60,00 | 120,00 |
| `defuzz_som` | 0,00 | 60,00 | 60,00 | 60,00 | 120,00 |
| `defuzz_lom` | 0,00 | 60,00 | 60,00 | 60,00 | 120,00 |

## Vybraný model

Ako „optimálny“ sme vybrali `mf_tri5` (5 funkcií `trimf` na premennú, 25
pravidiel, `centroid`). Zo všetkých variantov má najnižšie RMSE (12,91 min) aj
maximálnu chybu (25,00 min), základný model mal RMSE 15,59 min. Pomohlo jemnejšie
delenie na 5 funkcií, s ktorým sa výstup viac priblíži lineárnej referencii. V bodoch siete je monotónny, medzi nimi však výstup miestami klesne, najviac o 2,75 min. To je najmenej zo všetkých variantov, pri ktorých sa pokles objavil. Ak by sme žiadali monotónnosť aj medzi bodmi siete, najlepší by bol `rules_reduced` s RMSE 15,64 min.

Model sme si pozreli aj v zobrazení Rule Inference (obr. 16) pre vstupy $M = 4{,}5$ kg a $ZB = 60$ %, kde dáva $CP = 60$ min. Na snímke je prvých 11 z 25 pravidiel. Plocha výstupu (obr. 17) ukazuje, že čas prania celkovo rastie s hmotnosťou aj so zašpinením.

![Obr. 11: Fuzzy Logic Designer: vybraný model (vstupy `M`, `ZB`, výstup `CP`)](img/z1/gui_fis.png)

*Obr. 11: Fuzzy Logic Designer: vybraný model (vstupy `M`, `ZB`, výstup `CP`)*

![Obr. 12: Membership Function (MF) Editor: vstup `M`](img/z1/gui_mf_M.png)

*Obr. 12: Membership Function (MF) Editor: vstup `M`*

![Obr. 13: Membership Function (MF) Editor: vstup `ZB`](img/z1/gui_mf_ZB.png)

*Obr. 13: Membership Function (MF) Editor: vstup `ZB`*

![Obr. 14: Membership Function (MF) Editor: výstup `CP`](img/z1/gui_mf_CP.png)

*Obr. 14: Membership Function (MF) Editor: výstup `CP`*

![Obr. 15: Rule Editor: pravidlá vybraného modelu](img/z1/gui_rules.png)

*Obr. 15: Rule Editor: pravidlá vybraného modelu*

*Tab. 8: Báza pravidiel vybraného modelu (riadky: `M`, stĺpce: `ZB`, bunky: `CP`).*

| M / ZB | velmi_nizke | nizke | stredne | vysoke | velmi_vysoke |
| :--- | :---: | :---: | :---: | :---: | :---: |
| `velmi_mala` | `velmi_kratky` | `kratky` | `kratky` | `stredny` | `stredny` |
| `mala` | `velmi_kratky` | `kratky` | `stredny` | `stredny` | `dlhy` |
| `stredna` | `kratky` | `kratky` | `stredny` | `dlhy` | `dlhy` |
| `velka` | `kratky` | `stredny` | `stredny` | `dlhy` | `velmi_dlhy` |
| `velmi_velka` | `stredny` | `stredny` | `dlhy` | `dlhy` | `velmi_dlhy` |

![Obr. 16: Rule Inference: vybraný model pri $M = 4{,}5$ kg, $ZB = 60$ % (výstup $CP = 60$ min, referencia 70 min; prvých 11 z 25 pravidiel)](img/z1/gui_ruleview.png)

*Obr. 16: Rule Inference: vybraný model pri $M = 4{,}5$ kg, $ZB = 60$ % (výstup $CP = 60$ min, referencia 70 min; prvých 11 z 25 pravidiel)*

![Obr. 17: Control Surface: vybraný model](img/z1/gui_surface.png)

*Obr. 17: Control Surface: vybraný model*

## Záver

Vytvorili sme fuzzy model práčky a otestovali ho v 11 variantoch. Vybrali sme `mf_tri5` s RMSE
12,91 min a maximálnou chybou 25,00 min voči našej referencii, ktorá je len odhad.
Chyba je stále dosť veľká: v bodoch siete dáva model len 5 rôznych hodnôt (9,6; 30; 60; 90; 110,4 min),
kým referencia rastie plynulo. Najväčšia je v bode $M = 4{,}5$ kg, $ZB = 40$ %, kde referencia
dáva 55 min a model 30 min, takže ide len o najlepší z testovaných variantov. Monotónny je len v bodoch siete, medzi nimi výstup miestami klesne najviac o 2,75 min. Varianty
`mf_gauss3` a `range_wide` neboli monotónne ani v bodoch siete a metódy `mom`, `som` a `lom` dávajú stupňovitý
výstup nevhodný na plynulé riadenie.
Zredukovaná báza pravidiel má takmer rovnaké RMSE ako úplná a minimálna ho zhoršila na 18,75 min.

<div style="page-break-after: always;"></div>

## Príloha: odovzdané súbory

Celý výpočet spustíme v MATLABe (R2026b, Fuzzy Logic Toolbox) z koreňa projektu príkazom `run('zadanie_1/run_zadanie1.m')`, testy príkazom `runtests('zadanie_1/tests')`.

- `zadanie_1/buildWasher.m`: zostaví fuzzy model práčky
- `zadanie_1/evalWasher.m`: porovná model s referenciou (RMSE, maximálna chyba, monotónnosť)
- `zadanie_1/refCP.m`: referenčný čas prania
- `zadanie_1/run_zadanie1.m`: hlavný skript, vytvorí a vyhodnotí všetky varianty

Modely (`.fis`) a tabuľky (`.csv`) sa zapíšu do `zadanie_1/out/`. Obrázky z tejto správy sú v `odovzdanie/img/z1/`, snímky z GUI v `zadanie_1/gui/`.
