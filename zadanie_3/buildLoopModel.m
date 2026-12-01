function modelPath = buildLoopModel()
%BUILDLOOPMODEL Create and save zadanie_3/fuzzy_loop.slx (fuzzy PI-type loop).
%   r -> Sum(r-y) -> Ke -> SatE -> Mux(1) -> Fuzzy -> Ku -> Int -> u -> Plant -> y
%   e -> dFilt (s/(0.5s+1)) -> Kde -> SatDE -> Mux(2)
%   Workspace variables expected at simulation: fis, Ke, Kde, Ku (see runLoop).
%   Everything is logged by one To Workspace block (LogOut, variable
%   "logdata", columns [y u r eN deN]) so all signals share one time vector.
%   Also writes zadanie_3/out/model.png (white background, dark lines).
    here = fileparts(mfilename('fullpath'));
    mdl = 'fuzzy_loop';
    modelPath = fullfile(here, [mdl '.slx']);
    if bdIsLoaded(mdl), close_system(mdl, 0); end
    load_system('fuzblock');
    flc = find_system('fuzblock', 'SearchDepth', 1, 'MaskType', 'Fuzzy Inference System');
    flc = flc(contains(flc, 'Fuzzy Logic') & ~contains(flc, 'Ruleviewer'));
    assert(isscalar(flc), 'Fuzzy Logic Controller library block not found.');

    new_system(mdl);
    set_param(mdl, 'Solver', 'ode45', 'StopTime', '300', 'MaxStep', '0.1', ...
        'SaveTime', 'on', 'TimeSaveName', 'tout', 'SaveOutput', 'off', ...
        'SignalLogging', 'off', 'ReturnWorkspaceOutputs', 'on');

    % name, type/source, position [x y w h], params
    addb('r',     'simulink/Sources/Step',            [30 100 60 30],   {'Time','0','Before','0','After','1'});
    addb('Sum',   'simulink/Math Operations/Sum',     [130 105 30 30],  {'Inputs','|+-','IconShape','round'});
    addb('Ke',    'simulink/Math Operations/Gain',    [200 60 50 30],   {'Gain','Ke'});
    addb('dFilt', 'simulink/Continuous/Transfer Fcn', [200 160 80 40],  {'Numerator','[1 0]','Denominator','[0.5 1]'});
    addb('Kde',   'simulink/Math Operations/Gain',    [320 165 50 30],  {'Gain','Kde'});
    addb('SatE',  'simulink/Discontinuities/Saturation',[300 55 60 40], {'UpperLimit','1','LowerLimit','-1'});
    addb('SatDE', 'simulink/Discontinuities/Saturation',[410 160 60 40],{'UpperLimit','1','LowerLimit','-1'});
    addb('Mux',   'simulink/Signal Routing/Mux',      [520 90 8 80],    {'Inputs','2'});
    addb('Fuzzy', flc{1},                             [580 95 110 70],  {'FIS','fis', ...
        'OutOfRangeInputValueMessage','none','NoRuleFiredMessage','error'});
    addb('Ku',    'simulink/Math Operations/Gain',    [740 110 50 30],  {'Gain','Ku'});
    addb('Int',   'simulink/Continuous/Integrator',   [830 105 40 40],  {'InitialCondition','0'});
    addb('Plant', 'simulink/Continuous/Transfer Fcn', [920 105 90 40],  {'Numerator','2.3','Denominator','[37 1]'});
    addb('LogMux','simulink/Signal Routing/Mux',      [1000 260 8 120], {'Inputs','5'});
    addb('LogOut','simulink/Sinks/To Workspace',      [1060 300 70 40], {'VariableName','logdata', ...
        'SaveFormat','Array','SampleTime','-1'});

    % Loop wiring
    ln('r/1','Sum/1');   ln('Sum/1','Ke/1');   ln('Ke/1','SatE/1');
    ln('SatE/1','Mux/1');
    ln('Sum/1','dFilt/1'); ln('dFilt/1','Kde/1'); ln('Kde/1','SatDE/1');
    ln('SatDE/1','Mux/2');
    ln('Mux/1','Fuzzy/1'); ln('Fuzzy/1','Ku/1'); ln('Ku/1','Int/1');
    ln('Int/1','Plant/1');
    ln('Plant/1','Sum/2');
    % Logging: y u r eN deN (columns 1..5)
    ln('Plant/1','LogMux/1'); ln('Int/1','LogMux/2'); ln('r/1','LogMux/3');
    ln('SatE/1','LogMux/4');  ln('SatDE/1','LogMux/5'); ln('LogMux/1','LogOut/1');

    nameSignal('Plant/1','y'); nameSignal('Int/1','u'); nameSignal('r/1','r');
    nameSignal('SatE/1','eN'); nameSignal('SatDE/1','deN');

    % Readable, white, dark-lined diagram regardless of desktop theme
    set_param(mdl, 'ScreenColor', 'white');
    blks = find_system(mdl, 'SearchDepth', 1, 'Type', 'Block');
    for k = 1:numel(blks)
        set_param(blks{k}, 'ForegroundColor', 'black', 'BackgroundColor', 'white');
    end

    save_system(mdl, modelPath);

    outDir = fullfile(here, 'out');
    if ~exist(outDir, 'dir'), mkdir(outDir); end
    open_system(mdl);
    print(['-s' mdl], '-dpng', '-r150', fullfile(outDir, 'model.png'));
    close_system(mdl, 0);

    function addb(name, src, pos, params)
        p = [mdl '/' name];
        add_block(src, p, 'Position', [pos(1) pos(2) pos(1)+pos(3) pos(2)+pos(4)]);
        if ~isempty(params), set_param(p, params{:}); end
    end
    function ln(a, b)
        sa = split(a, '/'); sb = split(b, '/');
        add_line(mdl, [sa{1} '/' sa{2}], [sb{1} '/' sb{2}], 'autorouting', 'smart');
    end
    function nameSignal(portSpec, nm)
        sp = split(portSpec, '/');
        ph = get_param([mdl '/' sp{1}], 'PortHandles');
        set_param(ph.Outport(str2double(sp{2})), 'Name', nm);
    end
end
