function tests = test_zadanie3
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

function test_counts(t)
    for n = [3 5]
        fis = buildController(n, "trimf");
        verifyEqual(t, numel(fis.Inputs(1).MembershipFunctions), n);
        verifyEqual(t, numel(fis.Inputs(2).MembershipFunctions), n);
        verifyEqual(t, numel(fis.Outputs(1).MembershipFunctions), 5);
        verifyEqual(t, numel(fis.Rules), n^2);
    end
end

function test_zero_in_zero_out(t)
    for s = ["trimf" "gaussmf"]
        for n = [3 5]
            verifyEqual(t, evalfis(buildController(n, s), [0 0]), 0, AbsTol=1e-6);
        end
    end
end

function test_odd_symmetry_and_sign(t)
    fis = buildController(5, "trimf");
    a = evalfis(fis, [0.6 0.2]); b = evalfis(fis, [-0.6 -0.2]);
    verifyGreaterThan(t, a, 0);
    verifyEqual(t, a, -b, AbsTol=1e-3);
end

function test_monotone_in_e(t)
    fis = buildController(3, "gaussmf");
    y = evalfis(fis, [linspace(-1,1,21)' zeros(21,1)]);
    verifyTrue(t, all(diff(y) >= -1e-6));
end

function test_names(t)
    verifyEqual(t, string(buildController(3, "gaussmf").Name), "A_gauss");
    verifyEqual(t, string(buildController(5, "trimf").Name), "B_tri");
end

function test_bad_arg(t)
    verifyError(t, @() buildController(4, "trimf"), 'zadanie3:badArg');
    verifyError(t, @() buildController(3, "pimf"), 'zadanie3:badArg');
end

function test_first_order_no_overshoot(t)
    tt = (0:0.01:100)'; y = 1 - exp(-tt/10);
    m = stepMetrics(tt, y, 1);
    verifyEqual(t, m.overshootPct, 0);
    verifyEqual(t, m.settlingTime, -10*log(0.02), AbsTol=0.02);
end

function test_overshoot_value(t)
    tt = (0:0.01:60)'; y = 1 - exp(-0.2*tt).*cos(tt);
    m = stepMetrics(tt, y, 1);
    verifyEqual(t, m.overshootPct, (max(y)-1)*100, AbsTol=1e-9);
    verifyGreaterThan(t, m.overshootPct, 10);
end

function test_never_settles_nan(t)
    tt = (0:0.1:10)'; y = 0.5*ones(size(tt));
    verifyTrue(t, isnan(stepMetrics(tt, y, 1).settlingTime));
end

function test_loop_tracks_setpoint(t)
    g = struct('Ke',1,'Kde',20,'Ku',0.2);
    o = runLoop(buildController(5, "trimf"), g);
    m = stepMetrics(o.t, o.y, 1);
    verifyLessThan(t, m.steadyStateError, 0.01);
    verifyFalse(t, isnan(m.settlingTime));
end

function test_inputs_saturated(t)
    g = struct('Ke',1,'Kde',20,'Ku',0.2);
    o = runLoop(buildController(3, "trimf"), g);
    verifyLessThanOrEqual(t, max(abs(o.eN)), 1 + 1e-9);
    verifyLessThanOrEqual(t, max(abs(o.deN)), 1 + 1e-9);
    verifyLessThan(t, max(abs(diff(o.u))), 0.05);   % no jump in u
end

function test_plant_open_loop_gain(t)
    % zero controller gain: y stays at 0
    o = runLoop(buildController(3, "trimf"), struct('Ke',1,'Kde',20,'Ku',0));
    verifyEqual(t, max(abs(o.y)), 0, AbsTol=1e-9);
end

function test_all_controllers_meet_criteria(t)
    g = struct('Ke',1,'Kde',20,'Ku',0.2);
    for n = [3 5]
        for s = ["trimf" "gaussmf"]
            o = runLoop(buildController(n, s), g);
            m = stepMetrics(o.t, o.y, 1);
            msg = sprintf('%d %s', n, s);
            verifyLessThan(t, m.steadyStateError, 0.01, msg);
            verifyLessThan(t, m.overshootPct, 25, msg);
            verifyLessThan(t, m.settlingTime, 150, msg);   % NaN fails
            verifyEqual(t, numel(o.y), numel(o.t), msg);
            verifyEqual(t, numel(o.deN), numel(o.t), msg);
        end
    end
end
