"""The light version of a hairstyle for game engines: strips ("hair cards") with a painted texture instead of strands. NumPy only.
One strip or two for every lock of the style, a few loose ones on top and a thin cap over the scalp. The texture is painted here too: strands, their shade, transparency and relief. Nothing from outside."""
import numpy as np

from .data import NODES, at, roots
from .fill import smooth, unit

COLUMNS, CAP = 7, 1/8          # the texture has a column for the cap (an eighth) and seven strips: five full, two with single strands


def strips(S, P, level=0):
    """Vertices, quads, uv, leading strand and place along it for every vertex, directions for soft light. level 0: near, 1: middle, 2: far."""
    k = P.shape[1]; r = np.random.default_rng(4); lock = S.lock.copy(); seg, over = ((18, 2), (9, 2), (5, 2))[level]; rope = S.spec.get('rope') is not None; seg = seg if not rope else (30, 16, 9)[level]
    if level == 2:                                                   # further away several locks share one strip
        n = lock.max()+1; c = np.stack([np.stack([np.bincount(lock, P[:, j, a], n) for a in range(3)], 1) for j in (0, k//2, k-1)], 1).reshape(n, -1)/np.bincount(lock, minlength=n)[:, None]; side = np.sign(np.bincount(lock, S.tied, n)-.05); m = max(12, n//3); pick = [int(r.integers(n))]; d = np.full(n, 9.)
        for _ in range(m-1):
            d = np.minimum(d, ((c-c[pick[-1]])**2).sum(1)+4.*(side != side[pick[-1]])); pick.append(int(d.argmax()))
        lock = np.argmin(((c[:, None]-c[pick][None])**2).sum(2)+4.*(side[:, None] != side[pick][None]), 1)[lock]
    V, Q, U, at_, W, O = [], [], [], [], [], []; count = 0; few = 3 if level < 2 else 1; head = np.array([0, .075, .012])
    for l in np.unique(lock):
        i = np.flatnonzero(lock == l)
        if len(i) < few:
            continue
        m = P[i].mean(0); a = unit(np.diff(m, axis=0)); turn = np.r_[0, np.arccos(np.clip((a[1:]*a[:-1]).sum(1), -1, 1)), 0]; bent = .15 if rope else .45; w = np.r_[0, np.cumsum(np.linalg.norm(np.diff(m, axis=0), axis=1)/max(np.linalg.norm(np.diff(m, axis=0), axis=1).sum(), 1e-9)+bent*(turn[1:]+turn[:-1])/max(turn.sum()*2, 1e-9))]; t = np.interp(np.linspace(0, w[-1], seg+1), w, np.arange(k)); u = t/(k-1)          # more points where the lock bends
        q = at(P[i], np.tile(t, (len(i), 1))); c = q.mean(0); a = unit(np.gradient(c, axis=0)); o = c-head; o[:, 1] *= .35; o = unit(o-(o*a).sum(1, keepdims=True)*a); b = np.cross(a, o); x = np.einsum('nka,ka->nk', q-c, b); z = np.einsum('nka,ka->nk', q-c, o); wide = np.clip(1.9*x.std(0)+.0035, .0055, (.017, .021, .036)[level]); thick = z.std(0); wide = np.r_[wide[:1]*1.15, (wide[:-2]+2*wide[1:-1]+wide[2:])/4, wide[-1:]]; s = i[((q-c)**2).sum((1, 2)).argmin()]
        layers = [0.] if level or np.median(thick) < .0035 else [-.8, .8]; loose = level == 0 and r.random() < .22
        for h in [*layers, *([1.6] if loose else [])]:
            fly = h == 1.6; e = np.linspace(-1, 1, over); w = wide*(1.25 if fly else 1.); y = c+o*((.5*thick+.0016) if fly else h*thick)[:, None]+b*((r.uniform(-.3, .3)*wide)[:, None] if len(layers) > 1 or fly else 0); v = y[:, None]+b[:, None]*(e[None, :, None]*w[:, None, None])-o[:, None]*((e**2)[None, :, None]*w[:, None, None]*.28); f = int(r.integers(5, 7)) if fly else int(r.integers(0, 5)); m = r.random() < .5; x0 = CAP+(1-CAP)*f/COLUMNS; g = (e if m else -e)*.5+.5; V.append(v.reshape(-1, 3)); O.append(unit(o[:, None]+.55*b[:, None]*e[None, :, None]).reshape(-1, 3)); U.append(np.stack(np.broadcast_arrays(x0+(1-CAP)/COLUMNS*(.02+.96*g[None]), 1-u[:, None]), -1).reshape(-1, 2)); j, n_ = np.meshgrid(np.arange(seg), np.arange(over-1), indexing='ij'); p = count+j*over+n_; Q.append(np.stack([p, p+1, p+over+1, p+over], -1).reshape(-1, 4)); at_.append(np.full((seg+1)*over, s)); W.append(np.repeat(u, over)); count += len(V[-1])
    return np.concatenate(V), np.concatenate(Q), np.concatenate(U), np.concatenate(at_), np.concatenate(W), np.concatenate(O)


def cap(skin, tri, paint):
    """A thin layer of hair on the scalp. skin: places in the space of the head bone, paint: 0..1 for every point. -> places, triangles, directions, uv, numbers of the skin points"""
    t = tri[(paint[tri] > .30).any(1)]; i, q = np.unique(t, return_inverse=True); q = q.reshape(-1, 3); v = skin[i]; n = np.zeros_like(v); a = np.cross(v[q[:, 1]]-v[q[:, 0]], v[q[:, 2]]-v[q[:, 0]]); [np.add.at(n, q[:, j], a) for j in range(3)]; n = unit(n); x = np.arctan2(v[:, 0], v[:, 2]-.01)*3.2; x = np.abs((x/2) % 2-1); return v+n*.0012, q, n, np.c_[CAP*(.04+.92*x), .02+.96*np.clip((paint[i]-.30)/.70, 0, 1)], i


def texture(root, tip, streak=None, streaks=0., fade=.45, size=1024, seed=7):
    """-> colour with transparency (linear, size x size x 4), relief (OpenGL normals), roughness."""
    r = np.random.default_rng(seed); n = size; tone = np.zeros((n, n), np.float32); high = np.zeros((n, n), np.float32); alpha = np.zeros((n, n), np.float32); lit = np.zeros((n, n), np.float32); y = np.arange(n)
    def strand(x, w, level, light, a, b):                            # one strand from row a to row b, w: half its width in pixels
        rows = y[a:b]; xs = x[a:b]; ws = w[a:b]
        for d in range(-3, 4):
            c = np.floor(xs).astype(int)+d; ok = (c >= 0) & (c < n); q = (c+.5-xs)/np.maximum(ws, .35); f = np.clip((1-np.abs(q))*np.maximum(ws, .35)+.5, 0, 1)*np.minimum(ws/.35, 1); m = ok & (f > .02); i, j = rows[m], c[m]; g = f[m]; tone[i, j] = tone[i, j]*(1-g)+level*g; high[i, j] = np.maximum(high[i, j], (light+.3)*np.sqrt(np.clip(1-q[m]**2, 0, 1))*g); alpha[i, j] = np.maximum(alpha[i, j], g); lit[i, j] = lit[i, j]*(1-g)+(light > .8)*g
    v = y/(n-1)                                                       # 0 root, 1 tip
    for c in range(COLUMNS):
        a, b = (n*(CAP+(1-CAP)*(c+q)/COLUMNS) for q in (0, 1)); mid, half = (a+b)/2, (b-a)/2-3; full = c < 5; m = int((150 if full else 16)*size/1024); wave = [(r.uniform(-1, 1), r.uniform(.6, 2.2), r.uniform(0, 6.28)) for _ in range(5)]
        for s in range(m):
            depth = s/m; x = r.uniform(-1, 1); x = np.sign(x)*np.abs(x)**.85; g = wave[int((x+1)*2.49)]; narrow = 1-(.42 if full else .2)*v**2.2*r.uniform(.5, 1.1); own = .05*np.sin(v*6.28*r.uniform(.5, 1.6)+r.uniform(0, 6.28))+.06*g[0]*np.sin(v*6.28*g[1]+g[2]); q = mid+half*np.clip(x*narrow+own*v, -1, 1); end = int(n*(1-(r.random()**2.2)*(.45 if full else .55)-.004)); w = (r.uniform(1.0, 2.1) if full else r.uniform(.6, 1.1))*size/1024*(1-smooth(v, end/n-.30, end/n)*.93)*(.6+.4*smooth(v, 0, .04)); strand(q, w, (.50+.50*depth)*r.uniform(.80, 1.18), depth, 0, end)
    a = int(n*CAP)                                                    # the cap: from single hairs at the hairline (below) to closed hair (above)
    for s in range(int(560*size/1024)):
        u = r.random(); top = int(n*(1-u)); long = int(n*r.uniform(.25, .50)); x = r.uniform(2, a-3)+2.5*np.sin(y*.006+r.uniform(0, 6.28)); e = min(top+long, n); w = np.full(n, r.uniform(.5, .8+.7*u)*size/1024)
        if r.random() < .03+.97*u**1.6:
            strand(x, w, r.uniform(.40, .80), r.random()*.6, top, e)
    fill = np.zeros((n, n), bool); fill[:, :a] = (y[:, None] < n*.55); tone = np.where(fill & (alpha < .5), .42, tone); alpha = np.where(fill, 1., alpha)
    root, tip = np.asarray(root, float), np.asarray(tip, float); t = smooth(v, fade*.75, fade*.75+.45)[:, None]; t = np.where(np.arange(n)[None] < a, 0, t)[..., None]; col = root*(1-t)+tip*t
    if streak is not None and streaks:
        k = (lit*min(1., streaks*2.2)*smooth(v, .05, .2)[:, None])[..., None]*.7; k[:, :a] = 0; col = col*(1-k)+np.asarray(streak, float)*k
    # colours run on under the transparent parts, so no light seam shows
    know = alpha > .3; tone_ = np.where(know, tone, 0); num, den = tone_, know.astype(np.float32)
    for _ in range(6):
        for ax in (0, 1):
            num = num+np.roll(num, 1, ax)+np.roll(num, -1, ax); den = den+np.roll(den, 1, ax)+np.roll(den, -1, ax)
        num, den = num/9, den/9
    tone = np.where(know, tone, np.where(den > 1e-9, num/np.maximum(den, 1e-9), .7)); rgb = np.clip(col*tone[..., None]*1.75, 0, 1); gx = (np.roll(high, -1, 1)-np.roll(high, 1, 1))*.9; gy = (np.roll(high, -1, 0)-np.roll(high, 1, 0))*.15; N = unit(np.stack([-gx, gy, np.ones_like(gx)], -1)); rough = np.clip(.62-.16*tone, .3, .8); return np.concatenate([rgb, alpha[..., None]], -1).astype(np.float32), (N*.5+.5).astype(np.float32), rough.astype(np.float32)
