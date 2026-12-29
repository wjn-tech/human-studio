"""python build/build_shoes.py [NAME ...] : data/shoes/<name>.npz and data/textures/shoes_<name>_*.jpg|png out of the designs in build/shoes. Run it after a change of a design or of the body mesh.

A shoe is held by three frames that are read from her finished skin: back of the foot, toes, lower leg. Every point keeps its place in each of them and goes along with the same shares as the skin has at that length of the foot,
so the sole bends at the ball exactly where she bends. The frames grow with length and width of her foot. Built for the left foot, the right shoe is its mirror image."""
import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parents[1]; sys.path[:0] = [str(HERE/'build'), str(HERE), str(HERE.parent/'11_Rig_R5')]
import cv2                                                                                 # noqa: E402
from scipy.spatial import cKDTree                                                          # noqa: E402

from shoes import last as L_                                                               # noqa: E402


def foot_file():
    """Her skin in the T-pose of the model figure, with nails and weights."""
    sys.path.insert(0, str(HERE/'review')); import bench as Q; from rig import blend as RB; from soft.blend import get
    Q.figure({}, {}); Q.wear(); Q.pose('T-pose'); b = Q.C.body(); dg = Q.bpy.context.evaluated_depsgraph_get(); v = get(b.evaluated_get(dg).data.vertices, 'co', 3)[:len(b.data.vertices)].astype(float); R = RB.rig(); r = R.row; nails = []
    for o in Q.O:
        if o.name.startswith('NailPlate_L_'):
            x = o.evaluated_get(dg); W = np.array(x.matrix_world); nails.append(get(x.data.vertices, 'co', 3).astype(float)@W[:3, :3].T+W[:3, 3])
    w = np.zeros((len(v), len(R.names))); np.add.at(w, (np.arange(len(v))[:, None], R.bone), R.weight); np.savez(L_.KEEP, v=v, tri=Q.C._tris(b), nails=np.concatenate(nails), foot_w=w[:, [r['LeftFoot'], r['LeftToes']]], right_w=w[:, [r['RightFoot'], r['RightToes']]], J=R.now[0], E=R.now[1])


# ---- the frames ----------------------------------------------------------------------------------------------------------------------------------
MARKS = dict(heel=((.0830, .042, .022), (.1270, .042, .022), (.1045, .0630, .028), (.0930, .058, .024), (.1165, .056, .024), (.1045, .0640, .020)), inner=((.0735, -.060, .020), (.0735, -.060, .028), (.0735, -.062, .012)), outer=((.1445, -.060, .016), (.1445, -.060, .022), (.1440, -.062, .010)),
             toe_in=((.0705, -.1180, .012), (.0705, -.1150, .012), (.0715, -.1220, .014)), toe_out=((.1430, -.1080, .010), (.1440, -.1060, .012), (.1420, -.1100, .012)), tip=((.0850, -.1405, .012), (.0950, -.1405, .012), (.1040, -.1390, .010)),
             shin=((.1005, -.030, .200), (.0960, -.030, .205), (.1050, -.030, .205)), calf=((.1000, .060, .200), (.0960, .060, .205), (.1040, .060, .205)), leg_in=((.0670, .015, .200), (.0670, .020, .205), (.0670, .010, .205)), leg_out=((.1350, .015, .200), (.1350, .020, .205), (.1350, .010, .205)))


def marks(v, w, side):
    """Points of the skin nearest to these places that move with one bone only."""
    out = []
    for k, ps in MARKS.items():
        i = np.flatnonzero(w[:, 0] > .999) if k in ('heel', 'inner', 'outer') else np.flatnonzero(w[:, 1] > .999) if k in ('toe_in', 'toe_out', 'tip') else np.flatnonzero((w.sum(1) < .001) & (v[:, 0]*side > .03) & (v[:, 2] < .3) & (v[:, 2] > .15)); t = cKDTree(v[i]); used = []
        for p in ps:
            d, j = t.query(np.array(p)*(side, 1, 1), k=8); q = next(i[a] for a in np.atleast_1d(j) if i[a] not in used); used.append(int(q))
        out.append(used+used[:6-len(used)] if len(used) == 3 else used)
    return np.array(out)


def main(names):
    from shoes import designs as D, make as M
    from clothes import shoes as S
    if not L_.KEEP.exists() or 'right_w' not in np.load(L_.KEEP).files:
        foot_file()
    foot = L_.Foot(); z = np.load(L_.KEEP); v = z['v'].astype(float); (HERE/'data/shoes').mkdir(exist_ok=True); mk = np.stack([marks(v, z['foot_w'], 1), marks(v, z['right_w'], -1)]); left = np.flatnonzero((v[:, 0] > .03) & (v[:, 0] < .22) & (v[:, 2] < .30)); right = np.flatnonzero((v[:, 0] < -.03) & (v[:, 0] > -.22) & (v[:, 2] < .30))
    np.savez_compressed(HERE/'data/shoes/_frames.npz', marks=mk.astype(np.int32), joints=np.array([L_.HINGE, L_.ANKLE]))
    for n in names or D.SHOES:
        parts, q = D.SHOES[n](foot); A = M.assemble(parts); st = q['stand']; P = A['v']; wB, wC = L_.TOE_SHARE(P[:, 1]), st.leg(P); done = np.isin(A['part'], [i for i, p in enumerate(parts) if p.name in ('heel', 'heel tip')]); wB, wC = np.where(done, 0, wB), np.where(done, 0, wC); low = st(P, done=done)[:, 2]; (T, a, b), (Tr, ar, br) = cover(foot, v, left, q), cover(foot, v*(-1, 1, 1), right, q); tone = tones(A, len(P)); inner = np.zeros(len(P), bool)
        if 'shape' in q:
            inner = (A['part'] == [p.name for p in parts].index('upper')) & (q['shape'][0].value(P) < -.7*q['shape'][1])
        m = v[mk].copy(); [m.__setitem__((k, j), st.bent(m[k, j]) if j < 3 else m[k, j]+st.slide if j < 6 else m[k, j]) for k in (0, 1) for j in range(10)]; base = S.frames(m.mean(2), hinge=st.H1, ankle=st.axis); VA = np.where(done[:, None], P, st.bent(P)); off = S.offsets(np.stack([VA, P+st.slide, P], 1), base); f = A['f']; spec = dict(name=n, title=q['title'], colours=[list(c) for c in q['colours']], pitch=st.pitch, arch=st.bow, toes=st.toes, sole=st.sole, lift=round(st.lift, 5), tip=float(contact(P, st, done)), high=round(float(st.rear(np.array([.1045, .045, 0]))[2]), 4), covers=q['cover'], gold=bool(q.get('gold')), triangles=int((np.array([len(set(k)) for k in f])-2).sum()*2), parts=[p.name for p in parts])
        np.savez_compressed(HERE/f'data/shoes/{n}.npz', spec=json.dumps(spec), **{f'base_{k}': np.asarray(q_, np.float64) for k, q_ in base.items()}, v=P.astype(np.float32), f=f.astype(np.int32), uv=A['uv'].astype(np.float32), part=A['part'].astype(np.int16), off=off.astype(np.float32), wb=wB.astype(np.float32), wc=wC.astype(np.float32), tone=tone.astype(np.float32), inner=inner, under=left.astype(np.int32), under_r=right.astype(np.int32), t=T.astype(np.float32), t_r=Tr.astype(np.float32), to_a=a.astype(np.int32), to_b=b.astype(np.int32), to_a_r=ar.astype(np.int32), to_b_r=br.astype(np.int32))
        t_ = HERE/'data/textures'; jpg = lambda k, im, qu: cv2.imwrite(str(t_/f'shoes_{n}_{k}.jpg'), np.clip(im*255+.5, 0, 255).astype(np.uint8), [cv2.IMWRITE_JPEG_QUALITY, qu]); jpg('detail', A['extra'][..., ::-1], 90); jpg('normal', (A['normal']*.5+.5)[..., ::-1], 92); cv2.imwrite(str(t_/f'shoes_{n}_areas.png'), (A['mask'][..., [2, 1, 0]]*255+.5).astype(np.uint8), [cv2.IMWRITE_PNG_COMPRESSION, 9])
        print('SHOE', n, spec['triangles'], 'triangles', 'lift', spec['lift'], 'lowest mm', round(low.min()*1e3, 2), 'covered', int((T > 0).sum()), 'deepest', round(float(T.max()), 2), flush=True)


def contact(P, st, done):
    """Where the heel touches the floor, metres behind the ankle."""
    q = st(P, done=done); m = (q[:, 2] < .0015) & (P[:, 1] > .0); return q[m, 1].max()-st.K[1] if m.any() else .035


def tones(A, n):
    """Which colour area every point belongs to, for the plain grey view: four shares and the shade."""
    from shoes.make import W
    uv = np.zeros((n, 2)); uv[A['f'].ravel()] = A['uv'].reshape(-1, 2); x, y = np.clip((uv[:, 0]*W).astype(int), 0, W-1), np.clip(((1-uv[:, 1])*W).astype(int), 0, W-1); m = cv2.blur(A['mask'], (9, 9))[y, x]; e = cv2.blur(A['extra'], (9, 9))[y, x]; return np.c_[m, e[:, 0]*2, e[:, 2]]


def cover(foot, v, left, q):
    """How far covered skin steps back: every point on the way to the middle of the foot until it is inside the lining. Returns share and the two points whose middle is the goal."""
    T = np.zeros(len(left)); p = v[left]; stations = np.array([(.106, y, .017) for y in np.arange(-.108, .0201, .008)]+[(.1045, .026, z) for z in np.arange(.02, .25, .01)]+[(.105, y, z) for y, z in ((-.05, .028), (-.035, .032), (-.02, .036), (0., .04))]); C = v[left]; low = foot.v
    def pair(c):
        near = (np.abs(p[:, 1]-c[1]) < .006) & (np.abs(p[:, 2]-c[2]) < .007); i = np.flatnonzero(near); return left[i[p[i, 0].argmin()]], left[i[p[i, 0].argmax()]]
    two = np.array([pair(c) for c in stations]); goal = .5*(v[two[:, 0]]+v[two[:, 1]]); w = np.where((stations[:, 2] < .019)[None], 1., 1.); g = cKDTree(goal).query(p*(1, 1, 1))[1]; a, b = two[g, 0], two[g, 1]
    if q['cover'] == 'open' or 'shape' not in q:
        return T, a, b
    last, th = q['shape']; e = q['edge']; out = last.onto(p); far = np.linalg.norm(out-p, axis=1); near, k = cKDTree(e).query(out); m = len(e); n = last.normal(e); t = L_.unit(np.roll(e, -1, 0)-np.roll(e, 1, 0)) if q['cover'] == 'shoe' else L_.unit(np.gradient(e, axis=0)); down = np.cross(n, t); mid = np.array([.105, -.05, .0]); s = np.sign(((mid-e)*down).sum(1)); s = np.sign(np.median(s)) if q['cover'] == 'shoe' else s; down = down*np.reshape(s, (-1, 1)); inside = ((out-e[k])*down[k]).sum(1); below = np.where(inside > 0, near, -near); on = L_.smooth(below, .0005, .0105)
    if q['cover'] == 'front':
        on = np.where(p[:, 1] < -.012, on, 0)
    G = goal[g]; need = np.zeros(len(p)); keep = np.full(len(p), False)
    for s_ in np.linspace(0, .85, 69):
        x = p+(G-p)*s_; ok = last.value(x) <= -(th+.0022); need = np.where(~keep, s_, need); keep |= ok
    need = np.maximum(need, .10); tree = cKDTree(p); _, j = tree.query(p, k=14); need = np.maximum(need, .85*need[j].max(1)); T = need*on
    for _ in range(2):
        T = np.maximum(T[j].mean(1), T*(on > .9)*(need > .101)); T *= on > 0
    T = np.maximum(T, need*(on > .9)); return np.where(T > .004, T, 0), a, b


if __name__ == '__main__':
    main(sys.argv[1:])
