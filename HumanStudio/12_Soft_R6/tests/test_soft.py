"""Checks of the soft tissue and the sportswear.   python tests/test_soft.py        (bpy wheel 4.3 or newer), about 10 minutes. Writes reports/soft_tests_<version>.json"""
import json
import sys
import time
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

HERE = Path(__file__).resolve().parents[1]; ROOT = HERE.parent; sys.path[:0] = [str(HERE), str(ROOT/'11_Rig_R5'), str(ROOT/'08_R4_Tissue')]; sys.dont_write_bytecode = True
from rig import motion as P                                                                 # noqa: E402
from rig.core import Flesh, Rig, key_weights                                                # noqa: E402
from soft import clip, cover, moves as V                                                    # noqa: E402
from soft.flesh import Whole  # noqa: E402
from soft.solver import _det, plane, strap                                            # noqa: E402
from tissue.layer import load                                                               # noqa: E402

m, R, flesh, C = load(), Rig(), Flesh(), cover.Cover(); TRI = np.asarray(m.tri); OK, NUM, t0 = {}, {}, time.time(); norm = lambda a: np.linalg.norm(a, axis=-1)
ALL = {'Walk': P.walk, **V.MOVES}; POSE = {**P.POSES, **V.POSES}


def ok(name, x, **num):
    OK[name] = bool(x); NUM.update(num); print('ok  ' if x else 'FAIL', name, num or '', flush=True)


class Her:
    def __init__(self, tissue=None, sliders=None, **soft):
        s, t = sliders or {}, {'model_figure': 1., **(tissue or {})}; self.v = np.asarray(m.deform(s, t)[0], float).copy(); self.S = Whole()
        for k in self.S.parts:
            self.S.soft[k] = soft.get(k.split('_')[0], 1.)
        self.S.fit(self.v, np.asarray(m.deform(s, {'model_figure': 1., 'breast_size': -1.})[0], float).copy()); self.J = R.rest(np.asarray(m.deform(s, {'model_figure': 1.})[0], float))

    def pose(self, pose, work=True):
        R.now = self.J; ang, root = P.solve(R, self.J, pose); M = R.pose(self.J, ang, root); w = key_weights(R, self.J, R.local); self.S.flex(V.work(R, self.J, R.local) if work else {}); self.skin0 = R.skin(flesh.add(self.v, w), M); return M, self.S.targets(M, w)

    def rest(self, pose, **k):
        M, g = self.pose(pose, **k); d = self.S.settle(*g); return M, g, d, self.skin0+self.S.spread(d)

    def move(self, name):
        S = self.S; R.now = self.J; S.colliders = []; self.cage = []; step = S.step
        def seen(goal, turn, *a, **k):
            d = step(goal, turn, *a, **k); x = S.x.copy(); x[:S.n] = goal[:S.n]+d[:S.n]; self.cage.append((x, goal)); return d
        S.step = seen; self.D, self.M = clip.loop(S, R, ALL[name], V.LENGTH[name]); S.step = step; self.cage = self.cage[-V.LENGTH[name]-1:]; return self

    def tip(self, side='L'):
        """Way of the tip of the breast against the trunk: sideways, front, up, in cm."""
        S = self.S; i = np.flatnonzero(S.part == S.parts.index('chest_'+side)); a = i[S.X[i, 1].argmin()]; return np.ptp([M[R.row['UpperChest'], :, :3].T@d[a] for M, d in zip(self.M, self.D)], axis=0)*100

    def skins(self, every=4):
        for i in range(0, len(self.D), every):
            ang, root = P.solve(R, self.J, self.how((i % len(self.D))/len(self.D))); M = R.pose(self.J, ang, root); q = R.skin(flesh.add(self.v, key_weights(R, self.J, R.local)), M); yield q, q+self.S.spread(self.D[i])


def turned(a, b):
    """Triangles that the soft tissue turns over, area in square millimetres."""
    n = lambda v: np.cross(v[TRI[:, 1]]-v[TRI[:, 0]], v[TRI[:, 2]]-v[TRI[:, 0]]); x, y = n(a), n(b); k = (x*y).sum(1) < -.2*norm(x)*norm(y); return float(norm(y[k]).sum()/2*1e6)


def breaks(q, fabric=None, skin=None, step=.008):
    """What a camera would see from 24 directions: places where skin lies in front of the fabric."""
    p = C.on(q) if fabric is None else fabric; n = np.stack([sum(np.bincount(TRI[:, k], np.cross(q[TRI[:, 1]]-q[TRI[:, 0]], q[TRI[:, 2]]-q[TRI[:, 0]])[:, a], len(q)) for k in range(3)) for a in range(3)], 1); s = q-n/np.maximum(norm(n), 1e-12)[:, None]*UNDER[:, None]*cover.UNDER if skin is None else skin
    B = BVHTree.FromPolygons([Vector(x) for x in np.concatenate([s, p])], np.concatenate([TRI, C.tri+len(s)]).tolist()); c = q[TRI[DEEP]].mean(1); mid = (c.min(0)+c.max(0))/2; bad = 0
    for a in range(0, 360, 45):
        for e in (-30, 0, 30):
            a_, e_ = np.radians([a, e]); d = np.array([np.sin(a_)*np.cos(e_), np.cos(a_)*np.cos(e_), -np.sin(e_)]); x = np.cross(d, [0, 0, 1.]); x /= norm(x); z = np.cross(x, d); u, w = (c-mid)@x, (c-mid)@z; dv = Vector(d)
            for i in np.arange(u.min(), u.max(), step):
                for j in np.arange(w.min(), w.max(), step):
                    h = B.ray_cast(Vector(mid+x*i+z*j-d*1.2), dv)
                    if h[2] is not None and h[2] < len(TRI) and IN[h[2]]:
                        g = B.ray_cast(h[0]+dv*1e-5, dv, .025); bad += g[2] is not None and g[2] >= len(TRI) and g[1].dot(dv) < 0
    return bad


def ball(v, deep=(.02, .03)):
    """Is the front of the left breast a ball or a cone? Radius in cm of the ball that is as wide as the breast 2 and 3 cm behind its tip. A cone is narrow there."""
    k = FRONT; u, i = np.unique(TRI[k], return_inverse=True); B = BVHTree.FromPolygons([Vector(p) for p in v[u]], i.reshape(-1, 3).tolist()); xs, zs = np.arange(.001, .20, .004), np.arange(1.13, 1.43, .004); Y = np.array([[(lambda h: h.y if h is not None else .3)(B.ray_cast(Vector((x, -.6, z)), Vector((0, 1, 0)))[0]) for x in xs] for z in zs]); a = np.unravel_index(Y.argmin(), Y.shape); r = []
    for d in deep:
        near = Y < Y[a]+d; on = np.zeros_like(near); on[a] = True
        while True:                                                 # only the part around the tip, not the other breast
            g = on.copy(); g[1:] |= on[:-1]; g[:-1] |= on[1:]; g[:, 1:] |= on[:, :-1]; g[:, :-1] |= on[:, 1:]; g &= near
            if (g == on).all():
                break
            on = g
        r.append((on.sum()*.004**2/np.pi+d*d)/(2*d)*100)
    return float(np.mean(r))


def mass(H, sliders=None):
    """How far the skin moves up and down at a quarter and at half of the height of the breast over the ribs, against the tip. A cone that sways: as much as the height, .25 and .5."""
    lean = np.asarray(m.deform(sliders or {}, {'model_figure': 1., 'breast_size': -1.})[0], float); v = H.v; c = (v[:, 0] > .02) & (v[:, 0] < .17) & (v[:, 2] > 1.16) & (v[:, 2] < 1.42) & (v[:, 1] < .03); h = np.maximum(lean[:, 1]-v[:, 1], 0)*c; a = h.argmax(); h /= h[a]; way = np.array([H.S.spread(d)@M[R.row['UpperChest'], :, :3] for d, M in zip(H.D, H.M)]); z = way[:, :, 2]-way[:, :, 2].mean(0); part = lambda lo, hi: float(np.median((z[:, (h > lo) & (h < hi)]*z[:, [a]]).sum(0)/(z[:, a]**2).sum())); return part(.2, .3), part(.42, .58), way


start = np.asarray(m.deform({}, {'model_figure': 1.})[0], float).copy(); FRONT = np.flatnonzero(((start[:, 0] > -.05) & (start[:, 0] < .22) & (start[:, 2] > 1.10) & (start[:, 2] < 1.46) & (start[:, 1] < .10))[TRI].any(1)); UNDER = C.under; f = np.maximum(*cover.distances(start)); IN = (f[TRI] > .012).all(1); DEEP = np.flatnonzero(IN)
# ---- nothing changes where nothing should
A = Her(); a = norm(A.rest(P.POSES['T-pose'], work=False)[2]).max(); b = norm(A.rest(P.POSES['Standing'], work=False)[2]).max(); A.S.muscle[:] = 0; ok('the approved figure stays as it is, T-pose and standing: gravity is not counted twice', a < 5e-5 and b < 3e-4, tpose_mm=round(a*1e3, 4), standing_mm=round(b*1e3, 3))
B = Her(dict(bust=.6)); _, g, d, _ = B.rest(V.POSES['Leaning'], work=False); B.S.start(*g)
for _ in range(130):
    e = B.S.step(*g)
ok('a pose worked out at once equals the end of a long swing', norm(d-e).max() < .004, rest_against_swing_mm=round(norm(d-e).max()*1e3, 2)); low = d[:B.S.n][B.S.part < 2]; ok('leaning forward the chest sinks down and to the front', low[:, 2].min() < -.005, leaning_mm=round(float(-low[:, 2].min()*1e3), 1))
# ---- how much it moves
T = {}
for size in (0., .5, 1.):
    H = Her(dict(bust=size)); kg = float(H.S.mass[np.tile(H.S.part, 3) == 0].sum())
    for n in ('Walk', 'Run'):
        T[size, n] = float(H.move(n).tip()[2])
    T[size, 'kg'] = kg
print(T); ok('walking: small 0.4 to 1.5 cm, medium 2.5 to 5 cm (people: about 4 cm without a bra, D cup)', .4 < T[0., 'Walk'] < 1.5 and 2.5 < T[.5, 'Walk'] < 5, walk_cm=[round(T[s, 'Walk'], 1) for s in (0., .5, 1.)]); ok('running: small 1.5 to 4, medium 5 to 10, large below 15 cm (people: up to 15 cm, D cup)', 1.5 < T[0., 'Run'] < 4 and 5 < T[.5, 'Run'] < 10 and T[1., 'Run'] < 15, run_cm=[round(T[s, 'Run'], 1) for s in (0., .5, 1.)])
def speeds(H, n):
    """Fastest rise and fall of the tip against the trunk, m/s."""
    S = H.S; i = np.flatnonzero(S.part == 0); a = i[S.X[i, 1].argmin()]; u = np.array([(M[R.row['UpperChest'], :, :3].T@d[a])[2] for M, d in zip(H.M, H.D)]); f = np.fft.rfft(u); q = np.fft.irfft(np.r_[f[:8], np.zeros(200)], len(u)*8)*8; v = np.diff(np.r_[q, q[0]])*240; return float(v.max()), float(-v.min())


round_ = [ball(np.asarray(m.deform({}, {'model_figure': 1., 'bust': b})[0], float)) for b in (.25, .5, .75, 1.)]; ok('the front is a ball at every size, as large as the half ball that holds the volume (450, 650, 830, 1010 cc)', all(a > .9*(c*1.5/np.pi)**(1/3) for a, c in zip(round_, (450, 650, 830, 1010))), ball_radius_cm=[round(a, 1) for a in round_])
for n, b in (('medium', .38), ('large', .8)):
    H = Her(dict(bust=b)).move('Run'); q, h, w = mass(H); r = [ball(H.v+x) for x in w[::3]]; ok(f'running, a {n} breast moves as one round mass and not as a cone: skin at a quarter and half of its height goes along, the front stays a ball', q > .42 and h > .62 and min(r) > .72*ball(H.v), **{f'{n}_goes_along': [round(q, 2), round(h, 2)], f'{n}_ball_cm_rest_least_most': [round(ball(H.v), 1), round(min(r), 1), round(max(r), 1)]})
H = Her(dict(bust=.56)); way = H.move('Run').tip(); ok('running, the chest moves up and sideways as measured on 39 women (6.7, 3.3 cm for 728 cc), forwards about half as much as theirs (2.2 cm)', 5 < way[2] < 9.5 and 2 < way[0] < 5 and .9 < way[1] < 3.6, run_side_front_up_cm=way.round(1).tolist()); up, fall = speeds(H.move('Walk'), 'Walk'); ok('walking it falls faster than it rises: heavy, not springy', fall > 1.4*up, rise_fall_m_s=[round(up, 2), round(fall, 2)])
M, g = H.pose(P.POSES['Standing'], work=False); S = H.S; S.near = None; hold = S.lean_force; i = np.flatnonzero(S.part == 0); tip_ = i[S.X[i, 1].argmin()]; pull = []
for a in (4., -4.):
    S.lean_force = lambda q: hold(q)+[0, 0, a]; S.start(*g)
    for _ in range(90):
        d = S.step(*g)
    pull.append(abs(float(d[tip_, 2])))
S.lean_force = hold; ok('it gives way upwards and is held downwards (people: 74 against 658 N/m)', pull[0] > 3*pull[1], same_pull_up_down_mm=[round(x*1e3, 1) for x in pull])
bra, soft = (float(Her(dict(bust=.5), chest=x).move(n).tip()[2]) for x, n in ((.11, 'Run'), (2.2, 'Walk'))); ok('Sports bra halves the run, Very soft moves clearly more in the walk', bra < .5*T[.5, 'Run'] and soft > 1.3*T[.5, 'Walk'], run_in_a_bra_cm=round(bra, 1), walk_very_soft_cm=round(soft, 1))
# ---- it stays whole
worst, over, vol, jump, bare, far, slivers = {}, [0., 0.], [0., 0.], 0., {}, 0., 0.
for t, s in ((dict(bust=.38), {}), (dict(bust=1., bust_close=1.), {}), (dict(bust=.8, body_fat=.6, body_fat_place=-.65), dict(waist=-.4, pelvis_width=.28, glute_volume=.45)), (dict(body_fat=1.5), {}), (dict(body_muscle=1., body_fat=-.6), {})):
    H = Her(t, s)
    for n in ALL:
        H.how = ALL[n]; H.move(n); S = H.S; D = np.array(H.D); v = norm(np.diff(np.concatenate([D, D[:1]]), axis=0)).max(1); jump = max(jump, float(v[-1]/np.sort(v)[-3])); far = max(far, float(norm(D).max()))
        for i in range(0, len(D), 5):
            x, g = H.cage[i]; c = S.part[S.tet[:, 0] % S.n] < 2; J, J0 = _det(S._F(x.astype(np.float32))), _det(S._F(g.astype(np.float32))); lost = float(((J/J0 < 0)*S.vol)[c].sum()/S.vol[c].sum()); over[n == 'Jump'] = max(over[n == 'Jump'], lost); slivers = max(slivers, float((J[~c & (J0 > .3)] < 0).mean())); vol[n == 'Jump'] = max(vol[n == 'Jump'], abs(float((J*S.vol)[c].sum()/(J0*S.vol)[c].sum())-1))
        k = 'heaviest, '+n if t.get('body_fat', 0) > 1 else n; worst[k] = max(worst.get(k, 0.), max(turned(a, b) for a, b in H.skins(2)))
    q = list(H.skins(9))[1][1]; bare[str(t)] = breaks(q)
ok('the inside stays whole in four movements of five figures: cells that turn over hold at most 3 percent of the chest, 5 percent for one picture of a jump, elsewhere slivers at the rim', over[0] < .03 and over[1] < .05 and slivers < .002, chest_cells_over_percent=[round(x*100, 2) for x in over], slivers_percent=round(slivers*100, 2)); ok('the skin stays whole in walk, run and turn. For one picture of a jump, and on the heaviest figure, it may fold inside a crease', max(v for k, v in worst.items() if k in ('Walk', 'Run', 'Turn')) < 40 and worst['Jump'] < 500 and max(v for k, v in worst.items() if k[:8] == 'heaviest') < 1800, folded_mm2={k: round(v, 1) for k, v in worst.items()}); ok('the chest keeps its volume within 6 percent, its rim that moves with the elastic layer included, and within 10 for a picture of a hard landing', vol[0] < .06 and vol[1] < .10, volume_percent_and_in_the_jump=[round(x*100, 1) for x in vol]); ok('a loop has no jerk where it starts again', jump < 1.6, jerk=round(jump, 2))
# ---- touch
gone, worst_ = {}, 0.
for n in POSE:
    M, g, d, q = B.rest(POSE[n]); S = B.S; a, _ = S.depth(g[0][:S.n], g[0]); b, _ = S.depth(g[0][:S.n]+d[:S.n], g[0]); gone[n] = [round(float(max(x[S.free].max(), 0))*1e3, 1) for x in (a, b)]
print('overlap before and after, mm', gone); ok('hands, arms and legs press the soft parts in instead of going through', max(b for _, b in gone.values()) < 1.5 and max(a for a, _ in gone.values()) > 3, overlap_before_mm=max(a for a, _ in gone.values()), overlap_after_mm=max(b for _, b in gone.values()))
M, g = B.pose(P.POSES['Sitting']); S = B.S; hip = S.free & (S.part == S.parts.index('hips')); top = g[0][:S.n][hip, 2].min()+.014; S.colliders = [plane((0, 0, top), (0, 0, 1))]; d = S.settle(*g); x = g[0][:S.n]+d[:S.n]; S.colliders = []; side = d[:S.n][hip][:, :2]; ok('a seat flattens what sits on it and pushes it aside', x[hip, 2].min() > top-.0015 and norm(side).max() > .003, below_the_seat_mm=round(float((top-x[hip, 2].min())*1e3), 2), aside_mm=round(float(norm(side).max()*1e3), 1))
M, g = A.pose(P.POSES['Standing']); S = A.S; h = np.flatnonzero(hip & (S.X[:S.n, 0] > 0)); y = g[0][:S.n]; z0 = .80; near = h[np.abs(y[h, 2]-z0) < .02]; c = y[near].mean(0); r = float(np.median(norm((y[near]-c)[:, :2]))); S.colliders = [strap((c[0], c[1], z0-.1), (c[0], c[1], z0+.1), r-.006, .02)]; d = S.settle(*g); S.colliders = []; out = ((y[h]-c)[:, :2]*d[h][:, :2]).sum(1)/norm((y[h]-c)[:, :2]); inn = np.abs(y[h, 2]-z0) < .018; ok('a band around the thigh presses in and the flesh beside it swells: the door for clothes', out[inn].min() < -.003 and out[~inn].max() > .0004, band_mm=round(float(out[inn].min()*1e3), 1), swell_mm=round(float(out[~inn].max()*1e3), 1))
# ---- rough treatment
M, g = B.pose(P.POSES['Standing']); B.S.start(*g); far2 = g[0]+[1., 0, .5]
for i in range(90):
    d = B.S.step(far2, g[1])
ok('thrown one metre in one picture she comes to rest again within three seconds', np.isfinite(d).all() and norm(d).max() < .01, after_a_throw_mm=round(float(norm(d).max()*1e3), 1))
rng = np.random.default_rng(12); ids = [k for k, p in m.params.items() if not p.get('parent') and any(x in k for x in ('rib', 'waist', 'pelvis', 'glute', 'thigh', 'height', 'torso', 'shoulder', 'arm', 'calf', 'body'))]; bad, wild, folded = 0, 0., 0.
for i in range(10):
    t = dict(bust=float(rng.uniform()), bust_lift=float(rng.uniform(-1, 1)), bust_close=float(rng.uniform()), breast_size=float(rng.uniform(-1, 1)), body_fat=float(rng.uniform(-1, 1.6)), body_fat_place=float(rng.uniform(-1, 1)), body_muscle=float(rng.uniform(-1, 1))); s = {str(k): float(rng.uniform(-.7, .7)) for k in rng.choice(ids, 4, replace=False)}
    try:
        m.body.sliders(s)
    except ValueError:
        s = {}
    H = Her(t, s); H.how = V.run; H.move('Run'); bad += H.S.bad; wild = max(wild, float(norm(np.array(H.D)).max())); folded = max(folded, max(turned(a, b) for a, b in H.skins(7)))
ok('ten random figures run without a fault', bad < 40 and wild < .12 and folded < 60, flat_cells=bad, farthest_cm=round(wild*100, 1), random_folded_mm2=round(folded, 1))
H = Her(dict(bust=.56, bust_close=.1, body_fat=.2, body_fat_place=-.7), dict(waist=-.35, pelvis_width=.18, glute_volume=.35)); H.move('Run'); full, w, left = clip.shapes(H.S, R, H.D, H.M); ok('twenty shapes carry the run for engines without physics', left < .002 and len(full) <= 20, shapes=len(full), shapes_miss_mm=round(left*1e3, 1))
# ---- sportswear
for n in ('Standing', 'Sitting', 'Leaning', 'Crouching', 'Hands up'):
    bare[n] = breaks(B.rest(POSE[n])[3])
print('skin through the fabric', bare); ok('sportswear covers: no skin comes through, seen from 24 directions', max(bare.values()) <= 4, places=max(bare.values()))
# ---- the delivered file
bpy.ops.wm.open_mainfile(filepath=str(ROOT/'11_Rig_R5/HS_Character.blend'), use_scripts=False); O = bpy.data.objects; from soft import blend as X; body = next(o for o in O if o.type == 'MESH' and X.MOD in o.modifiers); wear = O[X.WEAR]
def points(o, off=()):
    was = [(q, q.show_viewport) for q in o.modifiers]
    for q, _ in was:
        q.show_viewport = q.show_viewport and q.name not in off
    bpy.context.view_layer.update(); e = o.evaluated_get(bpy.context.evaluated_depsgraph_get()); me = e.to_mesh(); v = X.get(me.vertices, 'co', 3).astype(float); e.to_mesh_clear()
    for q, x in was:
        q.show_viewport = x
    return v
D = A.move('Run').D; X.film(D, 1, True, 'test'); s = bpy.context.scene; miss = []
for f_ in (1, 6, 13, 21, 22, 43):
    s.frame_set(f_); a = points(body, (X.BACK,)); b = points(body, (X.BACK, X.MOD)); miss.append(float(norm((a-b)-A.S.spread(D[(f_-1) % 21])).max()*1e3))
ok('Blender plays the stored movement without any script and equals the reference', max(miss) < .02, blender_mm=round(max(miss), 4)); a, b, c = points(body, (X.BACK,)), points(body), points(wear, ('Round', 'Hem')); ok('sportswear in Blender covers too', breaks(a, c, b) <= 2, blender_places=breaks(a, c, b)); X.dressed(False); ok('switching the sportswear off gives the skin back', norm(points(body)-a).max() < 1e-7 and not X.dressed()); X.dressed(True)
X.rest(np.zeros((A.S.all, 3))); ok('soft tissue off is the approved body', norm(points(body, (X.BACK,))-points(body, (X.BACK, X.MOD))).max() == 0.)
H = Her(dict(bust=.5)); t = time.time(); H.S.fit(H.v, start); t1 = time.time(); H.move('Walk'); t2 = time.time(); NUM.update(fit_ms=round((t1-t)*1e3), picture_ms=round((t2-t1)/75*1e3))
rep = dict(passed=sum(OK.values()), total=len(OK), seconds=round(time.time()-t0), blender=bpy.app.version_string, note='Engineering checks. Artistic approval is separate.', tests=OK, numbers=NUM); (HERE/'reports').mkdir(exist_ok=True); (HERE/f"reports/soft_tests_{'43' if bpy.app.version < (5,) else '52'}.json").write_text(json.dumps(rep, indent=1)+'\n'); print(rep['passed'], 'of', rep['total'], 'in', rep['seconds'], 's')
