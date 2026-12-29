"""python build/make_lace.py : data/textures/stockings_lace.png, one repeat of a lace band, drawn from formulas for this project. Red: how much yarn, green: 1 = cloth, 0 = outside the scalloped edge. Left and right edge fit together."""
from pathlib import Path

import cv2
import numpy as np

W, H = 1024, 1024; S = 2; w, h = W*S, H*S; X, Y = np.meshgrid((np.arange(w)+.5)/w, (np.arange(h)+.5)/h); A = np.zeros((h, w))          # Y: 0 upper edge, 1 lower edge of the band


def soft(d, e=.004): return np.clip(.5-d/e, 0, 1)
def add(m, k=1.):
    global A
    A = np.maximum(A, m*k)


def around(x0, y0):
    x = (X-x0+.5) % 1-.5; y = Y-y0; return np.hypot(x, y), np.arctan2(y, x), x, y


def line(p, t, k=1.):
    """A thread along points, also over the left and right edge."""
    for o in (-1, 0, 1):
        m = np.zeros((h, w), np.uint8); cv2.polylines(m, [np.round((np.asarray(p)+(o, 0))*(w, h)*16).astype(np.int32)], False, 255, max(1, int(t*w)), cv2.LINE_AA, 4); add(m/255., k)


def flower(x0, y0, r, n, turn=0., k=1.):
    d, a, _, _ = around(x0, y0); p = r*(.66+.34*np.cos(n*(a-turn))); veins = .5+.5*np.cos(n*6*(a-turn)); add(soft(d-p)*(.62+.38*(veins > .35)), k); add(soft(np.abs(d-p)-.004), 1.); m = soft(d-.23*r); globals().__setitem__('A', A*(1-m)); add(soft(np.abs(d-.23*r)-.004)); add(soft(d-.10*r))


def leaf(x0, y0, l, b, turn):
    _, _, x, y = around(x0, y0); c, s = np.cos(turn), np.sin(turn); u, v = (x*c+y*s)/l, -x*s+y*c; e = np.where((u > 0) & (u < 1), b*np.sin(np.pi*np.clip(u, 0, 1))**.8, -1.); add(soft(np.abs(v)-e)*(np.abs(v) > .0035)*.72); add(soft(np.abs(np.abs(v)-e)-.0035)*(e > 0))


# ground: fine net of six-sided meshes
q = 34; a, b = X*q, Y*q/np.sqrt(3)*1.0; g = np.full((h, w), 9.)
for ox, oy in ((0, 0), (.5, .5)):
    x, y = (a+ox) % 1-.5, (b*1.0+oy) % 1-.5; g = np.minimum(g, np.hypot(x, y*np.sqrt(3)))
add(np.clip((g-.40)/.10, 0, 1), .62)
# motives
t = np.linspace(0, 1, 160); edge = .115+.060*np.abs(np.cos(np.pi*2*t))**.8*-1; line(np.c_[t, .62+.045*np.sin(2*np.pi*t)], .010); line(np.c_[t, .66+.045*np.sin(2*np.pi*t)], .005)
flower(.25, .43, .150, 6, .3); flower(.75, .47, .115, 5, .1); flower(.50, .27, .070, 5, .5); flower(.0, .30, .062, 5, .9)
for x0, y0, l, b_, o in ((.25, .43, .27, .040, -.55), (.25, .43, .27, .040, np.pi+.45), (.75, .47, .22, .034, -.75), (.75, .47, .22, .034, np.pi+.75), (.50, .60, .16, .028, .55), (.0, .62, .16, .028, np.pi-.45), (.50, .27, .12, .022, -.2), (.0, .30, .12, .022, .25)):
    leaf(x0, y0, l, b_, o)
flower(.25, .43, .150, 6, .3); flower(.75, .47, .115, 5, .1)
# elastic lower edge: two solid ribs with a row of holes between
for y0, y1 in ((.80, .855), (.925, .985)):
    add(soft(np.abs(Y-(y0+y1)/2)-(y1-y0)/2))
add(((Y > .855) & (Y < .925))*(.35+.65*(np.abs(((X*22) % 1)-.5) > .27)))
# scalloped upper edge with small loops
top = .030+.070*(1-np.abs(np.sin(np.pi*4*X))**.75); inside = soft(top-Y); add(soft(np.abs(Y-top-.012)-.010)); add(soft(np.abs(Y-top-.040)-.004)); A = A*inside
im = np.zeros((h, w, 3)); im[..., 2] = A; im[..., 1] = inside; im[..., 0] = 0; im = cv2.resize(im, (W, H), interpolation=cv2.INTER_AREA); f = Path(__file__).resolve().parents[1]/'data/textures/stockings_lace.png'; cv2.imwrite(str(f), np.round(im*255).astype(np.uint8), [cv2.IMWRITE_PNG_COMPRESSION, 9]); print(f, f.stat().st_size)
