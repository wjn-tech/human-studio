"""R4.4: how muscle, fat and body proportions act on each other. Called by build_r44.py.

Nothing here replaces an approved shape. The coupling decides how strongly each shape is used, and adds one small corrective shape
for each body slider whose edge would show under fat. Everything stays an ordinary morph target with a weight."""
import numpy as np
import geo

# Where fat goes first. Artistic values after the common pear and apple types, not measured data. 1 = same as everywhere.
FAT_LEGS = dict(fat_abdomen=.45, fat_back=.45, fat_chest=.60, fat_upper_arm=.75, fat_forearm=.70, fat_gluteal=1.35, fat_thigh=1.45, fat_lower_leg=1.30)
FAT_TRUNK = dict(fat_abdomen=1.40, fat_back=1.40, fat_chest=1.30, fat_upper_arm=1.05, fat_forearm=.90, fat_gluteal=.55, fat_thigh=.35, fat_lower_leg=.30)
_L, _U = ('quadriceps', 'hamstrings', 'adductors', 'gluteal', 'calf', 'shin'), ('trapezius', 'deltoid', 'biceps', 'triceps', 'forearm', 'chest', 'upper_back', 'lats'); _M = ('abdominal', 'lower_back')
MUSCLE_LEGS = {**{f'muscle_{k}': 1.5 for k in _L}, **{f'muscle_{k}': .3 for k in _U}, **{f'muscle_{k}': .9 for k in _M}}
MUSCLE_UPPER = {**{f'muscle_{k}': .3 for k in _L}, **{f'muscle_{k}': 1.5 for k in _U}, **{f'muscle_{k}': 1.1 for k in _M}}
# Neighbouring fat areas and how closely they belong together.
PAIRS = [('fat_abdomen', 'fat_back', 1.), ('fat_back', 'fat_chest', 1.), ('fat_abdomen', 'fat_chest', .7), ('fat_abdomen', 'fat_gluteal', .7), ('fat_gluteal', 'fat_thigh', 1.), ('fat_thigh', 'fat_lower_leg', .8),
         ('fat_chest', 'fat_upper_arm', .6), ('fat_back', 'fat_upper_arm', .7), ('fat_upper_arm', 'fat_forearm', .8)]
LINK = dict(free=1.05, soft=.5, lift=.45, give=.12)
SHIFT = .35
# Rings of skin whose mean radius tells how large the frame is there: axis, from, to.
RINGS = dict(ribs=(2, 1.125, 1.185), waist=(2, .99, 1.07), pelvis=(2, .855, .925), thigh=(2, .56, .72), calf=(2, .26, .38), upper_arm=(0, .235, .335), forearm=(0, .455, .545))
RING_OF = dict(fat_abdomen='waist', fat_back='ribs', fat_chest='ribs', fat_gluteal='pelvis', fat_thigh='thigh', fat_lower_leg='calf', fat_upper_arm='upper_arm', fat_forearm='forearm',
               muscle_abdominal='waist', muscle_lower_back='waist', muscle_chest='ribs', muscle_upper_back='ribs', muscle_lats='ribs', muscle_trapezius='ribs', muscle_gluteal='pelvis', muscle_quadriceps='thigh',
               muscle_hamstrings='thigh', muscle_adductors='thigh', muscle_calf='calf', muscle_shin='calf', muscle_deltoid='upper_arm', muscle_biceps='upper_arm', muscle_triceps='upper_arm', muscle_forearm='forearm')
FRAME_LIMITS = (.80, 1.20)
# Body sliders whose shape ends at the waist. radius in mm of the softening, and the height range in which it acts.
COVERED = dict(rib_width=70., rib_depth=70., waist=70., waist_width=60., pelvis_width=60., pelvis_depth=60., abdomen_lower=50.)


def rings(b):
    out = {}
    for n, (ax, lo, hi) in RINGS.items():
        t = b.v[:, ax] if ax == 2 else np.abs(b.v[:, 0]); m = (t > lo) & (t < hi) & ((np.abs(b.v[:, 0]) < .24) if ax == 2 else (b.v[:, 2] > 1.25))
        for s, g in ((('l', 1), ('r', -1)) if n in ('thigh', 'calf', 'upper_arm', 'forearm') else (('', 0),)):
            i = np.flatnonzero(m & (b.v[:, 0]*g > 0 if g else np.ones(len(b.v), bool))); i = i[np.argsort(b.v[i, ax], kind='stable')]; i = np.sort(i[np.unique(np.linspace(0, len(i)-1, 240).astype(int))])
            out[f'{n}_{s}' if s else n] = dict(axis=ax, vertices=i.tolist(), radius=float(radius(b.v, i, ax)))
    return out


def radius(v, i, ax):
    p = np.delete(np.asarray(v, float)[i], ax, axis=1); return np.linalg.norm(p-p.mean(0), axis=1).mean()


def covered(b, deform):
    """Per slider unit: softened shape minus the slider's own shape. The breasts, the hips and everything above the ribs keep the slider."""
    z = b.v[:, 2]; s = geo.smooth; out = {}
    for k, r in COVERED.items():
        d = (deform({k: .5})-deform({}))/.5
        if k.startswith('pelvis') or k == 'abdomen_lower':
            w = s((z-.93)/.06)*(1-s((z-1.10)/.06))
        else:
            w = s((z-.955)/.055)*(1-s((z-1.215)/.060))
        w = b.diffuse(w*(1-s((np.abs(b.v[:, 0])-.17)/.03)), 14.); c = (b.diffuse(d, r)-d)*w[:, None]; c[b.rim] = 0; c[np.linalg.norm(c, axis=1) < 2e-5] = 0; out[k] = c
    return out


# Where a full area meets a lean one, the approved shapes end too quickly. fuller areas, leaner area, height range of the new slope
BRIDGES = dict(hip_to_flank=(('fat_gluteal', 'fat_thigh'), 'fat_abdomen', (.895, 1.055)), flank_to_hip=(('fat_abdomen',), 'fat_gluteal', (.875, 1.015)))
BRIDGE = dict(soft=.12)


def slope(b, d, lo, hi):
    """The smoothest surface between the offsets below lo and above hi: height and slope fit on both sides (bi-Laplacian on the skin)."""
    from scipy import sparse
    from scipy.sparse.linalg import splu
    z = b.v[:, 2]; free = (z > lo) & (z < hi) & (np.abs(b.v[:, 0]) < .22); A = (b.L@sparse.diags(1/b.m)@b.L).tocsr(); i, k = np.flatnonzero(free), np.flatnonzero(~free)
    out = d.copy(); out[i] = splu(A[i][:, i].tocsc()).solve(-(A[i][:, k]@d[k])); return out


def bridges(b, pos):
    """pos(control, side) -> full-size offsets of one stage. Result per side and stage: the smooth slope minus the slope of the approved shapes, at the side of the hip."""
    x, y, z = b.v.T; s = geo.smooth; out = {}
    for n, (full, lean, (lo, hi)) in BRIDGES.items():
        for side, g, stage in ((*q, e) for q in (('l', 1), ('r', -1)) for e in ('', '_heavy')):
            d = sum(pos(k+stage, side) for k in full); c = (slope(b, d, lo, hi)-d)*s((x*g-.045)/.055)[:, None]
            c = b.diffuse(c, 5.); c[x*g < .03] = 0; c[b.rim] = 0; c[np.linalg.norm(c, axis=1) < 2e-5] = 0; out[f'{n}{stage}_{side}'] = c
    return out
