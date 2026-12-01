% RUN_ZADANIE3 Build four Mamdani fuzzy PI-type controllers, simulate the loop
%   with plant 2.3/(37s+1) and write models, tables and figures to out/.
%   Run from anywhere, e.g. run('zadanie_3/run_zadanie3.m') from the repo root.
rng(0); close all;
here = fileparts(mfilename('fullpath'));
addpath(here);
outDir = fullfile(here, 'out');
if ~isfolder(outDir), mkdir(outDir); end

% Shared gains (final values, see header of runLoop.m); written to gains.csv.
gains = struct('Ke', 1, 'Kde', 20, 'Ku', 0.2);
writetable(struct2table(gains), fullfile(outDir, 'gains.csv'));

%% Controllers: id, number of e/de MFs, shape
cfg = {"A_tri", 3, "trimf"; "A_gauss", 3, "gaussmf"; "B_tri", 5, "trimf"; "B_gauss", 5, "gaussmf"};
n = size(cfg, 1);
id = strings(n, 1); eMFs = zeros(n, 1); deMFs = zeros(n, 1); duMFs = zeros(n, 1);
shape = strings(n, 1); rules = zeros(n, 1);
overshootPct = zeros(n, 1); settlingTime = zeros(n, 1); steadyStateError = zeros(n, 1);
res = cell(n, 1); fises = cell(n, 1);

for k = 1:n
    id(k) = cfg{k, 1}; shape(k) = cfg{k, 3};
    fis = buildController(cfg{k, 2}, shape(k));
    assert(string(fis.Name) == id(k), 'Controller name %s does not match id %s.', fis.Name, id(k));
    fises{k} = fis;
    writeToFis(fis, fullfile(outDir, id(k) + ".fis"));

    out = runLoop(fis, gains);
    m = stepMetrics(out.t, out.y, out.r(end));
    res{k} = out;
    eMFs(k) = numel(fis.Inputs(1).MembershipFunctions);
    deMFs(k) = numel(fis.Inputs(2).MembershipFunctions);
    duMFs(k) = numel(fis.Outputs(1).MembershipFunctions);
    rules(k) = numel(fis.Rules);
    overshootPct(k) = round(m.overshootPct, 6);
    settlingTime(k) = round(m.settlingTime, 3);
    steadyStateError(k) = round(m.steadyStateError, 9);

    writeRuleTable(fis, fullfile(outDir, id(k) + "_rules.csv"));
    plotMF3(fis, fullfile(outDir, id(k) + "_mf.png"));
    plotSurface(fis, fullfile(outDir, id(k) + "_surface.png"), id(k));
    plotResponse(out, fullfile(outDir, id(k) + "_response.png"), id(k));
end

T = table(id, eMFs, deMFs, duMFs, shape, rules, overshootPct, settlingTime, steadyStateError);
writetable(T, fullfile(outDir, 'results.csv'));
disp(T);

%% Comparison figures
plotCompare(res, id, "y", fullfile(outDir, 'compare_response.png'));
plotCompare(res, id, "u", fullfile(outDir, 'compare_u.png'));

%% Block diagram (existing model is loaded, never rebuilt, so the .slx stays untouched)
slx = fullfile(here, 'fuzzy_loop.slx');
if ~isfile(slx), buildLoopModel(); end
wasLoaded = bdIsLoaded('fuzzy_loop');
load_system(slx);
printLoopModel('fuzzy_loop', fullfile(outDir, 'model.png'));
close_system('fuzzy_loop', 0);
if wasLoaded, load_system(slx); end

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

function writeRuleTable(fis, path)
    % Matrix: rows = e MFs, columns = de MFs, cells = output MF name.
    eN = string({fis.Inputs(1).MembershipFunctions.Name});
    dN = string({fis.Inputs(2).MembershipFunctions.Name});
    oN = string({fis.Outputs(1).MembershipFunctions.Name});
    C = strings(numel(eN), numel(dN));
    for r = fis.Rules
        C(r.Antecedent(1), r.Antecedent(2)) = oN(r.Consequent(1));
    end
    assert(~any(C(:) == ""), 'Rule base is not a complete e x de grid.');
    writematrix([["e\de" dN]; [eN(:) C]], path);
end

function plotMF3(fis, path)
    fig = newFig(760, 820);
    tl = tiledlayout(fig, 3, 1, TileSpacing="compact", Padding="compact");
    vars = {"input", 1, 'e', 'Vstup e'; "input", 2, 'de', 'Vstup de'; "output", 1, 'du', 'Výstup du'};
    for i = 1:3
        [xv, mf] = plotmf(fis, vars{i, 1}, vars{i, 2});   % with outputs it only returns data
        if vars{i, 1} == "input", v = fis.Inputs(vars{i, 2}); else, v = fis.Outputs(vars{i, 2}); end
        ax = nexttile(tl);
        plot(ax, xv, mf, LineWidth=2);
        legend(ax, {v.MembershipFunctions.Name}, Location="eastoutside");
        styleAxes(ax, vars{i, 3}, 'Stupeň príslušnosti', ...
            sprintf('%s (%s)', vars{i, 4}, strrep(char(fis.Name), '_', '\_')));
        xlim(ax, [-1 1]); ylim(ax, [0 1.05]);
    end
    exportgraphics(fig, path, Resolution=200); close(fig);
end

function plotSurface(fis, path, id)
    [x, y, z] = gensurf(fis);   % with outputs it only returns data
    fig = newFig(760, 560); ax = axes(fig);
    surf(ax, x, y, z, EdgeColor=[0.3 0.3 0.3], EdgeAlpha=0.4);
    colormap(ax, parula); cb = colorbar(ax); cb.Color = "k"; cb.Label.String = 'du';
    cb.Label.Color = "k"; cb.FontSize = 11;
    view(ax, -37.5, 30);
    styleAxes(ax, 'e', 'de', sprintf('Riadiaca plocha (%s)', strrep(char(id), '_', '\_')));
    zlabel(ax, 'du', FontSize=13, Color="k"); ax.ZColor = "k"; ax.ZGrid = "on";
    xlim(ax, [-1 1]); ylim(ax, [-1 1]);
    exportgraphics(fig, path, Resolution=200); close(fig);
end

function plotResponse(out, path, id)
    fig = newFig(760, 480); ax = axes(fig); hold(ax, "on");
    xmax = 150;
    patch(ax, [0 xmax xmax 0], [0.98 0.98 1.02 1.02], [0.6 0.8 0.6], FaceAlpha=0.35, EdgeColor="none");
    plot(ax, out.t, out.r, "--", LineWidth=1.5, Color=[0.4 0.4 0.4]);
    plot(ax, out.t, out.y, "-", LineWidth=2, Color=[0 0.447 0.741]);
    legend(ax, 'pásmo ±2 %', 'r (referencia)', 'y (výstup)', Location="southeast");
    styleAxes(ax, 'Čas t [s]', 'Amplitúda', sprintf('Prechodová charakteristika (%s)', strrep(char(id), '_', '\_')));
    xlim(ax, [0 xmax]); ylim(ax, [0 1.15]);
    exportgraphics(fig, path, Resolution=200); close(fig);
end

function plotCompare(res, id, sig, path)
    cols = [0 0.447 0.741; 0.85 0.325 0.098; 0.466 0.674 0.188; 0.494 0.184 0.556];
    styles = ["-" "--" "-." ":"];
    xmax = 150;
    if sig == "y"
        fig = newFig(760, 760);
        tl = tiledlayout(fig, 2, 1, TileSpacing="compact", Padding="compact");
        ax1 = nexttile(tl); ax2 = nexttile(tl); axs = [ax1 ax2];
    else
        fig = newFig(760, 480); axs = axes(fig);
    end
    for a = axs
        hold(a, "on");
        if sig == "y"
            plot(a, [0 xmax], [1 1], "-", LineWidth=1, Color=[0.5 0.5 0.5]);
            patch(a, [0 xmax xmax 0], [0.98 0.98 1.02 1.02], [0.6 0.8 0.6], FaceAlpha=0.3, EdgeColor="none");
        end
        for k = 1:numel(res)
            plot(a, res{k}.t, res{k}.(sig), styles(k), LineWidth=2, Color=cols(k, :));
        end
        xlim(a, [0 xmax]);
    end
    names = strrep(cellstr(id), '_', '\_');
    if sig == "y"
        ylim(ax1, [0 1.15]); ylim(ax2, [0.9 1.05]); xlim(ax2, [20 xmax]);
        legend(ax1, ['r' ; 'pásmo ±2 %'; names], Location="southeast");
        styleAxes(ax1, 'Čas t [s]', 'y', 'Porovnanie prechodových charakteristík');
        styleAxes(ax2, 'Čas t [s]', 'y', 'Detail okolo ustálenej hodnoty');
    else
        legend(axs, names, Location="northeast");
        styleAxes(axs, 'Čas t [s]', 'u', 'Porovnanie akčných zásahov u');
    end
    exportgraphics(fig, path, Resolution=200); close(fig);
end
