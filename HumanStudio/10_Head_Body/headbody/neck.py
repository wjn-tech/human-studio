"""Neck piece between the R9 head and the frozen body.

Upper edge = a ring of 40 vertices of the R9 head, lower edge = the 294 rim vertices of the body, exactly. Between them a surface that
leaves the head in the direction the head already has and arrives at the body in the direction the body already has.
Every position is a fixed linear function of the head vertices, so each shape key of the face gets an exact counterpart on the neck
and the link needs no script. Nothing here writes to the head or the body."""
import numpy as np


def arc(p, front, back):
    """0..1 round a closed ring: 0 front, .5 back, both halves by their own length, so that front and back stay in the middle."""
    n = len(p); o = (np.arange(n)+front) % n; q = p[o]; s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(np.r_[q, q[:1]], axis=0), axis=1))]
    k = int((back-front) % n); u = np.empty(n); w = np.where(np.arange(n) <= k, .5*s[:-1]/s[k], .5+.5*(s[:-1]-s[k])/(s[-1]-s[k])); u[o] = w; return u


def periodic(u, at, kind='cubic'):
    """Matrix that interpolates values given at u (closed ring, 0..1) to the places `at`."""
    n = len(u); o = np.argsort(u); x = u[o]; W = np.zeros((len(at), n)); a = np.mod(at, 1.)
    if kind == 'cubic':
        W[:, o] = _spline(x, np.where(a < x[0], a+1, a)); return W
    j = np.searchsorted(x, a, side='right')-1; lo = j % n; hi = (j+1) % n; d = (x[hi]-x[lo]) % 1.; f = ((a-x[lo]) % 1.)/d; r = np.arange(len(at)); W[r, o[lo]] += 1-f; W[r, o[hi]] += f; return W


def _spline(x, at):
    """Closed cubic spline through points at x (rising, period 1): weights of the points for the places `at`."""
    n = len(x); h = np.diff(np.r_[x, x[0]+1]); I = np.eye(n); nx, pv = np.roll(np.arange(n), -1), np.roll(np.arange(n), 1); S = np.zeros((n, n)); r = np.arange(n)
    S[r, r] = 2*(h[pv]+h); S[r, pv] += h[pv]; S[r, nx] += h; slope = (I[nx]-I)/h[:, None]; M = np.linalg.solve(S, 6*(slope-slope[pv]))                # second derivatives
    k = np.searchsorted(x, at, side='right')-1; d = (at-x[k])[:, None]; H = h[k][:, None]; return I[k]+d*(slope[k]-H*(2*M[k]+M[nx[k]])/6)+d**2*M[k]/2+d**3*(M[nx[k]]-M[k])/(6*H)


def smooth(u, at, width):
    """Same, as a gaussian average over a small arc (for the directions, which carry the noise of the short rim edges)."""
    d = (np.asarray(at)[:, None]-u[None]+.5) % 1.-.5; seg = np.empty(len(u)); o = np.argsort(u); x = u[o]; seg[o] = ((np.roll(x, -1)-x) % 1.+(x-np.roll(x, 1)) % 1.)/2
    W = np.exp(-.5*(d/width)**2)*seg; return W/W.sum(1, keepdims=True)


class Topology:
    """40 columns at the head, then 80, then 160, and a last strip of triangles to the 294 rim vertices of the body, so that every rim
    vertex has its own edge going up (without one the smoothed surface would lie flat at that point)."""

    def __init__(self, ul, ur, rows):
        o = np.argsort(ul); base = ul[o]; cols = {40: base}; self.t, self.u, self.faces = [], [], []
        for k in (80, 160):
            p = cols[k//2]; m = p+((np.roll(p, -1)-p) % 1.)/2; cols[k] = np.stack([p, m], 1).ravel() % 1.
        ids = [o.copy()]; count = len(ul)                          # ring 0 = the head's own ring, local numbers 0..39
        for t, k in rows:
            ids.append(np.arange(count, count+k)); count += k; self.u.append(cols[k]); self.t.append(np.full(k, t))
        ro = np.argsort(ur); ids.append(count+ro); self.rim = count; self.count = count+len(ur)
        for a, b in zip(ids[:-2], ids[1:-1]):
            na, nb = len(a), len(b)
            for i in range(na):
                j = (i+1) % na; self.faces.append([a[i], b[i], b[j], a[j]] if na == nb else [a[i], b[2*i], b[2*i+1], b[(2*i+2) % nb], a[j]])
        a, b = ids[-2], ids[-1]; ua, ub = self.u[-1], ur[ro]; n, m = len(a), len(b); ub = np.r_[ub, ub+1]; k0 = int(np.argmin(np.abs((ub[:m]-ua[0]+.5) % 1.-.5)))
        off = np.round(ub[k0]-ua[0]); i = 0; k = k0; ua = np.r_[ua, ua[:1]+1]; ue = lambda q: ub[q % (2*m)]+2*(q//(2*m))-off    # shortest-diagonal strip
        while i < n or k < k0+m:
            if k < k0+m and (i == n or abs(ue(k+1)-ua[i]) <= abs(ue(k)-ua[i+1])):
                self.faces.append([a[i % n], b[k % m], b[(k+1) % m]]); k += 1
            else:
                self.faces.append([a[i % n], b[k % m], a[(i+1) % n]]); i += 1
        self.rows = ids

    def sharp(self):
        """The last strip stays flat between its points: its lower edge is made of the straight edges of the body's rim."""
        return [int(i) for i in self.rows[-2]]+list(range(self.rim, self.count))


def cc_limit(count, faces, sharp):
    """Matrix: control vertices -> their place on the subdivided surface (Catmull-Clark). `sharp` vertices stay where they are."""
    def step(nv, F, sh):
        E = {}
        for f, p in enumerate(F):
            for i, a in enumerate(p):
                E.setdefault((min(a, p[i-1]), max(a, p[i-1])), []).append(f)
        ek = list(E); en = {e: i for i, e in enumerate(ek)}; r, c, w = [], [], []
        def add(i, cols, ws):
            r.extend([i]*len(cols)); c.extend(cols); w.extend(ws)
        nf = len(F); fp = [(list(p), [1/len(p)]*len(p)) for p in F]
        for f, p in enumerate(F):
            add(nv+f, *fp[f])
        for e, fs in E.items():
            i = nv+nf+en[e]
            if len(fs) == 1 or (e[0] in sh and e[1] in sh):
                add(i, list(e), [.5, .5])
            else:
                add(i, list(e), [.25, .25])
                for f in fs:
                    add(i, fp[f][0], [.25*x for x in fp[f][1]])
        vf, ve = [[] for _ in range(nv)], [[] for _ in range(nv)]
        for f, p in enumerate(F):
            for a in p:
                vf[a].append(f)
        for e in ek:
            ve[e[0]].append(e); ve[e[1]].append(e)
        for a in range(nv):
            n = len(vf[a]); be = [e for e in ve[a] if len(E[e]) == 1]
            if a in sh or not n:
                add(a, [a], [1.]); continue
            if be:
                add(a, [a]+[x for e in be for x in e if x != a], [.75, .125, .125]); continue
            add(a, [a], [(n-3)/n])
            for f in vf[a]:
                add(a, fp[f][0], [x/n/n for x in fp[f][1]])
            for e in ve[a]:
                add(a, list(e), [1/n/n]*2)
        M = np.zeros((nv+nf+len(ek), nv)); np.add.at(M, (r, c), w); G = []
        for f, p in enumerate(F):
            for i, a in enumerate(p):
                G.append([a, nv+nf+en[(min(a, p[(i+1) % len(p)]), max(a, p[(i+1) % len(p)]))], nv+f, nv+nf+en[(min(a, p[i-1]), max(a, p[i-1]))]])
        return M, G
    M, G = step(count, faces, set(sharp)); nv = M.shape[0]; ed, fa = [set() for _ in range(count)], [[] for _ in range(count)]; tot = {}
    for q in G:
        a = q[0]
        if a < count:
            ed[a] |= {q[1], q[3]}; fa[a].append(q[2])
        for i in range(4):
            e = (min(q[i], q[i-1]), max(q[i], q[i-1])); tot[e] = tot.get(e, 0)+1
    r, c, w = [], [], []; sh = set(sharp)
    for a in range(count):
        n = len(fa[a]); b = [e for e in ed[a] if tot[(min(a, e), max(a, e))] == 1]
        if a in sh or not n:
            z = {a: 1.}
        elif b:
            z = {a: 2/3, b[0]: 1/6, b[1]: 1/6}
        else:
            z = {a: n*n}; z.update({e: 4. for e in ed[a]}); z.update({f: 1. for f in fa[a]}); s = n*(n+5); z = {k: x/s for k, x in z.items()}
        r += [a]*len(z); c += list(z); w += list(z.values())
    out = np.zeros((count, nv)); np.add.at(out, (r, c), w); return out@M


class Neck:
    """All places in body space (metres). up/ring/down: three neighbouring rows of the head, 40 vertices each, in ring order. rim, under,
    normal: the 294 rim vertices of the body, their neighbours one ring lower, the skin normals at the rim."""

    def __init__(self, up, ring, down, rim, under, normal, rows=((.24, 40), (.48, 40), (.74, 80), (.95, 160)), pull=(1., 1.), blur=.004):
        n = len(ring); self.ul = arc(ring, int(np.argmin(ring[:, 1])), int(np.argmax(ring[:, 1]))); front = rim[:, 1] < rim[:, 1].mean(); ax = np.abs(rim[:, 0])
        self.ur = arc(rim, int(np.argmin(ax+~front)), int(np.argmin(ax+front))); q, k = np.argmin(np.abs(self.ul-.25)), np.argmin(np.abs(self.ur-.25))
        if ring[q, 0]*rim[k, 0] < 0:                              # both rings must run the same way round
            self.ur = (1-self.ur) % 1.
        self.topo = T = Topology(self.ul, self.ur, rows); u, t = self.u, self.t = np.concatenate(T.u), np.concatenate(T.t)
        I = np.eye(n); near = np.roll(I, 1, 0)+np.roll(I, -1, 0); W = (4*I+near)/6                  # the head surface itself at the ring, and its direction down
        P = {'up': W/6, 'ring': W*4/6, 'down': W/6}; D = {'up': -W/2, 'ring': 0*W, 'down': W/2}; q = {'up': up, 'ring': ring, 'down': down}
        L, R = periodic(self.ul, u), periodic(self.ur, u, 'linear'); start = L@sum(P[k]@q[k] for k in q); slope = L@sum(D[k]@q[k] for k in q)
        gap = self.gap = np.linalg.norm(start-R@rim, axis=1); kl = pull[0]*gap/np.linalg.norm(slope, axis=1); kr = pull[1]*gap
        d = rim-under; d -= (d*normal).sum(1, keepdims=True)*normal; d /= np.linalg.norm(d, axis=1, keepdims=True); d = smooth(self.ur, u, blur)@d; d /= np.linalg.norm(d, axis=1, keepdims=True)
        h00 = 2*t**3-3*t**2+1; h10 = t**3-2*t**2+t; h01 = 1-h00; h11 = t**3-t**2
        self.A = {k: h00[:, None]*(L@P[k])+(h10*kl)[:, None]*(L@D[k]) for k in q}; self.C = h01[:, None]*(R@rim)-(h11*kr)[:, None]*d
        last = np.arange(len(u))[t == t.max()]; default = sum(self.A[k]@q[k] for k in q)[last]+self.C[last]; w = periodic(self.ur, u[last], 'linear'); nn = w@normal; nn /= np.linalg.norm(nn, axis=1, keepdims=True)
        self.C[last] -= ((default-w@rim)*nn).sum(1, keepdims=True)*nn                                  # the last strip lies in the tangent planes of the body
        self.target = {k: x.copy() for k, x in self.A.items()}, self.C.copy()
        # The surface that Blender shows lies a little inside its control points: solve for the control points whose surface is the wanted one.
        M = cc_limit(T.count, T.faces, T.sharp()); a, b, c = slice(0, n), slice(n, T.rim), slice(T.rim, T.count); S = np.linalg.inv(M[b, b])
        self.A['ring'] = self.A['ring']-M[b, a]; self.A = {k: S@x for k, x in self.A.items()}; self.C = S@(self.C-M[b, c]@rim); self.rim = rim

    def wanted(self, up, ring, down):
        A, C = self.target; return A['up']@up+A['ring']@ring+A['down']@down+C

    def inner(self, up, ring, down):
        return self.A['up']@up+self.A['ring']@ring+self.A['down']@down+self.C

    def sums(self):
        """How far the neck goes along when the whole head is moved: 1 at the head, 0 at the body."""
        return sum(a.sum(1) for a in self.A.values())
