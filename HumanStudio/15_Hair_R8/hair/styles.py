"""The hairstyles. Every function lays the leading strands of one style on the head H and returns a Style. Own designs."""
from dataclasses import dataclass, field

import numpy as np

from .grow import BACK, LEFT, UP, Parting, comb, cut, even, frames, gather, group, lengths, outside, soften, turn, wave
from .head import AXIS, smooth, unit


@dataclass
class Style:
    title: str
    lead: np.ndarray                                                                        # leading strands (n, POINTS, 3)
    zone: object                                                                            # zone(places) -> number, strands of different zones never mix
    look: dict = field(default_factory=dict)                                                # values for fill()
    ties: list = field(default_factory=list)                                                # bands: centre, axis, radius, thickness
    more: dict = field(default_factory=dict)                                                # spring: how firmly it keeps its shape, tied: share of the strand up to the band, short: how short it may be cut

    def locks(s, P): return group(P, 420, seed=21, side=s.zone(P[:, 0]))


def azimuth(p): return np.arctan2(p[:, 0], -(p[:, 1]-AXIS[1]))
def forehead(p, wide=.050, deep=-.040, low=1.655): return (p[:, 1] < deep) & (np.abs(p[:, 0]) < wide*np.clip((deep-p[:, 1])/(deep+.088), 0, 1.15)) & (p[:, 2] > low)
def cap(p): return smooth(p[:, 2], 1.60, 1.64)


def parted(H, root, normal, part, length, volume, sweep=.7, hold=.075, back=.06, layer=.028, inward=.26, stiff=.80, weight=1., more=None, cling=.55, free=None, forward=.0):
    """Loose hair falling to both sides of a parting. sweep: how far the front is combed back from the face, free: strands the parting does not move, forward: how much of the front half lies in front of the shoulders."""
    ahead = forward*smooth(-root[:, 1], -.030, .010)*smooth(np.abs(root[:, 0]), .0, .03); front = smooth(-root[:, 1], .015, .085)

    def aim(p, way, d):
        a, _ = part.away(p); on = cap(p)[:, None]; v = a*1.15*np.exp(-way/hold)*on+BACK*(front*sweep*np.exp(-way/back)-ahead*smooth(1.60-p[:, 2], 0, .06))[:, None]; v = v if free is None else np.where(free[:, None], 0, v)
        return v if more is None else v+more(p, way, d)
    return comb(H, root, normal, length, aim, volume, layer=layer, inward=inward, stiff=stiff, weight=weight, cling=cling)


def fall(root, base, layers, face=0., low=1.55, high=1.70):
    """Height of the ends: layers: metres that hair from the top is shorter, face: metres that hair beside the face is shorter."""
    return base+layers*smooth(root[:, 2], low, high)+face*smooth(-root[:, 1], .035, .085)


def leads(H, n=3600, seed=4): p, k, _, _, _ = H.roots(n, seed=seed); return p, k
def finish(P, fine, side, much=.6, begin=.2, count=900): g = group(P, count, seed=9, side=side); return gather(P, g, much, begin=begin), g


# ---- long and loose
def waves(H):
    p, k = leads(H); part = Parting(-.026, -.010, .035); z = part.side; side = z(p); vol = .003+.010*smooth(p[:, 2], 1.64, 1.70)*np.where(side > 0, 1.2, .75); P = parted(H, p, k, part, np.full(len(p), .70), vol, sweep=.80, layer=.022, inward=.20, forward=.30)
    big = group(P, 100, side=side); P = gather(P, big, .50, begin=.2); P = wave(P, big, .0205, .108, begin=.13, full=.34, order=.95, flat=.80, drift=.05, by_height=True, plane=True); P, fine = finish(P, 0, side, .62, .2, 760); P = wave(P, fine, .0028, .06, begin=.2, full=.6, order=0, flat=.8, seed=2)
    P = cut(P, fall(p, 1.235, .080, .050), soft=.013); P = turn(P, .018, .78); return Style('Long soft waves', outside(H, soften(P)), z, dict(gather=.6, loose=.0011, stray=.04, fly=.008), more=dict(spring=.8))


def sleek(H):
    p, k = leads(H); part = Parting(0., 0., .040); z = part.side; side = z(p); P = parted(H, p, k, part, np.full(len(p), .74), .0022+.0045*smooth(p[:, 2], 1.65, 1.70), sweep=.95, layer=.018, inward=.20, back=.09, forward=.22)
    big = group(P, 110, side=side); P = gather(P, big, .30, begin=.35); P, _ = finish(P, 0, side, .5, .3, 1100); P = cut(P, fall(p, 1.205, .015, .02), soft=.005); P = turn(P, .010, .82); return Style('Sleek and straight', outside(H, soften(P)), z, dict(gather=.45, loose=.0006, stray=.02, fly=.005, tail=.05), more=dict(spring=.2))


def layers(H):
    p, k = leads(H); part = Parting(0., .004, .035); fr = lambda q: forehead(q, .056, -.028); z = lambda q: part.side(q)*np.where(fr(q), 2, 1); side = part.side(p); f = fr(p); vol = np.where(f, .010, .005+.012*smooth(p[:, 2], 1.63, 1.70))
    more = lambda q, way, d: np.where(f[:, None], -BACK*1.15*np.exp(-(way/.032)**2)+LEFT*side[:, None]*(1.25*smooth(way, .012, .045)*np.exp(-(way/.088)**4))+BACK*(.55*smooth(way, .06, .09)*np.exp(-(way/.16)**4)), 0.)
    P = parted(H, p, k, part, np.where(f, .26, .62), vol, sweep=np.where(f, 0., .72), more=more, layer=.026, inward=.20, hold=np.where(f, .012, .075)[:, None]); lab = side+3*f; big = group(P, 130, side=lab); P = gather(P, big, .5, begin=.25); P = wave(P, big, .009, .19, begin=.35, full=.75, order=.95, flat=.7, by_height=True, plane=True); lay = smooth(p[:, 2], 1.60, 1.70)
    P = cut(P, np.where(f, 1.560+.030*(1-np.minimum(np.abs(p[:, 0])/.045, 1)), fall(p, 1.290, .115, .055)), soft=.012); P = turn(P, np.where(f, -.007, np.where(lay > .45, -.026, .020)), .60); P, _ = finish(P, 0, lab, .62, .2, 850); return Style('Layers with curtain fringe', outside(H, soften(P)), z, dict(gather=.58, loose=.0011, stray=.04, fly=.007), more=dict(spring=.6))


def fringe(H):
    p, k = leads(H, 4000); part = Parting(0., 0., .030); fr = lambda q: forehead(q, .125, -.018, 1.643); lock = lambda q: (~fr(q)) & (q[:, 1] < -.012) & (np.abs(q[:, 0]) > .040) & (q[:, 2] < 1.675); z = lambda q: np.where(fr(q), 5, part.side(q)*np.where(lock(q), 2, 1)); f, l = fr(p), lock(p); side = part.side(p)
    more = lambda q, way, d: np.where(f[:, None], (-BACK*1.2+LEFT*(p[:, 0]*7.0)[:, None])*np.exp(-(way/.060)**4), 0.)
    P = parted(H, p, k, part, np.where(f, .20, .74), np.where(f, .009, .003+.007*smooth(p[:, 2], 1.64, 1.70)), sweep=np.where(f | l, 0, .55), hold=np.where(f, .012, .075)[:, None], layer=.022, inward=.18, more=more, stiff=np.where(f, .70, .78)[:, None], free=f, cling=np.where(f, 1.4, .55), forward=.16); lab = z(p); big = group(P, 140, side=lab); P = gather(P, big, .30, begin=.3); P, _ = finish(P, 0, lab, .55, .3, 1000)
    P = cut(P, np.where(f, 1.6245-.55*np.maximum(np.abs(p[:, 0])-.030, 0), np.where(l, 1.508, 1.235)), soft=np.where(f, .0020, .004)); P = turn(P, np.where(f, .006, np.where(l, .006, .010)), .55); return Style('Full fringe with side locks', outside(H, soften(P)), z, dict(gather=.45, loose=.0006, stray=.018, fly=.004, tail=.04), more=dict(spring=.3))


def beach(H):
    p, k = leads(H); part = Parting(-.016, -.004, .030, .006); z = part.side; side = z(p); P = parted(H, p, k, part, np.full(len(p), .46), .004+.013*smooth(p[:, 2], 1.62, 1.70), sweep=.55, layer=.030, inward=.16)
    big = group(P, 170, side=side); P = gather(P, big, .66, begin=.15); P = wave(P, big, .0115, .082, begin=.14, full=.40, order=.45, flat=.85, drift=.22); P, fine = finish(P, 0, side, .7, .2, 820); P = wave(P, fine, .0035, .045, begin=.25, full=.6, order=0, flat=.9, seed=2)
    P = cut(P, fall(p, 1.405, .075, .020), soft=.014); return Style('Shoulder length, tousled', outside(H, soften(P, .8)), z, dict(gather=.66, loose=.0013, stray=.06, fly=.010), more=dict(spring=1.))


def bob(H):
    p, k = leads(H); part = Parting(.026, .012, .035); z = part.side; side = z(p); P = parted(H, p, k, part, np.full(len(p), .32), .004+.010*smooth(p[:, 2], 1.61, 1.69), sweep=.35, layer=.030, inward=.42, back=.045)
    big = group(P, 110, side=side); P = gather(P, big, .25, begin=.3); P, _ = finish(P, 0, side, .45, .3, 1000); fr = smooth(-p[:, 1], -.06, .08); P = turn(P, .026, .50); P = cut(P, 1.518-.026*fr, soft=.0018); return Style('Bob', outside(H, soften(P)), z, dict(gather=.40, loose=.0005, stray=.02, fly=.004, tail=.03), more=dict(spring=1.6))


def curls(H):
    p, k = leads(H, 4200); part = Parting(-.014, 0., .030, .006); z = part.side; side = z(p); top = smooth(p[:, 2], 1.58, 1.69); P = parted(H, p, k, part, np.full(len(p), .36), .008+.024*top, sweep=.45, layer=.085, inward=.02, stiff=.82)
    big = group(P, 520, side=side); P = gather(P, big, .90, begin=.05, end=.40); P = wave(P, big, .0085, .038, begin=.05, full=.25, order=0, flat=1., drift=.35); P = cut(P, fall(p, 1.420, .07, .02), soft=.014); return Style('Full curls', outside(H, P), z, dict(gather=.80, loose=.0010, stray=.07, fly=.010, tail=.12), more=dict(spring=2.5))


# ---- short
def pixie(H):
    p, k = leads(H, 4400); part = Parting(.034, .018, .030); z = part.side; side = z(p); a = np.abs(azimuth(p)); top = smooth(p[:, 2], 1.640, 1.695); fr = smooth(-p[:, 1], .020, .080); nape = smooth(1.61-p[:, 2], 0, .05)*smooth(a, 1.6, 2.4); long = side < 0; L = .024+.026*top+(.052*long+.022*~long)*fr*smooth(p[:, 2], 1.655, 1.685)-.005*nape; r = np.random.default_rng(3); g = group(np.repeat(p[:, None], 2, 1), 260, at=(0., 1.), pull=(1., 0.), side=side); yaw = r.normal(0, .30, g.max()+1)[g]

    def aim(q, way, d):
        w, _ = part.away(q); on = cap(q)[:, None]; v = w*np.where(long, 1.3, .8)[:, None]*on*np.exp(-way/.08)+BACK*np.where(long, fr*(.15-1.0*smooth(way, .0, .035)), .7*fr+.35*(1-top))[:, None]; return v+np.cross(v, UP)*yaw[:, None]
    P = comb(H, p, k, L, aim, .0020+.010*top, rise=.012, layer=.030, inward=.45, step=.003, stiff=.66, weight=1., cling=2.4); P = gather(P, g, .80, begin=.12); P = wave(P, g, .0028, .055, begin=.2, full=.9, order=.1); P, _ = finish(P, 0, side, .6, .3, 1300); P = even(P, r.uniform(.70, 1., g.max()+1)[g]*r.uniform(.88, 1., len(P))); return Style('Short crop', outside(H, P), z, dict(gather=.65, loose=.0007, stray=.04, fly=.004, tail=.25), more=dict(spring=6.))


# ---- tied up
def loose_front(H, q): a = np.abs(azimuth(q)); e = H.edge(q); return (a > .72) & (a < 1.02) & (e < .0062) & (q[:, 2] > 1.630)


def wisps(H, p, k, side, height=1.500, seed=3):
    """A few soft strands in front of the ears."""
    part = Parting(0., 0., .03); P = parted(H, p, k, part, np.full(len(p), .26), .007, sweep=.25, hold=.05, layer=.02, inward=.14, stiff=.80); g = group(P, 6, side=side); P = gather(P, g, .75, begin=.1); P = wave(P, g, .008, .075, begin=.25, full=.6, order=.6, flat=.8); r = np.random.default_rng(seed); return outside(H, soften(cut(P, height+r.uniform(-.02, .03, g.max()+1)[g], soft=.012)))


def tie_up(H, p, k, at, axis, ring, volume=.0035, layer=.020, stiff=.80, pull=2., weight=0., more=None):
    """Combs hair along the skin to a band. -> strands to the band, places in the band: angle and distance from its middle (0 to 1)"""
    at, axis = np.array(at, float), unit(np.array(axis, float)); far = np.linalg.norm(p-at, axis=1); L = far*1.6+.03

    def aim(q, way, d): return unit(at-q)*pull+(0 if more is None else more(q, way, d))
    P = comb(H, p, k, L, aim, volume, rise=.018, layer=layer, weight=weight, stiff=stiff, step=.004, inward=0.); d = np.linalg.norm(P-at, axis=2); u = unit(np.cross(axis, UP if abs(axis[2]) < .9 else BACK)); v = np.cross(axis, u); i = d.argmin(1); c = P[np.arange(len(P)), np.maximum(i-3, 0)]-at; c -= (c@axis)[:, None]*axis; ang = np.arctan2(c@v, c@u); order = np.empty(len(p)); order[np.argsort(far)] = np.arange(len(p))/len(p); rad = np.sqrt(order*.94+.03)
    end = at+ring*rad[:, None]*(np.cos(ang)[:, None]*u+np.sin(ang)[:, None]*v); near = (d < ring*2.2+.012*rad[:, None]); j = np.where(near.any(1), near.argmax(1), i); j = np.maximum(j, 1); A = even(P, j/(P.shape[1]-1)); w = np.linspace(0, 1, A.shape[1])[None, :, None]; gap = end[:, None]-A[:, -1:]; A = A+gap*smooth(w, .55, 1.); return A, ang, rad, u, v


def join(A, B, share=.4, points=32):
    """Two pieces of the same strands, one after the other. share: how many of the points the first piece gets."""
    n = int(points*share); C = np.concatenate([even(A, points=24), even(B, points=60)[:, 1:]], 1); a, b = lengths(A).sum(1), lengths(B).sum(1); t = np.concatenate([np.linspace(0, 1, n)[None]*(a/(a+b))[:, None], (a/(a+b))[:, None]+(b/(a+b))[:, None]*np.linspace(0, 1, points-n+1)[None, 1:]], 1); d = np.concatenate([np.zeros((len(C), 1)), np.cumsum(lengths(C), 1)], 1); d /= d[:, -1:]; return np.stack([np.stack([np.interp(t[j], d[j], C[j, :, m]) for m in range(3)], 1) for j in range(len(C))])


def tail(H, at, axis, ang, rad, u, v, ring, length, spread=.20, stiff=.86, weight=1., push=.030, seed=5):
    """The loose end behind a band: shoots out along its axis, then falls."""
    r = np.random.default_rng(seed); at, axis = np.array(at, float), unit(np.array(axis, float)); o = np.cos(ang)[:, None]*u+np.sin(ang)[:, None]*v; q = at+ring*rad[:, None]*o; way = unit(axis+o*(spread*rad*r.uniform(.8, 1.2, len(rad)))[:, None]); return comb(H, q, way, np.full(len(q), length), lambda p, w, d: way*2.2*np.exp(-w/push), -.004*np.ones(len(q)), layer=0., stiff=stiff, weight=weight, inward=0., clear=.004)


def along(spine, x, y, twist=0.):
    """Strands around a line. spine (m, 3). x, y: distance across and outward for every strand and point (n, m)."""
    t = unit(np.gradient(spine, axis=0)); o = spine-np.array([0, .02, spine[:, 2].mean()]); o[:, 2] *= .2; o = unit(o-(o*t).sum(1, keepdims=True)*t); a = np.cross(o, t); return spine[None]+x[..., None]*a[None]+y[..., None]*o[None]


def ponytail(H):
    p, k = leads(H, 4000); w = loose_front(H, p); z = lambda q: np.where(loose_front(H, q), np.where(q[:, 0] > 0, 2, 3), 1); out = np.zeros((len(p), 32, 3)); side = np.where(p[:, 0] > 0, 1, -1); out[w] = wisps(H, p[w], k[w], side[w]); m = ~w; at, axis, ring = (0., .088, 1.704), (0, .86, .52), .0125
    A, ang, rad, u, v = tie_up(H, p[m], k[m], at, axis, ring, .003+.003*smooth(p[m][:, 2], 1.66, 1.70)); B = tail(H, at, axis, ang, rad, u, v, ring, .58, spread=.33); big = group(B, 46, pull=(.3, 1., 1.)); B = gather(B, big, .45, begin=.2); B = wave(B, big, .011, .150, begin=.2, full=.5, order=.95, by_height=True, flat=.8, plane=True); g = group(B, 460, seed=9); B = gather(B, g, .6, begin=.15); B = cut(B, 1.300+.10*rad**3, soft=.02)
    out[m] = join(outside(H, soften(A)), outside(H, soften(B), .004)); return Style('High ponytail', out, z, dict(single=True, gather=.55, loose=.0006, stray=.02, fly=.004, begin=.3), [(at, axis, ring, .0042)], more=dict(spring=.6, tied=.40))


def half(H):
    p, k = leads(H, 4200); part = Parting(0., .004, .035); front = lambda q: (q[:, 1] < -.030+.010*np.sin(q[:, 2]*150)) & (q[:, 2] > 1.648) & ~loose_front(H, q); z = lambda q: np.where(loose_front(H, q), 3, np.where(front(q), 1, 2))*part.side(q); m = front(p); low = ~m; side = part.side(p); at, axis, ring = (0., .118, 1.640), (0, .55, -.80), .0085; out = np.zeros((len(p), 32, 3))
    P = parted(H, p[low], k[low], part, np.full(low.sum(), .62), .003+.006*smooth(p[low][:, 2], 1.64, 1.70), sweep=.75, layer=.018, inward=.18, forward=.30); lab = z(p[low]); big = group(P, 90, side=lab); P = gather(P, big, .5, begin=.2); P = wave(P, big, .0195, .108, begin=.16, full=.40, order=.95, flat=.80, drift=.05, by_height=True, plane=True); P = cut(P, fall(p[low], 1.255, .07, .05), soft=.013); P = turn(P, .016, .78); P, _ = finish(P, 0, lab, .62, .2, 640); out[low] = outside(H, soften(P))
    side_ = side[m]; A, ang, rad, u, v = tie_up(H, p[m], k[m], at, axis, ring, .0155+.004*smooth(p[m][:, 2], 1.66, 1.70), pull=1.6, more=lambda q, way, d: LEFT*side_[:, None]*(1.9*np.exp(-(way/.055)**2))-UP*(.55*np.exp(-(way/.085)**2))); g = group(A, 5, side=side_, at=(0., .2), pull=(1., .4)); A = gather(A, g, .55, begin=.25, end=.75); B = tail(H, at, axis, ang, rad, u, v, ring, .40, spread=.75, push=.012, weight=1.3); big = group(B, 26, pull=(.3, 1., 1.)); B = gather(B, big, .45, begin=.2); B = wave(B, big, .0175, .108, begin=.12, full=.40, order=.95, by_height=True, flat=.8, plane=True); g = group(B, 240, seed=9); B = gather(B, g, .6, begin=.15); B = cut(B, 1.320+.08*rad**3, soft=.02)
    out[m] = join(outside(H, soften(A), .004), outside(H, soften(B), .016)); return Style('Half up, soft waves', out, z, dict(gather=.58, loose=.0009, stray=.03, fly=.006, begin=.2), [(at, axis, ring, .0034)], more=dict(spring=.8, tied=.40))


def twins(H):
    p, k = leads(H, 4400); part = Parting(0., 0., .11); fr = lambda q: forehead(q, .125, -.020, 1.645); z = lambda q: np.where(fr(q), 5, part.side(q)*np.where(loose_front(H, q), 2, 1)); f = fr(p); w = loose_front(H, p) & ~f; side = part.side(p); out = np.zeros((len(p), 32, 3)); ties = []
    m = np.flatnonzero(f); more = lambda q, way, d: (-BACK*1.2+LEFT*(p[m, 0]*7.0)[:, None])*np.exp(-(way/.060)**4); F = comb(H, p[m], k[m], np.full(len(m), .20), more, .008, layer=.022, inward=.2, stiff=.70, cling=1.4); g = group(F, 30); F = gather(F, g, .60, begin=.25); F = cut(F, 1.6225-.7*np.maximum(np.abs(p[m, 0])-.030, 0)+.006*np.random.default_rng(1).uniform(-1, 1, g.max()+1)[g], soft=.0025); out[m] = outside(H, soften(F)); out[w] = wisps(H, p[w], k[w], side[w], 1.525)
    for s_ in (1, -1):
        m = np.flatnonzero((side == s_) & ~f & ~w); at, axis, ring = (s_*.071, .045, 1.690), (s_*.92, .22, .25), .0115; A, ang, rad, u, v = tie_up(H, p[m], k[m], at, axis, ring); B = tail(H, at, axis, ang, rad, u, v, ring, .60, spread=.44, push=.022); big = group(B, 30, pull=(.3, 1., 1.)); B = gather(B, big, .45, begin=.2); B = wave(B, big, .013, .150, begin=.2, full=.45, order=.95, by_height=True, flat=.8, plane=True); g = group(B, 260, seed=9); B = gather(B, g, .6, begin=.15); B = cut(B, 1.260+.10*rad**3, soft=.02); out[m] = join(outside(H, soften(A)), outside(H, soften(B), .004)); ties.append((at, axis, ring, .0050))
    return Style('Twin tails', out, z, dict(single=True, gather=.55, loose=.0006, stray=.02, fly=.004, begin=.3), ties, more=dict(spring=.6, tied=.40))


def bun(H):
    p, k = leads(H, 4000); w = loose_front(H, p); part = Parting(-.012, -.004, .010); z = lambda q: np.where(loose_front(H, q), part.side(q)*2, part.side(q)); side = part.side(p); out = np.zeros((len(p), 32, 3)); out[w] = wisps(H, p[w], k[w], side[w], 1.490); m = ~w; at, axis, ring = (0., .092, 1.596), (0, .97, .10), .012; q = p[m]; front = smooth(-q[:, 1], -.02, .08)
    away = lambda x, way: part.away(x)[0]*(1.5*np.exp(-way/.05)*cap(x))[:, None]; at_ = np.array(at); far = np.linalg.norm(q-at_, axis=1); A, ang, rad, u, v = tie_up(H, q, k[m], at, axis, ring, .004+.009*smooth(q[:, 2], 1.655, 1.70), layer=.030, pull=1.6, weight=.28*front)
    n = 72; t = np.linspace(0, 1, n); th = 2*np.pi*2.05*t; R = .0135+.0275*smooth(t, 0, .55)-.004*smooth(t, .85, 1); c = at_+unit(np.array(axis))*.010; rise = .017*(1-smooth(t, .05, .55))+.002; spine = c+(R*np.cos(th))[:, None]*u+(R*np.sin(th))[:, None]*v+rise[:, None]*unit(np.array(axis)); r = np.random.default_rng(2); tw = 2*np.pi*3.2*t; rope = .0142*(.72+.28*smooth(t, 0, .15))*(1-.45*smooth(t, .82, 1)); s_ = unit(np.gradient(spine, axis=0)); ax = unit(np.array(axis)); e1 = unit(ax-(s_@ax)[:, None]*s_); e2 = np.cross(s_, e1); g = ang[:, None]+tw[None]; rho = rad[:, None]*rope[None]*(1+.10*r.normal(size=(len(q), 1))); B = spine[None]+(rho*np.cos(g))[..., None]*e1[None]+(rho*np.sin(g))[..., None]*e2[None]
    B = even(B, r.uniform(.80, 1., len(q)), 60); out[m] = join(outside(H, soften(A)), outside(H, B, .002), .34); return Style('Low bun', out, z, dict(single=True, gather=.55, loose=.0008, stray=.03, fly=.005, begin=.2, tail=.02), more=dict(spring=9., tied=1., short=1.))


def braid(H):
    p, k = leads(H, 4000); w = loose_front(H, p); part = Parting(-.022, -.006, .030); z = lambda q: np.where(loose_front(H, q), part.side(q)*2, part.side(q)); side = part.side(p); out = np.zeros((len(p), 32, 3)); out[w] = wisps(H, p[w], k[w], side[w], 1.500); m = ~w; q = p[m]; front = smooth(-q[:, 1], -.02, .08); at, axis, ring = (.030, .078, 1.556), (.75, .05, -.65), .015; A, ang, rad, u, v = tie_up(H, q, k[m], at, axis, ring, .004+.010*smooth(q[:, 2], 1.655, 1.70), layer=.032, pull=1.6, weight=.28*front)
    from scipy.interpolate import CubicSpline
    X = np.array([at, (.052, .060, 1.535), (.076, .020, 1.512), (.090, -.030, 1.485), (.092, -.072, 1.445), (.088, -.100, 1.390), (.085, -.112, 1.320), (.083, -.114, 1.250), (.082, -.112, 1.185)]); d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(X, axis=0), axis=1))]; n = 110; s_ = np.linspace(0, d[-1], n); spine = CubicSpline(d, X)(s_)
    for _ in range(30):
        h, g = H.far(spine); spine = spine+g*np.maximum(.0165-h, 0)[:, None]; spine[1:-1] = .5*spine[1:-1]+.25*(spine[2:]+spine[:-2])
    L = d[-1]; t = s_/L; size = 1-.42*t; ph = 2*np.pi*s_/.066; loose_end = smooth(t, .875, .90); rope = .0108*size; j = np.argsort(np.argsort(ang))*3//len(q); r = np.random.default_rng(2); own = r.uniform(0, 2*np.pi, len(q)); a = ph[None]+(2*np.pi*j/3)[:, None]; W, D = .0150*size, .0080*size; x = W*np.sin(a); y = D*np.sin(2*a); rho = np.sqrt(r.random(len(q)))[:, None]*rope[None]; g = own[:, None]+.6*a; on = smooth(t, .0, .06)[None]; x = x*on*(1-loose_end)+rho*np.cos(g)*(1-.25*loose_end)*1.12; y = y*on*(1-loose_end)+rho*np.sin(g)*(1-.25*loose_end)*.86; neck = 1-.62*np.exp(-((t-.888)/.012)**2); B = along(spine, x*neck, y*neck)
    B = even(B, r.uniform(.955, 1., len(q)), 100); i = np.argmin(np.abs(t-.888)); ta = unit(np.gradient(spine, axis=0))[i]; out = np.concatenate([out, np.zeros((len(out), 16, 3))], 1); o2 = out.copy(); o2[w] = even(out[w][:, :32], points=48); o2[m] = join(outside(H, soften(A)), outside(H, B, .002), .22, 48); return Style('Side braid', o2, z, dict(single=True, gather=.5, loose=.0007, stray=.03, fly=.005, begin=.2, tail=.02), [(tuple(spine[i]), tuple(ta), .0052, .0030)], more=dict(spring=.3, tied=.22, short=1., rope=True))


STYLES = dict(waves=waves, half=half, sleek=sleek, layers=layers, fringe=fringe, beach=beach, bob=bob, curls=curls, pixie=pixie, ponytail=ponytail, twins=twins, bun=bun, braid=braid)
