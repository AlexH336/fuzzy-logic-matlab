function cp = refCP(M, ZB)
%REFCP Invented expert reference for the wash time [min].
%   cp = 20 + 100*(0.4*m + 0.6*z), m = (M-1)/7, z = (ZB-20)/80.
%   Vectorised; M and ZB must have compatible sizes.
    m = (M - 1) / 7;
    z = (ZB - 20) / 80;
    cp = 20 + 100 * (0.4 * m + 0.6 * z);
end
