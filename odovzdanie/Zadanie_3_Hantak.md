# Kontroling

## Zadanie III

### Riadenie procesov v uzavretej slučke s využitím fuzzy kontrolérov

**Autor:** Alex Hanták  
**Akademický rok:** ZS 2026/2027

<div style="page-break-after: always;"></div>

## Zadanie

Úlohou bolo v MATLABe a Simulinku odsimulovať riadenie procesu v uzavretej slučke fuzzy
kontrolérom s dvoma vstupmi, odchýlkou $e = r - y$ a jej zmenou $de$. Porovnali sme štyri kontroléry
s 3 + 3 alebo 5 + 5 funkciami príslušnosti vstupov a 5 funkciami výstupu, v tvare `trimf`
alebo `gaussmf`, podľa maximálneho preregulovania (%) a doby regulácie (s).

## Riadený proces a regulačná slučka

Riadený proces je systém prvého rádu

$$P(s) = \frac{2{,}3}{37\,s + 1}$$

so zosilnením $b = 2{,}3$ a časovou konštantou $a = 37$ s. Žiadaná hodnota $r$ je jednotkový
skok v čase $t = 0$.

![Obr. 1: Simulink: model regulačnej slučky s fuzzy kontrolérom](img/z3/gui_model.png)

*Obr. 1: Simulink: model regulačnej slučky s fuzzy kontrolérom*

![Obr. 2: Bloková schéma regulačnej slučky v Simulinku](img/z3/model.png)

*Obr. 2: Bloková schéma regulačnej slučky v Simulinku*

Slučku sme zostavili v Simulinku. Odchýlku $e$ násobíme zosilnením `Ke`, jej zmenu $de$
dostaneme filtrovanou deriváciou $s/(0{,}5\,s + 1)$ a násobíme zosilnením `Kde`. Obe potom
obmedzíme na $[-1, 1]$, čo je aj rozsah všetkých premenných kontroléra (`e`, `de`, `du`).

Výstupom kontroléra je prírastok `du`, ktorý vynásobíme zosilnením `Ku` a integrujeme, až tak
dostaneme akčný zásah $u = \int Ku \cdot du\ dt$. Bez integrátora by symetrická báza pravidiel
pri $e = 0$ a $de = 0$ dala nulový zásah. Proces však na udržanie $y = 1$ potrebuje trvalý zásah
$u = 1/2{,}3 \approx 0{,}43$, takže by zostala trvalá regulačná odchýlka. S integrátorom sa $u$
mení, kým odchýlka neklesne na nulu (štruktúra typu PI).

*Tab. 1: Zosilnenia použité pre všetky kontroléry.*

| Ke | Kde | Ku |
| :--- | ---: | ---: |
| 1 | 20 | 0,2 |

Zosilnenia sú pre všetky kontroléry rovnaké, aby sme porovnávali len samotné fuzzy kontroléry.
`Ku` sme raz doladili z počiatočnej hodnoty 0,08 na hodnotu v tabuľke, aby sa všetky kontroléry
ustálili do 150 s.

## Návrh fuzzy kontrolérov

Kontroléry sú typu Mamdani (AND a implikácia minimum, OR a agregácia maximum, defuzzifikácia
`centroid`). Funkcie príslušnosti sú rozložené rovnomerne na $[-1, 1]$, trojuholníky siahajú po
stredy susedov a gaussovské funkcie sa so susedmi pretínajú vo výške 0,5. Pri troch funkciách
sa volajú `N`, `Z`, `P`, pri piatich `NB`, `NS`, `Z`, `PS`, `PB`.

Pravidlá sme vytvorili z indexov funkcií ($-1, 0, 1$ alebo $-2, \dots, 2$). Výstup pravidla
má index

$$i_{du} = \operatorname{clamp}(i_e + i_{de},\ -2,\ 2).$$

Všetky pravidlá používajú AND a majú váhu 1. Báza je symetrická a zásah zosilní, keď sa
odchýlka aj jej zmena vychyľujú na tú istú stranu.

*Tab. 2: Prehľad navrhnutých kontrolérov.*

| Kontrolér | MF `e` | MF `de` | MF `du` | Tvar MF | Pravidlá |
| :--- | ---: | ---: | ---: | :--- | ---: |
| `A_tri` | 3 | 3 | 5 | `trimf` | 9 |
| `A_gauss` | 3 | 3 | 5 | `gaussmf` | 9 |
| `B_tri` | 5 | 5 | 5 | `trimf` | 25 |
| `B_gauss` | 5 | 5 | 5 | `gaussmf` | 25 |

### Kontrolér `A_tri`

Kontrolér `A_tri` (3 + 3 + 5 funkcií `trimf`, 9 pravidiel) mal pri skoku
preregulovanie 0,00 % a dobu regulácie 69,83 s.

![Obr. 3: Funkcie príslušnosti kontroléra `A_tri` (`e`, `de`, `du`)](img/z3/A_tri_mf.png)

*Obr. 3: Funkcie príslušnosti kontroléra `A_tri` (`e`, `de`, `du`)*

*Tab. 3: Báza pravidiel kontroléra `A_tri` (riadky: `e`, stĺpce: `de`, bunky: `du`).*

| e / de | N | Z | P |
| :--- | :---: | :---: | :---: |
| `N` | `NB` | `NS` | `Z` |
| `Z` | `NS` | `Z` | `PS` |
| `P` | `Z` | `PS` | `PB` |

![Obr. 4: Riadiaca plocha kontroléra `A_tri` (výstup `du` v závislosti od `e` a `de`)](img/z3/A_tri_surface.png)

*Obr. 4: Riadiaca plocha kontroléra `A_tri` (výstup `du` v závislosti od `e` a `de`)*

![Obr. 5: Prechodová charakteristika regulácie s kontrolérom `A_tri`](img/z3/A_tri_response.png)

*Obr. 5: Prechodová charakteristika regulácie s kontrolérom `A_tri`*

### Kontrolér `A_gauss`

Kontrolér `A_gauss` (3 + 3 + 5 funkcií `gaussmf`, 9 pravidiel) mal pri skoku
preregulovanie 0,97 % a dobu regulácie 62,25 s.

![Obr. 6: Funkcie príslušnosti kontroléra `A_gauss` (`e`, `de`, `du`)](img/z3/A_gauss_mf.png)

*Obr. 6: Funkcie príslušnosti kontroléra `A_gauss` (`e`, `de`, `du`)*

*Tab. 4: Báza pravidiel kontroléra `A_gauss` (riadky: `e`, stĺpce: `de`, bunky: `du`).*

| e / de | N | Z | P |
| :--- | :---: | :---: | :---: |
| `N` | `NB` | `NS` | `Z` |
| `Z` | `NS` | `Z` | `PS` |
| `P` | `Z` | `PS` | `PB` |

![Obr. 7: Riadiaca plocha kontroléra `A_gauss` (výstup `du` v závislosti od `e` a `de`)](img/z3/A_gauss_surface.png)

*Obr. 7: Riadiaca plocha kontroléra `A_gauss` (výstup `du` v závislosti od `e` a `de`)*

![Obr. 8: Prechodová charakteristika regulácie s kontrolérom `A_gauss`](img/z3/A_gauss_response.png)

*Obr. 8: Prechodová charakteristika regulácie s kontrolérom `A_gauss`*

### Kontrolér `B_tri`

Kontrolér `B_tri` (5 + 5 + 5 funkcií `trimf`, 25 pravidiel) mal pri skoku
preregulovanie 0,00 % a dobu regulácie 75,73 s.

![Obr. 9: Fuzzy Logic Designer: kontrolér `B_tri` (vstupy `e`, `de`, výstup `du`)](img/z3/gui_fis.png)

*Obr. 9: Fuzzy Logic Designer: kontrolér `B_tri` (vstupy `e`, `de`, výstup `du`)*

![Obr. 10: Membership Function (MF) Editor: vstup `e` kontroléra `B_tri`](img/z3/gui_mf_e.png)

*Obr. 10: Membership Function (MF) Editor: vstup `e` kontroléra `B_tri`*

![Obr. 11: Membership Function (MF) Editor: vstup `de` kontroléra `B_tri`](img/z3/gui_mf_de.png)

*Obr. 11: Membership Function (MF) Editor: vstup `de` kontroléra `B_tri`*

![Obr. 12: Membership Function (MF) Editor: výstup `du` kontroléra `B_tri`](img/z3/gui_mf_du.png)

*Obr. 12: Membership Function (MF) Editor: výstup `du` kontroléra `B_tri`*

![Obr. 13: Funkcie príslušnosti kontroléra `B_tri` (`e`, `de`, `du`)](img/z3/B_tri_mf.png)

*Obr. 13: Funkcie príslušnosti kontroléra `B_tri` (`e`, `de`, `du`)*

![Obr. 14: Rule Editor: pravidlá kontroléra `B_tri`](img/z3/gui_rules.png)

*Obr. 14: Rule Editor: pravidlá kontroléra `B_tri`*

*Tab. 5: Báza pravidiel kontroléra `B_tri` (riadky: `e`, stĺpce: `de`, bunky: `du`).*

| e / de | NB | NS | Z | PS | PB |
| :--- | :---: | :---: | :---: | :---: | :---: |
| `NB` | `NB` | `NB` | `NB` | `NS` | `Z` |
| `NS` | `NB` | `NB` | `NS` | `Z` | `PS` |
| `Z` | `NB` | `NS` | `Z` | `PS` | `PB` |
| `PS` | `NS` | `Z` | `PS` | `PB` | `PB` |
| `PB` | `Z` | `PS` | `PB` | `PB` | `PB` |

![Obr. 15: Riadiaca plocha kontroléra `B_tri` (výstup `du` v závislosti od `e` a `de`)](img/z3/B_tri_surface.png)

*Obr. 15: Riadiaca plocha kontroléra `B_tri` (výstup `du` v závislosti od `e` a `de`)*

![Obr. 16: Prechodová charakteristika regulácie s kontrolérom `B_tri`](img/z3/B_tri_response.png)

*Obr. 16: Prechodová charakteristika regulácie s kontrolérom `B_tri`*

### Kontrolér `B_gauss`

Kontrolér `B_gauss` (5 + 5 + 5 funkcií `gaussmf`, 25 pravidiel) mal pri skoku
preregulovanie 0,00 % a dobu regulácie 72,43 s.

![Obr. 17: Funkcie príslušnosti kontroléra `B_gauss` (`e`, `de`, `du`)](img/z3/B_gauss_mf.png)

*Obr. 17: Funkcie príslušnosti kontroléra `B_gauss` (`e`, `de`, `du`)*

*Tab. 6: Báza pravidiel kontroléra `B_gauss` (riadky: `e`, stĺpce: `de`, bunky: `du`).*

| e / de | NB | NS | Z | PS | PB |
| :--- | :---: | :---: | :---: | :---: | :---: |
| `NB` | `NB` | `NB` | `NB` | `NS` | `Z` |
| `NS` | `NB` | `NB` | `NS` | `Z` | `PS` |
| `Z` | `NB` | `NS` | `Z` | `PS` | `PB` |
| `PS` | `NS` | `Z` | `PS` | `PB` | `PB` |
| `PB` | `Z` | `PS` | `PB` | `PB` | `PB` |

![Obr. 18: Riadiaca plocha kontroléra `B_gauss` (výstup `du` v závislosti od `e` a `de`)](img/z3/B_gauss_surface.png)

*Obr. 18: Riadiaca plocha kontroléra `B_gauss` (výstup `du` v závislosti od `e` a `de`)*

![Obr. 19: Prechodová charakteristika regulácie s kontrolérom `B_gauss`](img/z3/B_gauss_response.png)

*Obr. 19: Prechodová charakteristika regulácie s kontrolérom `B_gauss`*

## Porovnanie kontrolérov

*Tab. 7: Kvalita regulácie (jednotkový skok, pásmo ±2 %).*

| Kontrolér | Preregulovanie [%] | Doba regulácie [s] | Ustálená odchýlka |
| :--- | ---: | ---: | ---: |
| `A_tri` | 0,00 | 69,83 | < 0,001 |
| `A_gauss` | 0,97 | 62,25 | < 0,001 |
| `B_tri` | 0,00 | 75,73 | < 0,001 |
| `B_gauss` | 0,00 | 72,43 | 0 |

Preregulovanie je $\max(0,\ \max y - 1)\cdot 100$ % a doba regulácie je posledný okamih, keď je $|y-1| > 0{,}02$.

![Obr. 20: Priebehy výstupu všetkých štyroch kontrolérov a žiadaná hodnota](img/z3/compare_response.png)

*Obr. 20: Priebehy výstupu všetkých štyroch kontrolérov a žiadaná hodnota*

![Obr. 21: Akčné zásahy všetkých štyroch kontrolérov](img/z3/compare_u.png)

*Obr. 21: Akčné zásahy všetkých štyroch kontrolérov*

Všetky štyri kontroléry riadia proces bez trvalej odchýlky (pod 0,001) a ustália sa za 62,25
až 75,73 s. Najrýchlejší je `A_gauss` (62,25 s) s preregulovaním 0,97 %,
najrýchlejší prakticky bez preregulovania (pod 0,5 %) je `A_tri` (69,83 s).
Kontroléry s 5 + 5 funkciami a 25 pravidlami neboli rýchlejšie než kontroléry s 3 + 3 funkciami
a 9 pravidlami (75,73 a 72,43 s oproti 69,83 a 62,25 s). Gaussovské funkcie dali pri
rovnakom počte funkcií kratšiu dobu regulácie než trojuholníkové.

## Záver

Navrhli sme fuzzy regulačnú slučku pre proces $P(s) = 2{,}3/(37s+1)$ a porovnali štyri kontroléry
pri rovnakých zosilneniach `Ke` = 1, `Kde` = 20 a `Ku` = 0,2. Všetky ustálili výstup
na žiadanej hodnote za 62,25 až 75,73 s a preregulovanie bolo najviac 0,97 %. Ak rozhoduje
doba regulácie, najlepší je `A_gauss` (62,25 s, preregulovanie 0,97 %). Ak chceme
reguláciu prakticky bez preregulovania (pod 0,5 %), najlepší je `A_tri` (69,83 s).

<div style="page-break-after: always;"></div>

## Príloha: odovzdané súbory

Celý výpočet spustíme v MATLABe (R2026b, Fuzzy Logic Toolbox a Simulink) z koreňa projektu príkazom `run('zadanie_3/run_zadanie3.m')`, testy príkazom `runtests('zadanie_3/tests')`.

- `zadanie_3/buildController.m`: zostaví fuzzy kontrolér typu Mamdani
- `zadanie_3/buildLoopModel.m`: zostaví simulačný model slučky
- `zadanie_3/printLoopModel.m`: nakreslí blokovú schému slučky
- `zadanie_3/runLoop.m`: odsimuluje slučku s daným kontrolérom
- `zadanie_3/run_zadanie3.m`: hlavný skript, vytvorí a odsimuluje všetky kontroléry
- `zadanie_3/stepMetrics.m`: vypočíta preregulovanie, dobu regulácie a ustálenú odchýlku
- `zadanie_3/fuzzy_loop.slx`: model slučky v Simulinku

Modely (`.fis`) a tabuľky (`.csv`) sa zapíšu do `zadanie_3/out/`. Obrázky z tejto správy sú v `odovzdanie/img/z3/`, snímky z GUI v `zadanie_3/gui/`.
