function out = runLoop(fis, gains)
%RUNLOOP Simulate fuzzy_loop.slx for 300 s and return the logged signals.
%   out = runLoop(fis, gains), gains struct with fields Ke, Kde, Ku.
%   Returns column vectors t, y, u, r, eN, deN on one common time vector.
%
%   Shared gains for all four controllers (final): Ke = 1, Kde = 20, Ku = 0.2
%   (tuned from the starting 0.08: A_gauss settled in 155.7 s > 150 s; with
%   Ku = 0.2 all four controllers settle in <= 76 s with overshoot <= 1 %)
%
%   Independent of the base workspace and current directory: the model is
%   located next to this file, built if missing, and fis/gains are passed
%   through Simulink.SimulationInput.
    here = fileparts(mfilename('fullpath'));
    slx = fullfile(here, 'fuzzy_loop.slx');
    if ~isfile(slx), buildLoopModel(); end
    mdl = 'fuzzy_loop';
    wasLoaded = bdIsLoaded(mdl);
    load_system(slx);
    cleanup = onCleanup(@() closeIfOpened(mdl, wasLoaded));

    in = Simulink.SimulationInput(mdl);
    in = in.setVariable('fis', fis);
    in = in.setVariable('Ke', gains.Ke);
    in = in.setVariable('Kde', gains.Kde);
    in = in.setVariable('Ku', gains.Ku);
    in = in.setModelParameter('StopTime', '300');
    so = sim(in);

    d = so.get('logdata');
    out.t = so.get('tout'); out.t = out.t(:);
    out.y = d(:,1); out.u = d(:,2); out.r = d(:,3);
    out.eN = d(:,4); out.deN = d(:,5);
end

function closeIfOpened(mdl, wasLoaded)
    if ~wasLoaded && bdIsLoaded(mdl), close_system(mdl, 0); end
end
