function tests = test_zadanie2
    tests = functiontests(localfunctions);
end

function setupOnce(t)
    here = fileparts(mfilename('fullpath'));
    t.TestData.dir = fullfile(here, '..');
    addpath(t.TestData.dir);
end

function teardownOnce(t)
    rmpath(t.TestData.dir);
end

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
