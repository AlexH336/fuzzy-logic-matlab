function fis = buildSugeno(N, shape, consequent, defuzz)
%BUILDSUGENO Sugeno FIS approximating y = (x+2)^2 on x in [-4, 0].
%   N MFs with centres uniformly spaced on the domain (both ends included),
%   one rule per MF. Constant consequent: f(c_k). Linear consequent: the
%   tangent at c_k, y = a*x + b with a = 2(c_k+2), b = 4 - c_k^2.
    shape = string(shape);
    consequent = string(consequent);
    defuzz = string(defuzz);
    if ~(isnumeric(N) && isscalar(N) && N >= 2 && N == fix(N)) ...
            || ~isscalar(shape) || ~ismember(shape, ["trimf" "gaussmf"]) ...
            || ~isscalar(consequent) || ~ismember(consequent, ["constant" "linear"]) ...
            || ~isscalar(defuzz) || ~ismember(defuzz, ["wtaver" "wtsum"])
        error('zadanie2:badArg', ...
            'N must be an integer >= 2; shape trimf|gaussmf; consequent constant|linear; defuzz wtaver|wtsum.');
    end

    lo = -4; hi = 0;
    c = linspace(lo, hi, N);
    d = (hi - lo) / (N - 1);

    fis = sugfis(Name="zadanie2", DefuzzificationMethod=defuzz);
    fis = addInput(fis, [lo hi], Name="x");
    fis = addOutput(fis, [0 4], Name="y");

    for k = 1:N
        name = "mf" + k;
        if shape == "trimf"
            fis = addMF(fis, "x", "trimf", [c(k)-d, c(k), c(k)+d], Name=name);
        else
            fis = addMF(fis, "x", "gaussmf", [d / 2.3548, c(k)], Name=name);
        end
        if consequent == "constant"
            fis = addMF(fis, "y", "constant", (c(k) + 2)^2, Name=name);
        else
            fis = addMF(fis, "y", "linear", [2*(c(k) + 2), 4 - c(k)^2], Name=name);
        end
    end

    k = (1:N)';
    fis = addRule(fis, [k k ones(N,1) ones(N,1)]);
end
