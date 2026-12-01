# Kontrolling Zadania 1–3 (Hanták) Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Produce the three Kontrolling assignments (fuzzy models in MATLAB/Simulink) as runnable scripts, saved models, figures and one Slovak Markdown report per assignment (exported to PDF from Obsidian by Alex).

**Architecture:** Each assignment is a self-contained folder of small MATLAB functions plus one `run_zadanieN.m` driver that regenerates every model, figure and results table into `out/`. A Python script then assembles the Markdown reports from those outputs. Nothing is built by hand in a GUI, so every number in a report can be reproduced by re-running the driver.

**Tech Stack:** MATLAB R2023a+ with Fuzzy Logic Toolbox and Simulink; MATLAB function-based unit tests; Python 3 (standard library) for reports.

**Spec:** `Zadania_matlab/zadanie_1.pdf`, `zadanie_2.pdf`, `zadanie_3.pdf`, plus the "Design decisions" section below (decisions the PDFs leave open).

**Execution method (chosen by Alex):** subagent-driven. Implementation subagents run on a cheaper model (Sonnet; Haiku for mechanical steps); each task is then checked by a separate reviewer subagent before the next starts. The main session coordinates and does the final check.

## Global Constraints

- Assigned values: Task 2 function `y = (x + 2)^2`; Task 3 plant `P(s) = 2.3 / (37 s + 1)`.
- Task 1 process: washing machine, inputs M (laundry weight, 1–8 kg) and ZB (soiling, 20–100 %), output CP (wash time, 0–120 min).
- All identifiers, FIS variable names and MF names are ASCII (no diacritics): `mala`, not `malá`. Diacritics appear only in report text and figure labels.
- Report language: Slovak. Code comments: English.
- No toolbox beyond Fuzzy Logic Toolbox and Simulink may be required. Do not call `stepinfo`, `tf`, or Report Generator.
- Every command in this plan runs from the repo root `/Users/alexhantak/Kontrolling`.
- Run MATLAB either through the MATLAB MCP tools (`run_matlab_file`, `run_matlab_test_file`, `evaluate_matlab_code`) or, equivalently, `matlab -batch "<code>"` in a shell. Both are acceptable; the plan writes the `-batch` form. `matlab` is not on PATH: wherever the plan says `matlab`, use `/Applications/MATLAB_R2026b.app/bin/matlab` (R2026b, trial licence, with Fuzzy Logic Toolbox, Simulink, Control System Toolbox; C compiler is Xcode Clang).
- Fuzzy Logic Toolbox function signatures in this plan are from memory. Before first use of any toolbox function, confirm its signature with `help <name>` in MATLAB and follow the installed version if it differs.
- Figures are exported with `exportgraphics(fig, path, Resolution=200)` from invisible figures (`figure(Visible="off")`), PNG, white background.
- Each driver starts with `rng(0)` and `close all` and must be re-runnable: it overwrites `out/`.

## Amendments (2026-12-01)

- **A1 — Zadanie 2 tie.** With `trimf`, constant consequents give piecewise-linear interpolation (error `+d²·t(1−t)`) and tangent consequents give error `−d²·t(1−t)`: equal RMSE. Pre-computed sweep: best RMSE is 0.0809 (N = 7, trimf), so the old `< 0.05` check and the old trimf "linear beats constant" test could not pass. Tests and thresholds are corrected in Tasks 2 and 3; the report explains the tie.
- **A2 — Markdown reports (Alex, 2026-12-01).** Reports are Markdown files with pictures, which Alex opens in Obsidian and exports to PDF. No `.docx`, no python-docx, no venv. Task 10 is rewritten accordingly.
- **A3 — GUI screenshots live in `zadanie_N/gui/`** (tracked in git), not in `out/`, because `out/` is git-ignored and wiped by the clean rebuild.
- **A4 — Report style follows the samples** (`Zadania_matlab/vzor_zadania_1.pdf` and the worked examples inside `zadanie_1.pdf` pp. 4–11 and `zadanie_2.pdf` pp. 3–10): a step-by-step walk-through where each step is one or two sentences followed by a screenshot or figure (FIS overview, MF editor per variable, rules, rule viewer, surface), an input-data table for Zadanie 2, and a short "Záver".
- **A5 — Zadanie 1 uses product implication.** With `min` implication the baseline is not monotone: the output's edge MFs are half-triangles cut by the range, so their centroid moves with the clipping level (CP along M at ZB = 20: 19.6, 23.0, 19.6, …). `buildWasher` therefore sets `ImplicationMethod = "prod"` (AND `min`, OR `max`, aggregation `max`) for every variant. The report states this choice and why.

## Design decisions (not in the PDFs)

**Task 2**
- Domain `x ∈ [-4, 0]` (symmetric about the vertex at −2, so `y ∈ [0, 4]`).
- MF centres `c_k` are `N` uniformly spaced points on the domain, including both ends. Spacing `d = 4/(N-1)`.
- `trimf` params `[c-d, c, c+d]`. `gaussmf` params `[sigma, c]` with `sigma = d / 2.3548` (neighbours cross at 0.5).
- Constant consequent for rule k: `f(c_k)`. Linear consequent: the tangent at `c_k`, params `[2*(c_k+2), 4 - c_k^2]` (meaning `y = a*x + b`).
- One rule per MF, weight 1.
- Sweep: `N ∈ {3,5,7}` × shape `{trimf, gaussmf}` × consequent `{constant, linear}` × defuzzification `{wtaver, wtsum}` = 24 models.
- Sugeno systems only offer `wtaver` and `wtsum`; the PDF's centroid/mom/bisector are Mamdani methods. The report states this.
- Quality metric: RMSE and max absolute error against the true function on 201 uniformly spaced points. Best model = lowest RMSE.

**Task 3**
- Fuzzy PI-type structure: the FIS output is a rate `du`, integrated to give `u`. A controller on `e` and `de` alone leaves a steady-state error on a first-order plant.
- Loop: `r` (unit step at t = 0) → `e = r − y` → gain `Ke` → saturation [−1, 1] → FIS input 1. `e` → filtered derivative `s/(0.5 s + 1)` → gain `Kde` → saturation [−1, 1] → FIS input 2. FIS output → gain `Ku` → integrator → `u` → plant → `y`.
- All FIS variables (`e`, `de`, `du`) have range [−1, 1]. Mamdani, min/max, centroid.
- Starting gains `Ke = 1`, `Kde = 20`, `Ku = 0.08`. The same gains are used for all four controllers so the comparison isolates the FIS. They may be tuned once (see Task 6) and the final values recorded.
- Four controllers:

| id | e MFs | de MFs | du MFs | shape | rules |
|---|---|---|---|---|---|
| `A_tri` | 3 | 3 | 5 | trimf | 9 |
| `A_gauss` | 3 | 3 | 5 | gaussmf | 9 |
| `B_tri` | 5 | 5 | 5 | trimf | 25 |
| `B_gauss` | 5 | 5 | 5 | gaussmf | 25 |

- MF names: 3 MFs `N, Z, P`; 5 MFs `NB, NS, Z, PS, PB`. Centres uniform on [−1, 1]; widths as in Task 2 (trimf to neighbours, gauss crossing at 0.5).
- Rule base: give each input MF a signed index (3 MFs: −1, 0, 1; 5 MFs: −2…2). Output index = `clamp(i_e + i_de, −2, 2)` mapped to `NB…PB`. AND connective, weight 1.
- Simulation: stop time 300 s, variable-step `ode45`, max step 0.1 s.
- Metrics: overshoot % = `max(0, max(y) − 1) * 100`; settling time = the last time `|y − 1| > 0.02`, or 0 if never, or `NaN` if still outside the band at the end.

**Task 1**
- Baseline: Mamdani, 3 `trimf` MFs per variable, 9 rules, centroid.
- MF names. M: `mala, stredna, velka`. ZB: `nizke, stredne, vysoke`. CP: `kratky, stredny, dlhy`. Five-MF versions add `velmi_*` at both ends (e.g. `velmi_mala`, `velmi_velka`).
- Rule base for n MFs per variable (0-based indices i for M, j for ZB): output index = `round(0.4*i + 0.6*j)`. Soiling weighs more than load.
- Reference used to judge "optimal": `CP_ref = 20 + 100 * (0.4*m + 0.6*z)` with `m = (M−1)/7`, `z = (ZB−20)/80`, evaluated on a 5 × 5 grid of the nominal ranges. This is an invented expert reference; the report presents it as such.
- Variant families (each changes one thing from the baseline):
  - (a) MFs: `trimf` 3, `gaussmf` 3, `trapmf` 3, `trimf` 5 (25 rules).
  - (b) ranges: nominal vs. widened (M [0, 10], ZB [0, 100], CP [0, 150]); test points stay inside the nominal ranges.
  - (c) rules: full 9; reduced 5 (`ZB nizke→kratky`, `ZB stredne→stredny`, `ZB vysoke→dlhy`, `M velka & ZB nizke→stredny`, `M mala & ZB vysoke→stredny`); minimal 3 (the three ZB-only rules).
  - (d) defuzzification: `centroid, bisector, mom, som, lom`.
- Selection: among variants whose surface is non-decreasing in both inputs on the 5 × 5 grid (tolerance 1e-6), choose the lowest RMSE against the reference.

## File Structure

```
zadanie_2/
  buildSugeno.m      one Sugeno FIS from (N, shape, consequent, defuzz)
  evalModel.m        RMSE / max error of a FIS against (x+2)^2
  run_zadanie2.m     sweep, results table, figures, saved .fis
  tests/test_zadanie2.m
  out/               results.csv, *.fis, *.png   (generated)
zadanie_3/
  buildController.m  one Mamdani controller from (nIn, shape)
  buildLoopModel.m   creates fuzzy_loop.slx programmatically
  runLoop.m          simulates the loop with a given FIS and gains
  stepMetrics.m      overshoot and settling time
  run_zadanie3.m     four controllers, table, figures
  tests/test_zadanie3.m
  out/
zadanie_1/
  buildWasher.m      one Mamdani washer FIS from an options struct
  refCP.m            reference wash time
  evalWasher.m       RMSE vs reference and monotonicity check
  run_zadanie1.m     variant families, tables, figures
  tests/test_zadanie1.m
  out/
zadanie_N/gui/       gui_*.png GUI screenshots (captured in Task 11, tracked)
report/
  make_reports.py    builds the three .md reports from out/ and gui/
  check_reports.py   counts images/tables, checks image links
odovzdanie/          Zadanie_1_Hantak.md, Zadanie_2_Hantak.md, Zadanie_3_Hantak.md, img/ (generated)
```

## Review Focus

1. **Derivative kick at t = 0.** The step in `r` makes `de` spike. Expected: the saturation keeps FIS input 2 inside [−1, 1] and `u` has no jump larger than the integrator allows. Pinned in Task 6 (`test_inputs_saturated`).
2. **Evaluation at the domain edges.** `gaussmf` with `wtsum` is not a partition of unity, so edge values are biased. Expected: the sweep still runs and reports the larger error rather than failing. Pinned in Task 2 (`test_edges_finite`).
3. **Input with no rule firing.** Reduced rule sets and narrow MFs can leave gaps; MATLAB then returns the mid-range value with a warning. Expected: `evalWasher` reports the count of such points instead of silently averaging them in. Pinned in Task 8 (`test_no_rule_fired_counted`).
4. **Never-settling response.** A badly tuned loop may not enter the 2 % band. Expected: settling time `NaN`, not the stop time. Pinned in Task 5 (`test_never_settles_nan`).
5. **Re-running a driver.** Expected: a second run overwrites `out/` and produces identical `results.csv`. Pinned in Tasks 3, 7, 9 (re-run step).

---

### Task 0: Environment check and scaffold

**Files:**
- Create: `.gitignore`, the empty folders in File Structure (with `.gitkeep`)

- [ ] **Step 1: Confirm MATLAB and toolboxes**

Run: `matlab -batch "v = ver; disp({v.Name}')"`
Expected: output lists `Fuzzy Logic Toolbox` and `Simulink`. If either is missing, stop and report to the user; do not continue.

- [ ] **Step 2: Confirm the key functions exist**

Run: `matlab -batch "assert(all(cellfun(@(f) exist(f)>0, {'mamfis','sugfis','addMF','addRule','evalfis','writeFIS','gensurf','plotmf'})))"`
Expected: exits 0.

- [ ] **Step 3: Initialise git and scaffold**

`git init`; `.gitignore` contains `*.asv`, `slprj/`, `*.slxc`, `.venv/`, `**/out/`, `.DS_Store`. Create the folders.

- [ ] **Step 4: Commit** — `chore: scaffold project`

---

### Task 1: Task 2 model builder

**Files:**
- Create: `zadanie_2/buildSugeno.m`, `zadanie_2/tests/test_zadanie2.m`

**Interfaces:**
- Produces: `fis = buildSugeno(N, shape, consequent, defuzz)` — `N` integer ≥ 2; `shape` `"trimf"|"gaussmf"`; `consequent` `"constant"|"linear"`; `defuzz` `"wtaver"|"wtsum"`. Returns a `sugfis` with input `x` on [−4, 0], output `y`, N MFs `mf1..mfN`, N rules. Errors with id `zadanie2:badArg` on any other value.

- [ ] **Step 1: Write failing tests** (function-based, `functiontests(localfunctions)`, with `addpath` of `zadanie_2` in `setupOnce`)

```matlab
function test_structure(t)
    fis = buildSugeno(5, "trimf", "constant", "wtaver");
    verifyClass(t, fis, 'sugfis');
    verifyEqual(t, numel(fis.Rules), 5);
    verifyEqual(t, fis.Inputs(1).Range, [-4 0]);
end
function test_trimf_constant_exact_at_centres(t)
    fis = buildSugeno(5, "trimf", "constant", "wtaver");
    c = linspace(-4, 0, 5)';
    verifyEqual(t, evalfis(fis, c), (c + 2).^2, AbsTol=1e-9);
end
function test_linear_is_tangent(t)
    fis = buildSugeno(3, "trimf", "linear", "wtaver");
    verifyEqual(t, evalfis(fis, -2), 0, AbsTol=1e-9);
    verifyEqual(t, evalfis(fis, -4), 4, AbsTol=1e-9);
end
function test_bad_arg(t)
    verifyError(t, @() buildSugeno(5, "pimf", "constant", "wtaver"), 'zadanie2:badArg');
end
```

- [ ] **Step 2: Run, expect failure**

Run: `matlab -batch "r = runtests('zadanie_2/tests'); disp(table(r)); assertSuccess(r)"`
Expected: FAIL, `buildSugeno` undefined.

- [ ] **Step 3: Implement `buildSugeno`** using the Task 2 design decisions (centres, widths, consequents).

- [ ] **Step 4: Run tests, expect PASS**

- [ ] **Step 5: Commit** — `feat(z2): Sugeno model builder`

---

### Task 2: Task 2 evaluation

**Files:**
- Create: `zadanie_2/evalModel.m`
- Modify: `zadanie_2/tests/test_zadanie2.m`

**Interfaces:**
- Consumes: `buildSugeno`.
- Produces: `[rmse, maxErr, x, yHat, yTrue] = evalModel(fis)` — evaluates on `x = linspace(-4, 0, 201)'`; all outputs are doubles, vectors are 201 × 1.

- [ ] **Step 1: Add failing tests**

```matlab
function test_eval_shapes(t)
    [rmse, maxErr, x, yHat, yTrue] = evalModel(buildSugeno(3, "trimf", "constant", "wtaver"));
    verifySize(t, x, [201 1]); verifySize(t, yHat, [201 1]);
    verifyEqual(t, yTrue, (x + 2).^2, AbsTol=1e-12);
    verifyGreaterThan(t, rmse, 0); verifyGreaterThanOrEqual(t, maxErr, rmse);
end
function test_more_mfs_is_better(t)
    r3 = evalModel(buildSugeno(3, "trimf", "constant", "wtaver"));
    r7 = evalModel(buildSugeno(7, "trimf", "constant", "wtaver"));
    verifyLessThan(t, r7, r3);
end
function test_linear_beats_constant(t)
    % gaussmf: with trimf the two consequent types tie exactly (see amendment A1)
    rc = evalModel(buildSugeno(5, "gaussmf", "constant", "wtaver"));
    rl = evalModel(buildSugeno(5, "gaussmf", "linear", "wtaver"));
    verifyLessThan(t, rl, rc);
end
function test_trimf_constant_linear_tie(t)
    rc = evalModel(buildSugeno(5, "trimf", "constant", "wtaver"));
    rl = evalModel(buildSugeno(5, "trimf", "linear", "wtaver"));
    verifyEqual(t, rl, rc, AbsTol=1e-9);
end
function test_edges_finite(t)
    [~, ~, ~, yHat] = evalModel(buildSugeno(3, "gaussmf", "constant", "wtsum"));
    verifyTrue(t, all(isfinite(yHat)));
end
```

- [ ] **Step 2: Run, expect failure** (`evalModel` undefined)
- [ ] **Step 3: Implement `evalModel`**
- [ ] **Step 4: Run tests, expect PASS**
- [ ] **Step 5: Commit** — `feat(z2): model evaluation`

---

### Task 3: Task 2 driver and outputs

**Files:**
- Create: `zadanie_2/run_zadanie2.m`

**Interfaces:**
- Consumes: `buildSugeno`, `evalModel`.
- Produces in `zadanie_2/out/`:
  - `results.csv` — 24 rows, columns `N,shape,consequent,defuzz,rmse,maxErr`, sorted by `rmse` ascending. `rmse` and `maxErr` are rounded to 9 decimals before sorting and writing. Ties are broken in this order: `maxErr` ascending, `constant` before `linear`, `wtaver` before `wtsum`, `trimf` before `gaussmf`. `best.fis` is row 1 after this sort (amendment A1: several N = 7 trimf models tie exactly).
  - `uloha1_constant.fis`, `uloha2_linear.fis` (N = 5, gaussmf, wtaver — mirrors the sample solution), `best.fis`.
  - `uloha1_mf.png`, `uloha1_fit.png`, `uloha2_fit.png` (model vs. true function), `best_mf.png`, `best_fit.png`, `compare_rmse.png` (grouped bar chart of RMSE by N, one group per shape/consequent, wtaver only), `compare_defuzz.png` (wtaver vs. wtsum for gaussmf).
  - `data_table.csv` — the centres `c_k` and `f(c_k)` for N = 5 (the "input data" table in the report).

- [ ] **Step 1: Implement the driver.** Fit plots show the true function as a solid line and the model as a dashed line, axes labelled `x`, `y`, legend `y = (x+2)^2` / `fuzzy model`.

- [ ] **Step 2: Run it**

Run: `matlab -batch "run('zadanie_2/run_zadanie2.m')"`
Expected: exits 0; prints the top 5 rows of the results table.

- [ ] **Step 3: Check outputs**

Run: `matlab -batch "T = readtable('zadanie_2/out/results.csv'); assert(height(T)==24); assert(issorted(T.rmse)); assert(T.rmse(1) < 0.1); d = dir('zadanie_2/out/*.png'); assert(numel(d)==7)"`
Expected: exits 0.

- [ ] **Step 4: Re-run and confirm identical results** — run the driver again; `results.csv` is byte-identical (`shasum` before and after).

- [ ] **Step 5: Look at `best_fit.png` and `compare_rmse.png`** (Read the images) and confirm the curves and labels are legible and the model curve tracks the parabola.

- [ ] **Step 6: Commit** — `feat(z2): sweep driver and figures`

---

### Task 4: Task 3 controller builder

**Files:**
- Create: `zadanie_3/buildController.m`, `zadanie_3/tests/test_zadanie3.m`

**Interfaces:**
- Produces: `fis = buildController(nIn, shape)` — `nIn` `3|5`; `shape` `"trimf"|"gaussmf"`. Returns a `mamfis` named `"A_tri"`, `"A_gauss"`, `"B_tri"` or `"B_gauss"`, inputs `e`, `de`, output `du`, all on [−1, 1]; inputs have `nIn` MFs, output has 5; `nIn^2` rules; centroid. Error id `zadanie3:badArg` otherwise.

- [ ] **Step 1: Write failing tests**

```matlab
function test_counts(t)
    for n = [3 5]
        fis = buildController(n, "trimf");
        verifyEqual(t, numel(fis.Inputs(1).MembershipFunctions), n);
        verifyEqual(t, numel(fis.Inputs(2).MembershipFunctions), n);
        verifyEqual(t, numel(fis.Outputs(1).MembershipFunctions), 5);
        verifyEqual(t, numel(fis.Rules), n^2);
    end
end
function test_zero_in_zero_out(t)
    for s = ["trimf" "gaussmf"]
        for n = [3 5]
            verifyEqual(t, evalfis(buildController(n, s), [0 0]), 0, AbsTol=1e-6);
        end
    end
end
function test_odd_symmetry_and_sign(t)
    fis = buildController(5, "trimf");
    a = evalfis(fis, [0.6 0.2]); b = evalfis(fis, [-0.6 -0.2]);
    verifyGreaterThan(t, a, 0);
    verifyEqual(t, a, -b, AbsTol=1e-3);
end
function test_monotone_in_e(t)
    fis = buildController(3, "gaussmf");
    y = evalfis(fis, [linspace(-1,1,21)' zeros(21,1)]);
    verifyTrue(t, all(diff(y) >= -1e-6));
end
function test_names(t)
    verifyEqual(t, string(buildController(3, "gaussmf").Name), "A_gauss");
    verifyEqual(t, string(buildController(5, "trimf").Name), "B_tri");
end
```

- [ ] **Step 2: Run, expect failure**

Run: `matlab -batch "r = runtests('zadanie_3/tests'); disp(table(r)); assertSuccess(r)"`

- [ ] **Step 3: Implement `buildController`** from the Task 3 design decisions (index-sum rule base).
- [ ] **Step 4: Run tests, expect PASS**
- [ ] **Step 5: Commit** — `feat(z3): fuzzy controller builder`

---

### Task 5: Task 3 step metrics

**Files:**
- Create: `zadanie_3/stepMetrics.m`
- Modify: `zadanie_3/tests/test_zadanie3.m`

**Interfaces:**
- Produces: `m = stepMetrics(t, y, r)` — `t`, `y` column vectors, `r` scalar reference. Returns struct with `overshootPct`, `settlingTime`, `steadyStateError` (`abs(r − y(end))`), `peak`. Band is 2 % of `r`.

- [ ] **Step 1: Add failing tests**

```matlab
function test_first_order_no_overshoot(t)
    tt = (0:0.01:100)'; y = 1 - exp(-tt/10);
    m = stepMetrics(tt, y, 1);
    verifyEqual(t, m.overshootPct, 0);
    verifyEqual(t, m.settlingTime, -10*log(0.02), AbsTol=0.02);
end
function test_overshoot_value(t)
    tt = (0:0.01:60)'; y = 1 - exp(-0.2*tt).*cos(tt);
    m = stepMetrics(tt, y, 1);
    verifyEqual(t, m.overshootPct, (max(y)-1)*100, AbsTol=1e-9);
    verifyGreaterThan(t, m.overshootPct, 10);
end
function test_never_settles_nan(t)
    tt = (0:0.1:10)'; y = 0.5*ones(size(tt));
    verifyTrue(t, isnan(stepMetrics(tt, y, 1).settlingTime));
end
```

- [ ] **Step 2: Run, expect failure**
- [ ] **Step 3: Implement `stepMetrics`**
- [ ] **Step 4: Run tests, expect PASS**
- [ ] **Step 5: Commit** — `feat(z3): step response metrics`

---

### Task 6: Task 3 Simulink loop

**Files:**
- Create: `zadanie_3/buildLoopModel.m`, `zadanie_3/runLoop.m`
- Modify: `zadanie_3/tests/test_zadanie3.m`

**Interfaces:**
- Consumes: `buildController`, `stepMetrics`.
- Produces:
  - `buildLoopModel()` — creates and saves `zadanie_3/fuzzy_loop.slx` (overwrites), with the structure in the Task 3 design decisions. Block names: `r`, `Sum`, `Ke`, `dFilt`, `Kde`, `SatE`, `SatDE`, `Mux`, `Fuzzy`, `Ku`, `Int`, `Plant`. The Fuzzy Logic Controller block's FIS parameter is the workspace variable `fis`; gains are workspace variables `Ke`, `Kde`, `Ku`. Plant numerator `2.3`, denominator `[37 1]`. Signals `y`, `u`, `r` and the two FIS inputs (`eN`, `deN`) are logged. Lines are laid out left to right so the diagram is readable in a screenshot.
  - `out = runLoop(fis, gains)` — `gains` struct with fields `Ke`, `Kde`, `Ku`. Builds the model if the `.slx` is missing, simulates 300 s, returns struct with column vectors `t`, `y`, `u`, `r`, `eN`, `deN`. Uses `Simulink.SimulationInput` with `setVariable`, so it does not depend on the base workspace.
  - `zadanie_3/out/model.png` — image of the block diagram (`print('-sfuzzy_loop','-dpng',...)`).

- [ ] **Step 1: Confirm block library paths** — in MATLAB, `load_system('fuzblock'); find_system('fuzblock','SearchDepth',1)` and `get_param(<FLC block>,'DialogParameters')`; use the names the installed version reports.

- [ ] **Step 2: Add failing tests**

```matlab
function test_loop_tracks_setpoint(t)
    g = struct('Ke',1,'Kde',20,'Ku',0.08);
    o = runLoop(buildController(5, "trimf"), g);
    m = stepMetrics(o.t, o.y, 1);
    verifyLessThan(t, m.steadyStateError, 0.01);
    verifyFalse(t, isnan(m.settlingTime));
end
function test_inputs_saturated(t)
    g = struct('Ke',1,'Kde',20,'Ku',0.08);
    o = runLoop(buildController(3, "trimf"), g);
    verifyLessThanOrEqual(t, max(abs(o.eN)), 1 + 1e-9);
    verifyLessThanOrEqual(t, max(abs(o.deN)), 1 + 1e-9);
    verifyLessThan(t, max(abs(diff(o.u))), 0.05);   % no jump in u
end
function test_plant_open_loop_gain(t)
    % zero controller gain: y stays at 0
    o = runLoop(buildController(3, "trimf"), struct('Ke',1,'Kde',20,'Ku',0));
    verifyEqual(t, max(abs(o.y)), 0, AbsTol=1e-9);
end
```

- [ ] **Step 3: Run, expect failure**
- [ ] **Step 4: Implement `buildLoopModel` and `runLoop`**
- [ ] **Step 5: Run tests.** If `test_loop_tracks_setpoint` fails only on settling or the response is slower than 150 s or overshoots more than 25 % for any of the four controllers, tune `Ku` then `Kde` (one shared set for all four) until every controller has steady-state error < 1 %, overshoot < 25 %, settling time < 150 s. Record the final gains in a comment at the top of `runLoop.m` and use them in the tests and in Task 7.
- [ ] **Step 6: Run tests, expect PASS**
- [ ] **Step 7: Commit** — `feat(z3): Simulink closed loop`

---

### Task 7: Task 3 driver and outputs

**Files:**
- Create: `zadanie_3/run_zadanie3.m`

**Interfaces:**
- Consumes: `buildController`, `runLoop`, `stepMetrics`.
- Produces in `zadanie_3/out/`:
  - `A_tri.fis`, `A_gauss.fis`, `B_tri.fis`, `B_gauss.fis`.
  - `results.csv` — 4 rows, columns `id,eMFs,deMFs,duMFs,shape,rules,overshootPct,settlingTime,steadyStateError`.
  - `gains.csv` — `Ke,Kde,Ku` used.
  - Per controller: `<id>_mf.png` (three stacked `plotmf` panels), `<id>_surface.png` (`gensurf`), `<id>_response.png` (y and r vs. time, 2 % band shaded), `<id>_rules.csv` (rule table as a matrix with row/column MF names).
  - `compare_response.png` (all four y curves and r on one axis), `compare_u.png` (all four control signals), `model.png`.

- [ ] **Step 1: Implement the driver**
- [ ] **Step 2: Run it**

Run: `matlab -batch "run('zadanie_3/run_zadanie3.m')"`
Expected: exits 0; prints the results table.

- [ ] **Step 3: Check outputs**

Run: `matlab -batch "T = readtable('zadanie_3/out/results.csv'); assert(height(T)==4); assert(all(T.steadyStateError<0.01)); assert(all(T.overshootPct<25)); assert(all(T.settlingTime<150)); assert(numel(dir('zadanie_3/out/*.png'))==15)"`
Expected: exits 0.

- [ ] **Step 4: Re-run and confirm `results.csv` is identical.**
- [ ] **Step 5: Read `compare_response.png` and `model.png`** and confirm they are legible and the diagram shows the full loop.
- [ ] **Step 6: Commit** — `feat(z3): comparison driver and figures`

---

### Task 8: Task 1 washer model and evaluation

**Files:**
- Create: `zadanie_1/buildWasher.m`, `zadanie_1/refCP.m`, `zadanie_1/evalWasher.m`, `zadanie_1/tests/test_zadanie1.m`

**Interfaces:**
- Produces:
  - `fis = buildWasher(opts)` — `opts` struct, all fields optional with these defaults: `nMF = 3` (`3|5`), `shape = "trimf"` (`"trimf"|"gaussmf"|"trapmf"`), `ranges = "nominal"` (`"nominal"|"wide"`), `rules = "full"` (`"full"|"reduced"|"minimal"`; the last two only with `nMF = 3`), `defuzz = "centroid"` (`"centroid"|"bisector"|"mom"|"som"|"lom"`). Returns a `mamfis` with inputs `M`, `ZB`, output `CP`. `trapmf`: end MFs are shoulders, middle MFs have a flat top of half the centre spacing. Error id `zadanie1:badArg` on invalid combinations.
  - `cp = refCP(M, ZB)` — vectorised reference from the design decisions.
  - `r = evalWasher(fis)` — struct with `rmse`, `maxErr`, `monotone` (logical), `noRuleCount` (number of the 25 grid points where no rule fires above 1e-6), `grid` (table `M,ZB,cpRef,cpFis`). Grid: `M = linspace(1,8,5)`, `ZB = linspace(20,100,5)`.

- [ ] **Step 1: Write failing tests**

```matlab
function test_ref(t)
    verifyEqual(t, refCP(1, 20), 20); verifyEqual(t, refCP(8, 100), 120);
    verifyEqual(t, refCP(4.5, 60), 70, AbsTol=1e-12);
end
function test_baseline_structure(t)
    fis = buildWasher(struct());
    verifyClass(t, fis, 'mamfis');
    verifyEqual(t, numel(fis.Rules), 9);
    verifyEqual(t, fis.Inputs(1).Range, [1 8]);
    verifyEqual(t, fis.Inputs(2).Range, [20 100]);
    verifyEqual(t, fis.Outputs(1).Range, [0 120]);
end
function test_rule_counts(t)
    verifyEqual(t, numel(buildWasher(struct('nMF',5)).Rules), 25);
    verifyEqual(t, numel(buildWasher(struct('rules',"reduced")).Rules), 5);
    verifyEqual(t, numel(buildWasher(struct('rules',"minimal")).Rules), 3);
end
function test_baseline_sensible(t)
    fis = buildWasher(struct());
    verifyLessThan(t, evalfis(fis, [1 20]), evalfis(fis, [8 100]));
    r = evalWasher(fis);
    verifyTrue(t, r.monotone);
    verifyEqual(t, r.noRuleCount, 0);
    verifySize(t, r.grid, [25 4]);
end
function test_wide_ranges(t)
    fis = buildWasher(struct('ranges',"wide"));
    verifyEqual(t, fis.Inputs(1).Range, [0 10]);
    verifyEqual(t, fis.Outputs(1).Range, [0 150]);
end
function test_no_rule_fired_counted(t)
    fis = buildWasher(struct());
    fis.Rules = fis.Rules(1);            % leave a single rule
    r = evalWasher(fis);
    verifyGreaterThan(t, r.noRuleCount, 0);
end
function test_bad_combo(t)
    verifyError(t, @() buildWasher(struct('nMF',5,'rules',"reduced")), 'zadanie1:badArg');
end
```

- [ ] **Step 2: Run, expect failure**

Run: `matlab -batch "r = runtests('zadanie_1/tests'); disp(table(r)); assertSuccess(r)"`

- [ ] **Step 3: Implement the three functions.** `evalWasher` gets rule firing strengths from the extra outputs of `evalfis` and suppresses the "no rules fired" warning locally.
- [ ] **Step 4: Run tests, expect PASS**
- [ ] **Step 5: Commit** — `feat(z1): washer model builder and evaluation`

---

### Task 9: Task 1 driver and outputs

**Files:**
- Create: `zadanie_1/run_zadanie1.m`

**Interfaces:**
- Consumes: `buildWasher`, `refCP`, `evalWasher`.
- Produces in `zadanie_1/out/`:
  - `results.csv` — one row per variant (baseline + 3 MF variants + 1 range variant + 2 rule variants + 4 defuzz variants = 11 rows), columns `id,family,nMF,shape,ranges,rules,defuzz,nRules,rmse,maxErr,monotone,noRuleCount`. `id` is a short ASCII slug (`baseline`, `mf_gauss3`, `mf_trap3`, `mf_tri5`, `range_wide`, `rules_reduced`, `rules_minimal`, `defuzz_bisector`, `defuzz_mom`, `defuzz_som`, `defuzz_lom`).
  - `best.txt` — the `id` of the selected model (selection rule in the design decisions).
  - Per variant: `<id>.fis`, `<id>_surface.png`, `<id>_grid.csv`.
  - For `baseline` and the selected model: `<id>_mf_M.png`, `<id>_mf_ZB.png`, `<id>_mf_CP.png`, `<id>_rules.csv` (rule table, M rows × ZB columns).
  - `reference_surface.png`, `compare_rmse.png` (bar chart, bars coloured by family), `compare_defuzz.png` (CP along the diagonal from (1, 20) to (8, 100) for the five defuzzification methods), `testpoints.csv` (5 named test points — e.g. small/light, medium, large/dirty — with reference and the output of every variant).

- [ ] **Step 1: Implement the driver**
- [ ] **Step 2: Run it**

Run: `matlab -batch "run('zadanie_1/run_zadanie1.m')"`
Expected: exits 0; prints the results table and the selected id.

- [ ] **Step 3: Check outputs**

Run: `matlab -batch "T = readtable('zadanie_1/out/results.csv'); assert(height(T)==11); b = strtrim(fileread('zadanie_1/out/best.txt')); assert(ismember(b, T.id)); assert(T.monotone(strcmp(T.id,b))==1); assert(numel(dir('zadanie_1/out/*.fis'))==11)"`
Expected: exits 0.

- [ ] **Step 4: Re-run and confirm `results.csv` is identical.**
- [ ] **Step 5: Read `<best>_surface.png` and `compare_rmse.png`** and confirm they are legible.
- [ ] **Step 6: Commit** — `feat(z1): variant driver and figures`

---

### Task 10: Markdown reports

**Files:**
- Create: `report/make_reports.py` (Python 3 standard library only; run with `/opt/homebrew/bin/python3`)

**Interfaces:**
- Consumes: everything in the three `out/` folders (names as listed in Tasks 3, 7, 9), plus any `zadanie_N/gui/gui_*.png` present.
- Produces: `odovzdanie/Zadanie_1_Hantak.md`, `Zadanie_2_Hantak.md`, `Zadanie_3_Hantak.md`, and `odovzdanie/img/zN/` holding a copy of every image the report for Zadanie N uses. `odovzdanie/` is self-contained: it can be opened as (or copied into) an Obsidian vault.
- CLI: `python3 report/make_reports.py [1|2|3|all]` (default `all`). Exits non-zero naming the first missing input file. Re-running overwrites the `.md` files and `img/`.
- GUI screenshots: the script holds, per report, an ordered mapping from report item to an expected `gui_<name>.png`. A present file is embedded before the generated figure for the same item; an absent one is skipped silently. The mapping's names are listed in a comment block at the top of the script so the screenshot step (Task 11) knows what to capture.

Markdown conventions (must render in Obsidian and survive its PDF export):
- Images: standard Markdown with relative paths, `![Obr. 3: …](img/z2/best_fit.png)`, followed by an italic caption line `*Obr. 3: …*`. No wiki-links, no absolute paths, no HTML `<img>`.
- Tables: pipe tables with an italic caption line `*Tab. 2: …*` above.
- Math: `$…$` / `$$…$$` (Obsidian MathJax).
- A page break `<div style="page-break-after: always;"></div>` after the title block and before the appendix.
- No YAML front matter.

Report contents (Slovak, headings, numbered figure and table captions, numbers to 3–4 significant figures, decimal comma in running text; style per amendment A4):

- **All three:** title block (Kontroling, Zadanie N, Alex Hanták, academic year from the PDF), the assignment text paraphrased in one paragraph, a closing "Záver" that states the chosen/best model with its numbers, and an appendix listing the delivered files.
- **Zadanie 2:** assigned function and domain; the data table; Úloha 1 (constant consequents: MFs figure, rules, fit figure); Úloha 2 (linear consequents: the tangent parameters, fit figure); Úloha 3 (full results table, RMSE bar chart, defuzzification comparison, the note that Sugeno has only `wtaver`/`wtsum`); conclusion naming the best model.
- **Zadanie 3:** plant; block diagram figure and the reason for the integrator on the controller output; gains; for each of the four controllers the MF figure, rule table, surface and response; the comparison table (overshoot %, settling time s) and comparison figure; conclusion.
- **Zadanie 1:** process and variables; baseline model (MF figures, rule table, surface); the reference and how "optimal" is judged, stated as the author's own criterion; one subsection per variant family (a–d) with its table rows and figures; test-point table; the selected model and why.

- [ ] **Step 1: Implement `make_reports.py`.** Text is written in the script as Slovak prose; every number comes from the CSV files, never typed in. The Zadanie 2 report explains the trimf constant/linear tie (amendment A1).

- [ ] **Step 2: Build**

Run: `/opt/homebrew/bin/python3 report/make_reports.py all`
Expected: exits 0, three `.md` files in `odovzdanie/`.

- [ ] **Step 3: Verify content** — write `report/check_reports.py` (standard library) that, for each report, counts image links and pipe tables and asserts every linked image file exists relative to the `.md`. Run it.
Expected (without GUI screenshots): Zadanie 1 ≥ 12 images and ≥ 4 tables; Zadanie 2 ≥ 6 images and ≥ 2 tables; Zadanie 3 ≥ 14 images and ≥ 5 tables; zero broken links; exit 0.

- [ ] **Step 4: Missing-input check** — temporarily rename `zadanie_2/out/results.csv`, run `make_reports.py 2`, expect a non-zero exit naming that file; restore it.

- [ ] **Step 5: GUI-optional check** — create a dummy `zadanie_2/gui/` PNG under one of the mapped names, rebuild report 2, confirm the image count rises by one and the link resolves; delete the dummy and rebuild.

- [ ] **Step 6: Commit** — `feat: Markdown report generator`

---

### Task 11: Final check and hand-over (main session)

- [ ] **Step 1:** From a clean state (`rm -rf zadanie_*/out odovzdanie`), run the three drivers and `make_reports.py all`; all exit 0.
- [ ] **Step 2:** Run all tests: `matlab -batch "r = runtests({'zadanie_1/tests','zadanie_2/tests','zadanie_3/tests'}); disp(table(r)); assertSuccess(r)"`.
- [ ] **Step 3:** Read each report end to end against its PDF: every "Úlohy" item has a section; the numbers in the conclusions match the CSVs.
- [ ] **Step 4:** GUI screenshots (main session, via computer use on the MATLAB desktop; not delegated). The sample `Zadania_matlab/vzor_zadania_1.pdf` is built almost entirely from GUI screenshots, so each report gets them:
  - Zadanie 1, for the selected model: FIS overview (`fuzzyLogicDesigner(fis)`), membership function view for `M`, `ZB`, `CP`, rule editor, rule viewer at one test point, surface viewer. Saved as `zadanie_1/gui/gui_*.png`.
  - Zadanie 2, for `uloha1_constant`, `uloha2_linear`, `best`: MF view of `x`, output/consequent view, rules, surface. Saved as `zadanie_2/gui/gui_*.png`.
  - Zadanie 3: the open `fuzzy_loop.slx` diagram, and for one controller the MF views and rules. Saved as `zadanie_3/gui/gui_*.png`.
  - File names follow the mapping at the top of `make_reports.py`. Rebuild the reports after capturing and re-run `check_reports.py`.
- [ ] **Step 5:** Tell Alex what to do: open `odovzdanie/` in Obsidian, export each `.md` to PDF, and send the PDF plus that task's folder (scripts, `.fis`, `.slx`). Sending the emails is left to Alex.
