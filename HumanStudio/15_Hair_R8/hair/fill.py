"""From the leading strands to a full head of hair. Only numpy, so that Blender can do it when a style is chosen."""
import numpy as np


def smooth(x, a, b): t = np.clip((x-a)/(b-a), 0, 1); return t*t*(3-2*t)
def unit(a): return a/np.maximum(np.linalg.norm(a, axis=-1, keepdims=True), 1e-12)
def lengths(P): return np.linalg.norm(np.diff(P, axis=1), axis=2)


def even(P, keep):
    """Every strand up to the share `keep` of its length, points evenly spread."""
    k = P.shape[1]; d = np.concatenate([np.zeros((len(P), 1)), np.cumsum(lengths(P), 1)], 1); u = np.linspace(0, 1, k)[None]*(d[:, -1]*keep)[:, None]; i = np.zeros(u.shape, int)
    for j in range(1, k-1):
        i += u >= d[:, j:j+1]
    r = np.arange(len(P))[:, None]; a, b = d[r, i], d[r, i+1]; w = np.clip((u-a)/np.maximum(b-a, 1e-9), 0, 1)[..., None]; return P[r, i]*(1-w)+P[r, i+1]*w


def curl(P, lock, size, long, seed=7, begin=.12):
    """Extra curl for whole locks, on top of the style. size: metres to each side, long: metres of one turn. Places in the space of the head bone: y is up."""
    n = int(lock.max())+1; c = np.bincount(lock, minlength=n); C = np.stack([np.stack([np.bincount(lock, P[:, j, a], n) for a in range(3)], 1) for j in range(P.shape[1])], 1)/np.maximum(c, 1)[:, None, None]; t = unit(np.gradient(C, axis=1)); o = C-np.array([0, .072, -.01]); o[..., 1] *= .25; o = unit(o-(o*t).sum(2, keepdims=True)*t); a = np.cross(o, t); s = np.concatenate([np.zeros((n, 1)), np.cumsum(lengths(C), 1)], 1); r = np.random.default_rng(seed); g = 2*np.pi*s/(long*(1+.3*r.uniform(-1, 1, n)))[:, None]+r.uniform(0, 6.28, n)[:, None]; u = np.linspace(0, 1, P.shape[1])[None]; m = size*(smooth(u, begin, .5)*smooth(s[:, -1:], .04, .15))[..., None]; D = (a*np.cos(g)[..., None]+o*(.8*np.sin(g))[..., None])*m; D -= D[:, :1]; return P+D[lock]


def fill(lead, root, near, share, gather=.55, loose=.0012, stray=.05, fly=.007, seed=1, chunk=20000, tail=.10, begin=.10, single=False):
    """lead: leading strands (n, k, 3). root: places of all strands. near, share: three leading strands for every root with their shares. gather: how much strands run together with the first of them, loose: metres of own way, stray: share of single hairs that go their own way, fly: how far, single: only the first leading strand counts, for hair that is tied. -> (strands, k, 3) float32"""
    n, k = len(root), lead.shape[1]; share = np.array([1., 0, 0])*np.ones((n, 1)) if single else share; r = np.random.default_rng(seed); u = np.linspace(0, 1, k, dtype=np.float32)[None, :, None]; out = np.empty((n, k, 3), np.float32); lead = lead.astype(np.float32); long = lengths(lead).sum(1); D = lead-lead[:, :1]
    for a in range(0, n, chunk):
        i = slice(a, min(a+chunk, n)); m = i.stop-a; q, w = near[i], share[i].astype(np.float32)[..., None, None]; L = (long[q]*share[i]).sum(1).astype(np.float32); P = root[i].astype(np.float32)[:, None]+(D[q[:, 0]] if single else (D[q]*w).sum(1)); first = lead[q[:, 0]]; off = P-first; g = (gather*r.uniform(.6, 1.25, (m, 1, 1)).clip(0, 1.)).astype(np.float32)*smooth(u, begin, .85); P = first+off*(1-np.clip(g, 0, .96))
        odd = (r.random(m) < stray)[:, None, None]; size = np.where(odd, fly*r.uniform(.3, 1., (m, 1, 1)), loose*r.uniform(.4, 1.6, (m, 1, 1))).astype(np.float32); s = u*L[:, None, None]; f = r.uniform(18, 46, (m, 1, 3)).astype(np.float32); ph = r.uniform(0, 6.283, (m, 1, 3)).astype(np.float32); N = (np.sin(s*f+ph)-np.sin(ph))*.6+(np.sin(s*f*2.3+ph*1.7)-np.sin(ph*1.7))*.3; P = P+N*size*smooth(s, .0, .10); keep = (1-tail*r.random((m, 1, 1))**2).astype(np.float32); v = (u*keep)[..., 0]*(k-1); j = np.minimum(v.astype(int), k-2); f_ = (v-j)[..., None]; x = np.arange(m)[:, None]; out[i] = P[x, j]*(1-f_)+P[x, j+1]*f_
    return out
