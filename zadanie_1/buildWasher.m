function fis = buildWasher(opts)
%BUILDWASHER Mamdani fuzzy model of a washing machine (inputs M, ZB; output CP).
%   opts is a struct with optional fields (defaults in brackets):
%     nMF     3|5                                   [3]
%     shape   "trimf"|"gaussmf"|"trapmf"            ["trimf"]
%     ranges  "nominal"|"wide"                      ["nominal"]
%     rules   "full"|"reduced"|"minimal"            ["full"]  (reduced/minimal: nMF = 3)
%     defuzz  "centroid"|"bisector"|"mom"|"som"|"lom" ["centroid"]
%   MF centres are uniform on each range (both ends included). trimf params
%   [c-d, c, c+d]; gaussmf [d/2.3548, c]; trapmf: end MFs are shoulders, middle
%   MFs have a flat top of d/2 (d = centre spacing). Full rule base: output index
%   = round(0.4*i + 0.6*j) with 0-based MF indices i (M) and j (ZB).
%   Operators: min AND, max OR, prod implication, max aggregation. Min
%   implication makes the centroid output dip between rule-saturated points
%   (non-monotone surface even for the baseline), prod does not.
    if ~isstruct(opts) || ~isscalar(opts)
        error('zadanie1:badArg', 'opts must be a scalar struct.');
    end
    o = struct('nMF', 3, 'shape', "trimf", 'ranges', "nominal", ...
        'rules', "full", 'defuzz', "centroid");
    for f = string(fieldnames(opts))'
        if ~isfield(o, f)
            error('zadanie1:badArg', 'Unknown option "%s".', f);
        end
        o.(f) = opts.(f);
    end
    o.shape = string(o.shape); o.ranges = string(o.ranges);
    o.rules = string(o.rules); o.defuzz = string(o.defuzz);
    if ~(isnumeric(o.nMF) && isscalar(o.nMF) && ismember(o.nMF, [3 5])) ...
            || ~isscalar(o.shape) || ~ismember(o.shape, ["trimf" "gaussmf" "trapmf"]) ...
            || ~isscalar(o.ranges) || ~ismember(o.ranges, ["nominal" "wide"]) ...
            || ~isscalar(o.rules) || ~ismember(o.rules, ["full" "reduced" "minimal"]) ...
            || ~isscalar(o.defuzz) || ~ismember(o.defuzz, ["centroid" "bisector" "mom" "som" "lom"])
        error('zadanie1:badArg', ['nMF 3|5; shape trimf|gaussmf|trapmf; ranges nominal|wide; ' ...
            'rules full|reduced|minimal; defuzz centroid|bisector|mom|som|lom.']);
    end
    if o.nMF ~= 3 && o.rules ~= "full"
        error('zadanie1:badArg', 'Reduced and minimal rule sets need nMF = 3.');
    end

    if o.ranges == "nominal"
        rM = [1 8]; rZB = [20 100]; rCP = [0 120];
    else
        rM = [0 10]; rZB = [0 100]; rCP = [0 150];
    end
    if o.nMF == 3
        nM = ["mala" "stredna" "velka"];
        nZB = ["nizke" "stredne" "vysoke"];
        nCP = ["kratky" "stredny" "dlhy"];
    else
        nM = ["velmi_mala" "mala" "stredna" "velka" "velmi_velka"];
        nZB = ["velmi_nizke" "nizke" "stredne" "vysoke" "velmi_vysoke"];
        nCP = ["velmi_kratky" "kratky" "stredny" "dlhy" "velmi_dlhy"];
    end

    fis = mamfis(Name="washer", ...
        AndMethod="min", OrMethod="max", ImplicationMethod="prod", ...
        AggregationMethod="max", DefuzzificationMethod=o.defuzz);
    fis = addInput(fis, rM, Name="M");
    fis = addInput(fis, rZB, Name="ZB");
    fis = addOutput(fis, rCP, Name="CP");
    fis = addMFs(fis, "M", nM, rM, o.shape);
    fis = addMFs(fis, "ZB", nZB, rZB, o.shape);
    fis = addMFs(fis, "CP", nCP, rCP, o.shape);

    n = o.nMF;
    switch o.rules
        case "full"
            rl = zeros(n^2, 5);
            r = 0;
            for a = 1:n
                for b = 1:n
                    r = r + 1;
                    rl(r, :) = [a b round(0.4*(a-1) + 0.6*(b-1)) + 1 1 1];
                end
            end
        case "reduced"
            % ZB-only rules plus two cross rules (M velka & ZB nizke, M mala & ZB vysoke)
            rl = [0 1 1 1 1; 0 2 2 1 1; 0 3 3 1 1; 3 1 2 1 1; 1 3 2 1 1];
        case "minimal"
            rl = [0 1 1 1 1; 0 2 2 1 1; 0 3 3 1 1];
    end
    fis = addRule(fis, rl);
end

function fis = addMFs(fis, varName, names, rng, shape)
    n = numel(names);
    c = linspace(rng(1), rng(2), n);
    d = (rng(2) - rng(1)) / (n - 1);
    for k = 1:n
        switch shape
            case "trimf"
                fis = addMF(fis, varName, "trimf", [c(k)-d, c(k), c(k)+d], Name=names(k));
            case "gaussmf"
                fis = addMF(fis, varName, "gaussmf", [d / 2.3548, c(k)], Name=names(k));
            case "trapmf"
                if k == 1
                    p = [c(k), c(k), c(k)+d/4, c(k)+d];
                elseif k == n
                    p = [c(k)-d, c(k)-d/4, c(k), c(k)];
                else
                    p = [c(k)-d, c(k)-d/4, c(k)+d/4, c(k)+d];
                end
                fis = addMF(fis, varName, "trapmf", p, Name=names(k));
        end
    end
end
