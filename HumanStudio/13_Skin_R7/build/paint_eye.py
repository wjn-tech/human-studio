"""Iris and white of the eye, painted by rule: fibres, the frill around the pupil, dark ring, veins. Texture space of the eyeball: middle .5, edge of the iris .198.   python build/paint_eye.py"""
from pathlib import Path

import cv2
import numpy as np
from scipy.ndimage import gaussian_filter, gaussian_filter1d, map_coordinates

OUT = Path(__file__).resolve().parents[1]/'data'; S, R, PUPIL = 1024, .198, .066; rng = np.random.default_rng(5)
ease = lambda x: np.clip(x, 0, 1)**2*(3-2*np.clip(x, 0, 1))
Y, X = np.mgrid[0:S, 0:S]; u, v = (X+.5)/S-.5, .5-(Y+.5)/S; r = np.hypot(u, v); a = (np.arctan2(v, u)/(2*np.pi)) % 1; t = np.clip((r-PUPIL)/(R-PUPIL), 0, 1)


def ring(n, soft, k):
    """Noise around the circle that closes."""
    x = gaussian_filter1d(np.random.default_rng(k).normal(size=n), soft, mode='wrap'); return x/x.std()


wob = map_coordinates(ring(256, 5, 1), [((a*256+t*9) % 256)], order=1, mode='grid-wrap')*.0035; A = (a+wob*t) % 1
f = np.zeros((S, S))
for n, s, w, k in ((900, 1.2, .16, 2), (420, 1.6, .20, 3), (150, 2., .16, 4)):
    f += w*map_coordinates(ring(n, s, k), [(A*n) % n], order=1, mode='grid-wrap')
fr = .30+.045*map_coordinates(ring(90, 1.6, 6), [(a*90) % 90], order=1, mode='grid-wrap'); frill = np.exp(-((t-fr)/.055)**2)          # the frill
light = .62+f*(.35+.65*ease(t*2.2))*.75+.20*frill-.22*np.exp(-((t-.13)/.10)**2)+.16*np.exp(-((t-.68)/.20)**2); light *= 1+.30*ease((-v/R+.15)/1.1)*ease((1-t)*4)-.22*ease((v/R-.25)/.7)      # light falls through from above and collects below, the lid shades the top
for k in range(16):                                                 # a few small hollows between the fibres
    b, q = rng.random(), rng.uniform(.38, .8); d = np.hypot(((a-b+.5) % 1-.5)*2*np.pi*(R*q+PUPIL)/.0065, (t-q)/.055); light -= .16*np.exp(-d*d)
inner = ease((fr+.13-t)/.22)*.9+.12*np.clip(f, 0, 1)*(t < .6); limb = ease((t-.80)/.17); pupil = 1-ease((r-PUPIL+.002)/.004)
light = np.where(r < R, light, .5); im = np.stack([np.clip(light, 0, 1)*(1-pupil), np.clip(inner, 0, 1)*(1-pupil), np.maximum(limb, pupil)], -1)
im = np.where((r < R+.02)[..., None], im, [0., 0., 1.]); cv2.imwrite(str(OUT/'Eye_Iris.png'), (np.clip(gaussian_filter(im, (.6, .6, 0)), 0, 1)[..., ::-1]*255+rng.random((S, S, 3))).clip(0, 255).astype(np.uint8), [cv2.IMWRITE_PNG_COMPRESSION, 9])

# white: warm, a little pink towards the corners, a soft grey edge at the iris
d = np.clip((r-R)/(.5-R), 0, 1); white = np.array([.80, .765, .735])[None, None]*(1-.10*d[..., None]*np.array([.2, 1., 1.])); corner = ease((np.abs(u)-.26)/.24)[..., None]; white = white*(1-corner*.30*np.array([.05, .75, .80])); white *= 1-.30*np.exp(-((r-R)/.018)**2)[..., None]
veins = np.zeros((S, S), np.float32)
def grow(p, way, w, n):
    for _ in range(n):
        way += rng.normal(0, .17); q = p+np.array([np.cos(way), np.sin(way)])*.008; cv2.line(veins, tuple(((np.array([p[0]+.5, .5-p[1]])*S)*16).astype(int)), tuple(((np.array([q[0]+.5, .5-q[1]])*S)*16).astype(int)), float(min(w, 1.)), max(1, int(round(w*1.6))), cv2.LINE_AA, 4); p = q; w *= .965
        if rng.random() < .11 and w > .25:
            grow(p.copy(), way+rng.choice([-1, 1])*rng.uniform(.4, .8), w*.7, n//2)
        if np.hypot(*p) < R+.045:
            return
for k in range(34):
    s = rng.choice([-1, 1]); th = rng.normal(0, .75); p = np.array([s*np.cos(th), np.sin(th)])*.49; grow(p, np.arctan2(-p[1], -p[0])+rng.normal(0, .3), rng.uniform(.35, 1.), 40)
veins = gaussian_filter(veins, .8)*.75+gaussian_filter(veins, 5)*.6; srgb = lambda x: np.where(x <= .0031308, 12.92*x, 1.055*np.maximum(x, 1e-6)**(1/2.4)-.055)
cv2.imwrite(str(OUT/'Eye_White.png'), (np.dstack([srgb(np.clip(white, 0, 1))[..., ::-1], np.clip(veins, 0, 1)])*255+rng.random((S, S, 4))).clip(0, 255).astype(np.uint8), [cv2.IMWRITE_PNG_COMPRESSION, 9]); print('eye painted')
