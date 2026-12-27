"""Fuller breasts. Called by build_r6.py.

The outline follows measured proportions of natural breasts (Mallucci and Branford 2014: the upper slope is straight or slightly hollow, the lower half is round and the fuller one). So the
breast thins out slowly towards the collarbone, the armpit and the breastbone and has no upper edge. A ball that begins and ends suddenly looks like an implant, that was the fault of the first version.
Lift, hang and closer together are worked out as forces on this shape: a volume of small cells between skin and chest wall, elastic, held by the ribs, both sides stop at the middle.
Projective dynamics (Bouaziz and others 2014), own code. The shapes are for a standing body and already hang under their own weight."""
import numpy as np
from scipy import sparse
from scipy.sparse.linalg import splu
from scipy.spatial import cKDTree
import breast_r45 as K
import geo

s = geo.smooth
# A breast that hangs by its own weight and is round in front. Found by a search (not by hand) for: height of the tip and of the underside (125.8 and 120.5 cm for 630 cc on this figure of 170 cm, the crease is at 122),
# volume, roundness (the front has to be the cap of a ball of 6.2, 7.0, 7.5 and 7.9 cm, that is the half ball that holds this volume; a cone is narrow behind its tip), no corner in the outline from the side, from 60 and from 40 degrees, and a gently round slope above it. All in metres. height: how far the tip stands out over the ribs, tip: from the middle and its height, aim: how far it points outwards, up, down, out, middle: how far the
# breast reaches from there, above, below, beside: how it thins out, (1 - p**a)**b, droop: what stands out by h sinks by droop * h * h more, calm: smoothing, firm: Pa, only for the forms
LEVELS = [dict(firm=2400.),
          dict(height=0.0437, tip=(0.0722, 1.2735), aim=0.050, up=0.0917, down=0.0809, out=0.0986, middle=0.0824, above=(4.49, 5.13), below=(5.85, 2.20), beside=(3.37, 2.87), droop=1.57, calm=8., firm=2000.),
          dict(height=0.0511, tip=(0.0787, 1.2897), aim=0.143, up=0.1291, down=0.1072, out=0.1215, middle=0.0862, above=(3.15, 8.80), below=(6.22, 1.16), beside=(5.31, 2.29), droop=3.36, calm=8., firm=2200.),
          dict(ball=0.0756, middle=(0.0873, 1.2616), front=0.0755, aim=0.329, seam=0.0624, neck=(1.4019, 0.0146), arm=(0.1413, 0.0155), droop=0.76, calm=5., firm=2600.),
          dict(ball=0.0870, middle=(0.0950, 1.2675), front=0.0905, aim=0.350, seam=0.0637, neck=(1.4100, 0.0398), arm=(0.1121, 0.0378), droop=0.98, calm=5., firm=3000.)]
# what the three shape controls do, as more or less gravity and pull to the middle in m/s2
FORMS = dict(lift=dict(down=-17.), hang=dict(down=12.), close=dict(down=-5., inward=(26., 26., 21., 14., 9.)))      # large ones touch by themselves
RAISE, HANG = (0., 5., 5.5, 5., 4.2), (9., 3.2, 2.6, 2.2, 1.9)       # the slider Lift: what stands out by h rises or sinks by this times h * h. Right: held up as in a bra. Left: hangs more, also the approved breast
SKIN = .012                                                         # metres of skin and fat over the chest wall
DENSITY = 950.


def normals(v, tri):
    c = np.cross(v[tri[:, 1]]-v[tri[:, 0]], v[tri[:, 2]]-v[tri[:, 0]]); n = np.stack([sum(np.bincount(tri[:, k], c[:, a], len(v)) for k in range(3)) for a in range(3)], 1); return n/np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)


def turned(A, R, n=2):
    """Nearest rotations, starting from R."""
    for _ in range(n):
        B = A@R.transpose(0, 2, 1); w = np.stack([B[:, 2, 1]-B[:, 1, 2], B[:, 0, 2]-B[:, 2, 0], B[:, 1, 0]-B[:, 0, 1]], 1)/(np.abs(np.trace(B, axis1=1, axis2=2))+1e-12)[:, None]; a = np.linalg.norm(w, axis=1); k = w/np.maximum(a, 1e-12)[:, None]; X = np.zeros_like(R)
        X[:, 0, 1], X[:, 0, 2], X[:, 1, 0], X[:, 1, 2], X[:, 2, 0], X[:, 2, 1] = -k[:, 2], k[:, 1], k[:, 2], -k[:, 0], -k[:, 1], k[:, 0]; R = (np.eye(3)+np.sin(a)[:, None, None]*X+(1-np.cos(a))[:, None, None]*X@X)@R
    return R


class Breast:
    """b: geo.Body. v: the figure that grows (the model figure). sg: 1 left, -1 right."""
    def __init__(self, b, v, tri, sg, reach=.045):
        N = len(v); self.sg, self.v = sg, v; i, _ = K.wall(b, sg); k = np.setdiff1d(np.arange(N), i); A = (b.L@sparse.diags(1/b.m)@b.L).tocsr(); w = v.copy(); w[i] = splu(A[i][:, i].tocsc()).solve(-(A[i][:, k]@v[k])); self.wall = w; h = np.linalg.norm(v-w, axis=1)
        e = np.unique(np.sort(np.concatenate([tri[:, [0, 1]], tri[:, [1, 2]], tri[:, [2, 0]]]), 1), axis=0); l = np.linalg.norm(v[e[:, 0]]-v[e[:, 1]], axis=1); d = np.full(N, 9.); d[i[h[i] > .004]] = 0
        for _ in range(25):
            np.minimum.at(d, e[:, 0], d[e[:, 1]]+l); np.minimum.at(d, e[:, 1], d[e[:, 0]]+l)
        self.near = d; z = self.z = np.flatnonzero((d < reach+.02) & (v[:, 0]*sg > -.012) & (v[:, 1] < .06)); look = np.full(N, -1); look[z] = np.arange(len(z)); t = look[tri]; t = t[(t >= 0).all(1)]; n = self.n = len(z); self.tri = t; self.rn = normals(w, tri); self.wn = self.rn[z]
        top = v[z]; deep = w[z]-self.wn*SKIN; X = np.concatenate([top, .5*(top+deep), deep]); T = np.sort(t, 1); tet = []
        for j in (0, 1):
            a, c = T+j*n, T+(j+1)*n; tet += [np.c_[a[:, 0], a[:, 1], a[:, 2], c[:, 2]], np.c_[a[:, 0], a[:, 1], c[:, 2], c[:, 1]], np.c_[a[:, 0], c[:, 1], c[:, 2], c[:, 0]]]
        tet = np.concatenate(tet); D = lambda t: np.stack([X[t[:, q]]-X[t[:, 0]] for q in (1, 2, 3)], 2); neg = np.linalg.det(D(tet)) < 0; tet[neg] = tet[neg][:, [0, 2, 1, 3]]; vol = np.linalg.det(D(tet))/6; ok = vol > 2e-10; tet, vol = tet[ok], vol[ok]; I = np.linalg.inv(D(tet))
        self.g = np.concatenate([-I.sum(1)[:, None], I], 1); self.tet, self.vol, self.X = tet, vol, X; move = (d[z] < reach) & (v[z, 0]*sg > .0015); self.free = np.r_[move, move, np.zeros(n, bool)]; self.h = h[z]; x = v[z, 0]*sg; self.up = K.growth(b, sg)[z]; self.mid = s((.075-x)/.05)*s(x/.014)*s(1-np.abs(v[z, 2]-1.285)/.055)
        L = b.L[z][:, z].tocsr(); self.smooth = (L.T@sparse.diags(1/b.m[z])@L).tocsr(); self.ribs = cKDTree(w)

    def form(self, skin, firm, down=0., inward=0., bulk=3., fair=5e-4, turns=600):
        """Where this breast comes to rest under more forces. skin: the whole body with the breast in its natural shape, which already hangs. Gives the cage before and after."""
        n = self.n; X = np.concatenate([skin[self.z], .5*(skin[self.z]+self.X[2*self.n:]), self.X[2*self.n:]]); t = self.tet; D = np.stack([X[t[:, q]]-X[t[:, 0]] for q in (1, 2, 3)], 2); vol = np.linalg.det(D)/6; ok = vol > 2e-10; t, vol, D = t[ok], vol[ok], D[ok]; I = np.linalg.inv(D); g = np.concatenate([-I.sum(1)[:, None], I], 1)
        w1, w2 = 2*firm*vol, 2*firm*bulk*vol; q = np.einsum('t,tia,tja->tij', w1+w2, g, g); M = sparse.coo_matrix((q.ravel(), (np.repeat(t, 4, 1).ravel(), np.tile(t, (1, 4)).ravel())), (3*n, 3*n)).tocsr()+sparse.block_diag([self.smooth*fair, sparse.csr_matrix((2*n, 2*n))]).tocsr()+sparse.eye(3*n)*1e-9; mass = np.bincount(t.ravel(), np.repeat(vol*DENSITY/4, 4), 3*n)
        f, k = np.flatnonzero(self.free), np.flatnonzero(~self.free); lu = splu(M[f][:, f].tocsc()); B = M[f][:, k]; x = X.copy(); R = np.tile(np.eye(3), (len(t), 1, 1)); load = np.zeros((3*n, 3)); load[:, 2] = -down*mass; load[:, 0] = -self.sg*inward*mass; load[:n] += self.smooth*fair@X[:n]; push = np.zeros((n, 3)); give = 1/M.diagonal()[:n]; J0 = np.maximum(np.bincount(t.ravel(), np.repeat(vol, 4), 3*n), 1e-15)
        for i in range(turns):
            F = np.einsum('tka,tkb->tab', x[t], g); R = turned(F, R); J = np.bincount(t.ravel(), np.repeat(np.linalg.det(F)*vol, 4), 3*n)/J0; c = np.clip(J[t].mean(1), .4, 2.5)**(-1/3); P = w1[:, None, None]*R+(w2*c)[:, None, None]*F; q = np.einsum('tka,tba->tkb', g, P).reshape(-1, 3); r = np.stack([np.bincount(t.ravel(), q[:, a_], 3*n) for a_ in range(3)], 1)+load; r[:n] += push; y = x.copy(); y[f] = lu.solve(r[f]-B@X[k])
            _, j = self.ribs.query(y[:n]); deep = .0005-((y[:n]-self.wall[j])*self.rn[j]).sum(1); deep = np.where((np.linalg.norm(y[:n]-self.wall[j], axis=1) < .05) & (self.h > .003), deep, -1.); p = np.clip(np.linalg.norm(push, axis=1)+.25*deep/give, 0, .02/give); push = p[:, None]*self.rn[j]; m = self.free[:n] & (y[:n, 0]*self.sg < .0012); y[:n][m, 0] = .0012*self.sg; step = np.abs(y-x).max(); x = y
            if i > 30 and step < 2e-6:
                break
        return X, x

    def volume(self, v):
        """Cubic metres between this skin (whole body) and the chest wall."""
        t = self.z[self.tri[(self.h[self.tri] > .0005).any(1)]]; a, b, c = (v[t[:, k]] for k in range(3)); d, e, f = (self.wall[t[:, k]] for k in range(3)); V = lambda p, q, r, o: np.einsum('ij,ij->i', np.cross(q-p, r-p), o-p)/6; return abs(float((V(d, e, f, a)+V(e, f, a, b)+V(f, a, b, c)).sum()))


class Slide:
    """Skin slides in from around, so that its points stay even on a large breast. The surface itself does not change: every point moves on curved triangles (Vlachos and others 2001) through the old points."""
    def __init__(self, x, tri, z, move, pull, fine=20, turns=110):
        look = np.full(len(x), -1); look[z] = np.arange(len(z)); t = look[tri]; self.t = t = t[(t >= 0).all(1)]; self.z, self.tri = z, tri; g = [(i/fine, j/fine) for i in range(fine+1) for j in range(fine+1-i)]; G = np.array(g); T = np.repeat(np.arange(len(t)), len(G)); U = np.tile(G, (len(t), 1)); C = self._net(x); cloud = self._at(C, T, U); tree = cKDTree(cloud)
        p = x[z].copy(); n = len(z); m = np.flatnonzero(move)
        for _ in range(turns):
            c = p[t]; area = np.linalg.norm(np.cross(c[:, 1]-c[:, 0], c[:, 2]-c[:, 0]), axis=1)**1.2; mid = c.mean(1)*area[:, None]; q = np.stack([np.bincount(t.ravel(), np.repeat(mid[:, a], 3), n) for a in range(3)], 1)/np.maximum(np.bincount(t.ravel(), np.repeat(area, 3), n), 1e-18)[:, None]; w = p.copy(); w[m] += (.8*pull[m])[:, None]*(q[m]-p[m]); _, j = tree.query(w[m]); p[m] = cloud[j]
        T, U = T[j], U[j].copy()
        for _ in range(3):                                          # from the nearest sample to the exact place
            h = 1e-3; q = self._at(C, T, U); a, b_ = (self._at(C, T, U+[h, 0])-q)/h, (self._at(C, T, U+[0, h])-q)/h; r = w[m]-q; A, B, D = (a*a).sum(1), (a*b_).sum(1), (b_*b_).sum(1); d = np.maximum(A*D-B*B, 1e-16); U += np.clip(np.c_[(D*(a*r).sum(1)-B*(b_*r).sum(1))/d, (A*(b_*r).sum(1)-B*(a*r).sum(1))/d], -.05, .05); U = np.clip(U, 0, 1); over = np.maximum(U.sum(1)-1, 0); U -= over[:, None]/2; U = np.clip(U, 0, 1)
        self.m, self.T, self.U = m, T, U

    def _net(self, x):
        n = normals(x, self.tri)[self.z][self.t]; p = x[self.z][self.t]; w = lambda i, j: ((p[:, j]-p[:, i])*n[:, i]).sum(1, keepdims=True); c = {(i, j): (2*p[:, i]+p[:, j]-w(i, j)*n[:, i])/3 for i in range(3) for j in range(3) if i != j}; E = sum(c.values())/6; return p, c, E+(E-p.mean(1))/2

    def _at(self, net, T, U):
        p, c, mid = net; v, w = U[:, :1], U[:, 1:]; u = 1-v-w; k = (u, v, w); return sum(k[i]**3*p[T, i] for i in range(3))+3*sum(k[i]**2*k[j]*q[T] for (i, j), q in c.items())+6*u*v*w*mid[T]

    def of(self, x):
        """The slid points on another state x of the same mesh."""
        q = x.copy(); q[self.z[self.m]] = self._at(self._net(x), self.T, self.U); return q


def outline(b, v, sg, wall, face, height, tip, aim, up, down, out, middle, above, below, beside, droop, calm, firm=0.):
    """The whole body with a natural breast of this size on one side."""
    x, y, z = v.T; ax = x*sg; had = np.maximum(wall[:, 1]-y, 0)*(np.linalg.norm(v-wall, axis=1) > 0); front = (ax > 0) & (ax < .20) & (y < .04) & (z > 1.17) & (z < 1.445); side = s((-face[:, 1]-.10)/.62); u, q = ax-tip[0], z-tip[1]; r = np.maximum(np.hypot(u, q), 1e-6); a, c, d, e = (np.maximum(k, 0)**2/r**2 for k in (q, -q, u, -u))
    p = np.clip(r*np.sqrt(a/up**2+c/down**2+d/out**2+e/middle**2), 0, 1)                       # 0 at the tip, 1 where the breast ends
    f = a*(1-p**above[0])**above[1]+c*(1-p**below[0])**below[1]+(d+e)*(1-p**beside[0])**beside[1]
    h = (had**4+(height*f*front*side)**4)**.25; more = np.maximum(h-had, 0); way = np.array([aim*sg, -1., 0.]); way /= np.linalg.norm(way); g = more[:, None]*way; g[:, 2] -= droop*h**2*s(more/.004)
    g[ax <= .0015] = 0; g = b.diffuse(g, calm); g *= (s((z-1.156)/.026)*s((1.438-z)/.026)*s((.066-y)/.024)*s((.196-ax)/.024))[:, None]; g[ax <= .0015] = 0; g[b.rim] = 0; return v+g


def cone(P, A, ra, B, rb):
    """Distance to the hull around two balls (after Quilez, exact round cone)."""
    ba = B-A; l2 = ba@ba; rr = ra-rb; a2 = l2-rr*rr; pa = P-A; y = pa@ba; z = y-l2; w = pa*l2-y[:, None]*ba; x2 = (w*w).sum(1); y2, z2 = y*y*l2, z*z*l2; k = np.sign(rr)*rr*rr*x2; d = (np.sqrt(x2*a2/l2)+y*rr)/l2-ra
    c = np.sign(z)*a2*z2 > k; e = ~c & (np.sign(y)*a2*y2 < k); d[c] = np.sqrt(x2+z2)[c]/l2-rb; d[e] = np.sqrt(x2+y2)[e]/l2-ra; return d


def melt(a, b, k):
    """The smaller of two distances, with a soft seam of the width k."""
    h = np.maximum(k-np.abs(a-b), 0)/k; return np.minimum(a, b)-h*h*h*k/6


def ball(b, v, sg, wall, face, ball, middle, front, aim, seam, neck, arm, droop, calm, firm=0.):
    """The large sizes: a real ball that hangs from the upper chest. ball: its radius, middle: from the middle of the body and height, front: how far it stands out over the ribs, neck: a slope runs from it up to this
    height and ends as a ball of this radius, arm: the same to the armpit, seam: how softly all this passes into the ribs. The outline by formula (above) gives a flat stretch and a corner under a large breast."""
    ax, y, z = v[:, 0]*sg, v[:, 1], v[:, 2]; m = np.array([sg, 1., 1.]); zone = np.flatnonzero((ax > -.01) & (ax < .21) & (wall[:, 1] < .07) & (wall[:, 2] > 1.12) & (wall[:, 2] < 1.46) & (face[:, 1] < -.05)); W, n = wall[zone]*m, face[zone]*m
    ribs = lambda x, q: W[np.argsort((W[:, 0]-x)**2+(W[:, 2]-q)**2)[:24], 1].mean(); x0, z0 = middle; A = np.array([x0, ribs(x0, z0)-front+ball, z0]); B = np.array([x0+.004, ribs(x0+.004, neck[0])+neck[1]-.004, neck[0]]); C = np.array([arm[0], ribs(arm[0], 1.33)+arm[1]-.004, 1.335]); way = np.array([aim, -1., 0.]); way /= np.linalg.norm(way); lean = np.maximum(n@way, .15)
    def away(t):
        P = W+t[:, None]*way; return melt(melt(cone(P, A, ball, B, neck[1]), cone(P, A, ball, C, arm[1]), .03), t*lean, seam)
    lo, hi, done = np.zeros(len(W)), np.full(len(W), .16), np.zeros(len(W), bool)
    for t in np.linspace(.16, 0, 65):                               # from the front to the ribs: the first place that is inside
        new = (away(np.full(len(W), t)) <= 0) & ~done; lo[new] = t; hi[new] = min(t+.0025, .16); done |= new
    for _ in range(12):
        t = .5*(lo+hi); q = away(t) <= 0; lo, hi = np.where(done & q, t, lo), np.where(done & ~q, t, hi)
    new = np.zeros(len(v)); new[zone] = lo*done*s((-n[:, 1]-.22)/.60); had = np.maximum(wall[:, 1]-y, 0)*(np.linalg.norm(v-wall, axis=1) > 0); h = (had**6+new**6)**(1/6); more = np.maximum(h-had, 0); g = more[:, None]*way*m; g[:, 2] -= droop*h**2*s(more/.004)          # it ends at the flank
    g[ax <= .0015] = 0; g = b.diffuse(g, calm); g *= (s((z-1.150)/.022)*s((1.438-z)/.026)*s((.066-y)/.024)*s((.196-ax)/.024))[:, None]; g[ax <= .0015] = 0; g[b.rim] = 0; return v+g


def shapes(b, v, tri):
    """{name: movement of every vertex}, against the approved figure v. bust_1 to bust_4: the sizes. bust_lift_0 to 4 and so on: added to the size with the same number."""
    out, cc = {}, {}
    for side, sg in (('l', 1), ('r', -1)):
        g = Breast(b, v, tri, sg); k = g.free[:g.n]; z = g.z[k]; cc[side] = [round(g.volume(v)*1e6)]
        def full(X, x, V):
            d = np.zeros_like(v); d[z] = (x[:g.n]-X[:g.n])[k]; d = b.diffuse(d, 3.); d[v[:, 0]*sg <= .0015] = 0; d[b.rim] = 0; return V+d
        def tidy(d, height):
            band = (s((.030-height)/.018)*s((.075-g.near)/.02))[:, None]; d = d.copy()                 # the mesh is very dense at the fold: calm it there
            for soft in (6., 9., 9.):
                d += band*(b.diffuse(d, soft)-d)
            d *= s(v[:, 0]*sg/.013)[:, None]; d[np.linalg.norm(d, axis=1) < 4e-5] = 0; d[b.rim] = 0; return d
        for i, q in enumerate(LEVELS):
            X = v if i == 0 else (ball if 'ball' in q else outline)(b, v, sg, g.wall, g.rn, **q); zone = np.flatnonzero((g.near < .075) & (v[:, 0]*sg > -.03) & (v[:, 1] < .07)); mv = (g.near[zone] < .062) & (v[zone, 0]*sg > .003) & (v[zone, 1] < .06); pull = s((.062-g.near[zone])/.03)*s((v[zone, 0]*sg-.002)/.030)*(.25+.75*s(np.linalg.norm(X-g.wall, axis=1)[zone]/.020)); S = Slide(X, tri, zone, mv, pull) if i else None; Y = S.of(X) if S else X
            over = np.linalg.norm(Y-g.wall, axis=1)
            if i:
                out[f'bust_{i}_{side}'] = tidy(Y-v, over); cc[side].append(round(g.volume(X)*1e6))
            for name, e in FORMS.items():
                e = {a: (c[i] if isinstance(c, tuple) else c) for a, c in e.items()}; W = full(*g.form(X, q['firm'], **e), X); high = np.maximum(g.wall[:, 1]-v[:, 1], 0) if i == 0 else np.linalg.norm((X-g.wall)[:, :2], axis=1)*(np.linalg.norm(X-v, axis=1) > 1e-6)
                sink = {'lift': -RAISE[i], 'hang': HANG[i]}.get(name, 0.)
                if sink:
                    down = np.zeros_like(v); down[:, 2] = -sink*high**2*(np.linalg.norm(v-g.wall, axis=1) > .0004 if i == 0 else 1.); down[g.v[:, 0]*sg <= .0015] = 0; down = b.diffuse(down, 5.); down[b.rim] = 0; W = W+down
                out[f'bust_{name}_{i}_{side}'] = tidy(b.diffuse((S.of(W) if S else W)-Y, 5.), over)
    return out, cc
