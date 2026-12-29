"""python build/import_shoes.py WORK_FOLDER : a boot that came with an outfit becomes a pair of the shoe system. WORK_FOLDER: results of build/prepare/second (boot_low.npz, boot_uv.npz, bake_boot_*.png).

The boot was placed on the foot as it stands in its heel. Every point gets its place in the three frames of the foot by going back from there, so in this pose the boot is exactly the original."""
import json
import sys
from pathlib import Path

import cv2
import numpy as np

HERE = Path(__file__).resolve().parents[1]; W = Path(sys.argv[1]); sys.path[:0] = [str(HERE/'build'), str(HERE), str(HERE.parent/'11_Rig_R5')]
import build_shoes as B                                                                    # noqa: E402
from shoes import last as L_                                                               # noqa: E402

NAME, TITLE, STAND = 'armor_boots', 'Armour boots', dict(pitch=17., sole=.016, toes=6., bow=12.)
AREAS = np.array([(.78, .75, .72), (.90, .28, .02), (.060, .060, .065), (.075, .075, .080)])          # white plates, orange light, sole and heel, dark shell. Linear, these are the first colours


def heights(uv, z, H):
    """A number of every corner spread over the picture."""
    out = np.full((H, H), 9., np.float32)
    for u, q in zip(uv, z):
        p = np.c_[u[:, 0]*H-.5, (1-u[:, 1])*H-.5]; lo, hi = np.maximum(np.floor(p.min(0)).astype(int)-2, 0), np.minimum(np.ceil(p.max(0)).astype(int)+3, H); X, Y = np.meshgrid(np.arange(lo[0], hi[0]), np.arange(lo[1], hi[1])); A = np.c_[p[1]-p[0], p[2]-p[0]]; d = np.linalg.det(A)
        if abs(d) < 1e-6:
            continue
        w = np.einsum('ij,jab->iab', np.linalg.inv(A), np.stack([X-p[0, 0], Y-p[0, 1]])); on = (w[0] > -.15) & (w[1] > -.15) & (w.sum(0) < 1.15); out[Y[on], X[on]] = (q[0]+w[0]*(q[1]-q[0])+w[1]*(q[2]-q[0]))[on]
    return out


def main():
    from clothes import shoes as S
    foot = L_.Foot(); z = np.load(L_.KEEP); v = z['v'].astype(float); mk = np.stack([B.marks(v, z['foot_w'], 1), B.marks(v, z['right_w'], -1)]); st = L_.Stand(**STAND); low = np.load(W/'boot_low.npz'); Q, f = low['boot.v'].astype(float), low['boot.f'][:, :3].astype(int); uv = np.load(W/'boot_uv.npz')['boot'].reshape(-1, 3, 2)
    back = st.back(Q); toe = L_.HINGE+(Q-st.H)@st.B; leg = Q-st.K+st.axis; b = L_.TOE_SHARE(toe[:, 1]); c = np.clip(st.leg(leg), 0, 1)*.85; b, c = np.where(Q[:, 1] > .0, 0, b), c*(1-b); a = 1-b-c; m = v[mk].copy()
    for k in (0, 1):
        for j in range(10):
            m[k, j] = st.bent(m[k, j]) if j < 3 else m[k, j]+st.slide if j < 6 else m[k, j]
    base = S.frames(m.mean(2), hinge=st.H1, ankle=st.axis); off = S.offsets(np.stack([back, toe+st.slide, leg], 1), base); P = back*a[:, None]+toe*b[:, None]+leg*c[:, None]
    # four colour areas out of the painted original, its shade beside them
    im = cv2.imread(str(W/'bake_boot_color.png'))[:, :, ::-1]/255.; lin = np.where(im < .04045, im/12.92, ((im+.055)/1.055)**2.4); H = len(im); size = 1024; grey = lin.mean(2); hot = np.clip((im[..., 0]-im[..., 2]-.22)/.10, 0, 1); light = np.clip((cv2.GaussianBlur(grey, (0, 0), 1.2)-.20)/.10, 0, 1)*(1-hot); high = heights(uv, st.back(Q)[f][:, :, 2], H)
    sole = np.clip((.0052-high)/.0012, 0, 1)*(1-hot)*(1-light); M = np.stack([light, hot, sole, (1-light)*(1-hot)*(1-sole)], 2); own = (M[..., None]*AREAS[None, None]).sum(2).mean(2); shade = np.clip(grey/np.maximum(own, 1e-3), .25, 1.6); shade = np.where(M.max(2) < .9, np.clip(shade, .6, 1.15), shade); rough = cv2.imread(str(W/'bake_boot_roughness.png'), 0).astype(float)/255; rough = cv2.resize(rough, (H, H)); rough = np.where(M[..., 0] > .5, .38, np.where(M[..., 2] > .5, .72, .52))*.7+.3*rough
    small = lambda a: cv2.resize(a.astype(np.float32), (size, size), interpolation=cv2.INTER_AREA); M, shade, rough = small(M), small(shade), small(rough); t_ = HERE/'data/textures'; cv2.imwrite(str(t_/f'shoes_{NAME}_areas.png'), (np.clip(M[..., [2, 1, 0]], 0, 1)*255+.5).astype(np.uint8), [cv2.IMWRITE_PNG_COMPRESSION, 9]); cv2.imwrite(str(t_/f'shoes_{NAME}_detail.jpg'), (np.clip(np.dstack([0*rough, rough, shade*.5]), 0, 1)*255+.5).astype(np.uint8), [cv2.IMWRITE_JPEG_QUALITY, 90]); cv2.imwrite(str(t_/f'shoes_{NAME}_normal.jpg'), small(cv2.imread(str(W/'bake_boot_normal.png'))), [cv2.IMWRITE_JPEG_QUALITY, 92])
    F = np.c_[f, f[:, 2]]; UV = np.concatenate([uv, uv[:, 2:]], 1).astype(np.float32); x, y = np.clip((UV[..., 0]*size).astype(int), 0, size-1), np.clip(((1-UV[..., 1])*size).astype(int), 0, size-1); at = np.zeros((len(Q), 2), int); at[F.ravel()] = np.c_[x.ravel(), y.ravel()]; tone = np.c_[cv2.blur(M, (5, 5))[at[:, 1], at[:, 0]], shade[at[:, 1], at[:, 0]], np.zeros(len(Q))]
    # the foot inside becomes thin: it goes towards the line in its middle, up to the edge of the boot
    left, right = np.flatnonzero((v[:, 0] > .03) & (v[:, 0] < .22) & (v[:, 2] < .30)), np.flatnonzero((v[:, 0] < -.03) & (v[:, 0] > -.22) & (v[:, 2] < .30)); out = {}
    for tag, w, i in (('', v, left), ('_r', v*(-1, 1, 1), right)):
        _, p, q = B.cover(foot, w, i, dict(cover='open')); T = .55*(1-L_.smooth(w[i, 2], .098, .132)); out |= {'t'+tag: T.astype(np.float32), 'to_a'+tag: p.astype(np.int32), 'to_b'+tag: q.astype(np.int32)}
    done = np.zeros(len(P), bool); spec = dict(name=NAME, title=TITLE, colours=[list(q) for q in AREAS.tolist()], pitch=st.pitch, arch=st.bow, toes=st.toes, sole=st.sole, lift=round(st.lift, 5), tip=float(Q[(Q[:, 2] < .0015) & (Q[:, 1] > 0), 1].max()-st.K[1]), high=round(float(st.rear(np.array([.1045, .045, 0]))[2]), 4), covers='shoe', gold=False, triangles=int(2*len(f)), parts=['upper'], original='armour of the pilot outfit')
    np.savez_compressed(HERE/f'data/shoes/{NAME}.npz', spec=json.dumps(spec), **{f'base_{k}': np.asarray(q, np.float64) for k, q in base.items()}, v=P.astype(np.float32), f=F.astype(np.int32), uv=UV, part=np.zeros(len(P), np.int16), off=off.astype(np.float32), wb=b.astype(np.float32), wc=c.astype(np.float32), tone=tone.astype(np.float32), inner=done, under=left.astype(np.int32), under_r=right.astype(np.int32), **out); print('SHOE', NAME, spec['triangles'], 'triangles lift', spec['lift'], 'tip', round(spec['tip'], 3))


if __name__ == '__main__':
    main()
