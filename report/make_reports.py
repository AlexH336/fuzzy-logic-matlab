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
RULEVIEW_INPUT = (4.5, 60.0)    # (M, ZB) set in the Rule Inference screenshot gui_ruleview.png
ACADEMIC_YEAR = "ZS 2026/2027"
GAUSS_SIGMA_RATIO = 2.3548      # FWHM / sigma of a Gaussian: d/sigma so neighbours cross at 0.5
NO_OVERSHOOT_PCT = 0.5          # overshoot below this counts as "practically none" (Zadanie 3)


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


def fmtf(x, dec=2):
    """Fixed number of decimals with decimal comma (tables)."""
    return f"{float(x):.{dec}f}".replace(".", ",").replace("-", "−")


_SUP = str.maketrans("-0123456789", "⁻⁰¹²³⁴⁵⁶⁷⁸⁹")


def fmt_sci(x, sig=2):
    """Scientific notation, e.g. 3,0·10⁻⁸ (unicode superscripts)."""
    mant, exp = f"{float(x):.{sig - 1}e}".split("e")
    return f"{mant.replace('.', ',')}·10{str(int(exp)).translate(_SUP)}"


def mfmt(x, sig=4):
    """Number for use inside $...$: decimal comma protected by braces."""
    return fmt(x, sig).replace(",", "{,}").replace("−", "-")


def join_and(items):
    """'3', '3 a 5', '3, 5 a 7'."""
    items = [str(i) for i in items]
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " a " + items[-1]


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
        self.final_img_dir = OUT_DIR / "img" / f"z{n}"
        # Images are staged here and swapped in by write(), so a failed build
        # (missing input) never deletes the previous images.
        self.img_dir = OUT_DIR / "img" / f"z{n}.tmp"
        if self.img_dir.exists():
            shutil.rmtree(self.img_dir)
        self.lines = []
        self.nfig = 0
        self.ntab = 0
        self.labels = {}                        # label -> figure number

    # -- plain text ---------------------------------------------------------
    def add(self, text=""):
        self.lines.append(text.strip("\n"))
        self.lines.append("")

    def h(self, level, text):
        self.add("#" * level + " " + text)

    # -- figures ------------------------------------------------------------
    def has_gui(self, name):
        return (self.gui_dir / name).is_file()

    def _embed(self, src, caption, label=None):
        self.nfig += 1
        if label:
            self.labels[label] = self.nfig
        self.img_dir.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(src, self.img_dir / src.name)
        cap = f"Obr. {self.nfig}: {caption}"
        self.lines.append(f"![{cap}](img/z{self.n}/{src.name})")
        self.lines.append("")
        self.lines.append(f"*{cap}*")
        self.lines.append("")

    def fig(self, name, caption, gui=(), label=None, fallback=False):
        """Embed generated figure `name` (from out/). `gui` is a list of
        (file, caption) pairs embedded before it when the file exists.
        With `fallback`, the generated figure shows the same thing as the GUI
        screenshot(s) and is embedded only when none of them exists.
        `label` names the first figure embedded by this call so that text can
        refer to its number with {{fig:label}} (resolved in write())."""
        shown = 0
        for gname, gcap in gui:
            gp = self.gui_dir / gname
            if gp.is_file():
                self._embed(gp, gcap, label)
                label = None
                shown += 1
        if name is not None and not (fallback and shown):
            self._embed(need(self.out_dir / name), caption, label)

    # -- tables -------------------------------------------------------------
    def table(self, caption, header, rows, align=None):
        self.ntab += 1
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
        rows = [[f"`{r[0]}`"] + [f"`{c}`" for c in r[1:]] for r in raw[1:]]
        self.table(caption, header, rows, align=["l"] + ["c"] * (len(header) - 1))

    # -- boilerplate --------------------------------------------------------
    def title(self, roman, subtitle):
        self.lines.append("# Kontroling")
        self.lines.append("")
        self.lines.append(f"## Zadanie {roman}")
        self.lines.append("")
        self.lines.append(f"### {subtitle}")
        self.lines.append("")
        self.lines.append(f"**Autor:** {AUTHOR}  ")
        self.lines.append(f"**Akademický rok:** {ACADEMIC_YEAR}")
        self.lines.append("")
        self.lines.append(PAGE_BREAK)
        self.lines.append("")

    def appendix(self, items, simulink=False):
        n = self.n
        self.lines.append(PAGE_BREAK)
        self.lines.append("")
        self.h(2, "Príloha: odovzdané súbory")
        tools = "Fuzzy Logic Toolbox a Simulink" if simulink else "Fuzzy Logic Toolbox"
        self.add(f"Celý výpočet spustíme v MATLABe (R2026b, {tools}) z koreňa projektu príkazom "
                 f"`run('zadanie_{n}/run_zadanie{n}.m')`, testy príkazom `runtests('zadanie_{n}/tests')`.")
        for path, desc in items:
            self.lines.append(f"- `{path}`: {desc}")
        self.lines.append("")
        self.add(f"Modely (`.fis`) a tabuľky (`.csv`) sa zapíšu do `zadanie_{n}/out/`. Obrázky z tejto správy "
                 f"sú v `odovzdanie/img/z{n}/`, snímky z GUI v `zadanie_{n}/gui/`.")

    def write(self, filename):
        OUT_DIR.mkdir(parents=True, exist_ok=True)
        text = "\n".join(self.lines).rstrip() + "\n"
        text = re.sub(r"\{\{fig:(\w+)\}\}", lambda m: str(self.labels[m.group(1)]), text)
        if self.final_img_dir.exists():
            shutil.rmtree(self.final_img_dir)
        if self.img_dir.exists():
            self.img_dir.rename(self.final_img_dir)
        (OUT_DIR / filename).write_text(text, encoding="utf-8")
        return OUT_DIR / filename


def describe(p):
    """One-line purpose of a project file, by name."""
    known = {
        "buildWasher.m": "zostaví fuzzy model práčky",
        "evalWasher.m": "porovná model s referenciou (RMSE, maximálna chyba, monotónnosť)",
        "refCP.m": "referenčný čas prania",
        "run_zadanie1.m": "hlavný skript, vytvorí a vyhodnotí všetky varianty",
        "buildSugeno.m": "zostaví model typu Sugeno",
        "evalModel.m": "porovná model s presnou funkciou (RMSE, maximálna chyba)",
        "run_zadanie2.m": "hlavný skript, vytvorí a porovná všetky modely",
        "buildController.m": "zostaví fuzzy kontrolér typu Mamdani",
        "buildLoopModel.m": "zostaví simulačný model slučky",
        "printLoopModel.m": "nakreslí blokovú schému slučky",
        "runLoop.m": "odsimuluje slučku s daným kontrolérom",
        "stepMetrics.m": "vypočíta preregulovanie, dobu regulácie a ustálenú odchýlku",
        "run_zadanie3.m": "hlavný skript, vytvorí a odsimuluje všetky kontroléry",
        "fuzzy_loop.slx": "model slučky v Simulinku",
    }
    return known.get(p.name, "súbor projektu")


def listing(doc, patterns):
    """(relative path, description) for files in zadanie_N matching patterns."""
    items = []
    for pat in patterns:
        for p in sorted(doc.src.glob(pat)):
            items.append((p.relative_to(ROOT).as_posix(), describe(p)))
    return items


# ==========================================================================
# Zadanie 2 – Sugeno approximation of y = (x + 2)^2
# ==========================================================================

Z2_INTRO = """
Úlohou bolo aproximovať funkciu $y = (x+2)^2$ fuzzy modelom typu Sugeno, v úlohe 1
s konštantným výstupom pravidiel (singleton) a v úlohe 2 s lineárnym. V úlohe 3 sme rôzne
modely porovnali a vybrali najlepší.
"""

Z2_SETUP = """
Funkciu sme aproximovali na intervale $x \\in [-4, 0]$, ktorý je súmerný okolo vrcholu
$x = -2$, takže $y \\in [0, 4]$. Stredy funkcií príslušnosti $c_k$ sú rozložené rovnomerne
vrátane krajných bodov, vo vzdialenosti $d = 4/(N-1)$, kde $N$ je počet funkcií. Trojuholník `trimf` má parametre
$[c-d,\\ c,\\ c+d]$ a `gaussmf` má $\\sigma = d/<<sr>>$, aby sa susedné funkcie pretínali vo výške 0,5.
Každá funkcia má jedno pravidlo s váhou 1. RMSE a maximálnu absolútnu chybu sme merali
v 201 rovnomerne rozložených bodoch.
"""

Z2_U1 = """
Najprv sme si určili vstupné údaje pre $N = <<N>>$. V MATLABe sme potom vytvorili FIS typu
Sugeno so vstupom `x` a výstupom `y` a pre vstup sme nastavili <<N>> gaussovských funkcií
`mf1` až `mf<<N>>` so stredmi v bodoch $c_k$ (defuzzifikácia `wtaver`).
"""

Z2_U1_RULES = """
Každá funkcia má jedno pravidlo a jeho výstupom je konštanta $f(c_k)$ z tabuľky.
"""

Z2_U1_RESULT = """
Model má RMSE = <<rmse>> a maximálnu chybu <<maxerr>>. Krivka je hladká, ale od paraboly
sa viditeľne odchyľuje.
"""

Z2_U2 = """
V úlohe 2 sme vstupné funkcie nechali a výstupy pravidiel sme zmenili na dotyčnice funkcie
v strede $c_k$:

$$y = f(c_k) + f'(c_k)\\,(x - c_k) = 2\\,(c_k + 2)\\,x + 4 - c_k^2 .$$

Parametre pravidiel vyšli takto:
"""

Z2_U2_RESULT = """
Model s lineárnymi výstupmi má RMSE = <<rmse>> a maximálnu chybu <<maxerr>>, teda <<verdict>>
než v úlohe 1 (RMSE = <<rmse1>>). Lineárne výstupy sledujú sklon funkcie okolo každého stredu,
preto sa krivka viac drží paraboly.<<below>>
"""

Z2_U3_INTRO = """
V úlohe 3 sme vyhodnotili všetky kombinácie $N \\in \\{3, 5, 7\\}$, tvaru (`trimf`, `gaussmf`),
výstupu (konštantný, lineárny) a defuzzifikácie (`wtaver`, `wtsum`), spolu <<count>> modelov
zoradených podľa RMSE. Pri rovnakom RMSE rozhodla maximálna chyba, potom sme dali prednosť
konštantnému výstupu pred lineárnym, `wtaver` pred `wtsum` a `trimf` pred `gaussmf`.
"""

Z2_U3_DEFUZZ = """
Metódy `centroid`, `mom` a `bisector` zo zadania patria k modelom typu Mamdani, kde je výstupom
fuzzy množina. Pre Sugeno má MATLAB len vážený priemer `wtaver` a vážený súčet `wtsum`, preto
sme porovnali tieto dve. Pri `trimf` dávajú rovnaký výsledok, lebo váhy susedných trojuholníkov
majú v každom bode súčet 1. Gaussovské váhy majú v strede funkcie súčet asi <<wsum>> (vlastná
funkcia a dve susedné) a `wtsum` ho nenormuje, takže výstup je skreslený. <<wtsumNote>>
"""

Z2_U3_TIE = """
Pri `trimf` majú konštantné aj lineárne výstupy presne rovnakú chybu pre každé $N$. Platí to pre
našu voľbu výstupov, teda hodnoty funkcie a dotyčnice v stredoch. S trojuholníkmi je konštantný model
medzi susednými stredmi priamka medzi bodmi paraboly a leží nad ňou, model s dotyčnicami leží
o rovnaký kúsok pod ňou. Chyba je teda rovnako veľká, len s opačným znamienkom,
a vybrali sme jednoduchší konštantný výstup, ktorý má menej parametrov.
"""

Z2_U3_BEST = """
Najlepší je model, ktorý má <<nf>> príslušnosti `<<shape>>`, <<cons>> výstupy a defuzzifikáciu
`<<defuzz>>`. Jeho RMSE je <<rmse>> a maximálna chyba <<maxerr>>. Rovnakú chybu majú ešte
<<ties>> ďalšie modely, vybrali sme prvý podľa poradia z úvodu úlohy 3.
"""

Z2_CONCLUSION = """
Funkciu $y = (x+2)^2$ sme aproximovali modelmi typu Sugeno s konštantnými aj lineárnymi výstupmi
a RMSE klesalo s počtom funkcií príslušnosti vo všetkých kombináciách. Pri `trimf` mali oba typy
výstupov pri našej voľbe konštánt a dotyčníc rovnakú chybu, pri `gaussmf` s `wtaver` boli lineárne presnejšie pre každé $N$ a `wtsum`
bol pri gaussovských funkciách s konštantnými výstupmi horší. Z <<count>> modelov vyšiel najlepší
model s <<N>> funkciami `<<shape>>` a <<cons>> výstupmi (`<<defuzz>>`), ktorý má RMSE = <<rmse>>
a maximálnu chybu <<maxerr>> pri hodnotách funkcie od 0 do 4.
"""


def build_z2():
    d = Doc(2, ROOT / "zadanie_2")
    res = read_csv(d.out_dir / "results.csv")
    for r in res:
        r["N"] = int(r["N"])
        r["rmse"] = float(r["rmse"])
        r["maxErr"] = float(r["maxErr"])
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

    wsum = 1 + 2 * math.exp(-GAUSS_SIGMA_RATIO ** 2 / 2)
    lin_wt = [(N, row(N, "gaussmf", "linear", "wtsum")["rmse"] < row(N, "gaussmf", "linear", "wtaver")["rmse"])
              for N in (3, 5, 7)]
    if all(not b for _, b in lin_wt):
        wtsum_note = "Pri konštantných aj lineárnych výstupoch je `wtsum` horší než `wtaver` pre každé $N$."
    else:
        def n_text(ns):
            ns = [str(n) for n in ns]
            return f"$N = {ns[0]}$" + (" a " + join_and(ns[1:]) if len(ns) > 1 else "")
        better = n_text([N for N, b in lin_wt if b])
        worse = n_text([N for N, b in lin_wt if not b]) if not all(b for _, b in lin_wt) else ""
        wtsum_note = (f"Pri konštantných výstupoch je `wtsum` horší pre každé $N$. Pri lineárnych "
                      f"vyšiel pre {better} o niečo lepší, lebo väčšie váhy čiastočne vyrovnajú to, "
                      f"že dotyčnice ležia pod parabolou" + (f", pre {worse} je horší." if worse else "."))

    d.title("II", "Aproximácia nelineárnej funkcie pomocou fuzzy modelu typu Sugeno")

    d.h(2, "Zadanie")
    d.add(Z2_INTRO)
    d.add(fill(Z2_SETUP, sr=mfmt(GAUSS_SIGMA_RATIO)))

    # ---- Úloha 1
    d.h(2, "Úloha 1: Sugeno model s konštantným výstupom")
    d.add(fill(Z2_U1, N=n1))
    d.table(f"Vstupné údaje pre aproximáciu (N = {n1}).", ["k", "c_k", "f(c_k)"],
            [[i + 1, fmt(r["c_k"]), fmt(r["f_ck"])] for i, r in enumerate(data)])
    d.fig("uloha1_mf.png", "Vstupné funkcie príslušnosti `x` (úloha 1)",
          gui=[("gui_uloha1_mf_x.png", f"Membership Function (MF) Editor: vstup `x` s {n1} gaussovskými funkciami príslušnosti")],
          fallback=True)
    d.add(Z2_U1_RULES)
    if not d.has_gui("gui_uloha1_rules.png"):   # the screenshot shows the rules and their constants
        for i, r in enumerate(u1["rules"], 1):
            d.lines.append(f"{i}. {sugeno_rule_text(u1, r)}")
        d.lines.append("")
    d.fig(None, None, gui=[("gui_uloha1_rules.png", "Rule Editor: pravidlá modelu s konštantným výstupom (vpravo konštanty výstupu)")])
    d.fig("uloha1_fit.png", "Aproximácia funkcie $y = (x+2)^2$ modelom s konštantným výstupom (úloha 1)")
    d.add(fill(Z2_U1_RESULT, rmse=fmtf(r1["rmse"], 4), maxerr=fmtf(r1["maxErr"], 4)))

    # ---- Úloha 2
    d.h(2, "Úloha 2: Sugeno model s lineárnym výstupom")
    d.add(Z2_U2)
    rows = []
    for k, (c, mf) in enumerate(zip(data, u2["outputs"][0]["mfs"]), 1):
        rows.append([k, fmt(c["c_k"]), fmt(mf["params"][0]), fmt(mf["params"][1])])
    d.table("Parametre lineárnych výstupov $y = ax + b$ (dotyčnice v stredoch).", ["k", "c_k", "a", "b"], rows)
    if not d.has_gui("gui_uloha2_output.png"):  # the screenshot shows the same parameters
        d.add("Pravidlá:")
        for i, r in enumerate(u2["rules"], 1):
            d.lines.append(f"{i}. {sugeno_rule_text(u2, r)}")
        d.lines.append("")
    d.fig(None, None, gui=[("gui_uloha2_output.png", "Membership Function (MF) Editor: výstup `y` s lineárnymi výstupnými funkciami")])
    d.fig("uloha2_fit.png", "Aproximácia funkcie $y = (x+2)^2$ modelom s lineárnym výstupom (úloha 2)")
    # Task 2 model evaluated here (weighted average of the tangents) to describe where it lies.
    gm = [(mf["params"][0], mf["params"][1]) for mf in u2["inputs"][0]["mfs"]]      # (sigma, centre)
    assert all(mf["type"] == "gaussmf" for mf in u2["inputs"][0]["mfs"]) and u2["system"]["DefuzzMethod"] == "wtaver"
    lin = [mf["params"] for mf in u2["outputs"][0]["mfs"]]                          # [a, b]
    lo, hi = u2["inputs"][0]["range"]
    xs = [lo + (hi - lo) * i / 200 for i in range(201)]
    ys = []
    for x in xs:
        w = [math.exp(-(x - c) ** 2 / (2 * sg ** 2)) for sg, c in gm]
        ys.append(sum(wi * (a * x + b) for wi, (a, b) in zip(w, lin)) / sum(w))
    below = ""
    if all(y <= (x + 2) ** 2 + 1e-9 for x, y in zip(xs, ys)) and min(ys) < 0:
        below = f" Celá však leží pod parabolou a pri vrchole klesne mierne pod nulu (asi {fmtf(min(ys))})."
    d.add(fill(Z2_U2_RESULT, rmse=fmtf(r2["rmse"], 4), maxerr=fmtf(r2["maxErr"], 4), rmse1=fmtf(r1["rmse"], 4),
               verdict="menšiu chybu" if r2["rmse"] < r1["rmse"] else "väčšiu chybu", below=below))

    # ---- Úloha 3
    d.h(2, "Úloha 3: Porovnanie modelov a výber najlepšieho")
    d.add(fill(Z2_U3_INTRO, count=len(res)))
    d.table("Výsledky všetkých modelov zoradené podľa RMSE.",
            ["N", "Tvar MF", "Výstup", "Defuzzifikácia", "RMSE", "Max. chyba"],
            [[r["N"], f"`{r['shape']}`", "konštantný" if r["consequent"] == "constant" else "lineárny",
              f"`{r['defuzz']}`", fmtf(r["rmse"], 4), fmtf(r["maxErr"], 4)] for r in res],
            align=["r", "l", "l", "l", "r", "r"])
    d.fig("compare_rmse.png", "RMSE modelov podľa počtu funkcií príslušnosti (defuzzifikácia `wtaver`)")
    best_wtaver = {N: min(r["rmse"] for r in res if r["N"] == N and r["defuzz"] == "wtaver") for N in (3, 5, 7)}
    d.add("S väčším počtom funkcií chyba prudko klesá, najlepšie RMSE s `wtaver` je "
          f"{fmtf(best_wtaver[3], 4)} pri $N = 3$, {fmtf(best_wtaver[5], 4)} pri $N = 5$ a "
          f"{fmtf(best_wtaver[7], 4)} pri $N = 7$.")
    d.add(Z2_U3_TIE)
    d.fig("compare_defuzz.png", "Porovnanie defuzzifikácie `wtaver` a `wtsum` pre `gaussmf`")
    d.add(fill(Z2_U3_DEFUZZ, wsum=fmt(wsum, 3), wtsumNote=wtsum_note))

    cons_sk = "konštantnými" if best["consequent"] == "constant" else "lineárnymi"
    cons_acc = "konštantné" if best["consequent"] == "constant" else "lineárne"
    d.h(3, "Najlepší model")
    d.add(fill(Z2_U3_BEST, nf=nfun(best["N"]), shape=best["shape"], cons=cons_acc, defuzz=best["defuzz"],
               rmse=fmtf(best["rmse"], 4), maxerr=fmtf(best["maxErr"], 4), ties=len(ties) - 1))
    d.fig("best_mf.png", "Funkcie príslušnosti najlepšieho modelu",
          gui=[("gui_best_mf_x.png", "Membership Function (MF) Editor: vstup `x` najlepšieho modelu")],
          fallback=True)
    d.add("Pravidlá najlepšieho modelu:")
    for i, r in enumerate(best_fis["rules"], 1):
        d.lines.append(f"{i}. {sugeno_rule_text(best_fis, r)}")
    d.lines.append("")
    d.fig(None, None, gui=[("gui_best_rules.png", "Rule Editor: pravidlá najlepšieho modelu")])
    d.fig("best_fit.png", "Aproximácia funkcie $y = (x+2)^2$ najlepším modelom")

    d.h(2, "Záver")
    d.add(fill(Z2_CONCLUSION, count=len(res), N=best["N"], shape=best["shape"], cons=cons_sk,
               defuzz=best["defuzz"], rmse=fmtf(best["rmse"], 4), maxerr=fmtf(best["maxErr"], 4)))

    d.appendix(listing(d, ["*.m"]))
    return d.write("Zadanie_2_Hantak.md"), d


# ==========================================================================
# Zadanie 3 – fuzzy control of P(s) = 2.3 / (37 s + 1)
# ==========================================================================

Z3_INTRO = """
Úlohou bolo v MATLABe a Simulinku odsimulovať riadenie procesu v uzavretej slučke fuzzy
kontrolérom s dvoma vstupmi, odchýlkou $e = r - y$ a jej zmenou $de$. Porovnali sme štyri kontroléry
s 3 + 3 alebo 5 + 5 funkciami príslušnosti vstupov a 5 funkciami výstupu, v tvare `trimf`
alebo `gaussmf`, podľa maximálneho preregulovania (%) a doby regulácie (s).
"""

Z3_PLANT = """
Riadený proces je systém prvého rádu

$$P(s) = \\frac{2{,}3}{37\\,s + 1}$$

so zosilnením $b = 2{,}3$ a časovou konštantou $a = 37$ s. Žiadaná hodnota $r$ je jednotkový
skok v čase $t = 0$.
"""

Z3_LOOP = """
Slučku sme zostavili v Simulinku. Odchýlku $e$ násobíme zosilnením `Ke`, jej zmenu $de$
dostaneme filtrovanou deriváciou $s/(0{,}5\\,s + 1)$ a násobíme zosilnením `Kde`. Obe potom
obmedzíme na $[-1, 1]$, čo je aj rozsah všetkých premenných kontroléra (`e`, `de`, `du`).

Výstup kontroléra `du` je rýchlosť zmeny akčného zásahu. Vynásobíme ho zosilnením `Ku` a integrujeme,
čím dostaneme akčný zásah $u(t) = Ku \\int_0^t du(\\tau)\\,d\\tau$. Bez integrátora by symetrická báza pravidiel
pri $e = 0$ a $de = 0$ dala nulový zásah. Proces však na udržanie $y = 1$ potrebuje trvalý zásah
$u = 1/2{,}3 \\approx 0{,}43$, takže by zostala trvalá regulačná odchýlka. S integrátorom sa $u$
mení, kým odchýlka neklesne na nulu (štruktúra typu PI).
"""

Z3_GAINS = """
Pre všetky kontroléry sme použili rovnaké zosilnenia `Ke` = <<Ke>>, `Kde` = <<Kde>> a `Ku` = <<Ku>>,
aby sme porovnávali len samotné fuzzy kontroléry. S počiatočnou hodnotou `Ku` = 0,08 sa `A_gauss`
ustálil až za 155,7 s, preto sme `Ku` raz zvýšili.
"""

Z3_RULES = """
Kontroléry sú typu Mamdani (AND a implikácia minimum, OR a agregácia maximum, defuzzifikácia
`centroid`). Funkcie príslušnosti sú rozložené rovnomerne na $[-1, 1]$, trojuholníky siahajú po
stredy susedov a gaussovské funkcie sa so susedmi pretínajú vo výške 0,5. Pri troch funkciách
sa volajú `N`, `Z`, `P`, pri piatich `NB`, `NS`, `Z`, `PS`, `PB`.

Pravidlá sme vytvorili z indexov funkcií ($-1, 0, 1$ alebo $-2, \\dots, 2$). Výstup pravidla
má index

$$i_{du} = \\operatorname{clamp}(i_e + i_{de},\\ -2,\\ 2).$$

Všetky pravidlá používajú AND a majú váhu 1. Báza je symetrická a zásah zosilní, keď sa
odchýlka aj jej zmena vychyľujú na tú istú stranu.
"""

Z3_CTRL = """
Kontrolér `<<id>>` (<<e>> + <<de>> + <<du>> funkcií `<<shape>>`, <<rules>> pravidiel) mal pri skoku
preregulovanie <<os>> % a dobu regulácie <<ts>> s.
"""

Z3_COMPARE = """
Všetky štyri kontroléry riadia proces bez trvalej odchýlky (pod <<sse>>) a ustália sa za <<tmin>>
až <<tmax>> s. Najrýchlejší je `<<fastest>>` (<<tfast>> s) s preregulovaním <<osfast>> %,
najrýchlejší prakticky bez preregulovania (pod <<noos>> %) je `<<fastNoOs>>` (<<tno>> s).
Kontroléry s 5 + 5 funkciami a 25 pravidlami neboli rýchlejšie než kontroléry s 3 + 3 funkciami
a 9 pravidlami (<<tB1>> a <<tB2>> s oproti <<tA1>> a <<tA2>> s). Gaussovské funkcie dali pri
rovnakom počte funkcií kratšiu dobu regulácie než trojuholníkové.
"""

Z3_CONCLUSION = """
Navrhli sme fuzzy regulačnú slučku pre proces $P(s) = 2{,}3/(37s+1)$ a porovnali štyri kontroléry
pri rovnakých zosilneniach `Ke` = <<Ke>>, `Kde` = <<Kde>> a `Ku` = <<Ku>>. Všetky ustálili výstup
na žiadanej hodnote za <<tmin>> až <<tmax>> s a preregulovanie bolo najviac <<osmax>> %. Ak rozhoduje
doba regulácie, najlepší je `<<fastest>>` (<<tfast>> s, preregulovanie <<osfast>> %). Ak chceme
reguláciu prakticky bez preregulovania (pod <<noos>> %), najlepší je `<<fastNoOs>>` (<<tno>> s).
"""

SSE_LIMIT = 0.001               # steady-state errors below this are shown as "< 0,001"


def fmt_sse(x):
    """Steady-state error: values below the limit (including 0) as '< 0,001'."""
    x = abs(float(x))
    return f"< {fmt(SSE_LIMIT)}" if x < SSE_LIMIT else fmtf(x, 3)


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
            r[k] = float(r[k])
    by = {r["id"]: r for r in res}
    assert all(r["settlingTime"] < 150 for r in res), "niektorý kontrolér sa neustálil do 150 s"
    assert len(res) == 4

    tmin = min(r["settlingTime"] for r in res)
    tmax = max(r["settlingTime"] for r in res)
    fastest = min(res, key=lambda r: r["settlingTime"])
    no_os = [r for r in res if r["overshootPct"] < NO_OVERSHOOT_PCT]
    fast_no = min(no_os, key=lambda r: r["settlingTime"])
    sse = max(abs(r["steadyStateError"]) for r in res)
    assert sse < SSE_LIMIT, "ustálená odchýlka nie je pod limitom uvedeným v texte"
    assert by["A_gauss"]["settlingTime"] < by["A_tri"]["settlingTime"] and \
        by["B_gauss"]["settlingTime"] < by["B_tri"]["settlingTime"], "gauss nie je rýchlejší"
    assert min(by["A_tri"]["settlingTime"], by["A_gauss"]["settlingTime"]) < \
        min(by["B_tri"]["settlingTime"], by["B_gauss"]["settlingTime"]), "A nie je rýchlejší než B"

    d.title("III", "Riadenie procesov v uzavretej slučke s využitím fuzzy kontrolérov")
    d.h(2, "Zadanie")
    d.add(Z3_INTRO)
    d.h(2, "Riadený proces a regulačná slučka")
    d.add(Z3_PLANT)
    d.fig("model.png", "Bloková schéma regulačnej slučky v Simulinku",
          gui=[("gui_model.png", "Simulink: model regulačnej slučky s fuzzy kontrolérom")],
          fallback=True)
    d.add(Z3_LOOP)
    d.add(fill(Z3_GAINS, Ke=fmt(gains["Ke"]), Kde=fmt(gains["Kde"]), Ku=fmt(gains["Ku"])))

    d.h(2, "Návrh fuzzy kontrolérov")
    d.add(Z3_RULES)
    d.table("Prehľad navrhnutých kontrolérov.",
            ["Kontrolér", "MF `e`", "MF `de`", "MF `du`", "Tvar MF", "Pravidlá"],
            [[f"`{r['id']}`", r["eMFs"], r["deMFs"], r["duMFs"], f"`{r['shape']}`", r["rules"]] for r in res],
            align=["l", "r", "r", "r", "l", "r"])

    # The B controllers use the same 5 functions for e, de and du, so one GUI
    # screenshot (B_tri) covers all three variables; the 5 gaussmf of B_gauss
    # are the du functions already shown for A_gauss.
    assert all(by[c]["eMFs"] == by[c]["deMFs"] == by[c]["duMFs"] for c in ("B_tri", "B_gauss"))
    assert by["A_gauss"]["duMFs"] == by["B_gauss"]["duMFs"] and by["A_gauss"]["shape"] == by["B_gauss"]["shape"]
    gui_b = {
        "fis": ("gui_fis.png", "Fuzzy Logic Designer: kontrolér `B_tri` (vstupy `e`, `de`, výstup `du`)"),
        "e": ("gui_mf_e.png", "Membership Function (MF) Editor: vstup `e` kontroléra `B_tri` "
                              "(`de` a `du` majú rovnaké funkcie)"),
        "rules": ("gui_rules.png", "Rule Editor: pravidlá kontroléra `B_tri`"),
    }
    seen_rules = {}                             # rule table content -> (controller id, table number)
    for r in res:
        cid = r["id"]
        d.h(3, f"Kontrolér `{cid}`")
        d.add(fill(Z3_CTRL, id=cid, e=r["eMFs"], de=r["deMFs"], du=r["duMFs"], shape=r["shape"],
                   rules=r["rules"], os=fmtf(r["overshootPct"]), ts=fmtf(r["settlingTime"])))
        same = []                               # what this controller shares with an earlier one
        if cid == "B_gauss":
            same.append("funkcie príslušnosti sú rovnaké ako pri výstupe `du` kontroléra `A_gauss` "
                        "(obr. {{fig:mf_A_gauss}})")
        elif cid == "B_tri":
            d.fig(f"{cid}_mf.png", f"Funkcie príslušnosti kontroléra `{cid}` (`e`, `de`, `du`)",
                  gui=[gui_b["fis"], gui_b["e"]], fallback=True)
            d.fig(None, None, gui=[gui_b["rules"]])
        else:
            d.fig(f"{cid}_mf.png", f"Funkcie príslušnosti kontroléra `{cid}` (`e`, `de`, `du`)",
                  label=f"mf_{cid}")
        rules_key = tuple(map(tuple, read_csv_raw(d.out_dir / f"{cid}_rules.csv")))
        if rules_key in seen_rules:
            other, tabno = seen_rules[rules_key]
            same.append(f"pravidlá sú rovnaké ako pri kontroléri `{other}` (tab. {tabno})")
        else:
            d.csv_table(f"Báza pravidiel kontroléra `{cid}` (riadky: `e`, stĺpce: `de`, bunky: `du`).",
                        f"{cid}_rules.csv", first_header="e / de")
            seen_rules[rules_key] = (cid, d.ntab)
        if same:
            text = " a ".join(same) + "."
            d.add(text[0].upper() + text[1:])
        d.fig(f"{cid}_surface.png", f"Riadiaca plocha kontroléra `{cid}` (výstup `du` v závislosti od `e` a `de`)")

    d.h(2, "Porovnanie kontrolérov")
    d.table("Kvalita regulácie (jednotkový skok, pásmo ±2 %).",
            ["Kontrolér", "Preregulovanie [%]", "Doba regulácie [s]", "Ustálená odchýlka"],
            [[f"`{r['id']}`", fmtf(r["overshootPct"]), fmtf(r["settlingTime"]), fmt_sse(r["steadyStateError"])]
             for r in res])
    d.add("Preregulovanie je $\\max(0,\\ \\max y - 1)\\cdot 100$ % a doba regulácie je posledný "
          "okamih, keď je $|y-1| > 0{,}02$.")
    d.fig("compare_response.png", "Priebehy výstupu všetkých štyroch kontrolérov a žiadaná hodnota")
    d.add(fill(Z3_COMPARE, sse=fmt(SSE_LIMIT), tmin=fmtf(tmin), tmax=fmtf(tmax), fastest=fastest["id"],
               tfast=fmtf(fastest["settlingTime"]), osfast=fmtf(fastest["overshootPct"]),
               fastNoOs=fast_no["id"], tno=fmtf(fast_no["settlingTime"]), noos=fmt(NO_OVERSHOOT_PCT),
               tB1=fmtf(by["B_tri"]["settlingTime"]), tB2=fmtf(by["B_gauss"]["settlingTime"]),
               tA1=fmtf(by["A_tri"]["settlingTime"]), tA2=fmtf(by["A_gauss"]["settlingTime"])))

    d.h(2, "Záver")
    d.add(fill(Z3_CONCLUSION, Ke=fmt(gains["Ke"]), Kde=fmt(gains["Kde"]), Ku=fmt(gains["Ku"]),
               tmin=fmtf(tmin), tmax=fmtf(tmax), osmax=fmtf(max(r["overshootPct"] for r in res)),
               fastest=fastest["id"], tfast=fmtf(fastest["settlingTime"]), osfast=fmtf(fastest["overshootPct"]),
               fastNoOs=fast_no["id"], tno=fmtf(fast_no["settlingTime"]), noos=fmt(NO_OVERSHOOT_PCT)))

    d.appendix(listing(d, ["*.m", "*.slx"]), simulink=True)
    return d.write("Zadanie_3_Hantak.md"), d


# ==========================================================================
# Zadanie 1 – washing machine fuzzy model
# ==========================================================================

Z1_INTRO = """
Úlohou bolo vytvoriť „optimálny“ fuzzy model zvoleného procesu a otestovať ho pri rôznych
(a) funkciách príslušnosti a ich počte, (b) rozsahoch premenných, (c) pravidlách a
(d) defuzzifikačných metódach. Vybrali sme si práčku so vstupmi hmotnosť bielizne $M$
a zašpinenie $ZB$ a výstupom čas prania $CP$.
"""

Z1_PROCESS = """
V MATLABe sme si vytvorili fuzzy model typu Mamdani. Základná verzia má tri funkcie `trimf`
na premennú, 9 pravidiel a defuzzifikáciu `centroid` (AND minimum, OR a agregácia maximum). Implikáciu
sme vo všetkých variantoch zmenili z minima na súčin (`prod`), ktorý výstupnú funkciu pravidla len
zmenší a jej ťažisko neposunie.
Pri minime sa posúvalo ťažisko orezaných krajných funkcií výstupu a čas prania pri najmenšom
zašpinení s rastúcou hmotnosťou najprv stúpol a potom klesol.

Výstup pravidla má index $\\operatorname{round}(0{,}4\\,i + 0{,}6\\,j)$, kde $i$ a $j$ sú indexy
funkcií hmotnosti a zašpinenia (od 0, od najmenšej hodnoty), takže zašpinenie má väčšiu váhu.
"""

Z1_REF = """
Namerané údaje o praní nemáme, preto sme si zvolili vlastnú referenciu:

$$CP_{ref} = 20 + 100\\,(0{,}4\\,m + 0{,}6\\,z),\\qquad m = \\frac{M - 1}{7},\\quad z = \\frac{ZB - 20}{80}.$$

Je to náš vlastný odhad, v ktorom čas prania rastie s hmotnosťou aj so zašpinením a zašpinenie
má väčší vplyv. Modely sme s ňou porovnali na sieti 5 × 5 bodov v menovitých rozsahoch vstupov
a počítali RMSE a maximálnu chybu. Čas prania nesmie klesnúť, keď pridáme bielizeň alebo keď je
bielizeň špinavšia. Model, ktorý to v týchto 25 bodoch spĺňa, nazývame monotónny, a za „optimálny“
berieme monotónny model s najnižším RMSE.
"""

Z1_BASE = """
Funkcie príslušnosti základného modelu vyzerajú nasledovne:
"""

Z1_FAM_A = """
Najprv sme skúšali iné funkcie príslušnosti: tri `gaussmf`, tri `trapmf` a päť `trimf`
(25 pravidiel, pribudli krajné `velmi_*`). Ostatné nastavenia zostali ako v základnom modeli.
"""

Z1_FAM_B = """
Potom sme rozšírili rozsahy z $M \\in [<<m0>>, <<m1>>]$ kg, $ZB \\in [<<z0>>, <<z1>>]$ %,
$CP \\in [<<c0>>, <<c1>>]$ min na $M \\in [<<wm0>>, <<wm1>>]$ kg, $ZB \\in [<<wz0>>, <<wz1>>]$ %,
$CP \\in [<<wc0>>, <<wc1>>]$ min. Funkcie príslušnosti sme roztiahli, testovacie body zostali
v menovitých rozsahoch.
"""

Z1_FAM_C = """
Pri troch funkciách `trimf` sme potom zmenšili bázu pravidiel. Zredukovaná báza má <<nred>> pravidiel:

<<redrules>>

Minimálna báza má <<nmin>> pravidlá a závisí len od zašpinenia:

<<minrules>>
"""

Z1_FAM_D = """
Nakoniec sme menili defuzzifikáciu. Metóda `bisector` delí plochu pod agregovanou funkciou
na dve rovnaké časti, `mom`, `som` a `lom` berú stred, najmenšiu a najväčšiu hodnotu tam, kde
má agregovaná funkcia maximum. Tieto tri dávajú len niekoľko hodnôt: <<steps>> Čas prania sa mení
po skokoch<<zero>>, takže na plynulé riadenie sa nehodia, aj keď sú formálne monotónne. Na obrázku
je čas prania pozdĺž uhlopriečky od $(1\\ \\text{kg}, 20\\ \\%)$ po $(8\\ \\text{kg}, 100\\ \\%)$.
"""

Z1_SUMMARY = """
Najnižšie RMSE zo všetkých variantov má `<<allbest>>` (<<allrmse>> min). Nemonotónne sú dva
varianty, <<nonmono>> <<nonmonoWhere>>

Takáto práčka by po pridaní bielizne alebo pri väčšom zašpinení prala kratšie, preto sme tieto
varianty nevybrali<<hoci>>.
"""

Z1_TESTPOINTS = """
Varianty sme porovnali aj v piatich pomenovaných bodoch vnútri menovitých rozsahov:
"""

Z1_SELECTED = """
Ako „optimálny“ sme vybrali `<<best>>` (<<nMF>> funkcií `<<shape>>` na premennú, <<nRules>>
pravidiel, `<<defuzz>>`). Zo všetkých variantov má najnižšie RMSE (<<rmse>> min) aj
maximálnu chybu (<<maxerr>> min), základný model mal RMSE <<brmse>> min. Pomohlo jemnejšie
delenie na <<nMF>> funkcií, s ktorým sa výstup viac priblíži lineárnej referencii.<<fine>>
"""

# Shown after the summary: what a finer grid reveals about monotonicity.
Z1_FINE = """
Monotónnosť sme kontrolovali len v bodoch siete 5 × 5. Na jemnejšej sieti <<nM>> × <<nZ>> bodov
sa ukázalo, že medzi nimi výstup miestami klesne aj pri variantoch, ktoré v bodoch siete monotónne sú:
<<dips>>. Bez poklesu <<cleanVerb>> len <<clean>>.
"""

FINE_DROP_MIN = 0.05            # min: smaller falls on the fine grid are treated as none
RULEVIEW_VISIBLE = 11           # rules visible in the Rule Inference screenshot gui_ruleview.png

Z1_CONCLUSION = """
Vytvorili sme fuzzy model práčky a otestovali ho v <<count>> variantoch. Vybrali sme `<<best>>` s RMSE
<<rmse>> min a maximálnou chybou <<maxerr>> min voči našej referencii, ktorá je len odhad.
Chyba je stále dosť veľká: v bodoch siete dáva model len <<nvals>> rôznych hodnôt (<<vals>> min),
kým referencia rastie plynulo. Najväčšia je v bode $M = <<em>>$ kg, $ZB = <<ez>>$ %, kde referencia
dáva <<eref>> min a model <<efis>> min, takže ide len o najlepší z testovaných variantov.<<fineC>> Varianty
<<nonmono>> neboli monotónne ani v bodoch siete a metódy `mom`, `som` a `lom` dávajú stupňovitý
výstup nevhodný na plynulé riadenie.
Zredukovaná báza pravidiel má takmer rovnaké RMSE ako úplná a minimálna ho zhoršila na <<minrmse>> min.
"""

Z1_LABELS = {"nominal": "menovité", "wide": "rozšírené",
             "full": "úplná", "reduced": "zredukovaná", "minimal": "minimálna"}


def _monotone_issue(grid):
    """Describe the first place where the output decreases (along M or ZB)."""
    pts = {(float(r["M"]), float(r["ZB"])): float(r["cpFis"]) for r in grid}
    Ms = sorted({k[0] for k in pts})
    Zs = sorted({k[1] for k in pts})
    for z in Zs:
        for a, b in zip(Ms, Ms[1:]):
            if pts[(b, z)] < pts[(a, z)] - 1e-6:
                return (f"pri $ZB = {mfmt(z)}$ % klesne $CP$ z {fmtf(pts[(a, z)])} na {fmtf(pts[(b, z)])} min, "
                        f"keď hmotnosť vzrastie z {fmt(a)} na {fmt(b)} kg")
    for m in Ms:
        for a, b in zip(Zs, Zs[1:]):
            if pts[(m, b)] < pts[(m, a)] - 1e-6:
                return (f"pri $M = {mfmt(m)}$ kg klesne $CP$ z {fmtf(pts[(m, a)])} na {fmtf(pts[(m, b)])} min, "
                        f"keď zašpinenie vzrastie z {fmt(a)} na {fmt(b)} %")
    return None


def build_z1():
    d = Doc(1, ROOT / "zadanie_1")
    res = read_csv(d.out_dir / "results.csv")
    for r in res:
        for k in ("nMF", "nRules", "monotone", "noRuleCount"):
            r[k] = int(r[k])
        for k in ("rmse", "maxErr"):
            r[k] = float(r[k])
    by = {r["id"]: r for r in res}
    best_id = need(d.out_dir / "best.txt").read_text().strip()
    best = by[best_id]
    mono = [r for r in res if r["monotone"]]
    assert best["maxErr"] == min(r["maxErr"] for r in res), "max. chyba vybraného nie je najnižšia"
    assert best["rmse"] == min(r["rmse"] for r in res), "RMSE vybraného nie je najnižšie zo všetkých"
    # Largest fall of the output between points of the finer grid (run_zadanie1.m).
    fine_rows = read_csv(d.out_dir / "finegrid.csv")
    fine = {r["id"]: max(float(r["dropM"]), float(r["dropZB"])) for r in fine_rows}
    fine_n = (int(fine_rows[0]["fineM"]), int(fine_rows[0]["fineZB"]))
    dips = [r for r in mono if fine[r["id"]] > FINE_DROP_MIN]
    clean = [r for r in res if fine[r["id"]] <= FINE_DROP_MIN]
    assert best["rmse"] == min(r["rmse"] for r in mono), "best.txt nie je najlepší monotónny variant"
    nonmono = [r for r in res if not r["monotone"]]
    # Facts that the prose states: verify them against the data.
    b = by["baseline"]
    assert by["range_wide"]["rmse"] > b["rmse"], "range_wide nezhoršil RMSE"
    assert by["rules_minimal"]["rmse"] > b["rmse"], "minimálna báza nezhoršila RMSE"
    assert abs(by["rules_reduced"]["rmse"] - b["rmse"]) < 0.01 * b["rmse"], "zredukovaná báza nemá podobné RMSE"
    assert len(nonmono) == 2, "text predpokladá dva nemonotónne varianty"
    comparable = [r["id"] for r in nonmono if r["rmse"] <= 1.05 * b["rmse"]]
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
    how = "Modely zostavuje skript `buildWasher.m`"
    if d.has_gui("gui_fis.png"):
        how += (" a nastavenie vybraného modelu sme skontrolovali v aplikácii Fuzzy Logic Designer "
                "(obr. {{fig:gui_fis}})")
    d.add(how + ".")
    d.table("Premenné základného modelu.", ["Premenná", "Význam", "Typ", "Rozsah", "Funkcie príslušnosti"], rows,
            align=["l", "l", "l", "l", "l"])

    # ---- reference
    d.h(2, "Referencia a kritérium výberu")
    d.add(Z1_REF)
    d.fig("reference_surface.png", "Referenčná závislosť $CP_{ref}(M, ZB)$ (náš vlastný odhad)")

    # ---- baseline
    d.h(2, "Základný model")
    d.add(Z1_BASE)
    d.fig("baseline_mf_M.png", "Funkcie príslušnosti vstupu `M` (základný model)")
    d.fig("baseline_mf_ZB.png", "Funkcie príslušnosti vstupu `ZB` (základný model)")
    d.fig("baseline_mf_CP.png", "Funkcie príslušnosti výstupu `CP` (základný model)")
    d.add("Pravidlá a plocha výstupu:")
    d.csv_table("Báza pravidiel základného modelu (riadky: hmotnosť `M`, stĺpce: zašpinenie `ZB`, bunky: čas prania `CP`).", "baseline_rules.csv", first_header="M / ZB")
    d.fig("baseline_surface.png", "Plocha výstupu (vstupno-výstupná závislosť) základného modelu")
    assert b["monotone"], "text tvrdí, že základný model je monotónny"
    d.add(f"Základný model mal voči referencii RMSE {fmtf(b['rmse'])} min a maximálnu chybu "
          f"{fmtf(b['maxErr'])} min a jeho výstup je monotónny.")

    def fam_table(caption, family):
        rows = []
        for r in [by["baseline"]] + [x for x in res if x["family"] == family]:
            rows.append([f"`{r['id']}`", r["nMF"], f"`{r['shape']}`", Z1_LABELS[r["ranges"]],
                         f"{Z1_LABELS[r['rules']]} ({r['nRules']})", f"`{r['defuzz']}`",
                         fmtf(r["rmse"]), fmtf(r["maxErr"]), "áno" if r["monotone"] else "nie"])
        d.table(caption, ["Variant", "MF", "Tvar", "Rozsahy", "Pravidlá", "Defuzz.", "RMSE [min]",
                          "Max. chyba [min]", "Monotónny"], rows,
                align=["l", "r", "l", "l", "l", "l", "r", "r", "c"])

    # ---- (a)
    d.h(2, "Varianty podľa zadania")
    d.h(3, "a) Funkcie príslušnosti a ich počet")
    d.add(Z1_FAM_A)
    fam_table("Varianty a): zmena funkcií príslušnosti (prvý riadok je základný model).", "mf")
    d.fig("mf_gauss3_surface.png", "Plocha výstupu variantu `mf_gauss3` (gaussovské funkcie, 3 na premennú)")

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
    d.fig("range_wide_surface.png", "Plocha výstupu variantu `range_wide` (rozšírené rozsahy)")
    if not by["range_wide"]["monotone"]:
        d.add("S rozšírenými rozsahmi sa RMSE zhoršilo a výstup prestal byť monotónny.")

    # ---- (c)
    d.h(3, "c) Počet a podoba pravidiel")
    red = parse_fis(d.out_dir / "rules_reduced.fis")
    mini = parse_fis(d.out_dir / "rules_minimal.fis")
    d.add(fill(Z1_FAM_C, nred=len(red["rules"]), nmin=len(mini["rules"]),
               redrules="\n".join(f"{i}. {mamdani_rule_text(red, r)}" for i, r in enumerate(red["rules"], 1)),
               minrules="\n".join(f"{i}. {mamdani_rule_text(mini, r)}" for i, r in enumerate(mini["rules"], 1))))
    fam_table("Varianty c): zmena počtu pravidiel (prvý riadok je základný model).", "rules")
    d.fig("rules_minimal_surface.png", "Plocha výstupu variantu `rules_minimal`")

    # ---- (d)
    d.h(3, "d) Defuzzifikačná metóda")
    # Distinct output values per method; methods with identical value sets share one clause.
    groups = []                                 # [([methods], vals)]
    lowest = None
    for m in ("mom", "som", "lom"):
        g = read_csv(d.out_dir / f"defuzz_{m}_grid.csv")
        vals = sorted({round(float(x["cpFis"]), 3) for x in g})
        lowest = vals[0] if lowest is None else min(lowest, vals[0])
        if m == "mom":
            grid = f"{len({x['M'] for x in g})} × {len({x['ZB'] for x in g})}"
        if groups and groups[-1][1] == vals:
            groups[-1][0].append(m)
        else:
            groups.append(([m], vals))
    steps = []
    for i, (ms, vals) in enumerate(groups):
        names = join_and(f"`{m}`" for m in ms)
        count = f"{len(vals)} {'rôzne hodnoty' if len(vals) < 5 else 'rôznych hodnôt'}"
        lead = f"na sieti {grid} bodov má {names} iba" if i == 0 else f"{names} {'má' if len(ms) == 1 else 'majú'} iba"
        steps.append(f"{lead} {count} ({', '.join(fmt(v) for v in vals)} min)")
    zero = " (pri malej a čistej bielizni dokonca 0 min)" if lowest == 0 else ""
    d.add(fill(Z1_FAM_D, steps=join_and(steps) + ".", zero=zero))
    fam_table("Varianty d): zmena defuzzifikácie (prvý riadok je základný model).", "defuzz")
    d.fig("compare_defuzz.png", "Čas prania pozdĺž uhlopriečky pre päť defuzzifikačných metód")

    # ---- summary
    d.h(2, "Súhrn výsledkov")
    d.fig("compare_rmse.png", "RMSE všetkých variantov voči referencii")
    where = []
    for r in nonmono:
        issue = _monotone_issue(read_csv(d.out_dir / f"{r['id']}_grid.csv"))
        if issue:
            where.append(f"- `{r['id']}`: {issue}.")
    allbest = min(res, key=lambda r: r["rmse"])
    d.add(fill(Z1_SUMMARY, allbest=allbest["id"], allrmse=fmtf(allbest["rmse"]),
               nonmono=" a ".join(f"`{r['id']}`" for r in nonmono) + ".",
               hoci=(", hoci " + join_and(f"`{c}`" for c in comparable)
                     + (" má" if len(comparable) == 1 else " majú")
                     + " chybu porovnateľnú so základným modelom") if comparable else "",
               nonmonoWhere="Výstup v nich niekde klesá, hoci vstup rastie:\n\n" + "\n".join(where)
               if where else "", best=best_id))
    if dips:
        d.add(fill(Z1_FINE, nM=fine_n[0], nZ=fine_n[1],
                   dips=join_and(f"`{r['id']}` (najviac o {fmtf(fine[r['id']])} min)" for r in dips),
                   cleanVerb="je" if len(clean) == 1 else "sú",
                   clean=join_and(f"`{r['id']}`" for r in clean)))
    d.add(Z1_TESTPOINTS)
    header = ["Variant"] + [f"`{r['name']}` (M = {fmt(r['M'])}, ZB = {fmt(r['ZB'])})" for r in tp]
    rows = [["referencia"] + [fmtf(r["cpRef"]) for r in tp]]
    for r in res:
        rows.append([f"`{r['id']}`"] + [fmtf(t[r["id"]]) for t in tp])
    d.table("Testovacie body: čas prania $CP$ [min] podľa referencie a jednotlivých variantov.", header, rows)

    # ---- selected model
    d.h(2, "Vybraný model")
    fine_sel = fine_concl = ""
    if fine[best_id] > FINE_DROP_MIN:
        dipping = [v for v in fine.values() if v > FINE_DROP_MIN]
        least = " To je najmenej zo všetkých variantov, pri ktorých sa pokles objavil." \
            if fine[best_id] == min(dipping) and len(dipping) > 1 else ""
        strict = min(clean, key=lambda r: r["rmse"]) if clean else None
        alt = (f" Ak by sme žiadali monotónnosť aj medzi bodmi siete, najlepší by bol `{strict['id']}` "
               f"s RMSE {fmtf(strict['rmse'])} min.") if strict else ""
        fine_sel = (f" V bodoch siete je monotónny, medzi nimi však výstup miestami klesne, najviac o "
                    f"{fmtf(fine[best_id])} min.{least}{alt}")
        fine_concl = (f" Monotónny je len v bodoch siete, medzi nimi výstup miestami klesne najviac o "
                      f"{fmtf(fine[best_id])} min.")
    d.add(fill(Z1_SELECTED, best=best_id, nMF=best["nMF"], shape=best["shape"], nRules=best["nRules"],
               defuzz=best["defuzz"], rmse=fmtf(best["rmse"]), maxerr=fmtf(best["maxErr"]), brmse=fmtf(b["rmse"]),
               fine=fine_sel))
    ri_m, ri_z = RULEVIEW_INPUT
    pt = next(r for r in read_csv(d.out_dir / f"{best_id}_grid.csv")
              if float(r["M"]) == ri_m and float(r["ZB"]) == ri_z)
    if d.has_gui("gui_ruleview.png"):
        check = (f"Model sme si pozreli aj v zobrazení Rule Inference (obr. {{{{fig:ruleview}}}}) pre vstupy "
                 f"$M = {mfmt(ri_m)}$ kg a $ZB = {mfmt(ri_z)}$ %, kde dáva $CP = {mfmt(float(pt['cpFis']))}$ min. "
                 f"Na snímke je prvých {RULEVIEW_VISIBLE} z {best['nRules']} pravidiel. Plocha výstupu "
                 "(obr. {{fig:surface}}) ukazuje, že čas prania celkovo rastie s hmotnosťou aj so zašpinením.")
    else:
        check = ("Plocha výstupu (obr. {{fig:surface}}) ukazuje, že čas prania celkovo rastie "
                 "s hmotnosťou aj so zašpinením.")
    d.add(check)
    G = lambda n, c: [(n, c)]
    d.fig(None, None, label="gui_fis",
          gui=G("gui_fis.png", "Fuzzy Logic Designer: vybraný model (vstupy `M`, `ZB`, výstup `CP`)"))
    d.fig(f"{best_id}_mf_M.png", "Funkcie príslušnosti vstupu `M` vybraného modelu",
          gui=G("gui_mf_M.png", "Membership Function (MF) Editor: vstup `M`"), fallback=True)
    d.fig(f"{best_id}_mf_ZB.png", "Funkcie príslušnosti vstupu `ZB` vybraného modelu",
          gui=G("gui_mf_ZB.png", "Membership Function (MF) Editor: vstup `ZB`"), fallback=True)
    d.fig(f"{best_id}_mf_CP.png", "Funkcie príslušnosti výstupu `CP` vybraného modelu",
          gui=G("gui_mf_CP.png", "Membership Function (MF) Editor: výstup `CP`"), fallback=True)
    d.fig(None, None, gui=G("gui_rules.png", "Rule Editor: pravidlá vybraného modelu"))
    d.csv_table("Báza pravidiel vybraného modelu (riadky: `M`, stĺpce: `ZB`, bunky: `CP`).",
                f"{best_id}_rules.csv", first_header="M / ZB")
    d.fig(None, None, label="ruleview", gui=G(
        "gui_ruleview.png",
        f"Rule Inference: vybraný model pri $M = {mfmt(ri_m)}$ kg, $ZB = {mfmt(ri_z)}$ % "
        f"(výstup $CP = {mfmt(float(pt['cpFis']))}$ min, referencia {fmt(pt['cpRef'])} min; "
        f"prvých {RULEVIEW_VISIBLE} z {best['nRules']} pravidiel)"))
    d.fig(f"{best_id}_surface.png", "Plocha výstupu vybraného modelu", label="surface",
          gui=G("gui_surface.png", "Control Surface: vybraný model"), fallback=True)

    d.h(2, "Záver")
    bgrid = read_csv(d.out_dir / f"{best_id}_grid.csv")
    worst = max(bgrid, key=lambda r: abs(float(r["cpFis"]) - float(r["cpRef"])))
    assert abs(abs(float(worst["cpFis"]) - float(worst["cpRef"])) - best["maxErr"]) < 1e-3
    bvals = sorted({round(float(r["cpFis"]), 3) for r in bgrid})
    d.add(fill(Z1_CONCLUSION, count=len(res), best=best_id, rmse=fmtf(best["rmse"]), maxerr=fmtf(best["maxErr"]),
               nonmono=" a ".join(f"`{r['id']}`" for r in nonmono),
               nvals=len(bvals), vals="; ".join(fmt(v) for v in bvals),
               em=mfmt(worst["M"]), ez=mfmt(worst["ZB"]), eref=fmt(worst["cpRef"]), efis=fmt(worst["cpFis"]),
               fineC=fine_concl, minrmse=fmtf(by["rules_minimal"]["rmse"])))

    d.appendix(listing(d, ["*.m"]))
    return d.write("Zadanie_1_Hantak.md"), d


# --------------------------------------------------------------------------

BUILDERS = {"1": build_z1, "2": build_z2, "3": build_z3}


def main(argv):
    which = argv[1] if len(argv) > 1 else "all"
    if which not in ("1", "2", "3", "all"):
        sys.exit("Použitie: make_reports.py [1|2|3|all]")
    todo = ["1", "2", "3"] if which == "all" else [which]
    for n in todo:
        path, doc = BUILDERS[n]()
        print(f"Zadanie {n}: {path.relative_to(ROOT)} "
              f"({doc.nfig} obrázkov, {doc.ntab} tabuliek)")


if __name__ == "__main__":
    main(sys.argv)
