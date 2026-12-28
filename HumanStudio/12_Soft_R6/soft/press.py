"""Pressing, squeezing and pinching the skin, live. NumPy only.

    from soft.press import Press, Ball, Bone
    p = Press(thickness, stiffness)                          # per vertex: soft layer over the bone in metres, 0 soft .. 1 firm
    p.surface(points, normals)                               # the posed body, every time it has moved
    d = p.step([Ball(centre, radius)], dt)                   # how far every vertex is pushed, metres
    p.pale, p.red                                            # 0..1: blood pressed out of the skin, and the blood that comes back afterwards

The soft layer hardly changes its volume. What a finger pushes away comes up again beside it. That is written down once, as the answer of the layer to a push at one place
(a hollow around it, a low wide wall further out, together no volume), and the sum of these answers has to keep the skin outside everything that touches it. The pushes follow from
that, no cell of a grid is needed, and the hollow is as sharp as the mesh. Behind it stands a simple memory: soft flesh springs back at once, swings past its place a few times and creeps back the last eighth.
A ripple runs along the skin and dies out after a hand's width.
Shares and times are chosen by eye and by the usual order of size of such measurements. This is not a medical model."""
import numpy as np

MOST = 170                                                           # places that push at the same time
KEEP, CREEP = .13, .8                                                # share of a hollow that comes back slowly, and its time in seconds
RING, WAVE = .14, .60                                                # damping of the swing after letting go, speed of the ripple along the skin in metres a second
PALE, BACK = .10, 3.2                                                # seconds until the skin is pale, until the redness is gone
FIRM = 14000.                                                        # pascal: how firm soft tissue is under a finger. About 4 N push a fingertip 10 mm into a thigh
WHITE, EMPTY = 2000., 9000.                                          # pascal: from where the skin turns pale, where it is quite pale


class Ball:
    """A ball. stick: how much the skin goes along sideways, 0..1. axis: the way a finger comes, into the body. The finger behind its tip has no end, so it can go in deeper than it is thick."""
    def __init__(s, c, r, stick=1., axis=None):
        s.c = np.asarray(c, float); s.r = float(r); s.stick = stick; s.axis = None if axis is None else np.asarray(axis, float)/np.linalg.norm(axis)

    def out(s, p):
        """(depth inside, direction out) for points."""
        if s.axis is not None:
            e = p-s.c; h = e@s.axis; side = np.linalg.norm(e-h[:, None]*s.axis, axis=1); return np.where((side < s.r) & (h > -.10), np.sqrt(np.maximum(s.r**2-side**2, 0))-h, -1.), np.broadcast_to(s.axis, p.shape)
        e = p-s.c; l = np.linalg.norm(e, axis=1); return s.r-l, e/np.maximum(l, 1e-9)[:, None]


class Bone(Ball):
    """A finger or an arm: a rod with round ends, radius ra at a and rb at b."""
    def __init__(s, a, b, ra, rb, stick=1.):
        s.a, s.b = np.asarray(a, float), np.asarray(b, float); s.ra, s.rb = float(ra), float(rb); s.c = (s.a+s.b)/2; s.r = max(s.ra, s.rb)+np.linalg.norm(s.b-s.a)/2; s.stick = stick; s.axis = None

    def out(s, p):
        u = s.b-s.a; t = np.clip((p-s.a)@u/max(u@u, 1e-12), 0, 1); e = p-s.a-t[:, None]*u; l = np.linalg.norm(e, axis=1); return s.ra+(s.rb-s.ra)*t-l, e/np.maximum(l, 1e-9)[:, None]


class Thing(Ball):
    """Any object with a closed surface. near: function points -> (depth inside, direction out), here from Blender's search tree."""
    def __init__(s, c, r, near, stick=.7):
        super().__init__(c, r, stick); s.near = near

    def out(s, p): return s.near(p)


class Grab(Ball):
    """Skin that is held and pulled: everything within r of c goes along by `move`."""
    def __init__(s, c, r, move):
        super().__init__(c, r, 0.); s.move = np.asarray(move, float)

    def out(s, p): return np.full(len(p), -1.), np.zeros((len(p), 3))


class Press:
    def __init__(s, thickness, stiffness=None, still=None, area=None, edge=None):
        """still: vertices that never move, for example the edges of the eyelids (0..1, 1 = fixed). area: skin that belongs to a vertex, square metres. edge: neighbours in the mesh, for the ripple."""
        s.n = n = len(thickness); s.T = np.clip(np.asarray(thickness, float), .0015, .09); f = np.full(n, .5) if stiffness is None else np.asarray(stiffness, float); s.give = 1/(.55+.9*f); s.free = np.ones(n) if still is None else 1-np.clip(still, 0, 1)
        s.near = .0025+.40*np.minimum(s.T, .035); s.wide = .006+.58*np.minimum(s.T, .045); s.area = np.full(n, 3e-5) if area is None else np.asarray(area, float)                     # how far a hollow reaches, how far the wall around it
        s.hz = np.clip(9.5-170*s.T, 3.2, 9.)                                                             # thick soft flesh swings slowly when it is let go
        s.d = np.zeros((n, 3)); s.v = np.zeros((n, 3)); s.m = np.zeros((n, 3)); s.pale = np.zeros(n); s.red = np.zeros(n); s.held = np.zeros(n); s.anchor = {}; s.live = np.zeros(0, int); s.force = 0.; s.P = s.N = None; s.edge = None if edge is None else np.asarray(edge, int); s.long = None

    def surface(s, p, n):
        s.P, s.N = np.asarray(p, float), np.asarray(n, float); return s

    def calm(s):
        """Nothing moves any more."""
        return len(s.live) == 0

    def clear(s):
        for a in (s.d, s.v, s.m, s.pale, s.red, s.held):
            a[:] = 0
        s.anchor = {}; s.live = np.zeros(0, int); s.force = 0.

    # ---- the layer ------------------------------------------------------------------------------------------------------------
    def _answer(s, i, j, wall=.95):
        """How far the skin at i moves when it is pushed at j. A hollow with a low wall around it, without the wall for sideways pushes."""
        a, b = s.P[i].astype(np.float32), s.P[j].astype(np.float32); r2 = np.maximum((a*a).sum(1)[:, None]+(b*b).sum(1)[None]-2*a@b.T, 0); n, w = s.near, s.wide; q = .5*(n[i][:, None]**2+n[j][None]**2).astype(np.float32); g = np.exp(-r2/(2*q)); side = np.clip((s.N[i]@s.N[j].T+.35)/.6, 0, 1).astype(np.float32)          # the other side of an arm feels nothing
        if wall:
            u = .5*(w[i][:, None]**2+w[j][None]**2).astype(np.float32); k = wall*q/u; g = (g-k*np.exp(-r2/(2*u)))/(1-k)
        return g*side, r2, q

    def _around(s, c, hold):
        """The skin that feels something."""
        q = np.r_[s.P[c], np.array([b.c for b in hold]).reshape(-1, 3)]; far = 3.0*(s.wide[c].max() if len(c) else 0.); far = max(far, *(b.r+.055 for b in hold)) if hold else far; k = np.flatnonzero(((s.P > q.min(0)-far) & (s.P < q.max(0)+far)).all(1)); q = q[::2] if len(q) > 40 else q; a, b = s.P[k].astype(np.float32), q.astype(np.float32); return k[((a*a).sum(1)[:, None]+(b*b).sum(1)[None]-2*a@b.T).min(1) < far*far]

    def _touch(s, probes):
        """(vertices that touch, direction out, depth, probe) with the skin where it is now."""
        I, M, G, O = [], [], [], []
        for k, b in enumerate(probes):
            i = np.flatnonzero(((s.P-b.c)**2).sum(1) < (b.r+.004)**2)
            if len(i):
                g, m = b.out(s.P[i]); q = g > 0; i, g, m = i[q], g[q], m[q]; q = (m*s.N[i]).sum(1) < .30; I.append(i[q]); M.append(m[q]); G.append(g[q]); O.append(np.full(q.sum(), k))          # the way out leads into the body, not through it
        if not I:
            return (np.zeros(0, int), np.zeros((0, 3)), np.zeros(0), np.zeros(0, int))
        i, m, g, o = map(np.concatenate, (I, M, G, O)); q = np.argsort(-g); i, f = np.unique(i[q], return_index=True); return i, m[q][f], g[q][f], o[q][f]

    def goal(s, probes):
        """Where the skin comes to rest with these things on it: (vertices, movement, pressure)."""
        i, m, g, o = s._touch(probes); s.force = 0.; hold = [b for b in probes if isinstance(b, Grab)]
        if len(i) == 0 and not hold:
            s.anchor = {}; return np.zeros(0, int), np.zeros((0, 3)), np.zeros(0), i
        if len(i) > MOST:                                             # evenly thinned, the deepest stay
            q = np.unique(np.r_[np.argsort(-g)[:MOST//4], np.linspace(0, len(i)-1, MOST*3//4).astype(int)])
        else:
            q = np.arange(len(i))
        c, mc, gc = i[q], m[q], g[q]; lim = .80*s.T[c]*s.free[c]+1e-5; gc = lim*np.tanh(gc/lim); R = s._around(c, hold)
        A, _, _ = s._answer(c, c); B = A*np.clip(mc@mc.T, 0, 1); f = np.zeros(len(c)); B[np.diag_indices(len(c))] += .03; on = np.ones(len(c), bool)
        for _ in range(9):                                           # pushes only outwards from the thing, never glued: whoever would have to pull lets go
            f[:] = 0; f[on] = np.linalg.solve(B[np.ix_(on, on)], gc[on]); bad = f < 0; late = ~on & (gc-B@f > 1e-5)
            if not bad.any() and not late.any():
                break
            on = (on & ~bad) | (late if _ < 6 else False)
        f = np.maximum(f, 0)
        side = np.zeros((len(c), 3)); now = {}
        for a, k in enumerate(c):                                     # skin sticks to the finger and slides when it is pulled too far
            b = probes[o[q][a]]; w = s.anchor.get(k); w = (o[q][a], b.c.copy()) if w is None or w[0] != o[q][a] else w; t = (b.c-w[1])*b.stick; t -= (t@mc[a])*mc[a]; most = .55*s.T[k]+.003; l = np.linalg.norm(t); side[a] = t*min(1., most/max(l, 1e-9)); now[k] = (w[0], b.c-(b.c-w[1])*min(1., most/max(l*max(b.stick, 1e-6), 1e-9))); 
        s.anchor = now; u = s._answer(R, c)[0]@(f[:, None]*mc) if len(c) else np.zeros((len(R), 3)); cs = c
        for b in hold:                                                # held skin, the middle goes all the way
            k = np.flatnonzero(((s.P-b.c)**2).sum(1) < b.r**2); k = np.setdiff1d(k, cs)[:MOST]; w = 1-(np.linalg.norm(s.P[k]-b.c, axis=1)/b.r)**2; cs = np.r_[cs, k]; side = np.r_[side, (w*w*(3-2*w))[:, None]*b.move]
        if len(cs) and np.abs(side).max() > 1e-5:
            S = s._answer(cs, cs, 0.)[0]; ft = np.linalg.solve(S+np.eye(len(cs))*.10, side); H, _, qq = s._answer(R, cs, 0.); u += H@ft; e = s.P[R][:, None]-s.P[cs][None]; rise = ((e*ft[None]).sum(2)*H/qq).sum(1)*.42*np.minimum(s.T[R], .03); u += np.clip(rise, -.4*s.T[R], .5*s.T[R])[:, None]*s.N[R]          # in front of the finger the skin piles up, behind it it is stretched flat
        lim = (.80*s.T[R])[:, None]; l = np.linalg.norm(u, axis=1, keepdims=True); u *= lim*np.tanh(l/lim)/np.maximum(l, 1e-9); u *= s.free[R][:, None]; pos = np.full(s.n, -1); pos[R] = np.arange(len(R)); j = pos[i]; ok = j >= 0; j, k = j[ok], i[ok]; lim = .92*s.T[k]*s.free[k]
        for b_ in range(2):                                           # what still lies inside goes to the surface of the thing
            for a, b in enumerate(probes):
                t = o[ok] == a
                if t.any():
                    dd, mm = b.out(s.P[k[t]]+u[j[t]]); u[j[t]] += (np.clip(dd, 0, None)*(np.linalg.norm(u[j[t]], axis=1) < lim[t]))[:, None]*mm
        load = f*2*FIRM*s.near[c]/s.give[c]*(1+2.5*(gc/_most(s.T[c]))**4); s.force = float(load.sum()); q_ = np.zeros(s.n)          # newtons; thin flesh over the bone becomes hard
        for a, b in enumerate(probes):
            t, w = o == a, o[q] == a
            if t.any() and w.any():
                area = max(s.area[i[t]].sum(), 2e-6); q_[i[t]] = load[w].sum()/area*np.sqrt(g[t]/g[t].max())*1.25
        return R, u, q_[R], i

    def _links(s, L, h):
        """Neighbours inside L and how strongly they pull along in a step of h seconds."""
        if s.edge is None or len(L) < 3:
            return None
        if s.long is None:
            e = s.edge; s.long = np.maximum(np.linalg.norm(s.P[e[:, 0]]-s.P[e[:, 1]], axis=1), .002); s.many = np.maximum(np.bincount(e.ravel(), minlength=s.n), 1)
        p = np.full(s.n, -1); p[L] = np.arange(len(L)); i, j = p[s.edge[:, 0]], p[s.edge[:, 1]]; k = (i >= 0) & (j >= 0); a = np.minimum((WAVE*h/s.long[k])**2, .8)*4/(s.many[s.edge[k, 0]]+s.many[s.edge[k, 1]])*2/h*np.minimum(s.free[s.edge[k, 0]], s.free[s.edge[k, 1]]); return i[k], j[k], np.minimum(a, .9/h*2/(s.many[s.edge[k, 0]]+s.many[s.edge[k, 1]]))

    # ---- time -----------------------------------------------------------------------------------------------------------------------
    def step(s, probes, dt=1/30, quick=False):
        """quick: at once at rest, without swinging."""
        probes = [b for b in probes if b is not None]; R, u, q, hit = s.goal(probes) if probes else (np.zeros(0, int), np.zeros((0, 3)), np.zeros(0), np.zeros(0, int))
        if not probes:
            s.anchor = {}; s.force = 0.
        L = np.union1d(R, s.live)
        if s.edge is not None and len(s.live) and not quick:             # the ripple reaches the next ring of the skin
            k = np.zeros(s.n, bool); k[s.live[np.linalg.norm(s.v[s.live], axis=1) > .012]] = True; e = s.edge; k[e[k[e[:, 0]], 1]] = True; k[e[k[e[:, 1]], 0]] = True; L = np.union1d(L, np.flatnonzero(k & (s.free > 0)))
        if len(L) == 0:
            return s.d
        t = np.zeros((s.n, 3)); t[R] = u; w = np.zeros(s.n); w[R] = q; on = np.zeros(s.n, bool); on[hit] = True; loaded = len(hit) > 0
        if quick:
            s.d[L] = t[L]; s.v[L] = 0; s.m[L] = KEEP*t[L]
        else:
            k = 1-np.exp(-dt/(.35 if loaded else CREEP)); s.m[L] += k*(KEEP*t[L]-s.m[L]); under = np.linalg.norm(t[L], axis=1) > 1e-6; away = np.linalg.norm(t[L], axis=1) < np.linalg.norm(s.m[L], axis=1); aim = np.where(away[:, None], t[L]+s.m[L], t[L]); o = 2*np.pi*s.hz[L]*np.where(under, 1.7, 1.); z = np.where(under, .42, RING); n = max(4, int(np.ceil(dt/.006))); h = dt/n; x, v = s.d[L], s.v[L]; c = on[L]; near = s._links(L, h); q = np.sqrt(1-z*z)*o; r = np.exp(-z*o*h)[:, None]; cs, sn = np.cos(q*h)[:, None], (np.sin(q*h)/q)[:, None]; zo = (z*o)[:, None]; oo = (o*o)[:, None]
            for _ in range(n):                                       # a damped spring for every point, solved exactly, and its neighbours pull along. Only the swing travels, the hollow at rest stays as it is
                if near is not None:
                    i, j, a = near; y = x-aim; e = (y[j]-y[i])*a[:, None]; v = v+np.stack([np.bincount(i, e[:, b], len(L))-np.bincount(j, e[:, b], len(L)) for b in range(3)], 1); v[c] = 0
                y = x-aim; x, v = aim+r*((cs+zo*sn)*y+sn*v), r*((cs-zo*sn)*v-oo*sn*y)
            v[c] = .5*(t[L][c]-s.d[L][c])/max(dt, 1e-3); x[c] = t[L][c]; most = (.55*s.T[L]*s.free[L]+1e-6)[:, None]; l = np.linalg.norm(x-t[L], axis=1, keepdims=True); far = (l > most) & ~c[:, None]; x = np.where(far, t[L]+(x-t[L])*(most+(l-most)*.5)/np.maximum(l, 1e-9), x); s.d[L], s.v[L] = x, v
        a = w[L]; p = np.clip((a-WHITE)/(EMPTY-WHITE), 0, 1); s.pale[L] += (p-s.pale[L])*(1. if quick else 1-np.exp(-dt/np.where(p > s.pale[L], PALE, .22))); s.held[L] = np.minimum(np.where(p > .15, s.held[L]+dt, s.held[L]*np.exp(-dt/BACK)), 2.5); goal = np.clip(s.held[L]/1.1, 0, 1)*(1-np.clip(p*3, 0, 1)); s.red[L] += (goal-s.red[L])*(1-np.exp(-dt/.35)) if not quick else 0
        s.live = L[(np.abs(s.d[L]).max(1) > 1e-5) | (np.abs(s.v[L]).max(1) > 2e-4) | (np.abs(s.m[L]).max(1) > 1e-5) | (s.pale[L] > .004) | (s.red[L] > .004) | (s.held[L] > .01)]; done = np.setdiff1d(L, s.live)
        for b in (s.d, s.v, s.m, s.pale, s.red, s.held):
            b[done] = 0
        return s.d


def _most(T): return .80*T+1e-5
