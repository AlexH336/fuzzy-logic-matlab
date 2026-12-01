function m = stepMetrics(t, y, r)
%STEPMETRICS Step-response metrics without Control System Toolbox.
%   m.overshootPct     max(0, max(y) - r) / r * 100
%   m.settlingTime     last time |y - r| > 0.02*|r|; 0 if never outside the
%                      band; NaN if still outside it at the final sample
%   m.steadyStateError abs(r - y(end))
%   m.peak             max(y)
    t = t(:); y = y(:);
    m.peak = max(y);
    m.overshootPct = max(0, m.peak - r) / abs(r) * 100;
    m.steadyStateError = abs(r - y(end));

    outside = abs(y - r) > 0.02 * abs(r);
    if outside(end)
        m.settlingTime = NaN;
    elseif ~any(outside)
        m.settlingTime = 0;
    else
        m.settlingTime = t(find(outside, 1, 'last'));
    end
end
