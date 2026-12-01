function fis = buildController(nIn, shape)
%BUILDCONTROLLER Mamdani fuzzy PI-type controller (inputs e, de; output du).
%   nIn input MFs per input (3 or 5), 5 output MFs, all variables on [-1, 1].
%   MF centres are uniform on the range; trimf params [c-d, c, c+d], gaussmf
%   params [d/2.3548, c]. Rule base: output index = clamp(i_e + i_de, -2, 2)
%   where i_* are signed MF indices (3 MFs: -1..1, 5 MFs: -2..2).
    shape = string(shape);
    if ~(isnumeric(nIn) && isscalar(nIn) && ismember(nIn, [3 5])) ...
            || ~isscalar(shape) || ~ismember(shape, ["trimf" "gaussmf"])
        error('zadanie3:badArg', 'nIn must be 3 or 5; shape trimf|gaussmf.');
    end

    if nIn == 3
        inNames = ["N" "Z" "P"];
        prefix = "A";
    else
        inNames = ["NB" "NS" "Z" "PS" "PB"];
        prefix = "B";
    end
    outNames = ["NB" "NS" "Z" "PS" "PB"];
    if shape == "trimf", suffix = "tri"; else, suffix = "gauss"; end

    fis = mamfis(Name=prefix + "_" + suffix, ...
        AndMethod="min", OrMethod="max", ImplicationMethod="min", ...
        AggregationMethod="max", DefuzzificationMethod="centroid");
    fis = addInput(fis, [-1 1], Name="e");
    fis = addInput(fis, [-1 1], Name="de");
    fis = addOutput(fis, [-1 1], Name="du");

    fis = addMFs(fis, "e", inNames, shape);
    fis = addMFs(fis, "de", inNames, shape);
    fis = addMFs(fis, "du", outNames, shape);

    idx = -(nIn-1)/2 : (nIn-1)/2;
    rules = zeros(nIn^2, 5);
    r = 0;
    for a = 1:nIn
        for b = 1:nIn
            r = r + 1;
            o = max(-2, min(2, idx(a) + idx(b)));
            rules(r, :) = [a b o + 3 1 1];
        end
    end
    fis = addRule(fis, rules);
end

function fis = addMFs(fis, varName, names, shape)
    n = numel(names);
    c = linspace(-1, 1, n);
    d = 2 / (n - 1);
    for k = 1:n
        if shape == "trimf"
            fis = addMF(fis, varName, "trimf", [c(k)-d, c(k), c(k)+d], Name=names(k));
        else
            fis = addMF(fis, varName, "gaussmf", [d / 2.3548, c(k)], Name=names(k));
        end
    end
end
