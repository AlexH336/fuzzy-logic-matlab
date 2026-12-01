#!/usr/bin/env python3
"""Generate the three Slovak Markdown reports from the MATLAB outputs.

Usage:  python3 report/make_reports.py [1|2|3|all]

Reads  zadanie_N/out/*  (CSV tables, .fis models, PNG figures) and the
optional GUI screenshots zadanie_N/gui/gui_*.png, and writes
odovzdanie/Zadanie_N_Hantak.md together with odovzdanie/img/zN/.
Every number in the text comes from the CSV / FIS files at build time.

GUI screenshots expected by the reports (captured in a later step into
zadanie_N/gui/; a missing file is skipped silently, figure numbers stay
consecutive either way):

  Zadanie 1 (selected model):
    gui_fis.png  gui_mf_M.png  gui_mf_ZB.png  gui_mf_CP.png
    gui_rules.png  gui_ruleview.png  gui_surface.png
  Zadanie 2:
    gui_uloha1_mf_x.png  gui_uloha1_output.png  gui_uloha1_rules.png
    gui_uloha1_surface.png  gui_uloha2_output.png  gui_uloha2_surface.png
    gui_best_mf_x.png  gui_best_rules.png  gui_best_surface.png
  Zadanie 3 (controller B_tri):
    gui_model.png  gui_fis.png  gui_mf_e.png  gui_mf_de.png
    gui_mf_du.png  gui_rules.png
"""
import csv
import math
import re
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT_DIR = ROOT / "odovzdanie"
PAGE_BREAK = '<div style="page-break-after: always;"></div>'
AUTHOR = "Alex Hanták"


# --------------------------------------------------------------------------
# Shared helpers: inputs, number formatting
# --------------------------------------------------------------------------

def need(path):
    """Return path if it exists, otherwise stop naming the missing file."""
    path = Path(path)
    if not path.is_file():
        sys.exit(f"CHYBA: chýba vstupný súbor {path}")
    return path


def read_csv(path):
    with open(need(path), newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def read_csv_raw(path):
    with open(need(path), newline="", encoding="utf-8") as fh:
        return list(csv.reader(fh))


def num(x):
    """CSV text -> float or int-valued float."""
    return float(x)


def fmt(x, sig=4):
    """Number with decimal comma and `sig` significant figures."""
    x = float(x)
    if x == 0:
        return "0"
    if abs(x) < 1e-4:
        return fmt_sci(x, 2)
    s = f"{x:.{sig}g}"
    if "e" in s:
        s = f"{x:.{sig}f}".rstrip("0").rstrip(".")
    return s.replace(".", ",").replace("-", "−")


_SUP = str.maketrans("-0123456789", "⁻⁰¹²³⁴⁵⁶⁷⁸⁹")


def fmt_sci(x, sig=2):
    """Scientific notation, e.g. 3,0·10⁻⁸ (unicode superscripts)."""
    mant, exp = f"{float(x):.{sig - 1}e}".split("e")
    return f"{mant.replace('.', ',')}·10{str(int(exp)).translate(_SUP)}"


def mfmt(x, sig=4):
    """Number for use inside $...$: decimal comma protected by braces."""
    return fmt(x, sig).replace(",", "{,}").replace("−", "-")


def fill(text, **kw):
    """Replace <<name>> placeholders; an unknown name is a programming error."""
    def repl(m):
        return str(kw[m.group(1)])
    return re.sub(r"<<(\w+)>>", repl, text.strip("\n"))


# --------------------------------------------------------------------------
# FIS parsing (plain INI-like text)
# --------------------------------------------------------------------------

def parse_fis(path):
    fis = {"inputs": [], "outputs": [], "rules": [], "system": {}}
    section = None
    cur = None
    for line in need(path).read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line:
            continue
        m = re.match(r"\[(\w+)\]", line)
        if m:
            section = m.group(1)
            if section.startswith("Input"):
                cur = {"mfs": []}
                fis["inputs"].append(cur)
            elif section.startswith("Output"):
                cur = {"mfs": []}
                fis["outputs"].append(cur)
            continue
        if section == "System":
            k, v = line.split("=", 1)
            fis["system"][k] = v.strip("'")
        elif section == "Rules":
            m = re.match(r"([\d ]+),([\d ]+)\(([\d.]+)\) : (\d)", line)
            fis["rules"].append({
                "in": [int(t) for t in m.group(1).split()],
                "out": [int(t) for t in m.group(2).split()],
                "weight": float(m.group(3)),
                "and": m.group(4) == "1",
            })
        elif section and (section.startswith("Input") or section.startswith("Output")):
            m = re.match(r"MF(\d+)='([^']*)':'(\w+)'(?:,\[?([^\]]*)\]?)?", line)
            if m:
                params = [float(t) for t in (m.group(4) or "").split()]
                cur["mfs"].append({"name": m.group(2), "type": m.group(3), "params": params})
            else:
                k, v = line.split("=", 1)
                cur[k] = v.strip("'")
    for v in fis["inputs"] + fis["outputs"]:
        m = re.match(r"\[([^\]]+)\]", v.get("Range", ""))
        v["range"] = [float(t) for t in m.group(1).split()] if m else None
    return fis


def mamdani_rule_text(fis, rule):
    """'Ak M je mala a ZB je nizke, potom CP je kratky.'"""
    parts = []
    for var, idx in zip(fis["inputs"], rule["in"]):
        if idx > 0:
            parts.append(f"{var['Name']} je `{var['mfs'][idx - 1]['name']}`")
    conj = " a " if rule["and"] else " alebo "
    out = fis["outputs"][0]
    res = f"{out['Name']} je `{out['mfs'][rule['out'][0] - 1]['name']}`"
    return f"Ak {conj.join(parts)}, potom {res}."


def sugeno_rule_text(fis, rule):
    var = fis["inputs"][0]
    out = fis["outputs"][0]
    mf = out["mfs"][rule["out"][0] - 1]
    if mf["type"] == "constant":
        rhs = fmt(mf["params"][0])
    else:
        a, b = mf["params"]
        rhs = f"{fmt(a)}·{var['Name']} {'+' if b >= 0 else '−'} {fmt(abs(b))}"
    return f"Ak {var['Name']} je `{var['mfs'][rule['in'][0] - 1]['name']}`, potom {out['Name']} = {rhs}."


# --------------------------------------------------------------------------
# Document builder: numbered figures / tables, image copying
# --------------------------------------------------------------------------

class Doc:
    def __init__(self, n, src_dir):
        self.n = n
        self.src = src_dir                      # zadanie_N/
        self.out_dir = src_dir / "out"
        self.gui_dir = src_dir / "gui"
        self.img_dir = OUT_DIR / "img" / f"z{n}"
        self.lines = []
        self.nfig = 0
        self.ntab = 0
        self.nimg = 0
        self.ntables = 0
        self.copied = []

    # -- plain text ---------------------------------------------------------
    def add(self, text=""):
        self.lines.append(fill_safe(text))
        self.lines.append("")

    def h(self, level, text):
        self.add("#" * level + " " + text)

    # -- figures ------------------------------------------------------------
    def _embed(self, src, caption):
        self.nfig += 1
        self.nimg += 1
        self.img_dir.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(src, self.img_dir / src.name)
        self.copied.append(src.name)
        cap = f"Obr. {self.nfig}: {caption}"
        self.lines.append(f"![{cap}](img/z{self.n}/{src.name})")
        self.lines.append("")
        self.lines.append(f"*{cap}*")
        self.lines.append("")

    def fig(self, name, caption, gui=()):
        """Embed generated figure `name` (from out/). `gui` is a list of
        (file, caption) pairs embedded before it when the file exists."""
        for gname, gcap in gui:
            gp = self.gui_dir / gname
            if gp.is_file():
                self._embed(gp, gcap)
        if name is not None:
            self._embed(need(self.out_dir / name), caption)

    # -- tables -------------------------------------------------------------
    def table(self, caption, header, rows, align=None):
        self.ntab += 1
        self.ntables += 1
        self.lines.append(f"*Tab. {self.ntab}: {caption}*")
        self.lines.append("")
        self.lines.append("| " + " | ".join(header) + " |")
        al = align or ["l"] + ["r"] * (len(header) - 1)
        seps = {"l": ":---", "r": "---:", "c": ":---:"}
        self.lines.append("| " + " | ".join(seps[a] for a in al) + " |")
        for r in rows:
            self.lines.append("| " + " | ".join(str(c) for c in r) + " |")
        self.lines.append("")

    def csv_table(self, caption, name, first_header=None):
        raw = read_csv_raw(self.out_dir / name)
        header = list(raw[0])
        if first_header:
            header[0] = first_header
        rows = [[f"**`{r[0]}`**"] + [f"`{c}`" for c in r[1:]] for r in raw[1:]]
        self.table(caption, header, rows, align=["l"] + ["c"] * (len(header) - 1))

    # -- boilerplate --------------------------------------------------------
    def title(self, roman, subtitle, year=None):
        self.lines.append("# Kontroling")
        self.lines.append("")
        self.lines.append(f"## Zadanie {roman}")
        self.lines.append("")
        self.lines.append(f"### {subtitle}")
        self.lines.append("")
        self.lines.append(f"**Autor:** {AUTHOR}" + ("  " if year else ""))
        if year:
            self.lines.append(f"**Akademický rok:** {year}")
        self.lines.append("")
        self.lines.append(PAGE_BREAK)
        self.lines.append("")

    def appendix(self, intro, groups):
        self.lines.append(PAGE_BREAK)
        self.lines.append("")
        self.h(2, "Príloha: odovzdané súbory")
        self.add(intro)
        for title, items in groups:
            self.lines.append(f"**{title}**")
            self.lines.append("")
            for path, desc in items:
                self.lines.append(f"- `{path}` – {desc}")
            self.lines.append("")

    def write(self, filename):
        OUT_DIR.mkdir(parents=True, exist_ok=True)
        text = "\n".join(self.lines).rstrip() + "\n"
        (OUT_DIR / filename).write_text(text, encoding="utf-8")
        return OUT_DIR / filename


def fill_safe(text):
    return text.strip("\n")


def listing(doc, patterns, desc):
    """(relative path, description) for files in zadanie_N matching patterns."""
    items = []
    for pat in patterns:
        for p in sorted(doc.src.glob(pat)):
            items.append((p.relative_to(ROOT).as_posix(), desc(p)))
    return items


def fresh_img_dir(n):
    d = OUT_DIR / "img" / f"z{n}"
    if d.exists():
        shutil.rmtree(d)


# ==========================================================================
# Zadanie 2 – Sugeno approximation of y = (x + 2)^2
# ==========================================================================

Z2_INTRO = """
Úlohou je pre zadanú nelineárnu funkciu $y = (x+2)^2$ navrhnúť fuzzy model typu Sugeno,
ktorý ju aproximuje pomocou fuzzy množín. V úlohe 1 majú pravidlá konštantný výstup
(singleton), v úlohe 2 lineárny výstup. V úlohe 3 porovnáme kvalitu modelov pri rôznom
počte a tvare funkcií príslušnosti a pri rôznych defuzzifikačných metódach a vyberieme
z nich najlepší.
"""

Z2_SETUP = """
Funkciu aproximujeme na intervale $x \\in [-4, 0]$. Interval je súmerný okolo vrcholu
paraboly v bode $x = -2$, takže výstup sa mení v rozsahu $y \\in [0, 4]$.

Stredy funkcií príslušnosti $c_k$ rozložíme rovnomerne po celom intervale vrátane oboch
krajných bodov, vzdialenosť susedných stredov je $d = 4/(N-1)$, kde $N$ je počet funkcií
príslušnosti. Trojuholníková funkcia `trimf` má parametre $[c-d,\\ c,\\ c+d]$. Gaussovská
funkcia `gaussmf` má $\\sigma = d/2{,}3548$, takže sa susedné funkcie pretínajú vo výške 0,5.
Každej funkcii príslušnosti zodpovedá práve jedno pravidlo s váhou 1.

Kvalitu modelu meriame pomocou RMSE a maximálnej absolútnej chyby voči presnej funkcii
v 201 rovnomerne rozložených bodoch intervalu.
"""

Z2_U1 = """
Najprv potrebujeme vstupné údaje na aproximáciu. Pre $N = <<N>>$ funkcií príslušnosti sú
stredy $c_k$ a hodnoty funkcie v nich uvedené v tabuľke nižšie. Vytvoríme nový FIS typu
Sugeno s jedným vstupom `x` a jedným výstupom `y` a pre vstup zvolíme <<N>> gaussovských
funkcií príslušnosti `mf1` až `mf<<N>>` s centrami v bodoch $c_k$ (rovnako ako vo vzorovom
riešení). Defuzzifikácia je `wtaver`.
"""

Z2_U1_RULES = """
Výstup každého pravidla je konštanta, teda hodnota funkcie v strede príslušnej funkcie
príslušnosti, $f(c_k)$. Pravidlá majú tvar:
"""

Z2_U1_RESULT = """
Výsledný model aproximuje parabolu s chybou RMSE = <<rmse>> a maximálnou chybou <<maxerr>>.
Konštantné výstupy dávajú hladkú krivku, ktorá sa však od presnej paraboly viditeľne odchyľuje.
"""

Z2_U2 = """
V druhom modeli ponecháme vstupné funkcie príslušnosti z úlohy 1 a zmeníme len výstupy
pravidiel: namiesto konštanty použijeme lineárnu funkciu $y = a\\,x + b$. Ako lineárnu
náhradu zvolíme dotyčnicu funkcie v strede $c_k$:

$$y = f(c_k) + f'(c_k)\\,(x - c_k) = 2\\,(c_k + 2)\\,x + 4 - c_k^2 .$$

Parametre $[a,\\ b]$ všetkých pravidiel sú v tabuľke:
"""

Z2_U2_RESULT = """
Model s lineárnymi výstupmi dosiahol RMSE = <<rmse>> a maximálnu chybu <<maxerr>>, čo je
oproti konštantným výstupom z úlohy 1 (RMSE = <<rmse1>>) <<verdict>>. Lineárne výstupy
sledujú sklon funkcie v okolí každého stredu, preto sa krivka modelu viac drží presnej
paraboly.
"""

Z2_U3_INTRO = """
Pre porovnanie sme vyhodnotili všetky kombinácie počtu funkcií príslušnosti
$N \\in \\{3, 5, 7\\}$, tvaru funkcií príslušnosti (`trimf`, `gaussmf`), typu výstupu
(konštantný, lineárny) a defuzzifikačnej metódy (`wtaver`, `wtsum`), spolu <<count>> modelov.
Modely sú v tabuľke zoradené podľa RMSE od najlepšieho. Pri rovnakom RMSE sa rozhoduje
podľa maximálnej chyby, potom podľa jednoduchšieho typu výstupu (konštantný pred
lineárnym), podľa metódy (`wtaver` pred `wtsum`) a podľa tvaru (`trimf` pred `gaussmf`).
"""

Z2_U3_DEFUZZ = """
**Defuzzifikačné metódy.** Zadanie spomína metódy `centroid`, `mom` a `bisector`. Tie patria
k fuzzy modelom typu Mamdani, v ktorých je výstup fuzzy množina. Systém typu Sugeno má
výstup v tvare singletonov alebo lineárnych funkcií a v Matlabe pre neho existujú len dve
metódy: vážený priemer `wtaver` a vážený súčet `wtsum`. Preto porovnávame práve tieto dve.

Pre funkcie `trimf` dávajú obe metódy rovnaký výsledok, lebo súčet váh susedných
trojuholníkov je v každom bode intervalu rovný 1 a delenie súčtom váh v `wtaver` nič
nezmení. Pri `gaussmf` sa váhy v súčet 1 nedopĺňajú: v strede funkcie príslušnosti je
súčet váh približne <<wsum>> (príspevok vlastnej funkcie plus príspevky dvoch susedov). Metóda `wtsum`
ho nenormuje, a preto je výstup skreslený. <<wtsumNote>>
"""

Z2_U3_TIE = """
**Konštantný a lineárny výstup pri `trimf`.** V tabuľke vidno, že pri funkciách `trimf`
majú modely s konštantnými aj lineárnymi výstupmi presne rovnakú chybu (pre každé $N$).
Nie je to náhoda. Medzi dvoma susednými stredmi $a$ a $b = a + d$ je pre
$x = a + t\\,d$, $t \\in [0, 1]$, sú váhy pravidiel $a$ a $b$ rovné $1-t$ a $t$.
Konštantné výstupy dávajú lineárnu interpoláciu medzi $f(a)$ a $f(b)$, ktorá leží nad
konvexnou parabolou o $+d^2\\,t(1-t)$. Dotyčnica $T_c(x)$ v strede $c$ sa od paraboly líši o
$(x-c)^2$, teda $T_c(x) = f(x) - (x-c)^2$, a preto je výstup modelu s lineárnymi konzekventmi
$$(1-t)\\,T_a(x) + t\\,T_b(x) = f(x) - \\big[(1-t)\\,t^2 d^2 + t\\,(1-t)^2 d^2\\big] = f(x) - d^2\\,t(1-t),$$
teda chyba má rovnakú veľkosť, len opačné znamienko. RMSE aj maximálna chyba sú preto
rovnaké. Keďže ide o rovnako presné modely, v zhode s pravidlom o jednoduchšom modeli
uprednostňujeme konštantné výstupy: majú menej parametrov.
"""

Z2_U3_BEST = """
Najlepším modelom je podľa tabuľky model s <<N>> funkciami príslušnosti tvaru `<<shape>>`,
<<cons>> výstupmi a defuzzifikáciou `<<defuzz>>`: RMSE = <<rmse>>, maximálna chyba <<maxerr>>.
Rovnako dobré sú ešte <<ties>> ďalšie modely (rovnaké RMSE aj maximálna chyba, tabuľka vyššie),
vybrali sme prvý z nich podľa pravidla uvedeného v úvode úlohy 3.
"""

Z2_CONCLUSION = """
Aproximovali sme funkciu $y = (x+2)^2$ na intervale $[-4, 0]$ fuzzy modelmi typu Sugeno
s konštantnými aj lineárnymi výstupmi pravidiel. Z <<count>> vyhodnotených modelov je
najlepší model s <<N>> funkciami príslušnosti tvaru `<<shape>>` a <<cons>> výstupmi
(`<<defuzz>>`), ktorého chyba je RMSE = <<rmse>> a maximálna chyba <<maxerr>> (hodnoty funkcie
sa pohybujú v rozsahu 0 až 4). Zvyšovanie počtu funkcií príslušnosti znižuje chybu vo všetkých
sledovaných kombináciách (<<nTrend>>). Pri `trimf` majú konštantné a lineárne výstupy rovnakú
chybu, pri `gaussmf` s metódou `wtaver` sú lineárne výstupy presnejšie než konštantné pre každé $N$. Metóda `wtsum` pri
gaussovských funkciách nenormuje váhy, a preto je pri konštantných výstupoch horšia než `wtaver`.
"""


def build_z2():
    d = Doc(2, ROOT / "zadanie_2")
    res = read_csv(d.out_dir / "results.csv")
    for r in res:
        r["N"] = int(r["N"])
        r["rmse"] = num(r["rmse"])
        r["maxErr"] = num(r["maxErr"])
    data = read_csv(d.out_dir / "data_table.csv")
    u1 = parse_fis(d.out_dir / "uloha1_constant.fis")
    u2 = parse_fis(d.out_dir / "uloha2_linear.fis")
    best_fis = parse_fis(d.out_dir / "best.fis")
    best = res[0]

    def row(N, shape, cons, defuzz):
        for r in res:
            if (r["N"], r["shape"], r["consequent"], r["defuzz"]) == (N, shape, cons, defuzz):
                return r
        sys.exit(f"CHYBA: v results.csv chýba model {N},{shape},{cons},{defuzz}")

    n1 = len(u1["inputs"][0]["mfs"])
    assert n1 == len(u2["inputs"][0]["mfs"]) == len(data)
    r1 = row(n1, "gaussmf", "constant", "wtaver")
    r2 = row(n1, "gaussmf", "linear", "wtaver")

    # Facts that the prose states: verify them against the data.
    for shape in ("trimf", "gaussmf"):
        for cons in ("constant", "linear"):
            for df in ("wtaver", "wtsum"):
                e = [row(N, shape, cons, df)["rmse"] for N in (3, 5, 7)]
                assert e[0] > e[1] > e[2], f"RMSE neklesá s N: {shape} {cons} {df}"
    for N in (3, 5, 7):
        t = [row(N, "trimf", c, df) for c in ("constant", "linear") for df in ("wtaver", "wtsum")]
        assert len({(x["rmse"], x["maxErr"]) for x in t}) == 1, "trimf: chyby nie sú rovnaké"
        assert row(N, "gaussmf", "constant", "wtsum")["rmse"] > row(N, "gaussmf", "constant", "wtaver")["rmse"]
        assert row(N, "gaussmf", "linear", "wtaver")["rmse"] < row(N, "gaussmf", "constant", "wtaver")["rmse"]
    ties = [r for r in res if (r["rmse"], r["maxErr"]) == (best["rmse"], best["maxErr"])]
    assert (best_fis["inputs"][0]["mfs"][0]["type"], len(best_fis["inputs"][0]["mfs"])) == (best["shape"], best["N"])
    assert best_fis["system"]["DefuzzMethod"] == best["defuzz"]

    sigma_ratio = 2.3548
    wsum = 1 + 2 * math.exp(-sigma_ratio ** 2 / 2)
    lin_wt = [(N, row(N, "gaussmf", "linear", "wtsum")["rmse"] < row(N, "gaussmf", "linear", "wtaver")["rmse"])
              for N in (3, 5, 7)]
    if all(not b for _, b in lin_wt):
        wtsum_note = "Pri lineárnych výstupoch je `wtsum` pre gaussovské funkcie tiež horší."
    else:
        better = ", ".join(str(N) for N, b in lin_wt if b)
        wtsum_note = (f"Pri konštantných výstupoch je `wtsum` horší než `wtaver` pre každé $N$. "
                      f"Pri lineárnych výstupoch je skreslenie menej jednoznačné: pre $N = {better}$ vyšiel "
                      f"`wtsum` náhodou o niečo lepšie, pre ostatné $N$ je horší.")

    d.title("II", "Aproximácia nelineárnej funkcie pomocou fuzzy modelu typu Sugeno", "ZS 2025/2026")

    d.h(2, "Zadanie")
    d.add(Z2_INTRO)
    d.add("Pridelená funkcia: $y = (x+2)^2$.")
    d.add(Z2_SETUP)

    # ---- Úloha 1
    d.h(2, "Úloha 1: Sugeno model s konštantným výstupom")
    d.add(fill(Z2_U1, N=n1))
    d.table(f"Vstupné údaje pre aproximáciu (N = {n1}).", ["k", "c_k", "f(c_k)"],
            [[i + 1, fmt(r["c_k"]), fmt(r["f_ck"])] for i, r in enumerate(data)])
    d.fig("uloha1_mf.png", "Vstupné funkcie príslušnosti `x` (úloha 1)",
          gui=[("gui_uloha1_mf_x.png", "Membership Function Editor: vstup `x` s piatimi gaussovskými funkciami príslušnosti")])
    d.add(Z2_U1_RULES)
    for i, r in enumerate(u1["rules"], 1):
        d.lines.append(f"{i}. {sugeno_rule_text(u1, r)}")
    d.lines.append("")
    d.fig(None, None, gui=[("gui_uloha1_rules.png", "Rule Editor: pravidlá modelu s konštantným výstupom"),
                           ("gui_uloha1_output.png", "Výstupná premenná `y` s konštantnými funkciami príslušnosti"),
                           ("gui_uloha1_surface.png", "Surface Viewer: výstup modelu s konštantnými konzekventmi")])
    d.fig("uloha1_fit.png", "Aproximácia funkcie $y = (x+2)^2$ modelom s konštantným výstupom (úloha 1)")
    d.add(fill(Z2_U1_RESULT, rmse=fmt(r1["rmse"]), maxerr=fmt(r1["maxErr"])))

    # ---- Úloha 2
    d.h(2, "Úloha 2: Sugeno model s lineárnym výstupom")
    d.add(Z2_U2)
    rows = []
    for k, (c, mf) in enumerate(zip(data, u2["outputs"][0]["mfs"]), 1):
        rows.append([k, fmt(c["c_k"]), fmt(mf["params"][0]), fmt(mf["params"][1])])
    d.table("Parametre lineárnych výstupov $y = ax + b$ (dotyčnice v stredoch).", ["k", "c_k", "a", "b"], rows)
    d.add("Pravidlá:")
    for i, r in enumerate(u2["rules"], 1):
        d.lines.append(f"{i}. {sugeno_rule_text(u2, r)}")
    d.lines.append("")
    d.fig(None, None, gui=[("gui_uloha2_output.png", "Výstupná premenná `y` s lineárnymi funkciami príslušnosti"),
                           ("gui_uloha2_surface.png", "Surface Viewer: výstup modelu s lineárnymi konzekventmi")])
    d.fig("uloha2_fit.png", "Aproximácia funkcie $y = (x+2)^2$ modelom s lineárnym výstupom (úloha 2)")
    d.add(fill(Z2_U2_RESULT, rmse=fmt(r2["rmse"]), maxerr=fmt(r2["maxErr"]), rmse1=fmt(r1["rmse"]),
               verdict="menšia chyba" if r2["rmse"] < r1["rmse"] else "väčšia chyba"))

    # ---- Úloha 3
    d.h(2, "Úloha 3: Porovnanie modelov a výber najlepšieho")
    d.add(fill(Z2_U3_INTRO, count=len(res)))
    d.table("Výsledky všetkých modelov zoradené podľa RMSE.",
            ["N", "Tvar MF", "Výstup", "Defuzzifikácia", "RMSE", "Max. chyba"],
            [[r["N"], f"`{r['shape']}`", "konštantný" if r["consequent"] == "constant" else "lineárny",
              f"`{r['defuzz']}`", fmt(r["rmse"]), fmt(r["maxErr"])] for r in res],
            align=["r", "l", "l", "l", "r", "r"])
    d.fig("compare_rmse.png", "RMSE modelov podľa počtu funkcií príslušnosti (defuzzifikácia `wtaver`)")
    d.add("Chyba prudko klesá so zvyšujúcim sa počtom funkcií príslušnosti: najlepšie RMSE zo všetkých modelov je pri "
          f"$N = 3$ rovné {fmt(min(r['rmse'] for r in res if r['N'] == 3))}, pri "
          f"$N = 5$ je {fmt(min(r['rmse'] for r in res if r['N'] == 5))} a pri "
          f"$N = 7$ je {fmt(min(r['rmse'] for r in res if r['N'] == 7))}.")
    d.add(Z2_U3_TIE)
    d.fig("compare_defuzz.png", "Porovnanie defuzzifikácie `wtaver` a `wtsum` pre `gaussmf`")
    d.add(fill(Z2_U3_DEFUZZ, wsum=fmt(wsum, 3), wtsumNote=wtsum_note))

    cons_sk = "konštantnými" if best["consequent"] == "constant" else "lineárnymi"
    d.h(3, "Najlepší model")
    d.add(fill(Z2_U3_BEST, N=best["N"], shape=best["shape"], cons=cons_sk, defuzz=best["defuzz"],
               rmse=fmt(best["rmse"]), maxerr=fmt(best["maxErr"]), ties=len(ties) - 1))
    d.fig("best_mf.png", "Funkcie príslušnosti najlepšieho modelu",
          gui=[("gui_best_mf_x.png", "Membership Function Editor: vstup `x` najlepšieho modelu")])
    d.add("Pravidlá najlepšieho modelu:")
    for i, r in enumerate(best_fis["rules"], 1):
        d.lines.append(f"{i}. {sugeno_rule_text(best_fis, r)}")
    d.lines.append("")
    d.fig(None, None, gui=[("gui_best_rules.png", "Rule Editor: pravidlá najlepšieho modelu"),
                           ("gui_best_surface.png", "Surface Viewer: výstup najlepšieho modelu")])
    d.fig("best_fit.png", "Aproximácia funkcie $y = (x+2)^2$ najlepším modelom")

    trend = ", ".join(f"{fmt(min(r['rmse'] for r in res if r['N'] == N))} pri $N = {N}$" for N in (3, 5, 7))
    d.h(2, "Záver")
    d.add(fill(Z2_CONCLUSION, count=len(res), N=best["N"], shape=best["shape"], cons=cons_sk,
               defuzz=best["defuzz"], rmse=fmt(best["rmse"]), maxerr=fmt(best["maxErr"]),
               nTrend=f"najlepšie RMSE: {trend}"))

    d.appendix("Súčasťou odovzdania sú tieto súbory (cesty sú relatívne ku koreňu projektu).", [
        ("Matlab skripty", listing(d, ["*.m"], lambda p: "skript projektu")),
        ("Fuzzy modely", listing(d, ["out/*.fis"], lambda p: "model vo formáte FIS")),
        ("Tabuľky", listing(d, ["out/*.csv"], lambda p: "výsledky vo formáte CSV")),
        ("Obrázky", [(f"odovzdanie/img/z2/{n}", "obrázok použitý v správe") for n in d.copied]),
    ])
    return d.write("Zadanie_2_Hantak.md"), d


# ==========================================================================
# Zadanie 3 – fuzzy control of P(s) = 2.3 / (37 s + 1)
# ==========================================================================

Z3_INTRO = """
Úlohou je navrhnúť a v prostredí Matlab-Simulink odsimulovať riadenie zadaného procesu
pomocou fuzzy kontroléra. Potrebujeme simulačnú schému s regulačnou slučkou a spätnou väzbou,
fuzzy kontrolér s dvoma vstupmi (regulačná odchýlka $e = r - y$ a jej zmena $de$) a štyri
rôzne kontroléry: s 3 + 3 funkciami príslušnosti vstupov a 5 funkciami výstupu a s 5 + 5
funkciami príslušnosti vstupov a 5 funkciami výstupu, v tvaroch `trimf` alebo `gaussmf`.
Kvalitu riadenia vyhodnotíme pomocou maximálneho preregulovania (%) a doby regulácie (s)
a nakreslíme priebehy výstupu spolu so žiadanou hodnotou.
"""

Z3_PLANT = """
Riadený proces je systém prvého rádu

$$P(s) = \\frac{2{,}3}{37\\,s + 1},$$

teda s zosilnením $b = 2{,}3$ a časovou konštantou $a = 37$ s. Žiadanou hodnotou je jednotkový
skok $r$ v čase $t = 0$.
"""

Z3_LOOP = """
Regulačná slučka je zostavená v Simulinku podľa obrázka. Odchýlka $e = r - y$ sa vynásobí
zosilnením `Ke` a obmedzí na rozsah $[-1, 1]$. Jej zmenu získame filtrovanou deriváciou
$s/(0{,}5\\,s + 1)$, vynásobenou zosilnením `Kde` a tiež obmedzenou na $[-1, 1]$. Obe
normované veličiny vstupujú do fuzzy kontroléra. Všetky premenné kontroléra (`e`, `de`, `du`)
majú rozsah $[-1, 1]$.

**Prečo výstup kontroléra integrujeme.** Výstup fuzzy kontroléra nie je priamo akčný zásah $u$,
ale jeho prírastok (rýchlosť zmeny) `du`, ktorý sa po vynásobení zosilnením `Ku` integruje:
$u = \\int Ku \\cdot du\\ dt$. Dôvod je v tom, že kontrolér závislý iba od $e$ a $de$ by
na procese prvého rádu zanechal trvalú regulačnú odchýlku. V ustálenom stave je $de = 0$
a symetrická báza pravidiel dáva pri $e = 0$ nulový výstup. Aby sa však výstup procesu ustálil
na hodnote $y = 1$, treba trvalo nenulový zásah $u = 1/2{,}3 \\approx 0{,}43$, a ten by pri $e = 0$
kontrolér nevedel vytvoriť. S integrátorom sa zásah $u$ mení dovtedy, kým
je $e \\neq 0$, takže v ustálenom stave nastane $e = 0$ (štruktúra typu PI).
"""

Z3_GAINS = """
Zosilnenia `Ke`, `Kde` a `Ku` sú pre všetky štyri kontroléry rovnaké, aby porovnanie
ukázalo vplyv samotného fuzzy kontroléra (počtu a tvaru funkcií príslušnosti a počtu
pravidiel), nie ladenia. Zosilnenie `Ku` sme raz doladili z počiatočnej hodnoty 0,08
na hodnotu v tabuľke tak, aby sa všetky štyri kontroléry ustálili do 150 s.
"""

Z3_RULES = """
Kontroléry sú typu Mamdani (AND a implikácia minimum, OR a agregácia maximum, defuzzifikácia
`centroid`). Funkcie príslušnosti sú rozložené rovnomerne na intervale $[-1, 1]$; trojuholníky
siahajú po stredy susedov, gaussovské funkcie majú šírku zvolenú tak, že sa susedné pretínajú
vo výške 0,5. Funkcie príslušnosti sa volajú `N`, `Z`, `P` (3 funkcie) a `NB`, `NS`, `Z`,
`PS`, `PB` (5 funkcií).

**Báza pravidiel.** Každej vstupnej funkcii príslušnosti priradíme označený index
(pre 3 funkcie $-1, 0, 1$, pre 5 funkcií $-2, \\dots, 2$). Výstupná funkcia pravidla má index

$$i_{du} = \\operatorname{clamp}(i_e + i_{de},\\ -2,\\ 2),$$

čo zodpovedá funkciám `NB`, `NS`, `Z`, `PS`, `PB`. Pravidlá sú spojené operátorom AND
a majú váhu 1. Báza je teda symetrická a zosilňuje zásah vtedy, keď sa odchýlka aj jej zmena
zhodne vychyľujú na tú istú stranu.
"""

Z3_CTRL = """
Kontrolér `<<id>>` má pre `e` <<e>> príslušnosti, pre `de` <<de>> a pre `du` <<du>>
(`<<shape>>`) a <<rules>> pravidiel. Pri jednotkovom skoku dosiahol preregulovanie
<<os>> % a dobu regulácie <<ts>> s.
"""

Z3_COMPARE = """
Všetky štyri kontroléry riadia proces bez trvalej regulačnej odchýlky (ustálená odchýlka je
najviac <<sse>>) a ustália sa v rozmedzí <<tmin>> až <<tmax>> s. Rozdiely medzi nimi
sú malé. Najrýchlejší je `<<fastest>>` (<<tfast>> s), ale s preregulovaním <<osfast>> %.
Najrýchlejší bez preregulovania je `<<fastNoOs>>` (<<tno>> s). Variant s 5 + 5 funkciami
príslušnosti a 25 pravidlami nie je v tomto návrhu rýchlejší než variant s 3 + 3 funkciami a 9 pravidlami
(doby regulácie <<tB1>> a <<tB2>> s oproti <<tA1>> a <<tA2>> s). Gaussovské funkcie majú pri rovnakom počte
funkcií kratšiu dobu regulácie než trojuholníkové; pri `A_gauss` je to za cenu preregulovania <<osA>> %.
"""

Z3_CONCLUSION = """
Navrhli sme fuzzy regulačnú slučku pre proces $P(s) = 2{,}3/(37s+1)$ a porovnali štyri
kontroléry (3 + 3 a 5 + 5 funkcií príslušnosti, `trimf` a `gaussmf`) pri rovnakých zosilneniach
`Ke` = <<Ke>>, `Kde` = <<Kde>>, `Ku` = <<Ku>>. Výstup kontroléra je prírastok akčného zásahu,
ktorý sa integruje, inak by na procese prvého rádu zostala regulačná odchýlka. Všetky kontroléry
ustália výstup na žiadanej hodnote; doba regulácie je <<tmin>> až <<tmax>> s a preregulovanie
najviac <<osmax>> %. Ak rozhoduje doba regulácie, je najlepší `<<fastest>>` (<<tfast>> s,
preregulovanie <<osfast>> %). Ak sa vyžaduje regulácia bez preregulovania, je najlepší
`<<fastNoOs>>` (<<tno>> s).
"""


def nfun(n):
    return f"{n} funkcie" if n < 5 else f"{n} funkcií"


def build_z3():
    d = Doc(3, ROOT / "zadanie_3")
    res = read_csv(d.out_dir / "results.csv")
    gains = read_csv(d.out_dir / "gains.csv")[0]
    for r in res:
        for k in ("eMFs", "deMFs", "duMFs", "rules"):
            r[k] = int(r[k])
        for k in ("overshootPct", "settlingTime", "steadyStateError"):
            r[k] = num(r[k])
    by = {r["id"]: r for r in res}
    assert all(r["settlingTime"] < 150 for r in res), "niektorý kontrolér sa neustálil do 150 s"
    assert len(res) == 4

    tmin = min(r["settlingTime"] for r in res)
    tmax = max(r["settlingTime"] for r in res)
    fastest = min(res, key=lambda r: r["settlingTime"])
    no_os = [r for r in res if r["overshootPct"] < 0.5]
    fast_no = min(no_os, key=lambda r: r["settlingTime"])
    sse = max(abs(r["steadyStateError"]) for r in res)
    assert by["A_gauss"]["settlingTime"] < by["A_tri"]["settlingTime"] and \
        by["B_gauss"]["settlingTime"] < by["B_tri"]["settlingTime"], "gauss nie je rýchlejší"
    assert min(by["A_tri"]["settlingTime"], by["A_gauss"]["settlingTime"]) < \
        min(by["B_tri"]["settlingTime"], by["B_gauss"]["settlingTime"]), "A nie je rýchlejší než B"

    d.title("III", "Riadenie procesov v uzavretej slučke s využitím fuzzy kontrolérov", "ZS 2026/2027")
    d.h(2, "Zadanie")
    d.add(Z3_INTRO)
    d.h(2, "Riadený proces a regulačná slučka")
    d.add(Z3_PLANT)
    d.fig("model.png", "Blok schéma regulačnej slučky vo Simulinku",
          gui=[("gui_model.png", "Simulink: model regulačnej slučky s fuzzy kontrolérom")])
    d.add(Z3_LOOP)
    d.table("Zosilnenia použité pre všetky kontroléry.", ["Ke", "Kde", "Ku"],
            [[fmt(gains["Ke"]), fmt(gains["Kde"]), fmt(gains["Ku"])]])
    d.add(Z3_GAINS)

    d.h(2, "Návrh fuzzy kontrolérov")
    d.add(Z3_RULES)
    d.table("Prehľad navrhnutých kontrolérov.",
            ["Kontrolér", "MF `e`", "MF `de`", "MF `du`", "Tvar MF", "Pravidlá"],
            [[f"`{r['id']}`", r["eMFs"], r["deMFs"], r["duMFs"], f"`{r['shape']}`", r["rules"]] for r in res],
            align=["l", "r", "r", "r", "l", "r"])

    gui_b = {
        "fis": ("gui_fis.png", "Fuzzy Logic Designer: kontrolér `B_tri` (vstupy `e`, `de`, výstup `du`)"),
        "e": ("gui_mf_e.png", "Membership Function Editor: vstup `e` kontroléra `B_tri`"),
        "de": ("gui_mf_de.png", "Membership Function Editor: vstup `de` kontroléra `B_tri`"),
        "du": ("gui_mf_du.png", "Membership Function Editor: výstup `du` kontroléra `B_tri`"),
        "rules": ("gui_rules.png", "Rule Editor: pravidlá kontroléra `B_tri`"),
    }
    for i, r in enumerate(res, 1):
        cid = r["id"]
        d.h(3, f"Kontrolér `{cid}`")
        d.add(fill(Z3_CTRL, id=cid, e=nfun(r["eMFs"]), de=r["deMFs"], du=r["duMFs"], shape=r["shape"],
                   rules=r["rules"], os=fmt(r["overshootPct"]), ts=fmt(r["settlingTime"])))
        is_b = cid == "B_tri"
        d.fig(f"{cid}_mf.png", f"Funkcie príslušnosti kontroléra `{cid}` (`e`, `de`, `du`)",
              gui=[gui_b["fis"], gui_b["e"], gui_b["de"], gui_b["du"]] if is_b else [])
        if is_b:
            d.fig(None, None, gui=[gui_b["rules"]])
        d.csv_table(f"Báza pravidiel kontroléra `{cid}` (riadky: `e`, stĺpce: `de`, bunky: `du`).",
                    f"{cid}_rules.csv", first_header="e / de")
        d.fig(f"{cid}_surface.png", f"Prechodová plocha kontroléra `{cid}`")
        d.fig(f"{cid}_response.png", f"Prechodová charakteristika regulácie s kontrolérom `{cid}`")

    d.h(2, "Porovnanie kontrolérov")
    d.table("Kvalita regulácie (jednotkový skok, pásmo ±2 %).",
            ["Kontrolér", "Preregulovanie [%]", "Doba regulácie [s]", "Ustálená odchýlka"],
            [[f"`{r['id']}`", fmt(r["overshootPct"]), fmt(r["settlingTime"]), fmt_sci(r["steadyStateError"], 2)
              if r["steadyStateError"] else "0"] for r in res])
    d.add("Preregulovanie je $\\max(0,\\ \\max y - 1)\\cdot 100$ %. Dobou regulácie je posledný "
          "okamih, keď je $|y - 1| > 0{,}02$.")
    d.fig("compare_response.png", "Priebehy výstupu všetkých štyroch kontrolérov a žiadaná hodnota")
    d.fig("compare_u.png", "Akčné zásahy všetkých štyroch kontrolérov")
    d.add(fill(Z3_COMPARE, sse=fmt_sci(sse, 2), tmin=fmt(tmin), tmax=fmt(tmax), fastest=fastest["id"],
               tfast=fmt(fastest["settlingTime"]), osfast=fmt(fastest["overshootPct"]),
               fastNoOs=fast_no["id"], tno=fmt(fast_no["settlingTime"]),
               tB1=fmt(by["B_tri"]["settlingTime"]), tB2=fmt(by["B_gauss"]["settlingTime"]),
               tA1=fmt(by["A_tri"]["settlingTime"]), tA2=fmt(by["A_gauss"]["settlingTime"]),
               osA=fmt(by["A_gauss"]["overshootPct"])))

    d.h(2, "Záver")
    d.add(fill(Z3_CONCLUSION, Ke=fmt(gains["Ke"]), Kde=fmt(gains["Kde"]), Ku=fmt(gains["Ku"]),
               tmin=fmt(tmin), tmax=fmt(tmax), osmax=fmt(max(r["overshootPct"] for r in res)),
               fastest=fastest["id"], tfast=fmt(fastest["settlingTime"]), osfast=fmt(fastest["overshootPct"]),
               fastNoOs=fast_no["id"], tno=fmt(fast_no["settlingTime"])))

    d.appendix("Súčasťou odovzdania sú tieto súbory (cesty sú relatívne ku koreňu projektu).", [
        ("Matlab skripty a model Simulink", listing(d, ["*.m", "*.slx"], lambda p: "skript projektu" if p.suffix == ".m" else "simulačný model")),
        ("Fuzzy kontroléry", listing(d, ["out/*.fis"], lambda p: "kontrolér vo formáte FIS")),
        ("Tabuľky", listing(d, ["out/*.csv"], lambda p: "výsledky vo formáte CSV")),
        ("Obrázky", [(f"odovzdanie/img/z3/{n}", "obrázok použitý v správe") for n in d.copied]),
    ])
    return d.write("Zadanie_3_Hantak.md"), d


# ==========================================================================
# Zadanie 1 – washing machine fuzzy model
# ==========================================================================

Z1_INTRO = """
Úlohou je pre zvolený proces vytvoriť „optimálny“ fuzzy model a otestovať ho pri rôznych
voľbách: (a) funkcie príslušnosti a ich počet, (b) rozsahy vstupných a výstupných
premenných, (c) počet a podoba pravidiel a (d) defuzzifikačná metóda. Z otestovaných
variantov treba vybrať ten „optimálny“. Zvolili sme proces práčky s dvoma vstupmi
(hmotnosť bielizne $M$, zašpinenie $ZB$) a jedným výstupom (čas prania $CP$).
"""

Z1_PROCESS = """
Model je typu Mamdani. Základná verzia má pre každú premennú tri trojuholníkové funkcie príslušnosti
(`trimf`), 9 pravidiel a ťažiskovú defuzzifikáciu `centroid`. Spojka AND je minimum, OR je
maximum, agregácia je maximum. **Implikácia je súčin (`prod`)**, nie minimum, a týka sa všetkých
variantov. Dôvod: pri implikácii `min` sú krajné funkcie príslušnosti výstupu polovičné
trojuholníky, ktoré rozsah premennej odreže, a ťažisko orezanej plochy sa potom pri zmene
úrovne orezania posúva. Výsledný čas prania nebol monotónny voči hmotnosti (pri najmenšom
zašpinení najprv vzrástol a potom klesol), čo nezodpovedá procesu. Pri implikácii `prod` sa výstupná
plocha iba škáluje a tento problém zmizne.

Pravidlá vychádzajú z indexov funkcií príslušnosti: pre hmotnosť $i$ a zašpinenie $j$
(počítané od 0 v poradí od najmenšej hodnoty) je index výstupu $\\operatorname{round}(0{,}4\\,i + 0{,}6\\,j)$.
Zašpinenie má teda väčšiu váhu než hmotnosť.
"""

Z1_REF = """
Aby sme mohli o „optimálnom“ modeli vôbec rozhodnúť, potrebujeme mieru kvality. Žiadne namerané
údaje o praní nemáme, preto sme si zvolili vlastnú referenciu, ktorá slúži len ako meradlo:

$$CP_{ref} = 20 + 100\\,(0{,}4\\,m + 0{,}6\\,z),\\qquad m = \\frac{M - 1}{7},\\quad z = \\frac{ZB - 20}{80}.$$

Ide o vlastný odhad autora (vymyslená expertná závislosť, nie meranie): čas prania rastie
s hmotnosťou aj so zašpinením, pričom zašpinenie má väčší vplyv. Modely porovnávame s referenciou
na sieti 5 × 5 bodov rovnomerne rozložených po menovitých rozsahoch vstupov a hodnotíme RMSE a
maximálnu chybu. Pojem „optimálny“ tu teda znamená **najnižšie RMSE voči tejto referencii medzi
modelmi, ktorých výstup je monotónny** (neklesá s hmotnosťou ani so zašpinením, tolerancia
$10^{-6}$). Pre pranie je monotónnosť nutná podmienka: viac bielizne alebo špinavšia bielizeň
nemá skrátiť čas prania.
"""

Z1_BASE = """
Základný model vznikol podľa popisu vyššie. Premenné `M`, `ZB` a `CP` majú tieto funkcie
príslušnosti a rozsahy:
"""

Z1_FAM_A = """
Najprv meníme tvar a počet funkcií príslušnosti pri rovnakých rozsahoch, pravidlách a
defuzzifikácii: `gaussmf` s tromi funkciami, `trapmf` s tromi funkciami a `trimf` s piatimi
funkciami (25 pravidiel; k trom základným pribudnú krajné `velmi_*`).
"""

Z1_FAM_B = """
Ďalej zmeníme rozsahy premenných. Pôvodné (menovité) rozsahy sú $M \\in [<<m0>>, <<m1>>]$ kg,
$ZB \\in [<<z0>>, <<z1>>]$ %, $CP \\in [<<c0>>, <<c1>>]$ min. V rozšírenom variante sú
$M \\in [<<wm0>>, <<wm1>>]$ kg, $ZB \\in [<<wz0>>, <<wz1>>]$ %, $CP \\in [<<wc0>>, <<wc1>>]$ min. Funkcie príslušnosti sa
prispôsobia novým rozsahom, testovacie body zostávajú v menovitých rozsahoch.
"""

Z1_FAM_C = """
Tretia skupina mení počet pravidiel pri troch trojuholníkových funkciách. Úplná báza má
9 pravidiel (základný model). Zredukovaná báza má <<nred>> pravidiel:

<<redrules>>

Minimálna báza má <<nmin>> pravidlá, len závislosť od zašpinenia:

<<minrules>>
"""

Z1_FAM_D = """
Nakoniec meníme defuzzifikačnú metódu pri základnom modeli: `centroid` (základ), `bisector`
(prerozdeľuje plochu na polovice), `mom`, `som` a `lom` (stred, najmenšia a najväčšia hodnota z
množiny, na ktorej agregovaná funkcia dosahuje maximum). Metódy `mom`, `som` a `lom` dávajú len hrubo stupňovitý výstup:
<<steps>> Také modely sa pre plynulé riadenie nehodia, aj keď je ich výstup formálne
monotónny. Obrázok ukazuje čas prania pozdĺž uhlopriečky od $(M, ZB) = (1\\ \\text{kg}, 20\\ \\%)$ po
$(8\\ \\text{kg}, 100\\ \\%)$.
"""

Z1_SUMMARY = """
Súhrn všetkých variantov je v tabuľke a v stĺpcovom grafe. Najnižšie RMSE spomedzi všetkých
variantov (aj nemonotónnych) má `<<allbest>>` (<<allrmse>> min). Monotónne nie sú varianty:
<<nonmono>>

<<nonmonoWhere>>

Fyzikálne to znamená, že pri týchto modeloch by po pridaní bielizne alebo pri väčšom zašpinení
práčka prala kratšie, a také správanie je neprijateľné. Preto sa nemôžu stať vybraným modelom,
aj keď majú nízku chybu. Medzi monotónnymi variantmi je najlepší `<<best>>`.
"""

Z1_TESTPOINTS = """
Pre päť pomenovaných testovacích bodov (malá a čistá, malá a špinavá, stredná, veľká a čistá,
veľká a špinavá bielizeň) porovnávame výstup všetkých variantov s referenciou. Body ležia
vo vnútri menovitých rozsahov.
"""

Z1_SELECTED = """
Ako „optimálny“ sme podľa uvedeného kritéria vybrali model `<<best>>` (<<nMF>> funkcií
príslušnosti `<<shape>>` na každú premennú, <<nRules>> pravidiel, defuzzifikácia `<<defuzz>>`).
Má najnižšie RMSE (<<rmse>> min) a maximálnu chybu <<maxerr>> min medzi všetkými monotónnymi
variantmi, pričom základný model má RMSE <<brmse>> min. Dôvodom je zrejme jemnejšie delenie vstupov a výstupu na päť
funkcií príslušnosti, vďaka ktorému sa výstup viac priblíži lineárnej referencii.
"""

Z1_CONCLUSION = """
Vytvorili sme a otestovali fuzzy model práčky (vstupy $M$, $ZB$, výstup $CP$) v <<count>>
variantoch: pri zmene tvaru a počtu funkcií príslušnosti, rozsahov, počtu pravidiel a
defuzzifikačnej metódy. Vybraný „optimálny“ model je `<<best>>` s RMSE <<rmse>> min a
maximálnou chybou <<maxerr>> min voči vlastnej referencii $CP_{ref}$ (referencia je odhad autora,
nie meranie). Táto chyba je stále dosť veľká: ťažisková defuzzifikácia nedosiahne krajné hodnoty
rozsahu výstupu a referencia je lineárna. Rozhodnutie je preto relatívne, medzi variantmi,
nie absolútne. Nemonotónne varianty (<<nonmono>>) sme vylúčili. Hrubo stupňovité výstupy
metód `mom`, `som` a `lom` nie sú vhodné pre plynulé riadenie. Zredukovanie pravidiel
neprinieslo zlepšenie: zredukovaná báza má takmer rovnaké RMSE ako úplná, minimálna báza ho zhorší.
"""

Z1_LABELS = {"nominal": "menovité", "wide": "rozšírené",
             "full": "úplná", "reduced": "zredukovaná", "minimal": "minimálna"}


def _monotone_issue(grid):
    """Describe the first place where the output decreases (along M or ZB)."""
    pts = {(num(r["M"]), num(r["ZB"])): num(r["cpFis"]) for r in grid}
    Ms = sorted({k[0] for k in pts})
    Zs = sorted({k[1] for k in pts})
    for z in Zs:
        for a, b in zip(Ms, Ms[1:]):
            if pts[(b, z)] < pts[(a, z)] - 1e-6:
                return (f"pri $ZB = {mfmt(z)}$ % klesne $CP$ z {fmt(pts[(a, z)])} na {fmt(pts[(b, z)])} min, "
                        f"keď hmotnosť vzrastie z {fmt(a)} na {fmt(b)} kg")
    for m in Ms:
        for a, b in zip(Zs, Zs[1:]):
            if pts[(m, b)] < pts[(m, a)] - 1e-6:
                return (f"pri $M = {mfmt(m)}$ kg klesne $CP$ z {fmt(pts[(m, a)])} na {fmt(pts[(m, b)])} min, "
                        f"keď zašpinenie vzrastie z {fmt(a)} na {fmt(b)} %")
    return None


def build_z1():
    d = Doc(1, ROOT / "zadanie_1")
    res = read_csv(d.out_dir / "results.csv")
    for r in res:
        for k in ("nMF", "nRules", "monotone", "noRuleCount"):
            r[k] = int(r[k])
        for k in ("rmse", "maxErr"):
            r[k] = num(r[k])
    by = {r["id"]: r for r in res}
    best_id = need(d.out_dir / "best.txt").read_text().strip()
    best = by[best_id]
    mono = [r for r in res if r["monotone"]]
    assert best["maxErr"] == min(r["maxErr"] for r in mono), "max. chyba vybraného nie je najnižšia"
    assert best["rmse"] == min(r["rmse"] for r in mono), "best.txt nie je najlepší monotónny variant"
    nonmono = [r for r in res if not r["monotone"]]
    tp = read_csv(d.out_dir / "testpoints.csv")
    base_fis = parse_fis(d.out_dir / "baseline.fis")
    wide_fis = parse_fis(d.out_dir / "range_wide.fis")

    d.title("I", "Fuzzy model práčky: tvorba, testovanie a výber optimálneho variantu")
    d.h(2, "Zadanie")
    d.add(Z1_INTRO)

    # ---- process & variables
    d.h(2, "Proces a premenné")
    d.add(Z1_PROCESS)
    units = {"M": "kg", "ZB": "%", "CP": "min"}
    desc = {"M": "hmotnosť bielizne", "ZB": "zašpinenie bielizne", "CP": "čas prania (cyklus)"}
    rows = []
    for var, kind in [(v, "vstup") for v in base_fis["inputs"]] + [(v, "výstup") for v in base_fis["outputs"]]:
        rows.append([f"`{var['Name']}`", desc[var["Name"]], kind, f"[{fmt(var['range'][0])}; {fmt(var['range'][1])}] {units[var['Name']]}",
                     ", ".join(f"`{m['name']}`" for m in var["mfs"])])
    d.table("Premenné základného modelu.", ["Premenná", "Význam", "Typ", "Rozsah", "Funkcie príslušnosti"], rows,
            align=["l", "l", "l", "l", "l"])

    # ---- reference
    d.h(2, "Referencia a kritérium výberu")
    d.add(Z1_REF)
    d.fig("reference_surface.png", "Referenčná závislosť $CP_{ref}(M, ZB)$ (vlastný odhad autora)")

    # ---- baseline
    d.h(2, "Základný model")
    d.add(Z1_BASE)
    d.fig("baseline_mf_M.png", "Funkcie príslušnosti vstupu `M` (základný model)")
    d.fig("baseline_mf_ZB.png", "Funkcie príslušnosti vstupu `ZB` (základný model)")
    d.fig("baseline_mf_CP.png", "Funkcie príslušnosti výstupu `CP` (základný model)")
    d.csv_table("Báza pravidiel základného modelu (riadky: hmotnosť `M`, stĺpce: zašpinenie `ZB`, bunky: čas prania `CP`).", "baseline_rules.csv", first_header="M / ZB")
    d.fig("baseline_surface.png", "Prechodová plocha základného modelu")
    b = by["baseline"]
    d.add(f"Základný model má RMSE {fmt(b['rmse'])} min a maximálnu chybu {fmt(b['maxErr'])} min voči referencii; "
          f"jeho výstup je monotónny.")

    def fam_table(caption, family):
        rows = []
        for r in [by["baseline"]] + [x for x in res if x["family"] == family]:
            rows.append([f"`{r['id']}`", r["nMF"], f"`{r['shape']}`", Z1_LABELS[r["ranges"]],
                         f"{Z1_LABELS[r['rules']]} ({r['nRules']})", f"`{r['defuzz']}`",
                         fmt(r["rmse"]), fmt(r["maxErr"]), "áno" if r["monotone"] else "nie"])
        d.table(caption, ["Variant", "MF", "Tvar", "Rozsahy", "Pravidlá", "Defuzz.", "RMSE [min]",
                          "Max. chyba [min]", "Monotónny"], rows,
                align=["l", "r", "l", "l", "l", "l", "r", "r", "c"])

    # ---- (a)
    d.h(2, "Varianty podľa zadania")
    d.h(3, "a) Funkcie príslušnosti a ich počet")
    d.add(Z1_FAM_A)
    fam_table("Varianty a): zmena funkcií príslušnosti (prvý riadok je základný model).", "mf")
    for vid, name in [("mf_gauss3", "gaussovské funkcie, 3 na premennú"), ("mf_trap3", "lichobežníkové funkcie, 3 na premennú"),
                      ("mf_tri5", "trojuholníkové funkcie, 5 na premennú")]:
        d.fig(f"{vid}_surface.png", f"Prechodová plocha variantu `{vid}` ({name})")
    gauss = by["mf_gauss3"]
    if not gauss["monotone"]:
        d.add("Variant `mf_gauss3` má síce takmer rovnaké RMSE ako základný model, ale nie je monotónny; vysvetlenie je nižšie.")

    # ---- (b)
    d.h(3, "b) Rozsahy premenných")
    inp, wi = base_fis["inputs"], wide_fis["inputs"]
    d.add(fill(Z1_FAM_B,
               m0=fmt(inp[0]["range"][0]), m1=fmt(inp[0]["range"][1]),
               z0=fmt(inp[1]["range"][0]), z1=fmt(inp[1]["range"][1]),
               c0=fmt(base_fis["outputs"][0]["range"][0]), c1=fmt(base_fis["outputs"][0]["range"][1]),
               wm0=fmt(wi[0]["range"][0]), wm1=fmt(wi[0]["range"][1]),
               wz0=fmt(wi[1]["range"][0]), wz1=fmt(wi[1]["range"][1]),
               wc0=fmt(wide_fis["outputs"][0]["range"][0]), wc1=fmt(wide_fis["outputs"][0]["range"][1])))
    fam_table("Variant b): rozšírené rozsahy (prvý riadok je základný model).", "range")
    d.fig("range_wide_surface.png", "Prechodová plocha variantu `range_wide` (rozšírené rozsahy)")
    if not by["range_wide"]["monotone"]:
        d.add("Rozšírenie rozsahov zhoršilo RMSE a výstup variantu `range_wide` už nie je monotónny (podrobnosti sú v súhrne nižšie).")

    # ---- (c)
    d.h(3, "c) Počet a podoba pravidiel")
    red = parse_fis(d.out_dir / "rules_reduced.fis")
    mini = parse_fis(d.out_dir / "rules_minimal.fis")
    d.add(fill(Z1_FAM_C, nred=len(red["rules"]), nmin=len(mini["rules"]),
               redrules="\n".join(f"{i}. {mamdani_rule_text(red, r)}" for i, r in enumerate(red["rules"], 1)),
               minrules="\n".join(f"{i}. {mamdani_rule_text(mini, r)}" for i, r in enumerate(mini["rules"], 1))))
    fam_table("Varianty c): zmena počtu pravidiel (prvý riadok je základný model).", "rules")
    d.fig("rules_reduced_surface.png", "Prechodová plocha variantu `rules_reduced`")
    d.fig("rules_minimal_surface.png", "Prechodová plocha variantu `rules_minimal`")

    # ---- (d)
    d.h(3, "d) Defuzzifikačná metóda")
    steps = []
    for m in ("mom", "som", "lom"):
        g = read_csv(d.out_dir / f"defuzz_{m}_grid.csv")
        vals = sorted({round(num(x["cpFis"]), 3) for x in g})
        steps.append(f"`{m}` nadobúda iba {len(vals)} {'rôzne hodnoty' if len(vals) < 5 else 'rôznych hodnôt'} ({', '.join(fmt(v) for v in vals)} min)")
    d.add(fill(Z1_FAM_D, steps="; ".join(steps) + "."))
    fam_table("Varianty d): zmena defuzzifikácie (prvý riadok je základný model).", "defuzz")
    d.fig("compare_defuzz.png", "Čas prania pozdĺž uhlopriečky pre päť defuzzifikačných metód")
    for m in ("bisector", "mom", "som", "lom"):
        d.fig(f"defuzz_{m}_surface.png", f"Prechodová plocha variantu `defuzz_{m}`")

    # ---- summary
    d.h(2, "Súhrn výsledkov")
    d.table("Všetky varianty a ich chyba voči referencii.",
            ["Variant", "Skupina", "RMSE [min]", "Max. chyba [min]", "Monotónny"],
            [[f"`{r['id']}`", r["family"], fmt(r["rmse"]), fmt(r["maxErr"]), "áno" if r["monotone"] else "nie"]
             for r in res], align=["l", "l", "r", "r", "c"])
    d.fig("compare_rmse.png", "RMSE všetkých variantov voči referencii")
    where = []
    for r in nonmono:
        issue = _monotone_issue(read_csv(d.out_dir / f"{r['id']}_grid.csv"))
        if issue:
            where.append(f"- `{r['id']}`: {issue}.")
    allbest = min(res, key=lambda r: r["rmse"])
    d.add(fill(Z1_SUMMARY, allbest=allbest["id"], allrmse=fmt(allbest["rmse"]),
               nonmono=", ".join(f"`{r['id']}`" for r in nonmono) + ".",
               nonmonoWhere="V týchto modeloch výstup niekde klesá, hoci vstup rastie:\n\n" + "\n".join(where)
               if where else "", best=best_id))
    d.add(Z1_TESTPOINTS)
    names = [r["name"] for r in tp]
    header = ["Variant"] + [f"`{r['name']}` (M = {fmt(r['M'])}, ZB = {fmt(r['ZB'])})" for r in tp]
    rows = [["**referencia**"] + [fmt(r["cpRef"]) for r in tp]]
    for r in res:
        rows.append([f"`{r['id']}`"] + [fmt(t[r["id"]]) for t in tp])
    d.table("Testovacie body: čas prania $CP$ [min] podľa referencie a jednotlivých variantov.", header, rows)

    # ---- selected model
    d.h(2, "Vybraný model")
    d.add(fill(Z1_SELECTED, best=best_id, nMF=best["nMF"], shape=best["shape"], nRules=best["nRules"],
               defuzz=best["defuzz"], rmse=fmt(best["rmse"]), maxerr=fmt(best["maxErr"]), brmse=fmt(b["rmse"])))
    G = lambda n, c: [(n, c)]
    d.fig(None, None, gui=G("gui_fis.png", "Fuzzy Logic Designer: vybraný model (vstupy `M`, `ZB`, výstup `CP`)"))
    d.fig(f"{best_id}_mf_M.png", "Funkcie príslušnosti vstupu `M` vybraného modelu",
          gui=G("gui_mf_M.png", "Membership Function Editor: vstup `M`"))
    d.fig(f"{best_id}_mf_ZB.png", "Funkcie príslušnosti vstupu `ZB` vybraného modelu",
          gui=G("gui_mf_ZB.png", "Membership Function Editor: vstup `ZB`"))
    d.fig(f"{best_id}_mf_CP.png", "Funkcie príslušnosti výstupu `CP` vybraného modelu",
          gui=G("gui_mf_CP.png", "Membership Function Editor: výstup `CP`"))
    d.fig(None, None, gui=G("gui_rules.png", "Rule Editor: pravidlá vybraného modelu"))
    d.csv_table("Báza pravidiel vybraného modelu (riadky: `M`, stĺpce: `ZB`, bunky: `CP`).",
                f"{best_id}_rules.csv", first_header="M / ZB")
    d.fig(None, None, gui=G("gui_ruleview.png", "Rule Viewer: vybraný model pre jeden pár vstupov"))
    d.fig(f"{best_id}_surface.png", "Prechodová plocha vybraného modelu",
          gui=G("gui_surface.png", "Surface Viewer: vybraný model"))

    d.h(2, "Záver")
    d.add(fill(Z1_CONCLUSION, count=len(res), best=best_id, rmse=fmt(best["rmse"]), maxerr=fmt(best["maxErr"]),
               nonmono=", ".join(f"`{r['id']}`" for r in nonmono)))

    d.appendix("Súčasťou odovzdania sú tieto súbory (cesty sú relatívne ku koreňu projektu).", [
        ("Matlab skripty", listing(d, ["*.m"], lambda p: "skript projektu")),
        ("Fuzzy modely", listing(d, ["out/*.fis"], lambda p: "model vo formáte FIS")),
        ("Tabuľky", listing(d, ["out/*.csv", "out/best.txt"], lambda p: "výsledky")),
        ("Obrázky", [(f"odovzdanie/img/z1/{n}", "obrázok použitý v správe") for n in d.copied]),
    ])
    return d.write("Zadanie_1_Hantak.md"), d


# --------------------------------------------------------------------------

BUILDERS = {"1": build_z1, "2": build_z2, "3": build_z3}


def main(argv):
    which = argv[1] if len(argv) > 1 else "all"
    if which not in ("1", "2", "3", "all"):
        sys.exit("Použitie: make_reports.py [1|2|3|all]")
    todo = ["1", "2", "3"] if which == "all" else [which]
    for n in todo:
        fresh_img_dir(int(n))
        path, doc = BUILDERS[n]()
        print(f"Zadanie {n}: {path.relative_to(ROOT)} "
              f"({doc.nimg} obrázkov, {doc.ntables} tabuliek)")


if __name__ == "__main__":
    main(sys.argv)
