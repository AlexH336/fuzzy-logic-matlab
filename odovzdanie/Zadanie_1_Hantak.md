# Kontroling

## Zadanie I

### Fuzzy model práčky: tvorba, testovanie a výber optimálneho variantu

**Autor:** Alex Hanták  
**Akademický rok:** ZS 2026/2027

<div style="page-break-after: always;"></div>

## Zadanie

Úlohou je pre zvolený proces vytvoriť „optimálny“ fuzzy model a otestovať ho pri rôznej
voľbe (a) funkcií príslušnosti a ich počtu, (b) rozsahov vstupných a výstupných
premenných, (c) počtu a podoby pravidiel a (d) defuzzifikačnej metódy. Z otestovaných
variantov treba vybrať ten „optimálny“. Zvolili sme proces práčky s dvoma vstupmi
(hmotnosť bielizne $M$, zašpinenie $ZB$) a jedným výstupom (čas prania $CP$).

## Proces a premenné

Model je typu Mamdani. Základná verzia má pre každú premennú tri trojuholníkové funkcie príslušnosti
(`trimf`), 9 pravidiel a ťažiskovú defuzzifikáciu `centroid`. Operátor AND je realizovaný minimom, OR
maximom, agregácia maximom. **Implikácia je súčin (`prod`)**, nie minimum, a týka sa všetkých
variantov. Dôvod: pri implikácii `min` sú krajné funkcie príslušnosti výstupu polovičné
trojuholníky, ktoré rozsah premennej odreže, a ťažisko orezanej plochy sa potom pri zmene
úrovne orezania posúva. Výsledný čas prania nebol monotónny voči hmotnosti (pri najmenšom
zašpinení najprv vzrástol a potom klesol), čo nezodpovedá procesu. Pri implikácii `prod` sa výstupná
plocha iba škáluje a tento problém zmizne.

Pravidlá vychádzajú z indexov funkcií príslušnosti: pre hmotnosť $i$ a zašpinenie $j$
(počítané od 0 v poradí od najmenšej hodnoty) je index výstupu $\operatorname{round}(0{,}4\,i + 0{,}6\,j)$.
Zašpinenie má teda väčšiu váhu než hmotnosť.

Modely vytvára skript `buildWasher.m` a nastavenie vybraného modelu sme overili v aplikácii Fuzzy Logic Designer (obr. 18 v časti Vybraný model).

*Tab. 1: Premenné základného modelu.*

| Premenná | Význam | Typ | Rozsah | Funkcie príslušnosti |
| :--- | :--- | :--- | :--- | :--- |
| `M` | hmotnosť bielizne | vstup | [1; 8] kg | `mala`, `stredna`, `velka` |
| `ZB` | zašpinenie bielizne | vstup | [20; 100] % | `nizke`, `stredne`, `vysoke` |
| `CP` | čas prania (cyklus) | výstup | [0; 120] min | `kratky`, `stredny`, `dlhy` |

## Referencia a kritérium výberu

Aby sme mohli o „optimálnom“ modeli vôbec rozhodnúť, potrebujeme mieru kvality. Žiadne namerané
údaje o praní nemáme, preto sme si zvolili vlastnú referenciu, ktorá slúži len ako meradlo:

$$CP_{ref} = 20 + 100\,(0{,}4\,m + 0{,}6\,z),\qquad m = \frac{M - 1}{7},\quad z = \frac{ZB - 20}{80}.$$

Ide o vlastný odhad autora (zvolená expertná závislosť, nie meranie): čas prania rastie
s hmotnosťou aj so zašpinením, pričom zašpinenie má väčší vplyv. Modely porovnávame s referenciou
na sieti 5 × 5 bodov rovnomerne rozložených po menovitých rozsahoch vstupov a hodnotíme RMSE a
maximálnu chybu. Pojem „optimálny“ tu teda znamená **najnižšie RMSE voči tejto referencii medzi
modelmi, ktorých výstup je monotónny** (neklesá s hmotnosťou ani so zašpinením, tolerancia
$10^{-6}$). Pre pranie je monotónnosť nutná podmienka: viac bielizne alebo špinavšia bielizeň
nemá skrátiť čas prania.

![Obr. 1: Referenčná závislosť $CP_{ref}(M, ZB)$ (vlastný odhad autora)](img/z1/reference_surface.png)

*Obr. 1: Referenčná závislosť $CP_{ref}(M, ZB)$ (vlastný odhad autora)*

## Základný model

Základný model zodpovedá popisu vyššie. Premenné `M`, `ZB` a `CP` majú tieto funkcie
príslušnosti a rozsahy:

![Obr. 2: Funkcie príslušnosti vstupu `M` (základný model)](img/z1/baseline_mf_M.png)

*Obr. 2: Funkcie príslušnosti vstupu `M` (základný model)*

![Obr. 3: Funkcie príslušnosti vstupu `ZB` (základný model)](img/z1/baseline_mf_ZB.png)

*Obr. 3: Funkcie príslušnosti vstupu `ZB` (základný model)*

![Obr. 4: Funkcie príslušnosti výstupu `CP` (základný model)](img/z1/baseline_mf_CP.png)

*Obr. 4: Funkcie príslušnosti výstupu `CP` (základný model)*

*Tab. 2: Báza pravidiel základného modelu (riadky: hmotnosť `M`, stĺpce: zašpinenie `ZB`, bunky: čas prania `CP`).*

| M / ZB | nizke | stredne | vysoke |
| :--- | :---: | :---: | :---: |
| **`mala`** | `kratky` | `stredny` | `stredny` |
| **`stredna`** | `kratky` | `stredny` | `dlhy` |
| **`velka`** | `stredny` | `stredny` | `dlhy` |

![Obr. 5: Plocha výstupu (vstupno-výstupná závislosť) základného modelu](img/z1/baseline_surface.png)

*Obr. 5: Plocha výstupu (vstupno-výstupná závislosť) základného modelu*

Základný model má RMSE 15,59 min a maximálnu chybu 34,60 min voči referencii; jeho výstup je monotónny.

## Varianty podľa zadania

### a) Funkcie príslušnosti a ich počet

Najprv meníme tvar a počet funkcií príslušnosti pri rovnakých rozsahoch, pravidlách a
defuzzifikácii: `gaussmf` s tromi funkciami, `trapmf` s tromi funkciami a `trimf` s piatimi
funkciami (25 pravidiel; k trom základným pribudnú krajné `velmi_*`).

*Tab. 3: Varianty a): zmena funkcií príslušnosti (prvý riadok je základný model).*

| Variant | MF | Tvar | Rozsahy | Pravidlá | Defuzz. | RMSE [min] | Max. chyba [min] | Monotónny |
| :--- | ---: | :--- | :--- | :--- | :--- | ---: | ---: | :---: |
| `baseline` | 3 | `trimf` | menovité | úplná (9) | `centroid` | 15,59 | 34,60 | áno |
| `mf_gauss3` | 3 | `gaussmf` | menovité | úplná (9) | `centroid` | 15,58 | 34,04 | nie |
| `mf_trap3` | 3 | `trapmf` | menovité | úplná (9) | `centroid` | 15,78 | 35,35 | áno |
| `mf_tri5` | 5 | `trimf` | menovité | úplná (25) | `centroid` | 12,91 | 25,00 | áno |

![Obr. 6: Plocha výstupu (vstupno-výstupná závislosť) variantu `mf_gauss3` (gaussovské funkcie, 3 na premennú)](img/z1/mf_gauss3_surface.png)

*Obr. 6: Plocha výstupu (vstupno-výstupná závislosť) variantu `mf_gauss3` (gaussovské funkcie, 3 na premennú)*

![Obr. 7: Plocha výstupu (vstupno-výstupná závislosť) variantu `mf_trap3` (lichobežníkové funkcie, 3 na premennú)](img/z1/mf_trap3_surface.png)

*Obr. 7: Plocha výstupu (vstupno-výstupná závislosť) variantu `mf_trap3` (lichobežníkové funkcie, 3 na premennú)*

![Obr. 8: Plocha výstupu (vstupno-výstupná závislosť) variantu `mf_tri5` (trojuholníkové funkcie, 5 na premennú)](img/z1/mf_tri5_surface.png)

*Obr. 8: Plocha výstupu (vstupno-výstupná závislosť) variantu `mf_tri5` (trojuholníkové funkcie, 5 na premennú)*

Variant `mf_gauss3` má síce takmer rovnaké RMSE ako základný model, ale nie je monotónny (podrobnosti sú v súhrne nižšie).

### b) Rozsahy premenných

Ďalej zmeníme rozsahy premenných. Pôvodné (menovité) rozsahy sú $M \in [1, 8]$ kg,
$ZB \in [20, 100]$ %, $CP \in [0, 120]$ min. V rozšírenom variante sú
$M \in [0, 10]$ kg, $ZB \in [0, 100]$ %, $CP \in [0, 150]$ min. Funkcie príslušnosti sa
prispôsobia novým rozsahom, testovacie body zostávajú v menovitých rozsahoch.

*Tab. 4: Variant b): rozšírené rozsahy (prvý riadok je základný model).*

| Variant | MF | Tvar | Rozsahy | Pravidlá | Defuzz. | RMSE [min] | Max. chyba [min] | Monotónny |
| :--- | ---: | :--- | :--- | :--- | :--- | ---: | ---: | :---: |
| `baseline` | 3 | `trimf` | menovité | úplná (9) | `centroid` | 15,59 | 34,60 | áno |
| `range_wide` | 3 | `trimf` | rozšírené | úplná (9) | `centroid` | 17,20 | 38,11 | nie |

![Obr. 9: Plocha výstupu (vstupno-výstupná závislosť) variantu `range_wide` (rozšírené rozsahy)](img/z1/range_wide_surface.png)

*Obr. 9: Plocha výstupu (vstupno-výstupná závislosť) variantu `range_wide` (rozšírené rozsahy)*

Rozšírenie rozsahov zhoršilo RMSE a výstup variantu `range_wide` už nie je monotónny (podrobnosti sú v súhrne nižšie).

### c) Počet a podoba pravidiel

Tretia skupina mení počet pravidiel pri troch trojuholníkových funkciách príslušnosti na premennú. Úplná báza má
9 pravidiel (základný model). Zredukovaná báza má 5 pravidiel:

1. Ak ZB je `nizke`, potom CP je `kratky`.
2. Ak ZB je `stredne`, potom CP je `stredny`.
3. Ak ZB je `vysoke`, potom CP je `dlhy`.
4. Ak M je `velka` a ZB je `nizke`, potom CP je `stredny`.
5. Ak M je `mala` a ZB je `vysoke`, potom CP je `stredny`.

Minimálna báza má 3 pravidlá, ktoré opisujú len závislosť od zašpinenia:

1. Ak ZB je `nizke`, potom CP je `kratky`.
2. Ak ZB je `stredne`, potom CP je `stredny`.
3. Ak ZB je `vysoke`, potom CP je `dlhy`.

*Tab. 5: Varianty c): zmena počtu pravidiel (prvý riadok je základný model).*

| Variant | MF | Tvar | Rozsahy | Pravidlá | Defuzz. | RMSE [min] | Max. chyba [min] | Monotónny |
| :--- | ---: | :--- | :--- | :--- | :--- | ---: | ---: | :---: |
| `baseline` | 3 | `trimf` | menovité | úplná (9) | `centroid` | 15,59 | 34,60 | áno |
| `rules_reduced` | 3 | `trimf` | menovité | zredukovaná (5) | `centroid` | 15,64 | 34,60 | áno |
| `rules_minimal` | 3 | `trimf` | menovité | minimálna (3) | `centroid` | 18,75 | 40,40 | áno |

![Obr. 10: Plocha výstupu (vstupno-výstupná závislosť) variantu `rules_reduced`](img/z1/rules_reduced_surface.png)

*Obr. 10: Plocha výstupu (vstupno-výstupná závislosť) variantu `rules_reduced`*

![Obr. 11: Plocha výstupu (vstupno-výstupná závislosť) variantu `rules_minimal`](img/z1/rules_minimal_surface.png)

*Obr. 11: Plocha výstupu (vstupno-výstupná závislosť) variantu `rules_minimal`*

### d) Defuzzifikačná metóda

Nakoniec meníme defuzzifikačnú metódu pri základnom modeli: `centroid` (základ), `bisector`
(hodnota, ktorá delí plochu pod agregovanou funkciou na dve rovnaké časti), `mom`, `som` a `lom` (stred, najmenšia a najväčšia hodnota z
množiny, na ktorej agregovaná funkcia dosahuje maximum). Metódy `mom`, `som` a `lom` dávajú len hrubo stupňovitý výstup:
na sieti 5 × 5 bodov nadobúda `mom` iba 5 rôznych hodnôt (0, 30, 60, 90, 120 min); `som` nadobúda iba 3 rôzne hodnoty (0, 60, 120 min); `lom` nadobúda iba 3 rôzne hodnoty (0, 60, 120 min). Čas prania sa tak mení skokovo (pri malej a čistej bielizni vychádza dokonca 0 min), preto tieto metódy nie sú vhodné
pre plynulé riadenie, aj keď je ich výstup formálne monotónny. Obrázok ukazuje čas prania pozdĺž uhlopriečky od $(M, ZB) = (1\ \text{kg}, 20\ \%)$ po
$(8\ \text{kg}, 100\ \%)$.

*Tab. 6: Varianty d): zmena defuzzifikácie (prvý riadok je základný model).*

| Variant | MF | Tvar | Rozsahy | Pravidlá | Defuzz. | RMSE [min] | Max. chyba [min] | Monotónny |
| :--- | ---: | :--- | :--- | :--- | :--- | ---: | ---: | :---: |
| `baseline` | 3 | `trimf` | menovité | úplná (9) | `centroid` | 15,59 | 34,60 | áno |
| `defuzz_bisector` | 3 | `trimf` | menovité | úplná (9) | `bisector` | 16,20 | 36,60 | áno |
| `defuzz_mom` | 3 | `trimf` | menovité | úplná (9) | `mom` | 18,49 | 40,00 | áno |
| `defuzz_som` | 3 | `trimf` | menovité | úplná (9) | `som` | 30,69 | 65,00 | áno |
| `defuzz_lom` | 3 | `trimf` | menovité | úplná (9) | `lom` | 21,49 | 45,00 | áno |

![Obr. 12: Čas prania pozdĺž uhlopriečky pre päť defuzzifikačných metód](img/z1/compare_defuzz.png)

*Obr. 12: Čas prania pozdĺž uhlopriečky pre päť defuzzifikačných metód*

![Obr. 13: Plocha výstupu (vstupno-výstupná závislosť) variantu `defuzz_bisector`](img/z1/defuzz_bisector_surface.png)

*Obr. 13: Plocha výstupu (vstupno-výstupná závislosť) variantu `defuzz_bisector`*

![Obr. 14: Plocha výstupu (vstupno-výstupná závislosť) variantu `defuzz_mom`](img/z1/defuzz_mom_surface.png)

*Obr. 14: Plocha výstupu (vstupno-výstupná závislosť) variantu `defuzz_mom`*

![Obr. 15: Plocha výstupu (vstupno-výstupná závislosť) variantu `defuzz_som`](img/z1/defuzz_som_surface.png)

*Obr. 15: Plocha výstupu (vstupno-výstupná závislosť) variantu `defuzz_som`*

![Obr. 16: Plocha výstupu (vstupno-výstupná závislosť) variantu `defuzz_lom`](img/z1/defuzz_lom_surface.png)

*Obr. 16: Plocha výstupu (vstupno-výstupná závislosť) variantu `defuzz_lom`*

## Súhrn výsledkov

*Tab. 7: Všetky varianty a ich chyba voči referencii.*

| Variant | Skupina | RMSE [min] | Max. chyba [min] | Monotónny |
| :--- | :--- | ---: | ---: | :---: |
| `baseline` | baseline | 15,59 | 34,60 | áno |
| `mf_gauss3` | mf | 15,58 | 34,04 | nie |
| `mf_trap3` | mf | 15,78 | 35,35 | áno |
| `mf_tri5` | mf | 12,91 | 25,00 | áno |
| `range_wide` | range | 17,20 | 38,11 | nie |
| `rules_reduced` | rules | 15,64 | 34,60 | áno |
| `rules_minimal` | rules | 18,75 | 40,40 | áno |
| `defuzz_bisector` | defuzz | 16,20 | 36,60 | áno |
| `defuzz_mom` | defuzz | 18,49 | 40,00 | áno |
| `defuzz_som` | defuzz | 30,69 | 65,00 | áno |
| `defuzz_lom` | defuzz | 21,49 | 45,00 | áno |

![Obr. 17: RMSE všetkých variantov voči referencii](img/z1/compare_rmse.png)

*Obr. 17: RMSE všetkých variantov voči referencii*

Súhrn všetkých variantov je v tabuľke a v stĺpcovom grafe. Najnižšie RMSE spomedzi všetkých
variantov (aj nemonotónnych) má `mf_tri5` (12,91 min). Monotónne nie sú dva varianty:
`mf_gauss3` a `range_wide`.

V týchto modeloch výstup niekde klesá, hoci vstup rastie:

- `mf_gauss3`: pri $ZB = 20$ % klesne $CP$ z 25,89 na 22,54 min, keď hmotnosť vzrastie z 2,75 na 4,5 kg.
- `range_wide`: pri $ZB = 20$ % klesne $CP$ z 57,20 na 55,80 min, keď hmotnosť vzrastie z 2,75 na 4,5 kg.

Fyzikálne to znamená, že pri týchto modeloch by po pridaní bielizne alebo pri väčšom zašpinení
práčka prala kratšie, a také správanie je neprijateľné. Preto ich nevyberáme, hoci `mf_gauss3` má chybu porovnateľnú so základným modelom. Medzi monotónnymi variantmi je najlepší `mf_tri5`.

Pre päť pomenovaných testovacích bodov (malá a čistá, malá a špinavá, stredná, veľká a čistá,
veľká a špinavá bielizeň) porovnávame výstup všetkých variantov s referenciou. Body ležia
vo vnútri menovitých rozsahov.

*Tab. 8: Testovacie body: čas prania $CP$ [min] podľa referencie a jednotlivých variantov.*

| Variant | `mala_cista` (M = 1,5, ZB = 30) | `mala_spinava` (M = 2, ZB = 90) | `stredna` (M = 4,5, ZB = 60) | `velka_cista` (M = 7,5, ZB = 25) | `velka_spinava` (M = 7, ZB = 95) |
| :--- | ---: | ---: | ---: | ---: | ---: |
| **referencia** | 30,36 | 78,21 | 70,00 | 60,89 | 110,54 |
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

Ako „optimálny“ sme podľa uvedeného kritéria vybrali model `mf_tri5` (5 funkcií
príslušnosti `trimf` na každú premennú, 25 pravidiel, defuzzifikácia `centroid`).
Má najnižšie RMSE (12,91 min) a maximálnu chybu 25,00 min medzi všetkými monotónnymi
variantmi, pričom základný model má RMSE 15,59 min. Dôvodom je jemnejšie delenie vstupov a výstupu na 5
funkcií príslušnosti, vďaka ktorému sa výstup viac priblíži lineárnej referencii.

Výber sme overili aj graficky v zobrazení Rule Inference (obr. 26): pre zadané vstupy vidno, ktoré pravidlá sa aktivujú a ako z nich vzniká výstup, a plocha výstupu (obr. 27) potvrdzuje, že čas prania rastie s hmotnosťou aj so zašpinením.

![Obr. 18: Fuzzy Logic Designer: vybraný model (vstupy `M`, `ZB`, výstup `CP`)](img/z1/gui_fis.png)

*Obr. 18: Fuzzy Logic Designer: vybraný model (vstupy `M`, `ZB`, výstup `CP`)*

![Obr. 19: Membership Function (MF) Editor: vstup `M`](img/z1/gui_mf_M.png)

*Obr. 19: Membership Function (MF) Editor: vstup `M`*

![Obr. 20: Funkcie príslušnosti vstupu `M` vybraného modelu](img/z1/mf_tri5_mf_M.png)

*Obr. 20: Funkcie príslušnosti vstupu `M` vybraného modelu*

![Obr. 21: Membership Function (MF) Editor: vstup `ZB`](img/z1/gui_mf_ZB.png)

*Obr. 21: Membership Function (MF) Editor: vstup `ZB`*

![Obr. 22: Funkcie príslušnosti vstupu `ZB` vybraného modelu](img/z1/mf_tri5_mf_ZB.png)

*Obr. 22: Funkcie príslušnosti vstupu `ZB` vybraného modelu*

![Obr. 23: Membership Function (MF) Editor: výstup `CP`](img/z1/gui_mf_CP.png)

*Obr. 23: Membership Function (MF) Editor: výstup `CP`*

![Obr. 24: Funkcie príslušnosti výstupu `CP` vybraného modelu](img/z1/mf_tri5_mf_CP.png)

*Obr. 24: Funkcie príslušnosti výstupu `CP` vybraného modelu*

![Obr. 25: Rule Editor: pravidlá vybraného modelu](img/z1/gui_rules.png)

*Obr. 25: Rule Editor: pravidlá vybraného modelu*

*Tab. 9: Báza pravidiel vybraného modelu (riadky: `M`, stĺpce: `ZB`, bunky: `CP`).*

| M / ZB | velmi_nizke | nizke | stredne | vysoke | velmi_vysoke |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **`velmi_mala`** | `velmi_kratky` | `kratky` | `kratky` | `stredny` | `stredny` |
| **`mala`** | `velmi_kratky` | `kratky` | `stredny` | `stredny` | `dlhy` |
| **`stredna`** | `kratky` | `kratky` | `stredny` | `dlhy` | `dlhy` |
| **`velka`** | `kratky` | `stredny` | `stredny` | `dlhy` | `velmi_dlhy` |
| **`velmi_velka`** | `stredny` | `stredny` | `dlhy` | `dlhy` | `velmi_dlhy` |

![Obr. 26: Rule Inference: vybraný model pri $M = 4{,}5$ kg, $ZB = 60$ % (výstup $CP = 60$ min, referencia 70 min)](img/z1/gui_ruleview.png)

*Obr. 26: Rule Inference: vybraný model pri $M = 4{,}5$ kg, $ZB = 60$ % (výstup $CP = 60$ min, referencia 70 min)*

![Obr. 27: Control Surface: vybraný model](img/z1/gui_surface.png)

*Obr. 27: Control Surface: vybraný model*

![Obr. 28: Plocha výstupu (vstupno-výstupná závislosť) vybraného modelu](img/z1/mf_tri5_surface.png)

*Obr. 28: Plocha výstupu (vstupno-výstupná závislosť) vybraného modelu*

## Záver

Vytvorili sme a otestovali fuzzy model práčky (vstupy $M$, $ZB$, výstup $CP$) v 11
variantoch: pri zmene tvaru a počtu funkcií príslušnosti, rozsahov, počtu pravidiel a
defuzzifikačnej metódy. Vybraný „optimálny“ model je `mf_tri5` s RMSE 12,91 min a
maximálnou chybou 25,00 min voči vlastnej referencii $CP_{ref}$ (referencia je odhad autora,
nie meranie). Chyba je stále pomerne veľká, pretože ťažisková defuzzifikácia nedosiahne krajné hodnoty
rozsahu výstupu a 5 funkcií príslušnosti lineárnu referenciu len aproximuje. Výber je preto
relatívny: ide o najlepší z testovaných variantov, nie o absolútne optimum. Nemonotónne varianty (`mf_gauss3` a `range_wide`) sme vylúčili. Hrubo stupňovité výstupy
metód `mom`, `som` a `lom` nie sú vhodné pre plynulé riadenie. Zníženie počtu
pravidiel model nezlepšilo: zredukovaná báza má takmer rovnaké RMSE ako úplná, minimálna ho zhoršila
na 18,75 min.

<div style="page-break-after: always;"></div>

## Príloha: odovzdané súbory

Súčasťou odovzdania sú tieto súbory (cesty sú relatívne ku koreňu projektu).

**Spustenie.** V MATLABe (R2026b, Fuzzy Logic Toolbox) z koreňa projektu: `run('zadanie_1/run_zadanie1.m')`; výstupy vzniknú v `zadanie_1/out/`. Testy: `runtests('zadanie_1/tests')`.

Všetky obrázky sú v tejto správe (v priečinku `odovzdanie/img/z1/`); generuje ich `run_zadanie1.m` do `out/`, snímky GUI sú v `zadanie_1/gui/`.

**Skripty a funkcie MATLAB**

- `zadanie_1/buildWasher.m` – zostavenie fuzzy modelu práčky (varianty podľa zadania)
- `zadanie_1/evalWasher.m` – vyhodnotenie modelu voči referencii (RMSE, maximálna chyba, monotónnosť)
- `zadanie_1/refCP.m` – referenčná závislosť času prania
- `zadanie_1/run_zadanie1.m` – hlavný skript: vytvorí a vyhodnotí všetky varianty, zapíše tabuľky a obrázky do `out/`

**Testy**

- `zadanie_1/tests/test_zadanie1.m` – testy (`runtests`)

**Fuzzy modely**

- `zadanie_1/out/baseline.fis` – model vo formáte FIS
- `zadanie_1/out/defuzz_bisector.fis` – model vo formáte FIS
- `zadanie_1/out/defuzz_lom.fis` – model vo formáte FIS
- `zadanie_1/out/defuzz_mom.fis` – model vo formáte FIS
- `zadanie_1/out/defuzz_som.fis` – model vo formáte FIS
- `zadanie_1/out/mf_gauss3.fis` – model vo formáte FIS
- `zadanie_1/out/mf_trap3.fis` – model vo formáte FIS
- `zadanie_1/out/mf_tri5.fis` – model vo formáte FIS
- `zadanie_1/out/range_wide.fis` – model vo formáte FIS
- `zadanie_1/out/rules_minimal.fis` – model vo formáte FIS
- `zadanie_1/out/rules_reduced.fis` – model vo formáte FIS

**Tabuľky**

- `zadanie_1/out/baseline_grid.csv` – výstup modelu na sieti testovacích bodov
- `zadanie_1/out/baseline_rules.csv` – báza pravidiel (tabuľka)
- `zadanie_1/out/defuzz_bisector_grid.csv` – výstup modelu na sieti testovacích bodov
- `zadanie_1/out/defuzz_lom_grid.csv` – výstup modelu na sieti testovacích bodov
- `zadanie_1/out/defuzz_mom_grid.csv` – výstup modelu na sieti testovacích bodov
- `zadanie_1/out/defuzz_som_grid.csv` – výstup modelu na sieti testovacích bodov
- `zadanie_1/out/mf_gauss3_grid.csv` – výstup modelu na sieti testovacích bodov
- `zadanie_1/out/mf_trap3_grid.csv` – výstup modelu na sieti testovacích bodov
- `zadanie_1/out/mf_tri5_grid.csv` – výstup modelu na sieti testovacích bodov
- `zadanie_1/out/mf_tri5_rules.csv` – báza pravidiel (tabuľka)
- `zadanie_1/out/range_wide_grid.csv` – výstup modelu na sieti testovacích bodov
- `zadanie_1/out/results.csv` – súhrnná tabuľka výsledkov
- `zadanie_1/out/rules_minimal_grid.csv` – výstup modelu na sieti testovacích bodov
- `zadanie_1/out/rules_reduced_grid.csv` – výstup modelu na sieti testovacích bodov
- `zadanie_1/out/testpoints.csv` – výstup variantov v pomenovaných testovacích bodoch
- `zadanie_1/out/best.txt` – identifikátor vybraného modelu
