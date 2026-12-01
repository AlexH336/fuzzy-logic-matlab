# Fuzzy logic in MATLAB: modelling, approximation and control

Three university assignments from the *Kontroling* (Controlling) course, winter term 2026/2027.
Each one is a small, fully scripted MATLAB project: the models are built in code, checked by
unit tests, and a single driver script regenerates every figure and table used in the report.

| # | Topic | What it does | Result |
|---|---|---|---|
| 1 | Mamdani fuzzy model of a washing machine | Wash time from laundry weight and soiling; 11 variants that change membership functions, variable ranges, rule base and defuzzification | 5 triangular MFs per variable with 25 rules has the lowest error of the 11 variants (RMSE 12.9 min against a chosen reference, baseline 15.6 min) |
| 2 | Sugeno approximation of `y = (x + 2)^2` | 24 models: 3/5/7 membership functions, triangular or Gaussian, constant or linear consequents, `wtaver` or `wtsum` | 7 triangular MFs reach RMSE 0.081; the report explains why constant and tangent consequents tie exactly for triangular MFs |
| 3 | Fuzzy PI-type control of `P(s) = 2.3 / (37 s + 1)` in Simulink | Four controllers (3×3 or 5×5 input MFs, triangular or Gaussian) in the same closed loop with the same gains | Settling time 62–76 s, overshoot at most 0.97 %, no steady-state error |

![Step responses of the four fuzzy controllers](odovzdanie/img/z3/compare_response.png)

## Repository layout

```
zadanie_1/   washing-machine model (buildWasher, evalWasher, refCP, driver, tests)
zadanie_2/   Sugeno approximation (buildSugeno, evalModel, driver, tests)
zadanie_3/   fuzzy control loop (buildController, runLoop, stepMetrics, fuzzy_loop.slx, driver, tests)
report/      Python generator that turns the drivers' output into the Markdown reports
odovzdanie/  the three reports (in Slovak) with all figures
```

`zadanie_N/gui/` holds screenshots of the same models opened in the Fuzzy Logic Designer and Simulink.

## Running it

Requires MATLAB (developed on R2026b) with Fuzzy Logic Toolbox; assignment 3 also needs Simulink.
From the repository root:

```matlab
run('zadanie_1/run_zadanie1.m')   % likewise run_zadanie2.m, run_zadanie3.m
runtests({'zadanie_1/tests','zadanie_2/tests','zadanie_3/tests'})
```

Each driver writes its `.fis` models, CSV tables and PNG figures to `zadanie_N/out/`.
The reports are then rebuilt with Python 3 (standard library only):

```bash
python3 report/make_reports.py all
python3 report/check_reports.py
```

## Reports

The reports are written in Slovak, as required by the course:

- [Zadanie 1: fuzzy model of a washing machine](odovzdanie/Zadanie_1_Hantak.md)
- [Zadanie 2: Sugeno approximation](odovzdanie/Zadanie_2_Hantak.md)
- [Zadanie 3: fuzzy control in Simulink](odovzdanie/Zadanie_3_Hantak.md)

## Notes

- Assignment 1 uses product implication instead of MATLAB's default minimum, because with
  minimum the clipped edge membership functions make the output non-monotone. The report explains this.
- In assignment 3 the controller outputs a rate of change that is integrated, which removes the
  steady-state error a plain two-input fuzzy controller leaves on a first-order plant.
- Developed with the help of Claude Code (AI pair programming).
