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
