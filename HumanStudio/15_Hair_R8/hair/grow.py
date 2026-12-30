"""Hair from a recipe: 3,000 to 4,000 leading strands are laid over the head by comb direction, gravity and the hair below them, gathered into locks, waved or curled and cut. Everything is own work, no foreign hair model or data.

A strand set is an array (strands, POINTS, 3), points evenly spread from root to tip."""
import numpy as np
from scipy.cluster.vq import kmeans2
from scipy.ndimage import gaussian_filter1d
from scipy.spatial import cKDTree

from .head import AXIS, smooth, unit

POINTS = 32
UP, BACK, LEFT = np.array([0, 0, 1.]), np.array([0, 1., 0]), np.array([1., 0, 0])


def lengths(P): return np.linalg.norm(np.diff(P, axis=1), axis=2)


def even(P, keep=None, points=POINTS):
    """Points evenly spread along every strand. keep: what share of its length stays, 0 to 1."""
    d = np.concatenate([np.zeros((len(P), 1)), np.cumsum(lengths(P), 1)], 1); k = np.ones(len(P)) if keep is None else keep; u = np.linspace(0, 1, points)[None]*(d[:, -1]*k)[:, None]; i = np.zeros(u.shape, int)
    for j in range(1, P.shape[1]-1):
        i += u >= d[:, j:j+1]
    r = np.arange(len(P))[:, None]; a, b = d[r, i], d[r, i+1]; w = np.clip((u-a)/np.maximum(b-a, 1e-9), 0, 1)[..., None]; return P[r, i]*(1-w)+P[r, i+1]*w


def frames(P):
    """Direction, side (level where possible) and the third axis at every point."""
    t = unit(np.gradient(P, axis=1)); out = P-np.array([0, AXIS[1]+.0, 1.60]); out[..., 2] *= .25; o = unit(out-(out*t).sum(2, keepdims=True)*t); o = unit(np.stack([gaussian_filter1d(o[..., k], 2.5, axis=1, mode='nearest') for k in range(3)], 2)); o = unit(o-(o*t).sum(2, keepdims=True)*t); return t, np.cross(o, t), o


class Parting:
    """A line over the top of the head, from the hairline to the crown. Hair falls away from it to both sides."""
    def __init__(s, front=0., crown=0., end=.035, bend=0.): y = np.linspace(-.100, end, 60); w = (y-y[0])/(y[-1]-y[0]); s.line = np.c_[front+(crown-front)*w+bend*np.sin(np.pi*w), y]; s.k = cKDTree(s.line); s.end = end

    def away(s, p):
        d, i = s.k.query(p[:, :2]); q = p[:, :2]-s.line[i]; return np.c_[unit(q+1e-6), np.zeros(len(p))], d

    def side(s, p): return np.where(p[:, 0] > np.interp(p[:, 1], s.line[:, 1], s.line[:, 0]), 1, -1)


def comb(H, root, normal, length, aim, volume, rise=.022, stiff=.80, step=.006, layer=.05, inward=.10, clear=.0015, cling=.55, weight=1.):
    """Lays strands one short step after the other. aim(p, way, d): where the comb pulls (any vector, way: metres since the root), volume: metres above the skin, layer: hair from further away lies higher, by this share of the way, weight: pull of gravity, cling: how strongly hair that stands off comes back to the head."""
    n = int(np.ceil(length.max()/step)); p = root+normal*.0002; h0, _ = H.far(p); d = unit(normal*.9+unit(aim(p, 0., normal))); P = [p]; way = np.zeros(len(p))
    for i in range(n):
        h, g = H.far(p); a = aim(p, i*step, d); near = smooth(-h, -.05, -.004)[:, None]; top = smooth(p[:, 2], 1.555, 1.60); down = -UP*np.reshape(weight, (-1, 1))*(1-.35*near*smooth(p[:, 2], 1.66, 1.71)[:, None]); core = np.c_[-p[:, 0], -(p[:, 1]-.03), 0*h]; core = core/np.maximum(np.linalg.norm(core, axis=1, keepdims=True), .04); down = down+core*inward*(1-top[:, None])
        t = a+down; t -= g*np.minimum((t*g).sum(1), 0)[:, None]*near; t = unit(t); s_ = i*step; want = volume*(1-np.exp(-s_/rise))*(top if np.ndim(volume) else top)+way*layer*top+clear; lift = np.minimum(np.maximum((want-h)/.012, -cling), 1.1)*near[:, 0]*np.where(want > h, 1, top); t = unit(t+g*lift[:, None]); k = stiff if s_ > .02 else np.minimum(stiff, .55); d = unit(d*k+t*(1-k)); p = p+d*step; h, g = H.far(p); push = np.maximum(clear-h, 0); p = p+g*push[:, None]; d = unit(P[-1]*-1+p) if i else d; way = way+step*near[:, 0]; P.append(p)
    P = np.stack(P, 1); return even(P, np.clip(length/(n*step), .02, 1))


def turn(P, much, begin=.7, centre=(0, .02)):
    """Bends the ends towards the neck (much > 0) or away from it. much: metres at the tip, one number or one for every strand."""
    u = np.linspace(0, 1, P.shape[1])[None, :, None]; c = np.array([centre[0], centre[1]]); o = P[..., :2]-c; o = o/np.maximum(np.linalg.norm(o, axis=2, keepdims=True), .02); w = np.clip((u-begin)/(1-begin), 0, 1)**2; m = np.broadcast_to(np.reshape(much, (-1, 1, 1))*w, P.shape[:2]+(1,)); return P-np.concatenate([o*m, -.35*np.abs(m)*w], 2)


def group(P, count, seed=3, at=(.0, .45, .85), pull=(1.6, 1., .8), side=None):
    """Locks: strands that start near each other and run alike. -> number of the lock for every strand"""
    k = [int(q*(P.shape[1]-1)) for q in at]; f = np.concatenate([P[:, j]*w for j, w in zip(k, pull)], 1)
    if side is not None:
        f = np.c_[f, side*.5]
    c, l = kmeans2(f, count, minit='++', seed=seed, iter=12); _, l = np.unique(l, return_inverse=True); return l


def middle(P, lock):
    n = np.bincount(lock); C = np.zeros((len(n),)+P.shape[1:]); np.add.at(C, lock, P); return C/n[:, None, None]


def gather(P, lock, much, begin=.12, end=1., twist=0., seed=5):
    """Pulls every strand towards the middle of its lock, from nothing at `begin` to `much` at the tip."""
    C = middle(P, lock); u = np.linspace(0, 1, P.shape[1])[None, :, None]; w = much[lock][:, None, None] if np.ndim(much) else much; w = w*smooth(u, begin, end); D = P-C[lock]; D = D-D[:, :1]*0
    if twist:
        t, a, b = frames(C); g = twist*2*np.pi*u[..., 0]*lengths(C).sum(1)[lock][:, None]; x, y, z = ((D*q[lock]).sum(2) for q in (a, b, t)); D = (a[lock]*(x*np.cos(g)-y*np.sin(g))[..., None]+b[lock]*(x*np.sin(g)+y*np.cos(g))[..., None]+t[lock]*z[..., None])
    return C[lock]+D*(1-w)


def wave(P, lock, size, long, begin=.25, full=.6, flat=.45, seed=7, order=.8, phase=0., drift=.15, by_height=False, plane=False):
    """Waves (flat below 1) or curls (flat 1) for whole locks. size, long: metres. begin, full: where along the strand they start and are complete. order 1: neighbours swing together. plane: S-waves instead of a spiral."""
    C = middle(P, lock); t, a, b = frames(C); r = np.random.default_rng(seed); n = len(C); L = lengths(C).sum(1); s = np.concatenate([np.zeros((n, 1)), np.cumsum(lengths(C), 1)], 1); u = np.linspace(0, 1, P.shape[1])[None]; long = long*(1+drift*r.uniform(-1, 1, n))
    x = C[:, 0]; own = r.uniform(0, 2*np.pi, n); round_ = np.arctan2(x[:, 0], -(x[:, 1]-AXIS[1])); g = (2*np.pi*(1.715-C[..., 2])/long[:, None] if by_height else 2*np.pi*s/long[:, None])+phase+order*np.sin(round_*3+1.)[:, None]*.9+(1-order)*own[:, None]; amp = size*(1+.25*r.uniform(-1, 1, n))[:, None]*smooth(u, begin, full)*smooth(L, .03, .10)[:, None]
    hand = np.where(x[:, 0] > 0, 1., -1.)[:, None] if order > .5 else np.where(r.random(n) < .5, 1., -1.)[:, None]; D = a*(amp*np.cos(g)*hand)[..., None]+b*(amp*flat*(np.cos(g+.6) if plane else np.sin(g)))[..., None]; D -= D[:, :1]; return P+D[lock]


def cut(P, height, soft=.012, seed=11, least=.03):
    """Scissors: every strand ends where it first falls below `height` (one number for every strand)."""
    r = np.random.default_rng(seed); z = height+r.normal(0, soft, len(P)); low = P[..., 2] < z[:, None]; i = np.where(low.any(1), low.argmax(1), P.shape[1]-1); i = np.maximum(i, 1); a, b = P[np.arange(len(P)), i-1, 2], P[np.arange(len(P)), i, 2]; f = np.where(low.any(1), i-1+np.clip((a-z)/np.maximum(a-b, 1e-6), 0, 1), i)/(P.shape[1]-1); full = lengths(P).sum(1); return even(P, np.clip(np.maximum(f, least/np.maximum(full, 1e-6)), 0, 1))


def outside(H, P, clear=.0015, rounds=2):
    """Nothing goes through the skin."""
    for _ in range(rounds):
        q = P[:, 1:].reshape(-1, 3); h, g = H.far(q); m = np.maximum(clear-h, 0)[:, None]; P = np.concatenate([P[:, :1], (q+g*m).reshape(len(P), -1, 3)], 1)
    return P


def soften(P, sigma=1.2):
    """Takes corners out of strands, root and tip stay."""
    Q = np.stack([gaussian_filter1d(P[..., k], sigma, axis=1, mode='nearest') for k in range(3)], 2); u = np.linspace(0, 1, P.shape[1])[None, :, None]; w = smooth(u, 0, .12)*smooth(1-u, 0, .08); return P*(1-w)+Q*w
