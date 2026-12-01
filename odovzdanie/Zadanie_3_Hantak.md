# Kontroling

## Zadanie III

### Riadenie procesov v uzavretej slučke s využitím fuzzy kontrolérov

**Autor:** Alex Hanták  
**Akademický rok:** ZS 2026/2027

<div style="page-break-after: always;"></div>

## Zadanie

Úlohou je navrhnúť a v prostredí Matlab-Simulink odsimulovať riadenie zadaného procesu
pomocou fuzzy kontroléra. Potrebujeme simulačnú schému s regulačnou slučkou a spätnou väzbou,
fuzzy kontrolér s dvoma vstupmi (regulačná odchýlka $e = r - y$ a jej zmena $de$) a štyri
rôzne kontroléry: s 3 + 3 funkciami príslušnosti vstupov a 5 funkciami výstupu a s 5 + 5
funkciami príslušnosti vstupov a 5 funkciami výstupu, v tvaroch `trimf` alebo `gaussmf`.
Kvalitu riadenia vyhodnotíme pomocou maximálneho preregulovania (%) a doby regulácie (s)
a nakreslíme priebehy výstupu spolu so žiadanou hodnotou.

## Riadený proces a regulačná slučka

Riadený proces je systém prvého rádu

$$P(s) = \frac{2{,}3}{37\,s + 1},$$

teda s zosilnením $b = 2{,}3$ a časovou konštantou $a = 37$ s. Žiadanou hodnotou je jednotkový
skok $r$ v čase $t = 0$.

![Obr. 1: Simulink: model regulačnej slučky s fuzzy kontrolérom](img/z3/gui_model.png)

*Obr. 1: Simulink: model regulačnej slučky s fuzzy kontrolérom*

![Obr. 2: Blok schéma regulačnej slučky vo Simulinku](img/z3/model.png)

*Obr. 2: Blok schéma regulačnej slučky vo Simulinku*

Regulačná slučka je zostavená v Simulinku podľa obrázka. Odchýlka $e = r - y$ sa vynásobí
zosilnením `Ke` a obmedzí na rozsah $[-1, 1]$. Jej zmenu získame filtrovanou deriváciou
$s/(0{,}5\,s + 1)$, vynásobenou zosilnením `Kde` a tiež obmedzenou na $[-1, 1]$. Obe
normované veličiny vstupujú do fuzzy kontroléra. Všetky premenné kontroléra (`e`, `de`, `du`)
majú rozsah $[-1, 1]$.

**Prečo výstup kontroléra integrujeme.** Výstup fuzzy kontroléra nie je priamo akčný zásah $u$,
ale jeho prírastok (rýchlosť zmeny) `du`, ktorý sa po vynásobení zosilnením `Ku` integruje:
$u = \int Ku \cdot du\ dt$. Dôvod je v tom, že kontrolér závislý iba od $e$ a $de$ by
na procese prvého rádu zanechal trvalú regulačnú odchýlku. V ustálenom stave je $de = 0$
a symetrická báza pravidiel dáva pri $e = 0$ nulový výstup. Aby sa však výstup procesu ustálil
na hodnote $y = 1$, treba trvalo nenulový zásah $u = 1/2{,}3 \approx 0{,}43$, a ten by pri $e = 0$
kontrolér nevedel vytvoriť. S integrátorom sa zásah $u$ mení dovtedy, kým
je $e \neq 0$, takže v ustálenom stave nastane $e = 0$ (štruktúra typu PI).

*Tab. 1: Zosilnenia použité pre všetky kontroléry.*

| Ke | Kde | Ku |
| :--- | ---: | ---: |
| 1 | 20 | 0,2 |

Zosilnenia `Ke`, `Kde` a `Ku` sú pre všetky štyri kontroléry rovnaké, aby porovnanie
ukázalo vplyv samotného fuzzy kontroléra (počtu a tvaru funkcií príslušnosti a počtu
pravidiel), nie ladenia. Zosilnenie `Ku` sme raz doladili z počiatočnej hodnoty 0,08
na hodnotu v tabuľke tak, aby sa všetky štyri kontroléry ustálili do 150 s.

## Návrh fuzzy kontrolérov

Kontroléry sú typu Mamdani (AND a implikácia minimum, OR a agregácia maximum, defuzzifikácia
`centroid`). Funkcie príslušnosti sú rozložené rovnomerne na intervale $[-1, 1]$; trojuholníky
siahajú po stredy susedov, gaussovské funkcie majú šírku zvolenú tak, že sa susedné pretínajú
vo výške 0,5. Funkcie príslušnosti sa volajú `N`, `Z`, `P` (3 funkcie) a `NB`, `NS`, `Z`,
`PS`, `PB` (5 funkcií).

**Báza pravidiel.** Každej vstupnej funkcii príslušnosti priradíme označený index
(pre 3 funkcie $-1, 0, 1$, pre 5 funkcií $-2, \dots, 2$). Výstupná funkcia pravidla má index

$$i_{du} = \operatorname{clamp}(i_e + i_{de},\ -2,\ 2),$$

čo zodpovedá funkciám `NB`, `NS`, `Z`, `PS`, `PB`. Pravidlá sú spojené operátorom AND
a majú váhu 1. Báza je teda symetrická a zosilňuje zásah vtedy, keď sa odchýlka aj jej zmena
zhodne vychyľujú na tú istú stranu.

*Tab. 2: Prehľad navrhnutých kontrolérov.*

| Kontrolér | MF `e` | MF `de` | MF `du` | Tvar MF | Pravidlá |
| :--- | ---: | ---: | ---: | :--- | ---: |
| `A_tri` | 3 | 3 | 5 | `trimf` | 9 |
| `A_gauss` | 3 | 3 | 5 | `gaussmf` | 9 |
| `B_tri` | 5 | 5 | 5 | `trimf` | 25 |
| `B_gauss` | 5 | 5 | 5 | `gaussmf` | 25 |

### Kontrolér `A_tri`

Kontrolér `A_tri` má pre `e` 3 funkcie príslušnosti, pre `de` 3 a pre `du` 5
(`trimf`) a 9 pravidiel. Pri jednotkovom skoku dosiahol preregulovanie
0 % a dobu regulácie 69,83 s.

![Obr. 3: Funkcie príslušnosti kontroléra `A_tri` (`e`, `de`, `du`)](img/z3/A_tri_mf.png)

*Obr. 3: Funkcie príslušnosti kontroléra `A_tri` (`e`, `de`, `du`)*

*Tab. 3: Báza pravidiel kontroléra `A_tri` (riadky: `e`, stĺpce: `de`, bunky: `du`).*

| e / de | N | Z | P |
| :--- | :---: | :---: | :---: |
| **`N`** | `NB` | `NS` | `Z` |
| **`Z`** | `NS` | `Z` | `PS` |
| **`P`** | `Z` | `PS` | `PB` |

![Obr. 4: Prechodová plocha kontroléra `A_tri`](img/z3/A_tri_surface.png)

*Obr. 4: Prechodová plocha kontroléra `A_tri`*

![Obr. 5: Prechodová charakteristika regulácie s kontrolérom `A_tri`](img/z3/A_tri_response.png)

*Obr. 5: Prechodová charakteristika regulácie s kontrolérom `A_tri`*

### Kontrolér `A_gauss`

Kontrolér `A_gauss` má pre `e` 3 funkcie príslušnosti, pre `de` 3 a pre `du` 5
(`gaussmf`) a 9 pravidiel. Pri jednotkovom skoku dosiahol preregulovanie
0,9717 % a dobu regulácie 62,25 s.

![Obr. 6: Funkcie príslušnosti kontroléra `A_gauss` (`e`, `de`, `du`)](img/z3/A_gauss_mf.png)

*Obr. 6: Funkcie príslušnosti kontroléra `A_gauss` (`e`, `de`, `du`)*

*Tab. 4: Báza pravidiel kontroléra `A_gauss` (riadky: `e`, stĺpce: `de`, bunky: `du`).*

| e / de | N | Z | P |
| :--- | :---: | :---: | :---: |
| **`N`** | `NB` | `NS` | `Z` |
| **`Z`** | `NS` | `Z` | `PS` |
| **`P`** | `Z` | `PS` | `PB` |

![Obr. 7: Prechodová plocha kontroléra `A_gauss`](img/z3/A_gauss_surface.png)

*Obr. 7: Prechodová plocha kontroléra `A_gauss`*

![Obr. 8: Prechodová charakteristika regulácie s kontrolérom `A_gauss`](img/z3/A_gauss_response.png)

*Obr. 8: Prechodová charakteristika regulácie s kontrolérom `A_gauss`*

### Kontrolér `B_tri`

Kontrolér `B_tri` má pre `e` 5 funkcií príslušnosti, pre `de` 5 a pre `du` 5
(`trimf`) a 25 pravidiel. Pri jednotkovom skoku dosiahol preregulovanie
0 % a dobu regulácie 75,73 s.

![Obr. 9: Fuzzy Logic Designer: kontrolér `B_tri` (vstupy `e`, `de`, výstup `du`)](img/z3/gui_fis.png)

*Obr. 9: Fuzzy Logic Designer: kontrolér `B_tri` (vstupy `e`, `de`, výstup `du`)*

![Obr. 10: Membership Function Editor: vstup `e` kontroléra `B_tri`](img/z3/gui_mf_e.png)

*Obr. 10: Membership Function Editor: vstup `e` kontroléra `B_tri`*

![Obr. 11: Membership Function Editor: vstup `de` kontroléra `B_tri`](img/z3/gui_mf_de.png)

*Obr. 11: Membership Function Editor: vstup `de` kontroléra `B_tri`*

![Obr. 12: Membership Function Editor: výstup `du` kontroléra `B_tri`](img/z3/gui_mf_du.png)

*Obr. 12: Membership Function Editor: výstup `du` kontroléra `B_tri`*

![Obr. 13: Funkcie príslušnosti kontroléra `B_tri` (`e`, `de`, `du`)](img/z3/B_tri_mf.png)

*Obr. 13: Funkcie príslušnosti kontroléra `B_tri` (`e`, `de`, `du`)*

![Obr. 14: Rule Editor: pravidlá kontroléra `B_tri`](img/z3/gui_rules.png)

*Obr. 14: Rule Editor: pravidlá kontroléra `B_tri`*

*Tab. 5: Báza pravidiel kontroléra `B_tri` (riadky: `e`, stĺpce: `de`, bunky: `du`).*

| e / de | NB | NS | Z | PS | PB |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **`NB`** | `NB` | `NB` | `NB` | `NS` | `Z` |
| **`NS`** | `NB` | `NB` | `NS` | `Z` | `PS` |
| **`Z`** | `NB` | `NS` | `Z` | `PS` | `PB` |
| **`PS`** | `NS` | `Z` | `PS` | `PB` | `PB` |
| **`PB`** | `Z` | `PS` | `PB` | `PB` | `PB` |

![Obr. 15: Prechodová plocha kontroléra `B_tri`](img/z3/B_tri_surface.png)

*Obr. 15: Prechodová plocha kontroléra `B_tri`*

![Obr. 16: Prechodová charakteristika regulácie s kontrolérom `B_tri`](img/z3/B_tri_response.png)

*Obr. 16: Prechodová charakteristika regulácie s kontrolérom `B_tri`*

### Kontrolér `B_gauss`

Kontrolér `B_gauss` má pre `e` 5 funkcií príslušnosti, pre `de` 5 a pre `du` 5
(`gaussmf`) a 25 pravidiel. Pri jednotkovom skoku dosiahol preregulovanie
0,000413 % a dobu regulácie 72,43 s.

![Obr. 17: Funkcie príslušnosti kontroléra `B_gauss` (`e`, `de`, `du`)](img/z3/B_gauss_mf.png)

*Obr. 17: Funkcie príslušnosti kontroléra `B_gauss` (`e`, `de`, `du`)*

*Tab. 6: Báza pravidiel kontroléra `B_gauss` (riadky: `e`, stĺpce: `de`, bunky: `du`).*

| e / de | NB | NS | Z | PS | PB |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **`NB`** | `NB` | `NB` | `NB` | `NS` | `Z` |
| **`NS`** | `NB` | `NB` | `NS` | `Z` | `PS` |
| **`Z`** | `NB` | `NS` | `Z` | `PS` | `PB` |
| **`PS`** | `NS` | `Z` | `PS` | `PB` | `PB` |
| **`PB`** | `Z` | `PS` | `PB` | `PB` | `PB` |

![Obr. 18: Prechodová plocha kontroléra `B_gauss`](img/z3/B_gauss_surface.png)

*Obr. 18: Prechodová plocha kontroléra `B_gauss`*

![Obr. 19: Prechodová charakteristika regulácie s kontrolérom `B_gauss`](img/z3/B_gauss_response.png)

*Obr. 19: Prechodová charakteristika regulácie s kontrolérom `B_gauss`*

## Porovnanie kontrolérov

*Tab. 7: Kvalita regulácie (jednotkový skok, pásmo ±2 %).*

| Kontrolér | Preregulovanie [%] | Doba regulácie [s] | Ustálená odchýlka |
| :--- | ---: | ---: | ---: |
| `A_tri` | 0 | 69,83 | 3,0·10⁻⁸ |
| `A_gauss` | 0,9717 | 62,25 | 2,3·10⁻⁶ |
| `B_tri` | 0 | 75,73 | 1,7·10⁻⁷ |
| `B_gauss` | 0,000413 | 72,43 | 0 |

Preregulovanie je $\max(0,\ \max y - 1)\cdot 100$ %. Dobou regulácie je posledný okamih, keď je $|y - 1| > 0{,}02$.

![Obr. 20: Priebehy výstupu všetkých štyroch kontrolérov a žiadaná hodnota](img/z3/compare_response.png)

*Obr. 20: Priebehy výstupu všetkých štyroch kontrolérov a žiadaná hodnota*

![Obr. 21: Akčné zásahy všetkých štyroch kontrolérov](img/z3/compare_u.png)

*Obr. 21: Akčné zásahy všetkých štyroch kontrolérov*

Všetky štyri kontroléry riadia proces bez trvalej regulačnej odchýlky (ustálená odchýlka je
najviac 2,3·10⁻⁶) a ustália sa v rozmedzí 62,25 až 75,73 s. Rozdiely medzi nimi
sú malé. Najrýchlejší je `A_gauss` (62,25 s), ale s preregulovaním 0,9717 %.
Najrýchlejší bez preregulovania je `A_tri` (69,83 s). Variant s 5 + 5 funkciami
príslušnosti a 25 pravidlami nie je v tomto návrhu rýchlejší než variant s 3 + 3 funkciami a 9 pravidlami
(doby regulácie 75,73 a 72,43 s oproti 69,83 a 62,25 s). Gaussovské funkcie majú pri rovnakom počte
funkcií kratšiu dobu regulácie než trojuholníkové; pri `A_gauss` je to za cenu preregulovania 0,9717 %.

## Záver

Navrhli sme fuzzy regulačnú slučku pre proces $P(s) = 2{,}3/(37s+1)$ a porovnali štyri
kontroléry (3 + 3 a 5 + 5 funkcií príslušnosti, `trimf` a `gaussmf`) pri rovnakých zosilneniach
`Ke` = 1, `Kde` = 20, `Ku` = 0,2. Výstup kontroléra je prírastok akčného zásahu,
ktorý sa integruje, inak by na procese prvého rádu zostala regulačná odchýlka. Všetky kontroléry
ustália výstup na žiadanej hodnote; doba regulácie je 62,25 až 75,73 s a preregulovanie
najviac 0,9717 %. Ak rozhoduje doba regulácie, je najlepší `A_gauss` (62,25 s,
preregulovanie 0,9717 %). Ak sa vyžaduje regulácia bez preregulovania, je najlepší
`A_tri` (69,83 s).

<div style="page-break-after: always;"></div>

## Príloha: odovzdané súbory

Súčasťou odovzdania sú tieto súbory (cesty sú relatívne ku koreňu projektu).

**Matlab skripty a model Simulink**

- `zadanie_3/buildController.m` – skript projektu
- `zadanie_3/buildLoopModel.m` – skript projektu
- `zadanie_3/printLoopModel.m` – skript projektu
- `zadanie_3/runLoop.m` – skript projektu
- `zadanie_3/run_zadanie3.m` – skript projektu
- `zadanie_3/stepMetrics.m` – skript projektu
- `zadanie_3/fuzzy_loop.slx` – simulačný model

**Fuzzy kontroléry**

- `zadanie_3/out/A_gauss.fis` – kontrolér vo formáte FIS
- `zadanie_3/out/A_tri.fis` – kontrolér vo formáte FIS
- `zadanie_3/out/B_gauss.fis` – kontrolér vo formáte FIS
- `zadanie_3/out/B_tri.fis` – kontrolér vo formáte FIS

**Tabuľky**

- `zadanie_3/out/A_gauss_rules.csv` – výsledky vo formáte CSV
- `zadanie_3/out/A_tri_rules.csv` – výsledky vo formáte CSV
- `zadanie_3/out/B_gauss_rules.csv` – výsledky vo formáte CSV
- `zadanie_3/out/B_tri_rules.csv` – výsledky vo formáte CSV
- `zadanie_3/out/gains.csv` – výsledky vo formáte CSV
- `zadanie_3/out/results.csv` – výsledky vo formáte CSV

**Obrázky**

- `odovzdanie/img/z3/gui_model.png` – obrázok použitý v správe
- `odovzdanie/img/z3/model.png` – obrázok použitý v správe
- `odovzdanie/img/z3/A_tri_mf.png` – obrázok použitý v správe
- `odovzdanie/img/z3/A_tri_surface.png` – obrázok použitý v správe
- `odovzdanie/img/z3/A_tri_response.png` – obrázok použitý v správe
- `odovzdanie/img/z3/A_gauss_mf.png` – obrázok použitý v správe
- `odovzdanie/img/z3/A_gauss_surface.png` – obrázok použitý v správe
- `odovzdanie/img/z3/A_gauss_response.png` – obrázok použitý v správe
- `odovzdanie/img/z3/gui_fis.png` – obrázok použitý v správe
- `odovzdanie/img/z3/gui_mf_e.png` – obrázok použitý v správe
- `odovzdanie/img/z3/gui_mf_de.png` – obrázok použitý v správe
- `odovzdanie/img/z3/gui_mf_du.png` – obrázok použitý v správe
- `odovzdanie/img/z3/B_tri_mf.png` – obrázok použitý v správe
- `odovzdanie/img/z3/gui_rules.png` – obrázok použitý v správe
- `odovzdanie/img/z3/B_tri_surface.png` – obrázok použitý v správe
- `odovzdanie/img/z3/B_tri_response.png` – obrázok použitý v správe
- `odovzdanie/img/z3/B_gauss_mf.png` – obrázok použitý v správe
- `odovzdanie/img/z3/B_gauss_surface.png` – obrázok použitý v správe
- `odovzdanie/img/z3/B_gauss_response.png` – obrázok použitý v správe
- `odovzdanie/img/z3/compare_response.png` – obrázok použitý v správe
- `odovzdanie/img/z3/compare_u.png` – obrázok použitý v správe
