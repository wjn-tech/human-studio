"""The shoes. Own designs: no marks, side stripes or patterns of any brand. Every function returns (parts, facts).
facts: colours of the four areas, height of heel and sole, how far the skin is covered, what can be seen of the foot."""
import numpy as np

from . import kit as K
from .kit import Part
from .last import HINGE, OUTLINE, Field, Last, Stand, closed, even, offset, smooth, table, unit
from .paint import MAIN, SECOND, SOLE, TRIM, layers, noise

TOE = -.1530
HIGH = [(-.149, .026), (-.142, .033), (-.12, .0425), (-.10, .0485), (-.08, .0555), (-.06, .0655), (-.04, .078), (-.02, .088), (-.006, .084), (.008, .068), (.024, .052), (.045, .042)]          # height of a sneaker over the foot

HEELED = OUTLINE.copy(); HEELED[:5] = (.1045, .0606), (.1215, .0545), (.1296, .0385), (.1320, .015), (.1348, -.010); HEELED[18:] = (.0828, -.010), (.0810, .015), (.0795, .0385), (.0868, .0545)          # for shoes with a heel: the seat is narrower than the heel, which curves out above it


def tongue(last, foot, y0, top, w0, w1, pad=.0045, out=.0015, room=.0058, rows=28, across=11, bend=(.080, .100), rise=.0):
    """The tongue: from below the front of the opening to above the edge, padded at the top."""
    d = Field(last.d+out, foot.lo, foot.h); t = smooth(foot.Z, *bend)[None, None].astype(np.float32); d.d = d.d*(1-t)+(foot.field-room)*t; c = []
    for y in np.linspace(y0, -.030, 30):
        q = np.array([.5*(last.lat(y)+last.med(y))-.006, y, .02]); z = np.linspace(.01, .13, 400); p = np.c_[np.full(400, q[0]), np.full(400, y), z]; c.append(p[int(np.argmax(d.value(p) > 0))])
    for z in np.linspace(c[-1][2]+.004, top, 26):
        y = np.linspace(.01, -.09, 400); p = np.c_[np.full(400, .1005), y, np.full(400, z)]; c.append(p[int(np.argmax(d.value(p) > 0))])
    c = K.spline(np.array(c)[np.r_[0:30:5, 30:55:5, 55]], rows); s = np.linspace(0, 1, rows); w = (w0+(w1-w0)*smooth(s, .2, .8))*(1-.16*smooth(s, .90, 1.)); xi = np.linspace(-1, 1, across); P = c[:, None]+np.stack([xi[None]*w[:, None]/2, 0*xi[None]*w[:, None], 0*xi[None]*w[:, None]], -1)
    for _ in range(14):                                              # down onto the foot, without sliding sideways
        e, g = d(P.reshape(-1, 3)); g = g*(.15, 1, 1); P = P-(g*(e/np.maximum((g*g).sum(1), .1))[:, None]*.8).reshape(P.shape)
    N = d.normal(P.reshape(-1, 3)).reshape(P.shape); th = .0022+pad*smooth(s, .55, .85); puff = pad*.55*smooth(s, .55, .85)[:, None]*(1-np.abs(xi)[None]**4); r = np.sqrt(np.clip(1-np.abs(xi)**6, 0, 1))[None]; O = P+N*puff[..., None]*r[..., None]; I = P-N*(th[:, None]*(.25+.75*r))[..., None]; Q = np.concatenate([O, I[:, ::-1]], 1); m = Q.mean(1, keepdims=True); up = unit(P[-1]-P[-2]).mean(0); E = []
    for a in (30, 58, 80):
        E.append(m[-1]+(Q[-1]-m[-1])*np.array([.5+.5*np.cos(np.radians(a)), np.cos(np.radians(a)), np.cos(np.radians(a))])+up*np.sin(np.radians(a))*th[-1]*.6)
    return np.concatenate([Q, np.array(E)]), across


def eyelets(last, edge, ys, away=.0075):
    """Places of the holes on both sides of the opening. Returns (n, 2, 3): outer side, inner side."""
    m = int(edge[:, 1].argmin()); out = []
    for y in ys:
        two = []
        for part in (edge[:m], edge[m:]):
            q = part[part[:, 2] > .045]; q = q[(q[:, 1] < -.012)]; i = int(np.argmin(np.abs(q[:, 1]-y))); p = q[i]; n = last.normal(p[None])[0]; t = unit(q[min(i+4, len(q)-1)]-q[max(i-4, 0)]); a = unit(np.cross(n, t)); mid = last.ridge(p[1]); a = a if (p-mid)@a > 0 else -a; two.append(last.onto((p+a*away)[None])[0])
        out.append(two if two[0][0] > two[1][0] else two[::-1])
    return np.array(out)


def laces(last, holes, width=.0065, thick=.0016, bow=True, lift=.0006, seg=15, cross=True, top=None, flat=4.):
    """Laces through the holes, crossed, with a bow on top."""
    over = lambda p, a: last.onto(p, away=a, turns=5); T = []

    def band(line, up=None, w=width, taper=None, n=seg):
        l = K.spline(line, n); N = last.normal(l) if up is None else up; T.append(Part(f'lace {len(T)}', K.ribbon(l, N, w, thick, 8, flat, taper), True, lace, kind='lace', dense=.8))
    n = len(holes); a, b = holes[0]; g = last.normal(np.array([a, b])); s = np.linspace(0, 1, 7)[1:-1, None]; bar = over(a*(1-s)+b*s, thick*.5+lift); band([a-g[0]*.003, over(a[None], thick*.45)[0], *bar, over(b[None], thick*.45)[0], b-g[1]*.003])
    for i in range(n-1):
        for k in (0, 1):
            p, q = holes[i, k], holes[i+1, 1-k]; side = holes[i+1, 1-k]; far_ = p*.12+q*.88; s = np.linspace(.10, .86, 6)[:, None]; e = np.array([thick*.5+lift]*6)+(thick*1.0*np.exp(-((s[:, 0]-.5)/.2)**2) if k == (i % 2) else 0); l = np.array([last.onto((p*(1-t)+q*t)[None], away=h, turns=5)[0] for t, h in zip(s[:, 0], e)]); g0, g1 = last.normal(np.array([p, far_])); end = last.onto(far_[None], away=-.0032)[0]; band([p-g0*.0035, last.onto(p[None], away=thick*.5)[0], *l, end, last.onto((p*.04+q*.96)[None], away=-.0042)[0]])
    if bow:
        a, b = holes[-1]; m = last.onto((.5*(a+b))[None], away=thick*1.2+.0012)[0]; N = last.normal(m[None])[0]; f = unit(holes[-2].mean(0)-holes[-1].mean(0)); f = unit(f-N*(f@N))
        for k, h in ((1, a), (-1, b)):
            g0 = last.normal(h[None])[0]; band([h-g0*.0035, last.onto(h[None], away=thick*.5)[0], last.onto((h*.55+m*.45)[None], away=thick*.7)[0], m])
            x = unit((h-m)-N*((h-m)@N)); c = [m, m+x*.012+N*.0055-f*.001, m+x*.026+N*.006+f*.003, m+x*.036+N*.0015+f*.011, m+x*.031-N*.0005+f*.018, m+x*.018+N*.0022+f*.0125, m+N*.0008+f*.002]; c = np.array(c); e = last.value(c); c = c+last.normal(c)*np.maximum(thick*.7-e, 0)[:, None]; band(c, w=width*.95, n=26)
            c = np.array([m, m+x*.007+N*.002+f*.010, m+x*.013+N*.001+f*.022, m+x*.022+f*.034, m+x*.026+f*.045]); e = last.value(c); c = last.onto(c, away=thick*.7) if True else c; c[0] = m; c[1] += last.normal(c[1:2])[0]*.001; band(c, w=width*.95, n=16)
        q = K.spline([m-f*.0052-N*.0012, m-f*.0036+N*.0026, m+N*.0036, m+f*.0036+N*.0026, m+f*.0052-N*.0012], 9); T.append(Part('knot', K.ribbon(q, N, width*1.05, thick*1.7, 8, 3.), True, lace, kind='lace', dense=.8))
    return T


def lace(s):
    s.mask[:] = (0, 0, 0, 1); a, b = s.U/.0011, s.V/.0011; h = .5+.5*np.sin(2*np.pi*(a+b))*np.sin(2*np.pi*(a-b)); s.high += (.00012*h).astype(np.float32); s.shade *= (.90+.14*h).astype(np.float32); s.rough[:] = .85


def rings(last, holes, radius=.0021, tube=.0008):
    return [Part(f'eyelet {i}{k}', K.ring(last.onto(p[None], away=.0002)[0], last.normal(p[None])[0], radius, tube, 12, 6).transpose(1, 0, 2)[::-1], True, metal, kind='metal', dense=.5) for i, two in enumerate(holes) for k, p in enumerate(two)]


def metal(s): s.mask[:] = 0; s.metal[:] = 1; s.rough[:] = .26


def bed(outline, z=-.0006, n=112, look=None, inset=.0015, cup=.0, across=6):
    """The insole the foot stands on."""
    c = offset(outline, -inset); c = np.roll(c, -int(c[:, 1].argmax()), 0); c = even(c, n, marks=[np.argmin(c[:, 1])/len(c)], to=[.5]); f = z if callable(z) else (lambda x, y: np.full_like(x, z)); r = np.c_[c, f(c[:, 0], c[:, 1])+cup]; return Part('insole', K.plate(r, f, across), False, look or insole, dense=.6)


def insole(s): s.mask[:] = (0, 0, 0, 1); s.shade *= .55; s.weave(s.x, s.y, .0016, .00008, .95)


def lined(s, rows, area=TRIM, shade=.8):
    """The lining of an upper: everything after the outer rows."""
    d = (s.at-rows)*s.mm*8; on = s.at > rows; s.mask[on] = np.eye(4, dtype=np.float32)[area]; s.shade[on] = shade*(1+.08*noise(s.P, .0012, 3)[on]); s.high[on] = 0; s.rough[on] = .95; return on


def foxing(last, out, top, thick, spring=.009, heel_up=.002, rows=9, bulge=None, lip=.004, share=None):
    """A flat rubber sole with a high side: wall and tread. thick: metres below the foot, a number or function of y."""
    t = thick if callable(thick) else (lambda y: np.full_like(y, thick)); u = lambda y: -t(y)+spring*np.clip((-.088-y)/.066, 0, 1.3)**2+heel_up*np.clip((y-.045)/.028, 0, 1)**2; o = offset(last.outline, 0.); o = np.roll(o, -int(o[:, 1].argmax()), 0); zt = top if callable(top) else (lambda y: np.full_like(y, top)); share = np.r_[0., .03, np.linspace(.12, .97, rows-3), 1.] if share is None else np.asarray(share); b = bulge or (lambda q, y: 0*y); f = lambda q, y: out-(.0016 if q < .01 else 0.)-(.0009 if q > .999 else 0)+b(q, y); W_ = K.wall(o, zt, u, f, len(share), share=share); c = W_[-1].copy(); g = np.roll(c, -1, 0)-np.roll(c, 1, 0); n = unit(np.c_[g[:, 1], -g[:, 0]]); n *= np.sign(((c[:, :2]-c[:, :2].mean(0))*n).sum(1).mean()); L = c.copy(); L[:, :2] -= n*lip; L[:, 2] -= .0004; L = last.onto(L, away=-.0012, flat=True); return np.concatenate([W_, L[None]]), u


def sole_paint(rubber=.6, tread=None, lines=(), extra=None, area=SOLE):
    """How the side of a sole looks: rubber with fine lines at these heights."""
    def look(s):
        s.mask[:] = np.eye(4, dtype=np.float32)[area]; s.rubber(rubber)
        for z in lines:
            s.groove(s.z-z, .00050, .0004, .28)
        if extra:
            extra(s)
    return look


def leather_sole(s): s.mask[:] = np.eye(4, dtype=np.float32)[SOLE]; s.plain(.42); s.shade *= 1+.05*layers(s.P, .012, 6)


def low_line(last, z=.002): return K.feather(last, z)


# ---- 1 skate shoe --------------------------------------------------------------------------------------------------------------------------------
def skate(foot):
    last = Last(foot, height=HIGH, crown=2.7, room=.0032, join=.012); edge, mid = K.rim_line(last, .070, [('s', .047, .063), ('s', .027, .0575), ('s', .007, .061), ('s', -.008, .072), ('s', -.018, .0835), ('r', -.030, .0165), ('r', -.048, .0165), ('r', -.066, .016), ('r', -.080, .0125)], ('r', -.0865))
    P = K.upper(last, K.feather(last), edge, mid, rows=17); v = np.linspace(0, 1, 17); back = smooth(P[-1][:, 1], -.022, .012); puff = .0045*(np.exp(-((v-.90)/.13)**2)[:, None]*back[None]); U, rows, roll = K.finish(last, P, .0036, puff, .20, 7); holes = eyelets(last, edge, np.linspace(-.079, -.026, 6)); T, _ = tongue(last, foot, -.104, .110, .040, .050); W_, low = foxing(last, .0030, .0095, lambda y: .0145+.0015*smooth(y, -.05, .03), .008)
    dist = lambda s: s.away(edge)

    def paint(s):
        s.suede(); out = s.at <= rows+roll; stay = s.far((s.y < -.010) & (dist(s) < .0150) & out); cap = -s.y-.1105-.45*np.maximum(s.z-.010, 0)-3.2*(s.x-.106)**2
        panel = np.minimum(s.shape([(-.062, -.006), (-.054, .020), (-.040, .040), (-.018, .052), (.004, .042), (.020, .026), (.030, .004), (.026, -.012), (-.02, -.02)]), -stay-.0045); panel = np.where(out, panel, -1); k = smooth(panel, -.0003, .0003); s.shade[:] = s.shade*(1-k)+k; s.high[:] *= 1-k; s.weave(s.y, s.z, .0014, only=k); s.area(panel, SECOND, high=-.0008, rough=.86); s.stitch(-panel, .0015); s.stitch(-panel, .0034)
        cap = np.where(out, cap, -1); s.area(cap, MAIN, high=.0008); s.stitch(cap, .0016); s.stitch(cap, .0036); s.area(stay, MAIN, high=.0008); s.stitch(stay, .0016)
        heel = np.where(out, .0095+.17*np.maximum(.050-s.z, 0)-np.abs(s.x-.1045), -1)*1.; heel = np.where(s.y > .02, heel, -1); s.area(heel, SECOND, high=.0008, rough=.8); s.stitch(heel, .0016); collar = s.far((s.at > rows-1-4.2) & (s.y > -.012) & out); s.groove(collar, .0010, .0005, .30)
        for q in holes.reshape(-1, 3):
            s.hole(q, .0020)
        lined(s, rows+roll)

    def wall(s):
        sole_paint(.55, lines=(.0062, .0048))(s); h = np.sin(2*np.pi*(s.U/.0022)); on = smooth(-s.y, .112, .116)*smooth(s.z, -.0065, -.0060)*smooth(-s.z, -.0040, -.0035); s.high += (.00035*on*np.sign(h)*np.abs(h)**.5).astype(np.float32); s.shade *= (1-.12*on*(h < 0)).astype(np.float32)
    parts = [Part('upper', U, True, paint), Part('tongue', T, True, tongue_look), Part('sole wall', W_, True, wall), Part('tread', K.plate(W_[0], None), False, waffle, dense=.5), bed(last.outline)]+laces(last, holes, width=.0072, thick=.0018)
    return parts, dict(title='Skate shoes', colours=[(.028, .050, .043), (.33, .30, .24), (.72, .69, .62), (.74, .72, .67)], stand=Stand(.65, .0145), cover='shoe', shape=(last, .0036), edge=edge)


def tongue_look(s):
    c = s.U/s.U.max(); front = (c < .42) | (c > .985); s.weave(s.x, s.z-s.y, .0014); s.mask[:] = (0, 0, 0, 1); s.shade *= .8; f = s.far(c < .47); s.area(f, SECOND); s.shade /= np.where(c < .47, .8, 1); s.stitch(np.minimum(f, s.V.max()-s.V-.001), .0022, only=s.P[..., 2] > 0)


def waffle(s):
    s.mask[:] = (0, 0, 1, 0); s.rubber(.6); a, b = (s.x+s.y)/.0066, (s.x-s.y)/.0066; s.tread(1-smooth(np.maximum(np.abs((a % 1)-.5), np.abs((b % 1)-.5)), .36, .43), .0016)


# ---- 2 running shoe ------------------------------------------------------------------------------------------------------------------------------
def runner(foot):
    out = OUTLINE.copy(); out[9:13, 1] += (-.001, -.003, -.003, -.002); out[13, 0] += .001; h = [(-.153, .022), (-.145, .031), (-.125, .040), (-.105, .046), (-.085, .053), (-.065, .063), (-.045, .075), (-.025, .087), (-.008, .082), (.006, .066), (.022, .050), (.045, .040)]
    last = Last(foot, out, h, crown=2.45, room=lambda y, z: .0026+.0014*smooth(z, .05, .08), join=.012); edge, mid = K.rim_line(last, .078, [('s', .052, .070), ('s', .036, .0585), ('s', .014, .056), ('s', -.004, .067), ('s', -.016, .0815), ('r', -.028, .0150), ('r', -.046, .0145), ('r', -.062, .0135), ('r', -.074, .0105)], ('r', -.080)); P = K.upper(last, K.feather(last), edge, mid, rows=17); v = np.linspace(0, 1, 17); back = smooth(P[-1][:, 1], -.020, .012); puff = .0038*(np.exp(-((v-.88)/.13)**2)[:, None]*back[None]); flare = .0045*smooth(v, .86, 1.)[:, None]*smooth(P[-1][:, 1], .042, .058)[None]; U, rows, roll = K.finish(last, P, .0032, puff+flare, .20, 7)
    holes = eyelets(last, edge, np.linspace(-.073, -.025, 6), .0070); T, _ = tongue(last, foot, -.098, .108, .036, .046, pad=.0035); th = lambda y: .0165+.0857*np.maximum(y+.0800, 0); top = table([(-.17, .014), (-.150, .0125), (-.13, .009), (-.10, .0075), (-.07, .0085), (-.04, .0125), (-.01, .0145), (.02, .0125), (.05, .0165), (.09, .022)])
    bulge = lambda q, y: .0042*smooth(y, -.02, .04)*np.exp(-((q-.32)/.28)**2)+.0026*np.exp(-((y+.095)/.035)**2)*np.exp(-((q-.35)/.3)**2)-.0016*np.exp(-((q-.70)/.10)**2)*smooth(y, -.12, -.02)+.0050*smooth(y, .045, .075)*np.exp(-((q-.35)/.25)**2)-.0022*(q < .02); W_, low = foxing(last, .0026, top, th, .016, .0050, rows=15, bulge=bulge, share=np.r_[0, .03, np.linspace(.09, .98, 11), 1.])
    dist = lambda s: s.away(edge); dtop = top

    def paint(s):
        out = s.at <= rows+roll; vent = smooth(-s.y, .058, .072)*smooth(s.z, .016, .026); s.knit(s.uu, s.V, .0024, .00026, holes=vent*.9); wave = np.sin(2*np.pi*(s.y+.35*s.z)/.0120); side = smooth(s.y, -.052, -.030)*smooth(-s.y, -.030, -.012)*smooth(s.z, .010, .018)*smooth(-s.z, -.058, -.044); s.high += (.00035*side*smooth(wave, -.2, .6)).astype(np.float32); s.shade *= (1-.13*side*smooth(-wave, .0, .6)).astype(np.float32)
        toe = np.where(out, .0195+.0105*smooth(-s.y, .130, .150)-s.z-.30*np.maximum(s.y+.118, 0)-.6*np.maximum(-.100-s.y, 0)*0, -1)*1.; toe = np.where(s.y < -.055, toe, -1); s.area(toe, SECOND, high=.0004, rough=.38); stay = s.far((s.y < -.008) & (dist(s) < .0135) & out); s.area(stay, SECOND, high=.0005, rough=.45); s.stitch(stay, .0014)
        heel = np.where(out, s.shape([(.022, -.010), (.030, .014), (.040, .034), (.052, .050), (.075, .058), (.10, .04), (.10, -.02), (.05, -.03)]), -1); s.area(heel, SECOND, high=.0006, rough=.42); s.stitch(heel, .0016); collar = s.far((s.at > rows-1-4.6) & (s.y > -.012) & out); s.groove(collar, .0010, .0005, .28)
        for q in holes.reshape(-1, 3):
            s.hole(q, .0018)
        lined(s, rows+roll)

    def wall(s):
        q = (s.V/np.maximum(s.V[-1:], 1e-4)); s.mask[:] = (0, 0, 1, 0); s.rubber(.72); a = s.far(q < .155); s.area(a, TRIM, high=.0005, rough=.6, shade=.35)
        for k in range(4):
            s.groove((q-(.30+.115*k+.05*np.sin(2*np.pi*(s.y+.03*k)/.16)))*.026*smooth(s.y, -.10-.012*k, -.06)+.02*(1-smooth(s.y, -.10-.012*k, -.06)), .0011, .0009, .34)

    def under(s):
        s.mask[:] = (0, 0, 0, 1); s.rubber(.6); s.shade *= .35; a, b = s.x/.0125, s.y/.0125+.35*np.abs(((s.x/.0125) % 1)-.5); d = np.maximum(np.abs((a % 1)-.5), np.abs((b % 1)-.5)); s.tread(1-smooth(d, .34, .42), .0022); m = smooth(np.abs(s.x-.106), .0135, .0115)*smooth(s.y, -.085, -.07)*smooth(-s.y, -.04, -.028); s.mask += ((0, 0, 1, 0)-s.mask)*m[..., None].astype(np.float32); s.shade += (.95-s.shade)*m; s.high *= 1-m
    loop = K.spline([last.heel(.066)+(0, .0010, 0), last.heel(.074)+(0, .0065, 0), last.heel(.083)+(0, .0100, .001), last.heel(.0835)+(0, .0050, .0045), last.heel(.078)+(0, .0022, .0035)], 12); parts = [Part('upper', U, True, paint), Part('tongue', T, True, tongue_look), Part('sole wall', W_, True, wall), Part('tread', K.plate(W_[0], None), False, under, dense=.5), bed(last.outline), Part('pull tab', K.ribbon(loop, np.gradient(loop, axis=0)[:, [0, 2, 1]]*(0, -1, 1), .0095, .0012, 8, 5.), True, lace, dense=.6)]+laces(last, holes, width=.0046, thick=.0021, flat=2.4)
    return parts, dict(title='Running shoes', colours=[(.60, .62, .64), (.055, .075, .13), (.86, .86, .84), (.80, .22, .085)], stand=Stand(4.9, .0165), cover='shoe', shape=(last, .0032), edge=edge)


# ---- 3 high sneaker ------------------------------------------------------------------------------------------------------------------------------
def high_top(foot):
    last = Last(foot, height=[(y, z+.0015) for y, z in HIGH], crown=2.7, room=lambda y, z: .0034+.0035*smooth(z, .06, .12), join=.012, soft=2.); edge, mid = K.rim_line(last, .137, [('s', .036, .134), ('s', .018, .131), ('f', .140, .021), ('f', .128, .0150), ('f', .110, .0150), ('r', -.036, .0155), ('r', -.056, .0155), ('r', -.074, .0145), ('r', -.086, .011)], ('r', -.092)); P = K.upper(last, K.feather(last), edge, mid, rows=25); v = np.linspace(0, 1, 25); back = smooth(P[-1][:, 1], -.030, .010); puff = .0042*((np.exp(-((v-.93)/.07)**2)+.8*np.exp(-((v-.76)/.07)**2))[:, None]*back[None]); U, rows, roll = K.finish(last, P, .0036, puff, .080, 8)
    m = int(edge[:, 1].argmin()); sides = []
    for part in (edge[:m], edge[m:]):
        q = part[(part[:, 1] < -.010)]; q = q if q[0, 2] < q[-1, 2] else q[::-1]; l = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]; g = np.stack([np.interp(np.linspace(.013, l[-1]-.010, 8), l, q[:, k]) for k in range(3)], 1); t = unit(np.gradient(g, axis=0)); n = last.normal(g); a = np.cross(n, t); a *= np.sign((a[:, 0]*(g[:, 0]-.1005)).sum()); sides.append(last.onto(g+a*.0078))
    holes = np.stack(sides if sides[0][:, 0].mean() > sides[1][:, 0].mean() else sides[::-1], 1); T, _ = tongue(last, foot, -.108, .158, .042, .052, pad=.0040, bend=(.10, .13), rows=34); W_, low = foxing(last, .0030, .0110, lambda y: .0150+.002*smooth(y, -.05, .03), .008); dist = lambda s: s.away(edge)

    def paint(s):
        out = s.at <= rows+roll; s.grain(.0019, .00006, .42); stay = s.far((s.y < -.004) & (dist(s) < .0155) & out & (np.abs(s.x-.1005) < .06) & ((s.z < .128) | (s.y < -.012))); cap = np.where(out, -s.y-.1080-.35*np.maximum(s.z-.010, 0)-3.0*(s.x-.106)**2, -1); s.area(cap, SECOND, high=.0008); s.stitch(cap, .0016); dots = np.hypot(((s.x-.104)/.0062) % 1-.5, ((s.y+.1335)/.0062) % 1-.5)*.0062; vamp = smooth(np.abs(s.x-.104), .0190, .0175)*smooth(s.y, -.134, -.1325)*smooth(-s.y, .1210, .1222)*out*smooth(s.z, .024, .028); s.shade *= 1-.85*vamp*smooth(.0011-dots, -.0003, .0003); s.high -= (.0008*vamp*smooth(.0011-dots, -.0003, .0003)).astype(np.float32)
        s.area(stay, MAIN, high=.0009); s.stitch(stay, .0016); s.stitch(stay, .0034); heel = np.where(out, s.shape([(.012, -.012), (.022, .018), (.034, .040), (.040, .064), (.052, .078), (.09, .080), (.10, .03), (.10, -.02), (.05, -.03)]), -1); s.area(heel, SECOND, high=.0009); s.stitch(heel, .0016); s.stitch(heel, .0034); band = np.where(out, s.shape([(-.052, -.010), (-.044, .016), (-.026, .044), (-.010, .066), (.004, .084), (.018, .083), (.010, .060), (-.008, .034), (-.020, .008), (-.022, -.012)]), -1); band = np.minimum(band, -stay-.001); s.area(band, SECOND, high=.0008); s.stitch(band, .0016)
        for z0 in (.0,):
            g = s.far((s.at > rows-1-7.6) & (s.y > -.006) & out); s.groove(g, .0010, .0005, .28); g = s.far((s.at > rows-1-3.4) & (s.y > -.006) & out); s.groove(g, .0010, .0005, .24)
        for q in holes.reshape(-1, 3):
            s.hole(q, .0020)
        lined(s, rows+roll)
    parts = [Part('upper', U, True, paint), Part('tongue', T, True, tongue_leather), Part('sole wall', W_, True, sole_paint(.55, lines=(.0072, -.0085))), Part('tread', K.plate(W_[0], None), False, waffle, dense=.5), bed(last.outline)]+laces(last, holes, width=.0068, thick=.0018)
    return parts, dict(title='High sneakers', colours=[(.78, .77, .74), (.36, .035, .045), (.80, .79, .75), (.78, .77, .74)], stand=Stand(.85, .0150), cover='shoe', shape=(last, .0036), edge=edge)


def tongue_leather(s):
    c = s.U/s.U.max(); s.grain(.0019, .00006, .45); s.mask[:] = (0, 0, 0, 1); f = s.far(c < .47); s.area(f, MAIN); s.stitch(np.minimum(f, s.V.max()-s.V-.001), .0024)


# ---- 4 house slipper -----------------------------------------------------------------------------------------------------------------------------
def front_part(last, y0, y1, mid, z0=-.003, z1=.006, n=72, rows=15, turns=260):
    """An upper that covers only the front of the foot. y0, y1: where it begins on the outer and inner side, mid: foremost point of its opening on the ridge."""
    c = K.feather(last, z0); c = np.roll(c, -int(c[:, 1].argmax()), 0); c = c if c[len(c)//4, 0] > .105 else np.r_[c[:1], c[1:][::-1]]; t = int(c[:, 1].argmin()); i = np.argmin(np.abs(c[:t, 1]-y0)); j = t+np.argmin(np.abs(c[t:, 1]-y1)); low = even(c[i:j+1], n, wrap=False); a, b = last.side(y0+.004, z1, True), last.side(y1+.004, z1, False); m = last.ridge(mid); q = [a]
    for u in (.18, .36, .52, .68, .84):
        y = y0+.004+(mid-y0-.004)*u**1.5; q.append(last.onto((a*(1-u)+m*u+(0, y-(a*(1-u)+m*u)[1], .012*np.sin(np.pi*u)))[None])[0])
    r = []
    for u in (.84, .68, .52, .36, .18):
        y = y1+.004+(mid-y1-.004)*u**1.5; r.append(last.onto((b*(1-u)+m*u+(0, y-(b*(1-u)+m*u)[1], .012*np.sin(np.pi*u)))[None])[0])
    high = last.onto(K.spline(np.array([*q, m, *r, b]), 600), turns=4); k = int(np.argmin(np.linalg.norm(high-m, axis=1)))/599; h = even(high, n, marks=[k], to=[float((t-i)/(j-i))], wrap=False); s = np.linspace(0, 1, rows); P = low[None]*(1-s)[:, None, None]+h[None]*s[:, None, None]; P[1:-1] = last.onto(P[1:-1].reshape(-1, 3), turns=14).reshape(rows-2, n, 3)
    for k in range(turns):
        P[1:-1, 1:-1] += .5*(.4*.5*(P[1:-1, 2:]+P[1:-1, :-2])+.6*.5*(P[:-2, 1:-1]+P[2:, 1:-1])-P[1:-1, 1:-1]); P[1:-1, 0] += .5*(.5*(P[:-2, 0]+P[2:, 0])-P[1:-1, 0]); P[1:-1, -1] += .5*(.5*(P[:-2, -1]+P[2:, -1])-P[1:-1, -1])
        if k % 4 == 3 or k > turns-4:
            P[1:-1] = last.onto(P[1:-1].reshape(-1, 3), turns=2).reshape(rows-2, n, 3)
    return P, high


def slipper(foot):
    out = offset(closed(OUTLINE, 400), .0035); h = [(-.153, .030), (-.145, .038), (-.125, .048), (-.10, .055), (-.08, .063), (-.06, .073), (-.04, .085), (-.02, .094), (-.005, .070), (.01, .040), (.03, .030)]; last = Last(foot, out, h, crown=2.5, room=.0050, join=.014, soft=2.4); P, edge = front_part(last, -.018, -.012, -.040); r = noise(P, .008, 3)*.0009+noise(P, .0045, 4)*.0007; U, rows, roll = K.finish(last, P, .0062, r+.0010, .20, 7, wrap=False); N = 150; e = even(edge, N, wrap=False); e = np.r_[e[:1]-(0, 0, .006), e, e[-1:]-(0, 0, .006)]; rad = .0062+.0010*noise(e, .006, 5); roll_ = K.tube(last, e, rad, 14, False, away=-.0010); roll_ = roll_+((noise(roll_, .005, 8)*.0011)[..., None]*unit(roll_-roll_.mean(1, keepdims=True)))
    W_, low = foxing(last, .0022, lambda y: .0035+0*y, lambda y: .0115+.0035*smooth(y, -.06, .02), .010, .002, rows=8, bulge=lambda q, y: .0016*np.sin(np.pi*np.clip(q, 0, 1))); L = W_[-2].copy(); I = offset(last.outline, 0)
    ring_ = W_[-2]; W_ = W_[:-1]; c = ring_[:, :2]; bed_ = lambda x, y: .0005+.0025*0*x; ins = bed(last.outline, lambda x, y: np.full_like(x, .0006), inset=-.0012, look=plush_bed, across=10); ins.P[:, :, 2] += .0010*noise(ins.P, .006, 2)

    def paint(s): s.plush(); lined(s, rows+roll, TRIM, 1.) if False else None; on = s.at > rows+roll; s.mask[on] = (0, 1, 0, 0)
    def fluff(s): s.plush(.0040, .0018); s.mask[:] = (0, 1, 0, 0)
    parts = [Part('upper', U, False, paint), Part('fluffy edge', roll_, True, fluff, dense=.9), Part('sole wall', W_, True, sole_paint(.8, lines=(-.0030,))), Part('tread', K.plate(W_[0], None), False, dots, dense=.45), ins]
    return parts, dict(title='House slippers', colours=[(.56, .33, .30), (.80, .74, .66), (.62, .56, .49), (.80, .74, .66)], stand=Stand(1.5, .0115), cover='front', edge=edge, shape=(last, .0062), nap=1.)


def plush_bed(s): s.plush(.0036, .0010); s.mask[:] = (0, 1, 0, 0)


def dots(s): s.mask[:] = (0, 0, 1, 0); s.rubber(.75); a, b = s.x/.0062, s.y/.0062; s.tread(smooth(.30-np.hypot((a % 1)-.5, (b % 1)-.5), -.05, .05), .0012)


# ---- 5 slides ------------------------------------------------------------------------------------------------------------------------------------
def band(last, side0, side1, ridge, z0=-.004, rows=11, cols=36, lift=.0, dip=0.):
    """A strap across the foot. side0/side1: (y front, y back) where it leaves the sole on the outer and inner side, ridge: the same on the back of the foot. Returns outer net: rows along the foot, columns across."""
    R = []
    for k in np.linspace(0, 1, rows):
        a, b, m = (np.array(q)[0]*(1-k)+np.array(q)[1]*k for q in (side0, side1, ridge)); p = [last.side(a, z0, True)]
        A, B = last.side(a, z0, True), last.side(b, z0, False); M = last.ridge(m); c = [A]
        for u in np.linspace(.12, .88, 7):
            q = A*(1-u)**2+2*u*(1-u)*(2*M-.5*(A+B))+B*u*u; c.append(last.onto(q[None], away=lift)[0])
        c.append(B); R.append(even(last.onto(K.spline(np.array(c), 300), away=lift, turns=3), cols, wrap=False))
    return np.array(R).transpose(0, 1, 2)


def slides(foot):
    out = offset(closed(OUTLINE, 400), .0040); h = [(-.153, .028), (-.14, .036), (-.12, .043), (-.10, .050), (-.08, .057), (-.06, .066), (-.04, .078), (-.02, .085), (-.005, .060), (.01, .034), (.03, .026)]; last = Last(foot, out, h, crown=2.6, room=.0016, join=.010); O = band(last, (-.104, -.030), (-.104, -.030), (-.092, -.042), z0=-.0055); N = last.normal(O.reshape(-1, 3)).reshape(O.shape); th = .0052*np.ones(O.shape[:2]); O = O+N*.0030; Q = K.slab(O.transpose(1, 0, 2), N.transpose(1, 0, 2), th.T, 4)
    cup = lambda x, y: .0070*smooth(np.abs((x-.5*(last.lat(y)+last.med(y)))/np.maximum(.5*(last.lat(y)-last.med(y)), .01)), .55, 1.05)**1.6+.0045*smooth(y, .040, .074)+.0035*smooth(-y, .125, .155); t = lambda y: .0165+.0060*smooth(y, -.06, .03); o = closed(out, 224); o = np.roll(o, -int(o[:, 1].argmax()), 0); W_, low = foxing(last, .0006, lambda y: .0085+.0035*smooth(y, .03, .07), t, .011, .003, rows=11, bulge=lambda q, y: .0022*np.sin(np.pi*np.clip(q, 0, 1))-.0012*(q > .9)); W_ = W_[:-1]; rim = W_[-1]; n = len(rim); inner = rim.copy(); inner[:, :2] = offset(rim[:, :2], -.0040); inner[:, 2] -= .0004; ins = K.plate(inner, None, 14); g = lambda x, y: -.0012+cup(x, y); w = np.linspace(0, 1, 15)[:, None]; edge_ = np.minimum(w, 1-w); ins[..., 2] = np.where((w > 0) & (w < 1), np.minimum(g(ins[..., 0], ins[..., 1]), ins[..., 2]+0*w), ins[..., 2]); W_ = np.concatenate([W_, inner[None]])

    def strap(s): s.rubber(.5); s.mask[:] = (1, 0, 0, 0); c = s.U/s.U.max(); w = s.V/s.V.max(); f = c < .46; d = np.where(f, np.minimum(c, .46-c)*s.U.max(), -1); s.groove(d-.0050, .0010, .0008, .25); a = np.where(f, smooth(d, .0062, .0070), 0); h = np.sin(2*np.pi*(c*s.U.max()/.0048+.6*np.sin(2*np.pi*w*2.))); s.high += (.00055*a*smooth(h, -.3, .3)).astype(np.float32); s.shade *= (1-.10*a*(1-smooth(h, -.3, .3))).astype(np.float32); s.area(np.where(a > .5, (h-.0)*.001, -1), SECOND, rough=.5) if False else None
    def footbed(s): s.rubber(.62); s.mask[:] = (0, 0, 1, 0); r = np.sin(2*np.pi*(s.y+.004*np.sin(2*np.pi*(s.x-.105)/.05))/.0042); k = smooth(-np.abs(s.x-.106), -.034, -.028)*smooth(s.y, -.140, -.130)*smooth(-s.y, -.058, -.048); s.high += (.00050*k*smooth(r, -.4, .4)).astype(np.float32); s.shade *= (1-.14*k*(1-smooth(r, -.4, .4))).astype(np.float32)
    parts = [Part('strap', Q, True, strap), Part('sole wall', W_, True, sole_paint(.62, lines=(-.0065,))), Part('tread', K.plate(W_[0], None), False, zigzag, dense=.45), Part('footbed', ins, False, footbed, dense=.8)]
    return parts, dict(title='Slides', colours=[(.030, .032, .036), (.030, .032, .036), (.030, .032, .036), (.7, .7, .7)], stand=Stand(2.6, .0165), cover='open')


def zigzag(s): s.mask[:] = (0, 0, 1, 0); s.rubber(.6); h = np.sin(2*np.pi*(s.y+.0030*np.abs(((s.x/.012) % 1)*4-2))/.0060); s.tread(smooth(h, -.5, -.1), .0016)


# ---- 6 pumps -------------------------------------------------------------------------------------------------------------------------------------
POINTED = np.array([(.1045, .0572), (.1195, .0514), (.1268, .0370), (.1296, .015), (.1315, -.010), (.1375, -.035), (.1425, -.060), (.1442, -.082), (.1405, -.106), (.1290, -.131), (.1120, -.154), (.0995, -.1665), (.0880, -.1570), (.0765, -.135), (.0690, -.110), (.0668, -.084), (.0720, -.056), (.0805, -.030), (.0845, -.010), (.0830, .015), (.0822, .0370), (.0894, .0514)])


def heel_look(rubber=.0045, stand=None, gloss=.12, area=MAIN):
    def look(s):
        s.mask[:] = np.eye(4, dtype=np.float32)[area]; s.plain(gloss); z = stand.rear(s.P)[..., 2]; d = s.far(z < rubber); s.area(d, SOLE, rough=.7); s.groove(z-rubber, .0003, .0002, .4)
    return look


def lid(s): s.mask[:] = (0, 0, 1, 0); s.rubber(.7); s.shade *= .7


def pumps(foot):
    st = Stand(19., .0030, 0., 20.); h = [(-.1660, .008), (-.158, .0160), (-.145, .0235), (-.125, .0310), (-.105, .0375), (-.085, .0430), (-.065, .049), (-.045, .052), (-.02, .048), (.0, .034), (.02, .018), (.04, .010), (.06, .007)]; last = Last(foot, POINTED, h, crown=2.35, room=lambda y, z: .0011-.0066*smooth(-y, .104, .122), join=.009, soft=2.4); edge, mid = K.rim_line(last, .0500, [('s', .046, .0420), ('s', .022, .0335), ('s', -.018, .0300), ('s', -.045, .0315), ('s', -.068, .0350), ('r', -.0890, .0210), ('r', -.0985, .0110)], ('r', -.1015), fair=.0090)
    P = K.upper(last, K.feather(last, .0005), edge, mid, n=120, rows=13); U, rows, roll = K.finish(last, P, .0015, None, .20, 6, 2); W_, low = foxing(last, .0002, lambda y: .0012+0*y, lambda y: .0030-.0004*smooth(y, -.07, -.03), .0035, 0., rows=6, share=[0, .15, .5, .85, 1.], lip=.002); o = offset(last.outline, -.0012); B, L = K.block(st, o, low, (float(st.rear(np.array([.1045, .0455, 0]))[1]), .0052, .0050, 2.7), .0265, lambda t: .10*t+.90*t**4.2, rows=16, lean=-.0012)

    def paint(s): s.plain(.13); out = s.at <= rows+roll; d = s.far(out & (s.at > rows-.9)); s.groove(s.far(s.at <= rows-1.35), .0004, .00025, .22); lined(s, rows+roll, TRIM, .95)
    parts = [Part('upper', U, True, paint), Part('sole edge', W_, True, leather_sole, dense=.8), Part('sole', K.plate(W_[0], None), False, leather_sole, dense=.6), Part('heel', B, True, heel_look(.0040, st)), Part('heel tip', L, True, lid, dense=.6), bed(last.outline, look=leather_bed, inset=.0010)]
    return parts, dict(title='High heels', colours=[(.200, .006, .012), (.200, .006, .012), (.030, .026, .024), (.50, .33, .22)], stand=st, cover='shoe', edge=edge, shape=(last, .0016))


def leather_bed(s): s.mask[:] = (0, 0, 0, 1); s.plain(.5); s.shade *= .95


# ---- 7 sandals with a block heel -----------------------------------------------------------------------------------------------------------------
def patch(last, low, high, rows, turns=200, away=0.):
    """A net between two open curves with the same number of places."""
    n = len(low); s = np.linspace(0, 1, rows); P = low[None]*(1-s)[:, None, None]+high[None]*s[:, None, None]; P[1:-1] = last.onto(P[1:-1].reshape(-1, 3), turns=14, away=away).reshape(rows-2, n, 3)
    for k in range(turns):
        P[1:-1, 1:-1] += .5*(.4*.5*(P[1:-1, 2:]+P[1:-1, :-2])+.6*.5*(P[:-2, 1:-1]+P[2:, 1:-1])-P[1:-1, 1:-1])
        for j in (0, -1):
            P[1:-1, j] += .5*(.5*(P[:-2, j]+P[2:, j])-P[1:-1, j])
        if k % 4 == 3 or k > turns-4:
            P[1:-1] = last.onto(P[1:-1].reshape(-1, 3), turns=2, away=away).reshape(rows-2, n, 3)
    return P


def strap_part(name, last, O, thick, look, away=.0004, edge=3, dense=1.):
    """A strap out of its outer net (rows along the foot, columns across)."""
    N = last.normal(O.reshape(-1, 3)).reshape(O.shape); O = O+N*(thick+away); Q = K.slab(O.transpose(1, 0, 2), N.transpose(1, 0, 2), thick, edge); return Part(name, Q, True, look, dense=dense)


def strap_look(cols, area=MAIN, stitched=True):
    """Leather on the outside, lining on the inside, a seam along the borders."""
    def paint(s):
        s.grain(.0016, .00005, .40); f = s.uu/s.uu.max(); P_ = s.part.P; l = np.linalg.norm(np.diff(np.concatenate([P_, P_[:, :1]], 1), axis=1), axis=2).mean(0); share = float(l[:cols-1].sum()/l.sum()); on = f < share; s.mask[:] = np.eye(4, dtype=np.float32)[area]; back = (f > share+.04) & (f < .96); s.mask[back] = (0, 0, 0, 1); s.high[back] = 0
        if stitched:
            s.stitch(s.far(on), .0016)
    return paint


def sandals(foot, evening=False):
    """evening: on a thin high heel, one wide band over the toes, smooth satin."""
    st = Stand(19., .0045, 0., 20.) if evening else Stand(13., .0055, 0., 14.); o = offset(closed(HEELED, 400), -.0008); o[:, 1] = np.where(o[:, 1] < -.1, -.1+(o[:, 1]+.1)*.955, o[:, 1]); last = Last(foot, o, [(-.150, .006), (-.12, .008), (0, .010), (.05, .012)], crown=2.6, room=.0010, join=.004, soft=1.5); W_, low = foxing(last, .0006, lambda y: .0008+0*y, lambda y: st.sole-.0012*smooth(y, -.07, -.03), .0025, 0., rows=6, share=[0, .12, .5, .88, 1.], lip=.004)
    base = last; last = Last(foot, offset(o, -.0006), [(-.150, .010), (-.135, .018), (-.12, .0265), (-.105, .034), (-.09, .0405), (-.075, .046), (-.06, .050), (-.04, .046), (-.01, .032), (.02, .016), (.05, .010)], crown=2.3, room=.0016, join=.010, soft=3.2)
    parts = [Part('sole edge', W_, True, leather_sole, dense=.8), Part('sole', K.plate(W_[0], None), False, leather_sole, dense=.5), bed(base.outline, -.0003, look=leather_bed, inset=.0006)]; side = (lambda n: satin_strap(n)) if evening else strap_look
    if evening:
        B, L = K.block(st, offset(o, -.0004), low, (float(st.rear(np.array([.1045, .0455, 0]))[1]), .0050, .0048, 2.7), .0265, lambda t: .10*t+.90*t**4.2, rows=16, lean=-.0012); parts += [Part('heel', B, True, heel_look(.0040, st, .34)), Part('heel tip', L, True, lid, dense=.6)]; a = band(last, (-.1130, -.0745), (-.1200, -.0865), (-.1155, -.0775), z0=-.0020, rows=13, cols=34); parts.append(strap_part('toe strap', last, a, .0018, side(13)))
    else:
        B, L = K.block(st, offset(o, -.0004), low, (float(st.rear(np.array([.1045, .040, 0]))[1]), .0155, .0150, 4.2), .0165, lambda t: .10*t+.90*t**1.5, rows=9); parts += [Part('heel', B, True, stacked(st)), Part('heel tip', L, True, lid, dense=.6)]
        a = band(last, (-.1135, -.0985), (-.1190, -.1035), (-.1150, -.1000), z0=-.0020, rows=7, cols=30); p = strap_part('toe strap', last, a, .0018, strap_look(7)); parts.append(p); a = band(last, (-.0800, -.0665), (-.0960, -.0825), (-.0850, -.0715), z0=-.0020, rows=7, cols=30); parts.append(strap_part('second strap', last, a, .0018, strap_look(7)))
    c = K.feather(last, -.0015); c = np.roll(c, -int(c[:, 1].argmin()), 0); c = c if c[len(c)//4, 0] > .105 else np.r_[c[:1], c[1:][::-1]]; k = int(c[:, 1].argmax()); i, j = np.argmin(np.abs(c[:k, 1]-.012)), k+np.argmin(np.abs(c[k:, 1]-.012)); lowc = even(c[i:j+1], 36, wrap=False); q = [last.side(.0145, .010, True), last.side(.024, .030, True), last.side(.040, .042, True), last.heel(.0485), last.side(.040, .042, False), last.side(.024, .030, False), last.side(.0145, .010, False)]; high = last.onto(K.spline(np.array(q), 400), turns=4); cup = patch(last, lowc, even(high, 36, wrap=False), 11); parts.append(strap_part('heel cup', last, cup, .0018, side(11)))
    e, _ = K.rim_line(last, .0935, [('s', .022, .0930)], ('f', .0985)); e = even(e, 64); n = last.normal(e); al = unit(np.roll(e, -1, 0)-np.roll(e, 1, 0)); up = unit(np.cross(n, al)); up *= np.sign(up[:, 2:]); sh = np.linspace(-.5, .5, 5)[:, None, None]; r = last.onto((e[None]+up[None]*sh*.0095).reshape(-1, 3), turns=4, away=.0022).reshape(5, 64, 3); nn = last.normal(r.reshape(-1, 3)).reshape(r.shape); ring_ = np.concatenate([r, (r-nn*.0018)[::-1], r[:1]]); parts.append(Part('ankle strap', ring_, True, satin_ring if evening else ankle_look, dense=1.)); b = K.spline([last.heel(.040), last.heel(.055), last.heel(.072), last.heel(.0915)], 14); parts.append(Part('back strap', K.ribbon(b+last.normal(b)*.0016, last.normal(b), np.linspace(.013, .0105, 14), .0019, 10, 5.), True, satin if evening else plain_leather))
    m = r[2, 9]; nm = last.normal(m[None])[0]; t = unit(r[2, 10]-r[2, 8]); u = np.cross(nm, t); a = 2*np.pi*np.arange(24)/24; g = lambda v: np.sign(v)*np.abs(v)**.45; path = m+nm*.0012+t[None]*(g(np.cos(a))*.0068)[:, None]+u[None]*(g(np.sin(a))*.0075)[:, None]; d = unit(np.roll(path, -1, 0)-np.roll(path, 1, 0)); w = np.cross(d, nm); q = 2*np.pi*np.arange(8)/8; tube = path[None]+.0009*(np.cos(q)[:, None, None]*nm+np.sin(q)[:, None, None]*w[None]); parts.append(Part('buckle', tube, True, metal, dense=.5)); pin = K.spline([m-t*.0068+nm*.0012, m+nm*.0024, m+t*.0068+nm*.0022], 6); parts.append(Part('pin', K.ribbon(pin, nm, .0014, .0014, 6, 2.), True, metal, dense=.5))
    if evening:
        return parts, dict(title='Evening sandals', colours=[(.012, .098, .062), (.012, .098, .062), (.010, .060, .040), (.40, .27, .17)], stand=st, cover='open', gold=True)
    return parts, dict(title='Block heel sandals', colours=[(.235, .092, .036), (.235, .092, .036), (.13, .065, .032), (.52, .34, .21)], stand=st, cover='open', gold=True)


def satin(s): s.plain(.34); s.high += (.00002*np.sin(2*np.pi*(s.U+s.V)/.0007)).astype(np.float32)


def satin_strap(cols):
    leather = strap_look(cols, stitched=False)

    def look(s): leather(s); s.high[:] = 0; s.shade[:] = np.where(s.mask[..., 0] > .5, 1., s.shade); s.rough[:] = np.where(s.mask[..., 0] > .5, .32, s.rough)
    return look


def satin_ring(s): ankle_look(s); s.high[:] = 0; s.rough[:] = np.where(s.mask[..., 0] > .5, .32, s.rough)


def evening(foot): return sandals(foot, True)


def plain_leather(s): s.grain(.0016, .00005, .40)


def ankle_look(s):
    s.grain(.0016, .00005, .40); f = s.V/s.V.max(); on = f < .46; s.mask[~on] = (0, 0, 0, 1); w = s.V[on].max() if on.any() else 1.; d = np.where(on, np.minimum(s.V, w-s.V), -1); s.stitch(d, .0014)


def stacked(st, layer=.0042):
    """A heel of leather layers."""
    def look(s):
        s.mask[:] = (0, 0, 1, 0); s.plain(.42); z = st.rear(s.P)[..., 2]; k = np.floor(z/layer); s.shade *= 1+.10*(((k*7.13) % 1)-.5); s.groove(np.abs((z/layer) % 1-.5)*layer-.5*layer, .00022, .00012, .30); s.high += .00002*noise(s.P*(1, 1, 9), .004, 4); d = s.far(z < .0040); s.area(d, SOLE, rough=.75, shade=.45)
    return look


# ---- 8 ballet flats ------------------------------------------------------------------------------------------------------------------------------
def flats(foot):
    out = POINTED.copy(); out[:, 1] = np.where(out[:, 1] < -.10, -.10+(out[:, 1]+.10)*.86, out[:, 1]); out[9:14, 0] += (.0025, .0060, .0020, -.0035, -.0030); st = Stand(3., .0045, 0.); h = [(-.1560, .009), (-.150, .0170), (-.140, .0235), (-.125, .0295), (-.105, .0360), (-.085, .0420), (-.065, .048), (-.045, .050), (-.02, .046), (.0, .032), (.02, .017), (.04, .010), (.06, .007)]; last = Last(foot, out, h, crown=2.45, room=lambda y, z: .0010-.0046*smooth(-y, .108, .126), join=.009, soft=2.2)
    edge, mid = K.rim_line(last, .0455, [('s', .046, .0390), ('s', .022, .0310), ('s', -.015, .0275), ('s', -.045, .0290), ('s', -.072, .0335), ('r', -.0930, .0205), ('r', -.1030, .0110)], ('r', -.1060), fair=.0090); P = K.upper(last, K.feather(last, .0005), edge, mid, n=120, rows=13); v = np.linspace(0, 1, 13); U, rows, roll = K.finish(last, P, .0016, .0005*smooth(v, .93, 1.)[:, None]*np.ones((1, 120)), .20, 6, 3); W_, low = foxing(last, .0006, lambda y: .0010+0*y, lambda y: .0045-.0010*smooth(y, -.07, -.03), .0040, 0., rows=6, share=[0, .12, .5, .88, 1.], lip=.002); B, L = K.block(st, offset(last.outline, -.0008), low, (float(st.rear(np.array([.1045, .0392, 0]))[1]), .0205, .0158, 2.6), .0225, lambda t: .3+.7*t, rows=5)

    def paint(s): s.grain(.0013, .00004, .36); d = s.far(s.at > rows-1.35); on = s.at <= rows+roll; s.area(np.where(on, d, -1), SECOND, high=.0004, rough=.6); s.stitch(-d, .0012, colour=MAIN, tint=.75, only=on); lined(s, rows+roll, TRIM, .95)
    m = last.ridge(-.1062); n = last.normal(m[None])[0]; f = unit(np.array([0, -1., 0])-n*(-n[1])); x = np.cross(f, n); x *= np.sign(x[0]); parts = [Part('upper', U, True, paint), Part('sole edge', W_, True, leather_sole, dense=.8), Part('sole', K.plate(W_[0], None), False, leather_sole, dense=.5), Part('heel', B, True, stacked(st, .003)), Part('heel tip', L, True, lid, dense=.5), bed(last.outline, look=leather_bed, inset=.0010)]
    for k in (1, -1):
        c = np.array([m+n*.0012, m+x*k*.0060+f*-.0022+n*.0016, m+x*k*.0125-f*.0030+n*.0014, m+x*k*.0150+f*.0002+n*.0016, m+x*k*.0120+f*.0032+n*.0030, m+x*k*.0055+f*.0018+n*.0036, m+n*.0024]); e = last.value(c); c = c+last.normal(c)*np.maximum(.0011-e, 0)[:, None]; parts.append(Part('bow', K.ribbon(K.spline(c, 20), np.array([n]), .0052, .0007, 8, 5.), True, ribbon_look, dense=.8)); c = np.array([m+n*.0014, m+x*k*.0035+f*.0050+n*.0008, m+x*k*.0065+f*.0110]); c[1:] = last.onto(c[1:], away=.0009); parts.append(Part('bow end', K.ribbon(K.spline(c, 9), np.array([n]), .0046, .0007, 8, 5.), True, ribbon_look, dense=.8))
    q = K.spline([m-f*.0030+n*.0004, m-f*.0018+n*.0036, m+n*.0044, m+f*.0022+n*.0036, m+f*.0034+n*.0004], 9); parts.append(Part('knot', K.ribbon(q, np.array([n]), .0046, .0014, 8, 3.), True, ribbon_look, dense=.8)); return parts, dict(title='Ballet flats', colours=[(.50, .235, .215), (.40, .165, .150), (.16, .095, .055), (.60, .43, .32)], stand=st, cover='shoe', edge=edge, shape=(last, .0016))


def ribbon_look(s): s.mask[:] = (0, 1, 0, 0); s.rough[:] = .55; h = np.sin(2*np.pi*s.V/.0009); s.high += (.00006*h).astype(np.float32); s.shade *= (1+.06*h).astype(np.float32)


# ---- 9 loafers -----------------------------------------------------------------------------------------------------------------------------------
def loafers(foot):
    out = HEELED.copy(); out[8:14] += ((-.002, 0), (-.004, -.001), (-.004, -.004), (0, -.0055), (.003, -.004), (.002, -.001)); st = Stand(6., .0075, 0.); h = [(-.1584, .0135), (-.152, .0205), (-.140, .0290), (-.12, .0370), (-.10, .0430), (-.08, .0500), (-.06, .0600), (-.045, .069), (-.028, .076), (-.012, .062), (.006, .038), (.025, .018), (.045, .010)]; last = Last(foot, out, h, crown=2.55, room=lambda y, z: .0016-.002*smooth(-y, .110, .125), join=.009)
    edge, mid = K.rim_line(last, .0600, [('s', .046, .0520), ('s', .024, .0440), ('s', .000, .0430), ('s', -.020, .0510), ('r', -.0360, .0230), ('r', -.0470, .0120)], ('r', -.0500)); P = K.upper(last, K.feather(last, -.0015), edge, mid, n=120, rows=17); O_ = [(.0850, -.052), (.0770, -.085), (.0760, -.108), (.0830, -.127), (.0980, -.1355), (.1140, -.1310), (.1270, -.114), (.1330, -.090), (.1290, -.055), (.105, -.030)]; U, rows, roll = K.finish(last, P, .0020, None, .20, 6, 3); W_, low = foxing(last, .0030, lambda y: .0004+0*y, lambda y: .0065+.0010*smooth(-y, .04, .07), .0045, 0., rows=7, share=[0, .12, .5, .88, 1.], lip=.0045); B, L = K.block(st, offset(last.outline, .0020), low, (float(st.rear(np.array([.1045, .0398, 0]))[1]), .0255, .0205, 3.), .0165, lambda t: .15+.85*t, rows=7)

    def paint(s):
        s.plain(.22); out_ = s.at <= rows+roll; plug = s.shape(O_, s.x, s.y); on = out_ & (s.z > .012) & (s.y < -.034); d = np.where(on, plug, -.02); ridge = np.exp(-(d/.0013)**2)*on; s.high += (.0011*ridge).astype(np.float32); c = np.arctan2(s.x-.104, -(s.y+.075)); pucker = np.sin(2*np.pi*c/.115)*smooth(-s.y, .082, .10); s.high += (.00055*pucker*np.exp(-((d+.0026)/.0018)**2)*on).astype(np.float32); s.shade *= (1-.16*np.exp(-((d+.0016)/.0008)**2)*on-.16*np.exp(-((d-.0018)/.0008)**2)*on).astype(np.float32); s.stitch(np.where(on, d, -.02), .0004, long=.0018, gap=.0016, colour=MAIN, tint=.6, only=on); e = s.far(s.at <= rows-1.3); s.stitch(e, .0010, colour=MAIN, tint=.7, only=on | (s.z > .03)); heel = np.where(out_ & (s.y > .02), .0065-np.abs(s.x-.1045), -1); s.area(heel, MAIN, high=.0006); s.stitch(heel, .0012, colour=MAIN, tint=.7); lined(s, rows+roll, TRIM, .95)
    a = band(last, (-.0830, -.0520), (-.0830, -.0520), (-.0860, -.0600), z0=.0010, rows=11, cols=40); N = last.normal(a.reshape(-1, 3)).reshape(a.shape); O = a+N*.0020; Q = K.slab(O.transpose(1, 0, 2), N.transpose(1, 0, 2), .0019, 3)

    def saddle(s):
        s.plain(.22); f = s.uu/s.uu.max(); on = f < .43; s.mask[(f > .475) & (f < .955)] = (0, 0, 0, 1); a, b = f/.43-.5, s.V/s.V.max()-.5; w = s.uu.max()*.43; v = s.V.max(); d = s.far(on); s.stitch(d, .0015, colour=MAIN, tint=.7); eye = np.minimum(.0125-np.abs(b*v), .0032*(1-np.abs(b*v)/.0135)-np.abs(a*w-.0005)); eye = np.where(on, eye, -1); k = smooth(eye, -.0002, .0004).astype(np.float32); s.high -= .0014*k; s.shade *= 1-.72*k; e2 = np.where(on, eye+.0022, -1); s.stitch(e2, .0002, colour=MAIN, tint=.7)

    def edge_(s): leather_sole(s); s.high += (.0001*np.sin(2*np.pi*s.U/.0016)*(s.V > s.V.max()*.72)).astype(np.float32); s.stitch(s.V.max()-s.V, .0024, long=.0020, gap=.0014, colour=TRIM, tint=.8)
    parts = [Part('upper', U, True, paint), Part('saddle', Q, True, saddle), Part('sole edge', W_, True, edge_, dense=.9), Part('sole', K.plate(W_[0], None), False, leather_sole, dense=.5), Part('heel', B, True, stacked(st, .0045)), Part('heel tip', L, True, lid, dense=.5), bed(last.outline, look=leather_bed)]
    return parts, dict(title='Loafers', colours=[(.085, .012, .014), (.085, .012, .014), (.050, .024, .014), (.42, .26, .15)], stand=st, cover='shoe', edge=edge, shape=(last, .0020))


# ---- 10 ankle boots ------------------------------------------------------------------------------------------------------------------------------
def boots(foot):
    out = HEELED.copy(); out[8:14] += ((-.0025, 0), (-.0060, -.001), (-.0070, -.006), (0, -.0095), (.0055, -.006), (.0035, -.001)); st = Stand(10., .0080, 0., 10.); h = [(-.1622, .0150), (-.156, .0215), (-.142, .0300), (-.12, .0385), (-.10, .0455), (-.08, .0530), (-.06, .0640), (-.04, .078), (-.02, .090), (-.006, .084), (.008, .058), (.024, .028), (.045, .012)]; last = Last(foot, out, h, crown=2.55, room=lambda y, z: .0030+.0050*smooth(z, .07, .15)+.0042*np.exp(-((z-.092)/.026)**2)*smooth(y, .005, .035), join=.012, soft=2.2)
    edge, mid = K.rim_line(last, .1730, [('s', .030, .1700), ('s', .010, .1690), ('f', .1720, .017)], ('f', .1735)); P = K.upper(last, K.feather(last, -.0015), edge, mid, n=112, rows=27); U, rows, roll = K.finish(last, P, .0024, None, .105, 12, 3); W_, low = foxing(last, .0030, lambda y: .0006+0*y, lambda y: .0080-.0015*smooth(y, -.07, -.03), .0060, 0., rows=7, share=[0, .1, .5, .9, 1.], lip=.0045); B, L = K.block(st, offset(last.outline, .0018), low, (float(st.rear(np.array([.1045, .0380, 0]))[1]), .0245, .0225, 3.6), .0105, lambda t: .12+.88*t**1.15, rows=9)

    def paint(s):
        s.grain(.0018, .00006, .33); out_ = s.at <= rows+roll; g = np.where(out_, s.shape([(-.0020, .185), (.0325, .185), (.0300, .140), (.0220, .098), (.0120, .080), (.0035, .092), (-.0010, .130)]), -1); k = smooth(g, -.0003, .0003).astype(np.float32); s.high *= 1-k; s.shade[:] = s.shade*(1-k)+k; r = np.sin(2*np.pi*(s.y-.12*(s.z-.13))/.0022); s.high += (.00022*r*k).astype(np.float32); s.shade *= (1+.16*r*k).astype(np.float32); s.area(g, SECOND, high=-.0012, rough=.9); s.stitch(-g, .0014, colour=MAIN, tint=.7); s.stitch(-g, .0032, colour=MAIN, tint=.7); heel = np.where(out_ & (s.y > .02), .0060-np.abs(s.x-.1045), -1); s.area(heel, MAIN, high=.0007); s.stitch(heel, .0012, colour=MAIN, tint=.7); f = smooth(-s.y, .050, .070)*smooth(s.y, -.100, -.088)*smooth(s.z, .03, .045); s.high += (.0005*f*np.sin(2*np.pi*(s.y+.10*np.abs(s.x-.104)+.003*noise(s.P, .02, 3))/.0105)).astype(np.float32); lined(s, rows+roll, TRIM, .9)
    loop = K.spline([last.heel(.158)+(0, .0012, 0), last.heel(.172)+(0, .0030, 0), last.heel(.1725)+(0, .0055, .0120), last.heel(.1725)+(0, .0020, .0150), last.heel(.1725)+(0, -.0030, .0110), last.heel(.160)+(0, -.0036, 0)], 18); parts = [Part('upper', U, True, paint), Part('pull tab', K.ribbon(loop, np.gradient(loop, axis=0)[:, [0, 2, 1]]*(0, -1, 1), .0130, .0012, 8, 5.), True, tab_look, dense=.7), Part('sole edge', W_, True, boot_edge, dense=.8), Part('sole', K.plate(W_[0], None), False, zigzag, dense=.45), Part('heel', B, True, stacked(st, .0052)), Part('heel tip', L, True, lid, dense=.5), bed(last.outline)]
    return parts, dict(title='Ankle boots', colours=[(.022, .020, .020), (.022, .021, .022), (.030, .024, .021), (.33, .22, .15)], stand=st, cover='shoe', edge=edge, shape=(last, .0024))


def tab_look(s): s.mask[:] = (0, 1, 0, 0); s.weave(s.uu, s.V, .0012)
def boot_edge(s): s.mask[:] = (0, 0, 1, 0); s.rubber(.6); s.stitch(s.V.max()-s.V, .0024, long=.0022, gap=.0014, colour=TRIM, tint=.6)


SHOES = dict(skate=skate, runner=runner, high_top=high_top, slipper=slipper, slides=slides, pumps=pumps, sandals=sandals, evening=evening, flats=flats, loafers=loafers, boots=boots)
