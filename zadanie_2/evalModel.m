function [rmse, maxErr, x, yHat, yTrue] = evalModel(fis)
%EVALMODEL Compare a Sugeno FIS with y = (x+2)^2 on 201 points of [-4, 0].
%   rmse and maxErr are the root-mean-square and maximum absolute error;
%   x, yHat, yTrue are 201 x 1 column vectors.
    x = linspace(-4, 0, 201)';
    yTrue = (x + 2).^2;
    yHat = evalfis(fis, x);
    err = yHat - yTrue;
    rmse = sqrt(mean(err.^2));
    maxErr = max(abs(err));
end
