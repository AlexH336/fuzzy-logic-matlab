% RUN_ZADANIE1 Build the washing-machine Mamdani variants, evaluate them against
%   the reference and write models, tables and figures to out/.
%   Run from anywhere, e.g. run('zadanie_1/run_zadanie1.m') from the repo root.
rng(0); close all;
here = fileparts(mfilename('fullpath'));
addpath(here);
outDir = fullfile(here, 'out');
if ~isfolder(outDir), mkdir(outDir); end

%% Variants: id, family, options that differ from the baseline
V = struct('id', {}, 'family', {}, 'opts', {});
V(end+1) = struct('id', "baseline",        'family', "baseline", 'opts', struct());
V(end+1) = struct('id', "mf_gauss3",       'family', "mf",       'opts', struct('shape', "gaussmf"));
V(end+1) = struct('id', "mf_trap3",        'family', "mf",       'opts', struct('shape', "trapmf"));
V(end+1) = struct('id', "mf_tri5",         'family', "mf",       'opts', struct('nMF', 5));
V(end+1) = struct('id', "range_wide",      'family', "range",    'opts', struct('ranges', "wide"));
V(end+1) = struct('id', "rules_reduced",   'family', "rules",    'opts', struct('rules', "reduced"));
V(end+1) = struct('id', "rules_minimal",   'family', "rules",    'opts', struct('rules', "minimal"));
V(end+1) = struct('id', "defuzz_bisector", 'family', "defuzz",   'opts', struct('defuzz', "bisector"));
V(end+1) = struct('id', "defuzz_mom",      'family', "defuzz",   'opts', struct('defuzz', "mom"));
V(end+1) = struct('id', "defuzz_som",      'family', "defuzz",   'opts', struct('defuzz', "som"));
V(end+1) = struct('id', "defuzz_lom",      'family', "defuzz",   'opts', struct('defuzz', "lom"));
n = numel(V);
defaults = struct('nMF', 3, 'shape', "trimf", 'ranges', "nominal", 'rules', "full", 'defuzz', "centroid");
families = ["baseline" "mf" "range" "rules" "defuzz"];

% Test points inside the nominal ranges (not all on grid corners).
tpName = ["mala_cista"; "mala_spinava"; "stredna"; "velka_cista"; "velka_spinava"];
tpM = [1.5; 2; 4.5; 7.5; 7];
tpZB = [30; 90; 60; 25; 95];

%% Build and evaluate every variant
id = strings(n, 1); family = strings(n, 1); nMF = zeros(n, 1);
shape = strings(n, 1); ranges = strings(n, 1); rules = strings(n, 1); defuzz = strings(n, 1);
nRules = zeros(n, 1); rmse = zeros(n, 1); maxErr = zeros(n, 1);
monotone = zeros(n, 1); noRuleCount = zeros(n, 1);
fises = cell(n, 1); tpVals = zeros(numel(tpM), n);
ws = warning('off', 'fuzzy:general:warnEvalfis_NoRuleFired');   % sparse rule sets leave gaps
for k = 1:n
    o = defaults;
    for f = string(fieldnames(V(k).opts))'
        o.(f) = V(k).opts.(f);
    end
    fis = buildWasher(V(k).opts);
    r = evalWasher(fis);
    fises{k} = fis;
    id(k) = V(k).id; family(k) = V(k).family;
    nMF(k) = o.nMF; shape(k) = o.shape; ranges(k) = o.ranges; rules(k) = o.rules; defuzz(k) = o.defuzz;
    nRules(k) = numel(fis.Rules);
    rmse(k) = round(r.rmse, 6); maxErr(k) = round(r.maxErr, 6);
    monotone(k) = double(r.monotone); noRuleCount(k) = r.noRuleCount;

    writeToFis(fis, fullfile(outDir, id(k) + ".fis"));
    g = r.grid;
    g.cpRef = round(g.cpRef, 6); g.cpFis = round(g.cpFis, 6);
    writetable(g, fullfile(outDir, id(k) + "_grid.csv"));
    tpVals(:, k) = round(evalfis(fis, [tpM tpZB]), 6);
end
warning(ws);

%% Monotonicity on a finer grid
% The 5 x 5 evaluation grid cannot see dips between its nodes. Here the largest
% fall of CP from an earlier to a later point is measured along M and along ZB.
nFineM = 57; nFineZB = 65;                 % steps of 0.125 kg and 1.25 %
[Mf, Zf] = meshgrid(linspace(1, 8, nFineM), linspace(20, 100, nFineZB));
dropM = zeros(n, 1); dropZB = zeros(n, 1);
ws = warning('off', 'fuzzy:general:warnEvalfis_NoRuleFired');
for k = 1:n
    C = reshape(evalfis(fises{k}, [Mf(:) Zf(:)]), size(Mf));
    dropM(k) = round(max(cummax(C, 2) - C, [], 'all'), 6);
    dropZB(k) = round(max(cummax(C, 1) - C, [], 'all'), 6);
end
warning(ws);
fineM = repmat(nFineM, n, 1); fineZB = repmat(nFineZB, n, 1);
writetable(table(id, dropM, dropZB, fineM, fineZB), fullfile(outDir, 'finegrid.csv'));

T = table(id, family, nMF, shape, ranges, rules, defuzz, nRules, rmse, maxErr, monotone, noRuleCount);
writetable(T, fullfile(outDir, 'results.csv'));
disp(T);

%% Selection: lowest RMSE among variants that are monotone on the grid
cand = find(monotone == 1);
assert(~isempty(cand), 'No monotone variant to select.');
[~, i] = min(rmse(cand));          % ties: first in variant order
best = id(cand(i));
fid = fopen(fullfile(outDir, 'best.txt'), 'w'); fprintf(fid, '%s\n', best); fclose(fid);
fprintf('Selected model: %s (RMSE %.3f)\n', best, rmse(cand(i)));

%% Test points
tp = table(tpName, tpM, tpZB, round(refCP(tpM, tpZB), 6), 'VariableNames', {'name', 'M', 'ZB', 'cpRef'});
for k = 1:n
    tp.(char(id(k))) = tpVals(:, k);
end
writetable(tp, fullfile(outDir, 'testpoints.csv'));

%% Figures: surfaces, one colour scale and view for all
for k = 1:n
    plotSurface(fises{k}, fullfile(outDir, id(k) + "_surface.png"), ...
        "Plocha výstupu CP (" + id(k) + ")", ranges(k) == "wide");
end
plotSurface([], fullfile(outDir, 'reference_surface.png'), "Referenčná plocha CP", false);

%% Figures: MFs and rule tables for the baseline and the selected model
for name = unique([string("baseline"), best], 'stable')
    fis = fises{id == name};
    plotMF(fis, fullfile(outDir, name + "_mf_M.png"), "input", 1, 'Hmotnosť bielizne M [kg]', name);
    plotMF(fis, fullfile(outDir, name + "_mf_ZB.png"), "input", 2, 'Zašpinenie ZB [%]', name);
    plotMF(fis, fullfile(outDir, name + "_mf_CP.png"), "output", 1, 'Čas prania CP [min]', name);
    writeRuleTable(fis, fullfile(outDir, name + "_rules.csv"));
end

%% Comparison figures
plotCompareRmse(T, families, fullfile(outDir, 'compare_rmse.png'));
plotCompareDefuzz(fises, id, fullfile(outDir, 'compare_defuzz.png'));

%% Local functions
function writeToFis(fis, path)
    if isfile(path), delete(path); end
    writeFIS(fis, path);
end

function fig = newFig(w, h)
    fig = figure(Visible="off", Color="w", Position=[100 100 w h]);
    theme(fig, "light");   % the desktop may be in dark mode; the report needs black on white
    fig.Color = "w";
end

function styleAxes(ax, xl, yl, ttl)
    xlabel(ax, xl); ylabel(ax, yl); title(ax, ttl);
    ax.FontSize = 12; ax.XLabel.FontSize = 13; ax.YLabel.FontSize = 13;
    ax.Title.FontSize = 13; ax.Color = "w"; grid(ax, "on");
    ax.XColor = "k"; ax.YColor = "k"; ax.GridColor = [0.5 0.5 0.5];
    ax.Title.Color = "k"; ax.XLabel.Color = "k"; ax.YLabel.Color = "k";
    lg = ax.Legend;
    if ~isempty(lg)
        lg.Color = "w"; lg.TextColor = "k"; lg.EdgeColor = [0.6 0.6 0.6]; lg.FontSize = 11;
    end
end

function s = escUnderscore(name)
    s = strrep(char(name), '_', '\_');
end

function writeRuleTable(fis, path)
    % Matrix: rows = M MFs, columns = ZB MFs, cells = CP MF name ("-" if no rule).
    mN = string({fis.Inputs(1).MembershipFunctions.Name});
    zN = string({fis.Inputs(2).MembershipFunctions.Name});
    cN = string({fis.Outputs(1).MembershipFunctions.Name});
    C = repmat("-", numel(mN), numel(zN));
    for r = fis.Rules
        a = r.Antecedent;
        rowsM = a(1); if a(1) == 0, rowsM = 1:numel(mN); end
        colsZ = a(2); if a(2) == 0, colsZ = 1:numel(zN); end
        C(rowsM, colsZ) = cN(r.Consequent(1));
    end
    writematrix([["M\ZB" zN]; [mN(:) C]], path);
end

function plotMF(fis, path, kind, idx, xl, name)
    [xv, mf] = plotmf(fis, kind, idx);   % with outputs it only returns data
    if kind == "input", v = fis.Inputs(idx); else, v = fis.Outputs(idx); end
    fig = newFig(760, 480); ax = axes(fig);
    plot(ax, xv, mf, LineWidth=2);
    legend(ax, cellstr(strrep(string({v.MembershipFunctions.Name}), '_', '\_')), Location="eastoutside");
    styleAxes(ax, xl, 'Stupeň príslušnosti', ...
        sprintf('Funkcie príslušnosti %s (%s)', char(v.Name), escUnderscore(name)));
    xlim(ax, v.Range); ylim(ax, [0 1.05]);
    exportgraphics(fig, path, Resolution=200); close(fig);
end

function plotSurface(fis, path, ttl, wide)
    % fis = [] draws the reference. All plots share the colour scale and view.
    if isempty(fis) || ~wide
        rM = [1 8]; rZ = [20 100];
    else
        rM = [0 10]; rZ = [0 100];
    end
    [Mg, Zg] = ndgrid(linspace(rM(1), rM(2), 31), linspace(rZ(1), rZ(2), 31));
    if isempty(fis)
        cp = refCP(Mg, Zg);
    else
        ws = warning('off', 'fuzzy:general:warnEvalfis_NoRuleFired');
        cp = reshape(evalfis(fis, [Mg(:) Zg(:)]), size(Mg));
        warning(ws);
    end
    zmax = 120 + 30 * wide;
    fig = newFig(760, 560); ax = axes(fig);
    surf(ax, Mg, Zg, cp, EdgeColor=[0.3 0.3 0.3], EdgeAlpha=0.4);
    colormap(ax, parula); clim(ax, [0 150]);
    cb = colorbar(ax); cb.Color = "k"; cb.Label.String = 'CP [min]';
    cb.Label.Color = "k"; cb.FontSize = 11;
    view(ax, -37.5, 30);
    styleAxes(ax, 'Hmotnosť bielizne M [kg]', 'Zašpinenie ZB [%]', escUnderscore(ttl));
    zlabel(ax, 'Čas prania CP [min]', FontSize=13, Color="k"); ax.ZColor = "k"; ax.ZGrid = "on";
    xlim(ax, rM); ylim(ax, rZ); zlim(ax, [0 zmax]);
    exportgraphics(fig, path, Resolution=200); close(fig);
end

function plotCompareRmse(T, families, path)
    cols = [0.5 0.5 0.5; 0 0.447 0.741; 0.85 0.325 0.098; 0.466 0.674 0.188; 0.494 0.184 0.556];
    nT = height(T);
    fig = newFig(900, 520); ax = axes(fig); hold(ax, "on");
    for f = 1:numel(families)
        m = T.family == families(f);
        y = nan(nT, 1); y(m) = T.rmse(m);
        bar(ax, 1:nT, y, FaceColor=cols(f, :), DisplayName=char(families(f)));
    end
    for k = 1:nT
        text(ax, k, T.rmse(k), sprintf('%.1f', T.rmse(k)), HorizontalAlignment="center", ...
            VerticalAlignment="bottom", Color="k", FontSize=10);
    end
    ax.XTick = 1:nT; ax.XTickLabel = strrep(cellstr(T.id), '_', '\_'); ax.XTickLabelRotation = 35;
    legend(ax, Location="northwest");
    styleAxes(ax, 'Variant', 'RMSE [min]', 'Porovnanie RMSE variantov voči referencii');
    ylim(ax, [0 max(T.rmse) * 1.15]);
    exportgraphics(fig, path, Resolution=200); close(fig);
end

function plotCompareDefuzz(fises, id, path)
    t = linspace(0, 1, 41)';
    Md = 1 + 7 * t; Zd = 20 + 80 * t;
    names = ["baseline" "defuzz_bisector" "defuzz_mom" "defuzz_som" "defuzz_lom"];
    labels = ["centroid" "bisector" "mom" "som" "lom"];
    cols = [0 0.447 0.741; 0.85 0.325 0.098; 0.466 0.674 0.188; 0.494 0.184 0.556; 0.929 0.694 0.125];
    styles = ["-" "--" "-." ":" "-"];
    fig = newFig(760, 480); ax = axes(fig); hold(ax, "on");
    ws = warning('off', 'fuzzy:general:warnEvalfis_NoRuleFired');
    for k = 1:numel(names)
        cp = evalfis(fises{id == names(k)}, [Md Zd]);
        plot(ax, t * 100, cp, styles(k), LineWidth=2, Color=cols(k, :));
    end
    warning(ws);
    plot(ax, t * 100, refCP(Md, Zd), "-", LineWidth=1.5, Color=[0 0 0]);
    legend(ax, [cellstr(labels) {'referencia'}], Location="northwest");
    styleAxes(ax, 'Poloha na uhlopriečke od (M, ZB) = (1, 20) po (8, 100) [%]', ...
        'Čas prania CP [min]', 'Defuzzifikačné metódy na uhlopriečke');
    ylim(ax, [0 120]);
    exportgraphics(fig, path, Resolution=200); close(fig);
end
