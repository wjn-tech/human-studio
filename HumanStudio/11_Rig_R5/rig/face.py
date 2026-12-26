"""The moving face, NumPy only: movements by name, lids that close the gap that is there and rest on the eyeball, gaze.
This is the reference. `face_blend` builds the same as shape keys and geometry nodes, and the tests compare both.

Points 0..15552 are the head of R9, in the order of HS_Face. Everything is in the space of HS_Face (metres, Z up, front -Y, her left +X)."""
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parents[1]; HEAD = 15553; SIDES = ('Left', 'Right')
LOOK_SIDE, LOOK_UP, LOOK_DOWN = 28., 22., 28.                       # degrees of gaze at which the lid shapes are full
ROOM, SHUT = .0005, 1.07     # extra distance of a closing lid to the eyeball (m): its flat triangles must clear the round cornea. SHUT: closed lids overlap a little
_data = [None]


class Data:
    """Shapes {name: (points, 3)}, lid tables per side, names in the order of the panel."""

    def __init__(self, folder=HERE/'data'):
        with np.load(folder/'Face_Shapes_R5.npz', allow_pickle=False) as z:
            self.index = {str(n): (z[f'{n}.i'].astype(int), z[f'{n}.d'].astype(float)) for n in z['names']}
        with np.load(folder/'Face_Lids_R5.npz', allow_pickle=False) as z:
            self.lid = {k: z[k] for k in z.files}

    def add(self, v, name, a):
        i, d = self.index[name]; v[i] += a*d


def data():
    if _data[0] is None:
        _data[0] = Data()
    return _data[0]


CONTROLS = ('eyeBlinkLeft', 'eyeBlinkRight')                        # closed by the lid mechanism, not by a shape
HIDDEN = ('HS_bite',)                                               # always on


def names():
    """Every control a user can move, without the gaze shapes and the hidden one."""
    return [*CONTROLS, *(n for n in data().index if n not in HIDDEN and not n.startswith('eyeLook'))]


def both(e):
    """{'mouthSmile': .5} means both sides. Exact names win."""
    known = set(names()); o = {}
    for k, a in e.items():
        for n in ((k,) if k in known or k in ('side', 'up') else (k+'Left', k+'Right')):
            if n not in known and n not in ('side', 'up'):
                raise KeyError(k)
            o[n] = o.get(n, 0.)*(k not in known)+a if n not in e or n == k else o.get(n, 0.)
    return o


def look_shapes(side, up):
    """Strength of the lid shapes for a gaze in degrees (+ = her left, + = up)."""
    o = {}
    for n, g in zip(SIDES, (1, -1)):
        o['eyeLookOut'+n], o['eyeLookIn'+n] = max(side*g, 0)/LOOK_SIDE, max(-side*g, 0)/LOOK_SIDE; o['eyeLookUp'+n], o['eyeLookDown'+n] = max(up, 0)/LOOK_UP, max(-up, 0)/LOOK_DOWN
    return o


def turn(side, up):
    a, b = np.radians(side), np.radians(up); z = np.array([[np.cos(a), -np.sin(a), 0], [np.sin(a), np.cos(a), 0], [0, 0, 1]]); x = np.array([[1, 0, 0], [0, np.cos(b), np.sin(b)], [0, -np.sin(b), np.cos(b)]]); return z@x


def skin_radius(c, d, tri):
    """Distance from c along the unit vectors d to the outermost hit with the eyeball."""
    a = tri[:, 0]-c; u, w = tri[:, 1]-tri[:, 0], tri[:, 2]-tri[:, 0]; out = np.zeros(len(d)); q = np.cross(-a, u)
    for i in range(0, len(d), 300):
        D = d[i:i+300, None]; h = np.cross(D, w[None]); det = (u*h).sum(-1); det = np.where(np.abs(det) < 1e-18, 1e-18, det); s = (-a*h).sum(-1)/det; t = (D*q).sum(-1)/det; r = (w*q).sum(-1)/det
        out[i:i+300] = np.where((s >= -1e-6) & (t >= -1e-6) & (s+t <= 1+1e-6) & (r > 1e-5), r, 0).max(1)
    return out


def lids(v, blink=(0., 0.), side=0., up=0., contact=True):
    """Close the lids, turn the eyeballs, keep the lids on them. v: all head points."""
    L = data().lid; v = np.array(v, float); R = turn(side, up)
    for s in range(2):
        ball = L['ball'] == s+1; white = v[L['white'] == s+1]; c = (white.min(0)+white.max(0))/2; k = np.flatnonzero((L['side'] == s+1) & (L['weight'] > 0))
        if blink[s]:
            p = v.copy(); gap = lambda i: p[L['pa'][i]]*(1-L['pt'][i, None])+p[L['pb'][i]]*L['pt'][i, None]-p[i]
            v[k] += (gap(L['ma'][k])*(1-L['mt'][k, None])+gap(L['mb'][k])*L['mt'][k, None])*(SHUT*L['weight'][k]*blink[s])[:, None]
        v[ball] = (v[ball]-c)@R.T+c
        if contact:
            k = np.flatnonzero(L['side'] == s+1); d = v[k]-c; r = np.linalg.norm(d, axis=1); d /= r[:, None]; v[k] = c+d*np.maximum(r, skin_radius(c, d, v[L[f'outer{s+1}']])+L['clear'][k]+ROOM*L['weight'][k]*blink[s])[:, None]
    return v


def live(v, e=None, contact=True):
    """The face v (all points of HS_Face or only the head) with the values e; 'side' and 'up' are the gaze in degrees."""
    e = both(e or {}); side, up = e.pop('side', 0.), e.pop('up', 0.); v = np.array(v, float); D = data(); D.add(v, 'HS_bite', 1.)
    for k, a in {**e, **look_shapes(side, up)}.items():
        if a and k in D.index:
            D.add(v, k, a)
    v[:HEAD] = lids(v[:HEAD], (e.get('eyeBlinkLeft', 0.), e.get('eyeBlinkRight', 0.)), side, up, contact); return v
