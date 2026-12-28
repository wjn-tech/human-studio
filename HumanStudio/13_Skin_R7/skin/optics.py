"""The colour of skin from what is in it: melanin (brown, upper layer) and blood (red, lower layer). NumPy only.

Light goes down through the thin upper layer, which holds the melanin, is scattered in the layer below, which holds the blood, and comes back up. Worked out per wavelength and turned into colour.
Sources of the formulas and constants, all published measurements:
  blood      S. Prahl, Tabulated molar extinction coefficient for hemoglobin in water, omlc.org/spectra/hemoglobin
  melanin, skin without colour, scattering   S. Jacques, omlc.org, as used by Donner and Jensen 2006 and Jimenez et al. 2010
  light that comes back   T. Farrell, M. Patterson, B. Wilson 1992, diffusion
  colour of a spectrum    C. Wyman, P.-P. Sloan, P. Shirley 2013, fit of the CIE 1931 curves"""
import numpy as np

W = np.arange(400., 701., 10.)                                     # nm
_OXY = np.array([266232, 466840, 480360, 246072, 102580, 62816, 44480, 33209.2, 26629.2, 23684.4, 20932.8, 20035.2, 24202.4, 39956.8, 53236, 43016, 32613.2, 44496, 50104, 14400.8, 3200, 1506, 942, 610, 442, 368, 319.6, 294, 277.6, 276, 290])
_HB = np.array([223296, 303956, 407560, 528600, 413280, 103292, 23388.8, 16156.4, 14550, 16684, 20862, 25773.6, 31589.6, 39036.4, 46592, 53412, 53788, 45072, 37020, 28324.4, 14677.2, 9443.6, 6509.6, 5148.8, 4345.2, 3750.12, 3226.56, 2795.12, 2407.92, 2051.96, 1794.28])
_D65 = np.array([82.75, 91.49, 93.43, 86.68, 104.86, 117.01, 117.81, 114.86, 115.92, 108.81, 109.35, 107.80, 104.79, 107.69, 104.41, 104.05, 100., 96.33, 95.79, 88.69, 90.01, 89.60, 87.70, 83.29, 83.70, 80.03, 80.21, 82.28, 78.28, 69.72, 71.61])
OXYGEN, EPIDERMIS = .75, .008                                      # share of blood with oxygen; thickness in cm
SIZE = (64, 32)                                                    # steps of melanin, steps of blood


def _g(x, m, a, b):
    s = np.where(x < m, a, b); return np.exp(-.5*((x-m)/s)**2)


_X = 1.056*_g(W, 599.8, 37.9, 31.0)+.362*_g(W, 442.0, 16.0, 26.7)-.065*_g(W, 501.1, 20.4, 26.2); _Y = .821*_g(W, 568.8, 46.9, 40.5)+.286*_g(W, 530.9, 16.3, 31.1); _Z = 1.217*_g(W, 437.0, 11.8, 36.0)+.681*_g(W, 459.0, 26.0, 13.8)
_TO_RGB = np.array([[3.2406, -1.5372, -.4986], [-.9689, 1.8758, .0415], [.0557, -.2040, 1.0570]])


def melanin(t):
    """Slider 0..1 to the share of melanosomes in the upper layer: 0.8 % is porcelain, 24 % very deep."""
    return .008*(30.**np.asarray(t, float))


def blood(t):
    """Slider 0..1 to the share of blood in the lower layer: 0 is pressed white, .35 calm skin, 1 a deep blush or lips."""
    return .0005+.11*np.asarray(t, float)**2.1


def spectrum(m, h, warm=0.):
    """Reflected share of light per wavelength. m, h: volume shares; warm: -1 rosy to 1 golden, more reddish yellow melanin and carotene."""
    m, h = np.asarray(m, float)[..., None], np.asarray(h, float)[..., None]
    base = .244+85.3*np.exp(-(W-154)/66.2); mel = 6.6e11*W**-3.33; pack = m/(m+.10); flat = mel[15]*(W/550.)**-1.35; mel = mel*(1-pack)+flat*pack;          # grains that lie close together take light of all colours more evenly
    red = 2.9e15*W**-4.75; hb = 2.303*150/64500*(OXYGEN*_OXY+(1-OXYGEN)*_HB)
    w = np.clip(warm, 0, 1); pig = m*((1-.35*w)*mel+.35*w*red*(6.6e11*550.**-3.33/red[15])*1.25); caro = np.maximum(.06+1.1*warm, 0)*2.2*np.exp(-.5*((W-470)/28.)**2)
    up = pig+(1-m)*base; low = h*hb+(1-h)*base*.30+caro; sc = 147.4*W**-.22+2.2e12*W**-4        # 1/cm
    a = sc/(low+sc); k = np.sqrt(3*(1-a)); A = (1+.493)/(1-.493); rd = a/2*(1+np.exp(-4/3*A*k))*np.exp(-k); rd = np.clip(rd*1.08, 0, .97)
    t = np.exp(-up*EPIDERMIS*1.75); return t*t*rd+.034*(1-t*t)*(W/550.)**-.35     # the last part: scattered back by the upper layer itself, it keeps deep skin from turning black and orange


def colour(m, h, warm=0.):
    """Linear sRGB of skin under daylight. The cool side is a choice of taste, not of physics: a little less yellow than the model gives, as fair rosy skin is painted."""
    r = spectrum(m, h, warm)*_D65; n = (_D65*_Y).sum(); xyz = np.stack([(r*_X).sum(-1), (r*_Y).sum(-1), (r*_Z).sum(-1)], -1)/n; c = np.maximum(-np.asarray(warm, float), 0); return np.clip(xyz@_TO_RGB.T*np.stack([1+.035*c, 1+.005*c, 1+.27*c], -1), 0, 1)


def table(warm=0.):
    """[blood, melanin, RGB]"""
    u = (np.arange(SIZE[0])+.5)/SIZE[0]; v = (np.arange(SIZE[1])+.5)/SIZE[1]; return colour(melanin(u)[None, :]*np.ones((SIZE[1], 1)), blood(v)[:, None]*np.ones((1, SIZE[0])), warm)


def lab(rgb):
    M = np.linalg.inv(_TO_RGB); x = np.asarray(rgb)@M.T/np.array([.95047, 1., 1.08883]); f = np.where(x > .008856, np.cbrt(np.maximum(x, 1e-9)), 7.787*x+16/116); return np.stack([116*f[..., 1]-16, 500*(f[..., 0]-f[..., 1]), 200*(f[..., 1]-f[..., 2])], -1)


def srgb(x):
    x = np.clip(x, 0, 1); return np.where(x <= .0031308, 12.92*x, 1.055*x**(1/2.4)-.055)
