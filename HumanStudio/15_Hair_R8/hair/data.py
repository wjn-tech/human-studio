"""Files of the hairstyles: from numbers in data/ to strands. NumPy only."""
import json
from pathlib import Path

import numpy as np

from .fill import curl, fill, lengths, smooth, unit

DATA = Path(__file__).resolve().parents[1]/'data'; NODES = 16
TITLES = dict(waves='Long soft waves', half='Half up, soft waves', sleek='Sleek and straight', layers='Layers, curtain fringe', fringe='Full fringe, side locks', beach='Shoulder length, tousled', bob='Bob', curls='Full curls', pixie='Short crop', ponytail='High ponytail', twins='Twin tails', bun='Low bun', braid='Side braid')
FINE = dict(waves=24, half=24, beach=24, curls=30, twins=22, ponytail=22, braid=44)                                # points of a ribbon in the window, others 14
_kept = {}


def roots():
    if 'roots' not in _kept:
        with np.load(DATA/'roots.npz') as z:
            r = {k: z[k] for k in z.files}
        r['share'] = r['share'].astype(np.float32); r['share'] /= r['share'].sum(1, keepdims=True); _kept['roots'] = r
    return _kept['roots']


def at(P, t):
    """Strands read at places t (n, m), in numbers of points."""
    i = np.minimum(t.astype(int), P.shape[1]-2); f = (t-i)[..., None]; r = np.arange(len(P))[:, None]; return P[r, i]*(1-f)+P[r, i+1]*f


class Style:
    def __init__(s, name):
        with np.load(DATA/f'{name}.npz') as z:
            q = {k: z[k] for k in z.files}
        s.name, s.spec = name, json.loads(str(q['spec'])); s.lead = q['lead']/65535.*(q['high']-q['low'])+q['low']; s.lock = q['lock'].astype(int); s.tied = q['tied'].astype(float); s.near = q['near'].astype(int); a = q['share']/255.; s.share = np.c_[a, np.maximum(1-a.sum(1), 0)]; s.guide = q['guide'].astype(int); s.far = q['far'].astype(float); s.by = q['by'].astype(int); s.much = q['much'].astype(float)

    def leading(s, length=1., volume=0., curls=0., curl_size=.06):
        """Leading strands with the wishes of the panel. length: share that stays, longer than 1 stretches the loose part, volume 0..1, curls: metres to each side."""
        P = s.lead; k = P.shape[1]; u = np.linspace(0, 1, k)[None]; t = np.minimum(u, s.tied[:, None]); c = max(length, s.spec.get('short', .15))
        if c < 1.:
            P = at(P, (t+(u-t)*c)*(k-1))
        elif c > 1.:                                                 # longer: the loose lower part is stretched downwards
            a = np.concatenate([np.zeros((len(P), 1)), np.cumsum(lengths(P), 1)], 1); m = smooth(-P[..., 1], -.06, .06)*(1 if s.spec.get('rope') is None else 0); d = np.diff(P, axis=1); P = np.concatenate([P[:, :1], P[:, :1]+np.cumsum(d*(1+(c-1)*1.6*m[:, 1:, None]*(u[:, 1:] > t[:, 1:])[..., None]), 1)], 1)
        if volume:                                                   # away from the middle of the head, most above the ears
            o = P-np.array([0, .10, .015]); a = np.concatenate([np.zeros((len(P), 1)), np.cumsum(lengths(P), 1)], 1); P = P+unit(o)*(.022*volume*smooth(a, .0, .05)*(.35+.65*smooth(P[..., 1], .0, .12))*np.where(s.tied[:, None] > 0, np.clip((s.tied[:, None]-u)/np.maximum(s.tied[:, None], 1e-9)*2.2, 0, 1), 1.))[..., None]
        if curls and not s.spec.get('rope'):
            P = at(P, np.linspace(0, k-1, 64)[None].repeat(len(P), 0)); P = curl(P, s.lock, curls, curl_size, begin=max(.12, float(s.tied.max())))
        return P

    def guides(s, P):
        """The guides for the movement out of these leading strands -> places (g, NODES, 3), distance to the skin, share up to the band."""
        Q = P[s.guide]
        for _ in range(14):                                          # the middle line of the waves: only it moves, the waves go along
            Q = np.concatenate([Q[:, :1], (Q[:, :-2]+2*Q[:, 1:-1]+Q[:, 2:])/4, Q[:, -1:]], 1)
        t = np.linspace(0, Q.shape[1]-1, NODES)[None].repeat(len(Q), 0); return at(Q, t), at(s.far[s.guide*0+np.arange(len(s.guide))][..., None], np.linspace(0, s.far.shape[1]-1, NODES)[None].repeat(len(Q), 0))[..., 0], s.tied[s.guide]

    def strands(s, P, count, points=None, seed=1):
        """A full head of hair: (count, points, 3) float32, numbers of the roots."""
        i = np.arange(min(count, len(s.near))); F = fill(P, roots()['root'][i], s.near[i], s.share[i], seed=seed, **s.spec['look'])
        if points and points != F.shape[1]:
            F = at(F, np.linspace(0, F.shape[1]-1, points)[None].repeat(len(F), 0)).astype(np.float32)
        return F, i


def style(name):
    if name not in _kept:
        for k in [k for k in _kept if k != 'roots'][:-2]:
            del _kept[k]
        _kept[name] = Style(name)
    return _kept[name]
