% RUN_ZADANIE2 Sweep Sugeno models of y = (x+2)^2 and write all outputs to out/.
%   Run from anywhere, e.g. run('zadanie_2/run_zadanie2.m') from the repo root.
rng(0); close all;
here = fileparts(mfilename('fullpath'));
addpath(here);
outDir = fullfile(here, 'out');
if ~isfolder(outDir), mkdir(outDir); end

Ns = [3 5 7];
shapes = ["trimf" "gaussmf"];
consequents = ["constant" "linear"];
defuzzes = ["wtaver" "wtsum"];

%% Sweep: 24 models
nModels = numel(Ns) * numel(shapes) * numel(consequents) * numel(defuzzes);
N = zeros(nModels, 1);
shape = strings(nModels, 1); consequent = strings(nModels, 1); defuzz = strings(nModels, 1);
rmse = zeros(nModels, 1); maxErr = zeros(nModels, 1);
row = 0;
for n = Ns
    for s = shapes
        for c = consequents
            for d = defuzzes
                row = row + 1;
                [rmse(row), maxErr(row)] = evalModel(buildSugeno(n, s, c, d));
                N(row) = n; shape(row) = s; consequent(row) = c; defuzz(row) = d;
            end
        end
    end
end
rmse = round(rmse, 9);
maxErr = round(maxErr, 9);
T = table(N, shape, consequent, defuzz, rmse, maxErr);

% Sort by rmse, ties by maxErr, then constant < linear, wtaver < wtsum, trimf < gaussmf.
keyCons = double(T.consequent == "linear");
keyDefz = double(T.defuzz == "wtsum");
keyShape = double(T.shape == "gaussmf");
[~, idx] = sortrows([T.rmse T.maxErr keyCons keyDefz keyShape]);
T = T(idx, :);
writetable(T, fullfile(outDir, 'results.csv'));
disp(T(1:5, :));

%% Models written to .fis
fisBest = buildSugeno(T.N(1), T.shape(1), T.consequent(1), T.defuzz(1));
fis1 = buildSugeno(5, "gaussmf", "constant", "wtaver");
fis2 = buildSugeno(5, "gaussmf", "linear", "wtaver");
writeToFis(fis1, fullfile(outDir, 'uloha1_constant.fis'));
writeToFis(fis2, fullfile(outDir, 'uloha2_linear.fis'));
writeToFis(fisBest, fullfile(outDir, 'best.fis'));

%% Input-data table for N = 5
c5 = linspace(-4, 0, 5)';
writetable(table(c5, (c5 + 2).^2, VariableNames={'c_k', 'f_ck'}), fullfile(outDir, 'data_table.csv'));

%% Figures
plotMF(fis1, fullfile(outDir, 'uloha1_mf.png'), 'Funkcie príslušnosti vstupu x (N = 5, gaussmf)');
plotFit(fis1, fullfile(outDir, 'uloha1_fit.png'), 'Úloha 1: konštantné konzekventy (N = 5, gaussmf)');
plotFit(fis2, fullfile(outDir, 'uloha2_fit.png'), 'Úloha 2: lineárne konzekventy (N = 5, gaussmf)');
bestDesc = sprintf('N = %d, %s, %s, %s', T.N(1), T.shape(1), T.consequent(1), T.defuzz(1));
plotMF(fisBest, fullfile(outDir, 'best_mf.png'), ['Najlepší model: funkcie príslušnosti (' bestDesc ')']);
plotFit(fisBest, fullfile(outDir, 'best_fit.png'), ['Najlepší model (' bestDesc ')']);

% compare_rmse: RMSE by N, one bar series per shape/consequent, wtaver only.
combos = ["trimf" "constant"; "trimf" "linear"; "gaussmf" "constant"; "gaussmf" "linear"];
vals = zeros(numel(Ns), size(combos, 1));
for j = 1:size(combos, 1)
    for i = 1:numel(Ns)
        m = T.N == Ns(i) & T.shape == combos(j, 1) & T.consequent == combos(j, 2) & T.defuzz == "wtaver";
        vals(i, j) = T.rmse(m);
    end
end
fig = newFig();
ax = axes(fig); b = bar(ax, categorical(Ns), vals);
legend(ax, combos(:, 1) + ", " + combos(:, 2), Location="northeastoutside");
styleAxes(ax, 'N (počet funkcií príslušnosti)', 'RMSE', 'Porovnanie RMSE podľa N (wtaver)');
exportgraphics(fig, fullfile(outDir, 'compare_rmse.png'), Resolution=200); close(fig);

% compare_defuzz: wtaver vs. wtsum for gaussmf, grouped by consequent and N.
labels = strings(0, 1); dv = zeros(0, 2);
for c = consequents
    for n = Ns
        r = zeros(1, 2);
        for k = 1:2
            r(k) = T.rmse(T.N == n & T.shape == "gaussmf" & T.consequent == c & T.defuzz == defuzzes(k));
        end
        labels(end+1, 1) = c + ", N = " + n; %#ok<SAGROW>
        dv(end+1, :) = r; %#ok<SAGROW>
    end
end
fig = newFig(); fig.Position(3) = 1000;
ax = axes(fig); bar(ax, categorical(labels, labels), dv);
legend(ax, defuzzes, Location="northeastoutside");
styleAxes(ax, 'konzekvent a N', 'RMSE', 'Defuzzifikácia wtaver vs. wtsum (gaussmf)');
ax.XAxis.FontSize = 10;
exportgraphics(fig, fullfile(outDir, 'compare_defuzz.png'), Resolution=200); close(fig);

%% Local functions
function writeToFis(fis, path)
    if isfile(path), delete(path); end
    writeFIS(fis, path);
end

function fig = newFig()
    fig = figure(Visible="off", Color="w", Position=[100 100 760 480]);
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
        lg.Color = "w"; lg.TextColor = "k"; lg.EdgeColor = [0.6 0.6 0.6]; lg.FontSize = 12;
    end
end

function plotFit(fis, path, ttl)
    [~, ~, x, yHat, yTrue] = evalModel(fis);
    fig = newFig(); ax = axes(fig); hold(ax, "on");
    plot(ax, x, yTrue, "-", LineWidth=2, Color=[0 0.447 0.741]);
    plot(ax, x, yHat, "--", LineWidth=2, Color=[0.85 0.325 0.098]);
    legend(ax, "y = (x+2)^2", "fuzzy model", Location="north");
    styleAxes(ax, 'x', 'y', ttl);
    xlim(ax, [-4 0]);
    exportgraphics(fig, path, Resolution=200); close(fig);
end

function plotMF(fis, path, ttl)
    [xv, mf] = plotmf(fis, "input", 1);   % with outputs it only returns data
    fig = newFig(); ax = axes(fig);
    plot(ax, xv, mf, LineWidth=2);
    styleAxes(ax, 'x', 'Stupeň príslušnosti', ttl);
    xlim(ax, [-4 0]); ylim(ax, [0 1.05]);
    exportgraphics(fig, path, Resolution=200); close(fig);
end
