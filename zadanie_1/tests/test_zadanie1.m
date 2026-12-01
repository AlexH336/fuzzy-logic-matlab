function tests = test_zadanie1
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

function test_ref(t)
    verifyEqual(t, refCP(1, 20), 20); verifyEqual(t, refCP(8, 100), 120);
    verifyEqual(t, refCP(4.5, 60), 70, AbsTol=1e-12);
end
function test_baseline_structure(t)
    fis = buildWasher(struct());
    verifyClass(t, fis, 'mamfis');
    verifyEqual(t, numel(fis.Rules), 9);
    verifyEqual(t, fis.Inputs(1).Range, [1 8]);
    verifyEqual(t, fis.Inputs(2).Range, [20 100]);
    verifyEqual(t, fis.Outputs(1).Range, [0 120]);
end
function test_rule_counts(t)
    verifyEqual(t, numel(buildWasher(struct('nMF',5)).Rules), 25);
    verifyEqual(t, numel(buildWasher(struct('rules',"reduced")).Rules), 5);
    verifyEqual(t, numel(buildWasher(struct('rules',"minimal")).Rules), 3);
end
function test_baseline_sensible(t)
    fis = buildWasher(struct());
    verifyLessThan(t, evalfis(fis, [1 20]), evalfis(fis, [8 100]));
    r = evalWasher(fis);
    verifyTrue(t, r.monotone);
    verifyEqual(t, r.noRuleCount, 0);
    verifySize(t, r.grid, [25 4]);
end
function test_wide_ranges(t)
    fis = buildWasher(struct('ranges',"wide"));
    verifyEqual(t, fis.Inputs(1).Range, [0 10]);
    verifyEqual(t, fis.Outputs(1).Range, [0 150]);
end
function test_no_rule_fired_counted(t)
    fis = buildWasher(struct());
    fis.Rules = fis.Rules(1);            % leave a single rule
    r = evalWasher(fis);
    verifyGreaterThan(t, r.noRuleCount, 0);
end
function test_bad_combo(t)
    verifyError(t, @() buildWasher(struct('nMF',5,'rules',"reduced")), 'zadanie1:badArg');
end
