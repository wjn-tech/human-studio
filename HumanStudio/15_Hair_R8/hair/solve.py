"""Hair in motion. NumPy only, no recorded animation, nothing from outside.

About 260 guide strands are chains of points that keep their length. The roots go along with the head, near the scalp and on the head the style keeps its shape, further down the hair hangs, swings, lies on
shoulders, back and clothes and calms down by the friction between neighbouring strands. Many small steps for every picture (extended position based dynamics and the follow-the-leader correction of hair chains,
published methods, written here from scratch). Own weight is already in the shape of a style: standing upright nothing moves, and only what a bend carries is taken from the weight, so a strand really hangs down
when the head tilts."""
import numpy as np

G = np.array([0., 0., -9.81])


def smooth(x, a, b): t = np.clip((x-a)/(b-a), 0, 1); return t*t*(3-2*t)
def unit(a): return a/np.maximum(np.sqrt((a*a).sum(-1, keepdims=True)), 1e-12)


class Surface:
    """What hair lies on: points with directions. The nearest point is found by trying all, the matrix product is quicker than any tree here."""
    def __init__(s, p, n, near=6):
        s.p, s.n = p, n; d = s.between(p, p); s.nb = np.argpartition(d, near, axis=1)[:, :near+1]

    @staticmethod
    def between(a, b):
        a, b = a.astype(np.float32), b.astype(np.float32); c = b.mean(0); a, b = a-c, b-c; return (a*a).sum(1)[:, None]+(b*b).sum(1)[None]-2*(a@b.T)

    def ask(s, x, last=None):
        """-> numbers of seven near points, their shares, distance to the nearest. last: answer of a moment ago, then only the neighbours are tried."""
        r = np.arange(len(x))
        if last is None:
            c = s.p.mean(0); a, b = (x-c).astype(np.float32), (s.p-c).astype(np.float32); i = ((b*b).sum(1)[None]-2*(a@b.T)).argmin(1)
        else:
            q = x[:, None]-s.p[last]; i = last[r, np.einsum('nka,nka->nk', q, q).argmin(1)]
        j = s.nb[i]; q = x[:, None]-s.p[j]; e = np.einsum('nka,nka->nk', q, q); w = 1/(e+6e-5)**2; return j, w/w.sum(1, keepdims=True), np.sqrt(e.min(1))


class Hair:
    def __init__(s, rest, far, tied, spring, upright, steps=8, loose=1., heavy=1.):
        """rest (g, k, 3): guides in the space of the head bone, far (g, k): their distance to skin, tied (g): share of the strand up to a band, spring: how firmly the style keeps its shape, loose: more = swings more, heavy: more = less wind, upright (3, 3): the head bone when she stands."""
        s.upright = np.asarray(upright, float)[:3, :3]; s.pass_ = .9; s.g, s.k = rest.shape[:2]; s.far = far; s.tied, s.spring, s.steps, s.loose, s.heavy = tied, spring, steps, loose, heavy; s.x = s.still = None; s.wind = np.zeros(3); s.floor = -9.; s.shape(rest)

    def shape(s, rest):
        """New rest shape: other face, other length."""
        s.rest = rest; e = np.diff(rest, axis=1); s.L = np.sqrt((e*e).sum(2)); a = np.concatenate([np.zeros((s.g, 1)), np.cumsum(s.L, 1)], 1); u = np.linspace(0, 1, s.k)[None]; fixed = u <= s.tied[:, None]+1e-6; fixed[:, 0] = True; b = a-(a*fixed).max(1)[:, None]; tail = (s.tied > 0)[:, None]; z = rest[..., 1]          # height above the neck joint: the bone looks up along y
        hold = 2200*np.exp(-(np.where(tail, b, a)/.030)**2)+np.where(tail, 60*np.exp(-(b/.09)**2), 380*smooth(z, .02, .10)*smooth(.035-s.far, 0, .03))+4*s.spring; s.hold = np.where(fixed, 1e9, hold/s.loose); s.free = ~fixed; s.move = np.where(fixed, 0., 1.);
        up = smooth(z, -.02, .05); s.lie = np.maximum(.0015, up*np.minimum(s.far*.92-.001, .050)+(1-up)*np.minimum(s.far*.85-.001, .012)); s.force = s.support(rest)*(1-.85*up*smooth(.06-s.far, 0, .02))[..., None]          # hair below carries the hair above it
        q = rest.reshape(-1, 3); r = np.random.default_rng(0); d = Surface.between(q, q); own = np.repeat(np.arange(s.g), s.k); d[own[:, None] == own[None]] = 9.; i = np.argpartition(d, 4, axis=1)[:, :4]; w = 1/(np.take_along_axis(d, i, 1)+4e-4); s.by, s.share = i, w/w.sum(1, keepdims=True); s.stick = np.exp(-(np.sqrt(np.take_along_axis(d, i, 1).mean(1))/.03)**2).reshape(s.g, s.k); e2 = rest[:, 2:]-2*rest[:, 1:-1]+rest[:, :-2]; s.bend = e2/2; return s

    def support(s, rest):
        """What bending and the hair around carry while she stands: the part of weight and pull along the strand that is not taken by the strand itself, without what presses on the skin."""
        g = G@s.upright; e = np.diff(rest, axis=1); e /= np.maximum(s.L, 1e-9)[..., None]; pull = np.zeros((s.g, 3)); F = np.zeros_like(rest)
        for j in range(s.k-1, 0, -1):
            a = g+pull; t = np.maximum((a*e[:, j-1]).sum(1, keepdims=True), 0); F[:, j] = t*e[:, j-1]-a; pull = t*e[:, j-1]
        l = np.sqrt((F*F).sum(2, keepdims=True)); return F*np.minimum(1, 12/np.maximum(l, 1e-9))

    def goal(s, M): return np.einsum('ij,gkj->gki', M[:3, :3], s.rest)+M[:3, 3]

    def begin(s, M, p, n):
        s.x = s.goal(M); s.v = np.zeros_like(s.x); s.T = s.x.copy(); s.M = M.copy(); s.p = p.copy(); s.top = Surface(p, n); s.hit = None; s.count = 0; return s

    def step(s, M, p, n, dt=1/30, lead=None):
        """M: head bone, p, n: everything hair can touch, now. lead as in clothes.cloth: closes a loop. -> places of all guide points"""
        T0, T1 = s.T, s.goal(M); R = M[:3, :3]; P0, P1 = s.p, p; s.top.p = (P0+P1)/2; quick = np.abs(T1-T0).max(); steps = int(np.clip(quick/.006, s.steps, 2*s.steps)); h = dt/steps; f = s.free; air = 1.5/s.heavy; calm = np.exp(-2.3*h); a = (G+np.einsum('ij,gkj->gki', R, s.force))*h+s.wind*(air*h)*smooth(s.far, .0, .03)[..., None]; hold = s.hold*h*h; hold = (hold/(1+hold))[..., None]; bend = np.einsum('ij,gkj->gki', R, s.bend); c = min(1., 14*h); mix = (c*s.stick)[..., None]; v = s.v; x = s.x; w0, w1 = s.move[:, :-1], s.move[:, 1:]; ws = np.maximum(w0+w1, 1e-9); wa, wb = (w0/ws)[..., None], (w1/ws)[..., None]; even, odd = slice(0, None, 2), slice(1, None, 2); m = None
        for q in range(steps):
            u = (q+1)/steps; T = T0+(T1-T0)*u; x0 = x; V = v.reshape(-1, 3); near = (V[s.by]*s.share[..., None]).sum(1).reshape(v.shape); v = (v+(near-v)*mix)*calm+a; sp = np.sqrt((v*v).sum(2, keepdims=True)); v *= np.minimum(1, 6/np.maximum(sp, 1e-9)); x = np.where(f[..., None], x0+v*h, T); x = x+(T-x)*hold
            mid = (x[:, 2:]+x[:, :-2])/2-bend; x[:, 1:-1] += (mid-x[:, 1:-1])*(min(.3, 24*h)*s.move[:, 1:-1, None])
            for b in (even, odd, even, odd):
                i, j = x[:, :-1][:, b], x[:, 1:][:, b]; d = j-i; l = np.sqrt((d*d).sum(2, keepdims=True)); d *= 1-s.L[:, b, None]/np.maximum(l, 1e-9); i += d*wa[:, b]; j -= d*wb[:, b]
            if q % 3 == 0:
                y = x.reshape(-1, 3); ask = np.flatnonzero(f.ravel()) if m is None else m; hit, w, d = s.top.ask(y[ask], hit if m is not None else s.top.ask(y[ask], s.hit)[0] if s.count % 4 and s.hit is not None else None)          # all points are tried in every fourth picture
                if m is None:
                    s.hit = hit; s.count += 1
                    ok = d < .14; m, hit, w = ask[ok], hit[ok], w[ok]
                N, A, B = (np.einsum('nk,nka->na', w, q_[hit]) for q_ in (n, P0, P1)); N = unit(N); lie = s.lie.ravel()[m]
            back = np.zeros_like(x); 
            for j in range(1, s.k):                                 # from the root to the tip nothing stretches
                d = x[:, j]-x[:, j-1]; l = np.sqrt((d*d).sum(1, keepdims=True)); y = x[:, j-1]+d*(s.L[:, j-1:j]/np.maximum(l, 1e-9)); y = np.where(f[:, j:j+1], y, x[:, j]); back[:, j] = y-x[:, j]; x[:, j] = y
            y = x.reshape(-1, 3); C = A+(B-A)*u; e = ((y[m]-C)*N).sum(1); c_ = np.where(e > -.08, np.maximum(lie-e, 0), 0.); on = np.flatnonzero(c_ > 0)
            if len(on):
                k = m[on]; y[k] += (c_[on]*.6)[:, None]*N[on]; r = y[k]-x0.reshape(-1, 3)[k]-(B-A)[on]/steps; r -= (r*N[on]).sum(1, keepdims=True)*N[on]; y[k] -= r*.22
            low = f & (x[..., 2] < s.floor+.004)
            if low.any():
                x[low, 2] = s.floor+.004
            if lead is not None:
                x += (lead[0]+(lead[1]-lead[0])*u-x)*(lead[2]+(lead[3]-lead[2])*u)**3
            v = (x-x0)/h; v[:, :-1] -= back[:, 1:]*(s.pass_/h); v = np.where(f[..., None], v, (T1-T0)/dt)
            if len(on):                                              # what the skin pushes out does not jump away from it
                z = v.reshape(-1, 3); a_ = ((z[k]-(B-A)[on]/dt)*N[on]).sum(1, keepdims=True); z[k] -= np.maximum(a_, 0)*N[on]
        s.x, s.v, s.T, s.p, s.M = x, v, T1, p.copy(), M.copy(); s.C = x.copy(); s.N = np.zeros_like(x); s.C.reshape(-1, 3)[m] = B; s.N.reshape(-1, 3)[m] = N; return x

    def ground(s, M):
        """What lies below every guide point: place and direction, in the space of the head bone. No direction where nothing is near."""
        return np.einsum('gki,ij->gkj', s.C-M[:3, 3], M[:3, :3]), np.einsum('gki,ij->gkj', s.N, M[:3, :3])

    def moved(s, M, x=None):
        """How far every guide point has left the style, in the space of the head bone."""
        x = s.x if x is None else x; d = np.einsum('gki,ij->gkj', x-s.goal(M), M[:3, :3])
        if s.still is not None:                                      # standing on her first figure the style is exactly as it was made
            d = d-s.still*float(smooth(M[:3, 1]@s.upright[:, 1], .4, .95))
        return d
