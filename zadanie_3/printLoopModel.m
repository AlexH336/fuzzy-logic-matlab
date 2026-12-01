function printLoopModel(mdl, pngPath)
%PRINTLOOPMODEL Print the open block diagram of model mdl to a PNG (150 dpi).
%   The model must be loaded; it is opened for printing and left open, so the
%   caller closes it. Shared by buildLoopModel and run_zadanie3.
    open_system(mdl);
    print(['-s' mdl], '-dpng', '-r150', pngPath);
end
