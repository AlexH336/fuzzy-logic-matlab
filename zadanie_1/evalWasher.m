function r = evalWasher(fis)
%EVALWASHER Evaluate a washer FIS against refCP on the 5 x 5 nominal grid.
%   r.rmse, r.maxErr      error of the FIS output against refCP
%   r.monotone            output non-decreasing along M and along ZB (tol 1e-6)
%   r.noRuleCount         grid points where no rule fires above 1e-6
%   r.grid                table with variables M, ZB, cpRef, cpFis (25 rows)
    tol = 1e-6;
    [Mg, ZBg] = ndgrid(linspace(1, 8, 5), linspace(20, 100, 5));
    Mv = Mg(:); ZBv = ZBg(:);
    cpRef = refCP(Mv, ZBv);

    % The "no rules fired" warning is expected for sparse rule sets; the
    % firing strengths below are what the count is based on.
    ws = warning('off', 'fuzzy:general:warnEvalfis_NoRuleFired');
    restore = onCleanup(@() warning(ws));
    % evalfis returns firing strengths only for the last input row, so the grid
    % is evaluated point by point.
    n = numel(Mv);
    cpFis = zeros(n, 1);
    maxFiring = zeros(n, 1);
    for k = 1:n
        [cpFis(k), ~, ~, ~, firing] = evalfis(fis, [Mv(k) ZBv(k)]);
        maxFiring(k) = max(firing);
    end
    clear restore

    err = cpFis - cpRef;
    r.rmse = sqrt(mean(err.^2));
    r.maxErr = max(abs(err));
    Y = reshape(cpFis, 5, 5);            % dim 1 = M, dim 2 = ZB
    r.monotone = all(diff(Y, 1, 1) >= -tol, 'all') && all(diff(Y, 1, 2) >= -tol, 'all');
    r.noRuleCount = sum(maxFiring <= tol);
    r.grid = table(Mv, ZBv, cpRef, cpFis, 'VariableNames', {'M', 'ZB', 'cpRef', 'cpFis'});
end
