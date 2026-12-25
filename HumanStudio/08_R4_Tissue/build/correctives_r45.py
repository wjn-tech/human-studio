"""R4.5: corrective shapes for combinations. Called by build_r45.py. Nothing here replaces an approved shape.

edges      The body sliders end in edges: a ledge at the shoulder blades (rib depth), a ring at the waist (rib length), a step at the outer thigh.
           Alone they are part of the approved body library. As soon as muscle or fat is used in an area, the edge there is faired.
hip_line   From fat 1 to 2 the outline above the hip turns a corner, and the hollow behind the hip joint stays open. One fair surface closes both.
Tried and left out: filling the faint crease across the lower back of the default body. Every version was easier to see than the crease."""
import numpy as np
from scipy import sparse
from scipy.sparse.linalg import splu
import geo
from shapes_r43 import stiff_knots

s = geo.smooth
SLIDERS = ('shoulder_width', 'rib_width', 'rib_depth', 'rib_length', 'waist', 'waist_width', 'torso_length', 'body_width', 'pelvis_width', 'pelvis_depth', 'abdomen_lower', 'glute_volume', 'glute_upper_fill', 'thigh_circ', 'calf_circ')
FAIR = dict(back=26., waist=26., hip=34., thigh=36., calf=30.)     # mm. Edges narrower than this disappear, wider forms stay
SMALLEST = .25e-3                                # metres per slider unit. Smaller corrections are left out
AREAS = dict(back=('fat_back', 'muscle_upper_back', 'muscle_lats', 'muscle_trapezius'), waist=('fat_abdomen', 'muscle_abdominal', 'muscle_lower_back'), hip=('fat_gluteal', 'muscle_gluteal'), thigh=('fat_thigh', 'muscle_quadriceps', 'muscle_hamstrings', 'muscle_adductors'),
             calf=('fat_lower_leg', 'muscle_calf', 'muscle_shin'))
SPLIT = ('hip', 'thigh', 'calf')                 # areas with their own weight left and right
FULL_AT = .6                                     # amount of muscle or fat from which an edge is fully faired
HIP = dict(by='fat_gluteal', start=.8, end=2., top=.85)


def plate(b, lam):
    """Thin-plate low-pass on the skin: removes bends narrower than lam (mm) and keeps wide forms and their size."""
    f = splu((b.M+(lam*1e-3)**4*(b.L@sparse.diags(1/b.m)@b.L)).tocsc()); return lambda d: f.solve(b.m[:, None]*d)


def areas(b):
    """Soft areas that add up to one between ankle and shoulder. Creases that belong to the body are left out."""
    x, y, z = b.v.T; ax = np.abs(x); arm = 1-s((ax-.175)/.035)*(z > 1.1); up = lambda lo, hi: s((z-lo)/(hi-lo))
    a, c, d, e = up(1.20, 1.26), up(.965, 1.015), up(.755, .815), up(.44, .50); f = up(.13, .17)
    W = dict(back=a*(1-up(1.40, 1.44))*s((y+.02)/.05), waist=c*(1-a), hip=d*(1-c), thigh=e*(1-d), calf=f*(1-e)); W = {k: w*arm for k, w in W.items()}
    crease = (s((.052-ax)/.03)*s((1.02-z)/.03)*s((y-.0)/.02)                                                        # cleft
              + s((ax-.0)/.01)*s((.145-ax)/.03)*s((y-.0)/.03)*s((z-.80)/.015)*s((.885-z)/.015)                      # fold under the buttocks
              + s((.06-ax)/.02)*s((.90-z)/.02)*s((z-.74)/.03)                                                       # between the legs
              + s((1.02-np.hypot(x/.02, (z-1.065)/.02))/.3)*(y < 0)                                                 # navel
              + s((.085-np.abs(z-.47))/.03))                                                                        # knee
    keep = 1-np.clip(b.diffuse(np.clip(crease, 0, 1), 6.), 0, 1); return {k: np.clip(b.diffuse(w, 8.), 0, 1)*keep for k, w in W.items()}


def edges(b, deform):
    """Shapes per slider unit: the faired form of the slider minus its own form, one per area."""
    fair, W = {r: plate(b, r) for r in set(FAIR.values())}, areas(b); base = deform({}); out = {}
    for k in SLIDERS:
        d = (deform({k: .5})-base)/.5; C = {r: f(d)-d for r, f in fair.items()}
        for n, w in W.items():
            q = C[FAIR[n]]*w[:, None]; q = stiff_knots(b, q) if n in ('back', 'waist') else q; q[b.rim] = 0; q[np.linalg.norm(q, axis=1) < 3e-5] = 0
            if np.linalg.norm(q, axis=1).max() > SMALLEST:
                out.update({f'{k}.{n}_l': q*(b.v[:, :1] > 0), f'{k}.{n}_r': q*(b.v[:, :1] <= 0)} if n in SPLIT else {f'{k}.{n}': q})
    return out


def hip_line(b, full, lo=.900, hi=1.060):
    """full: the default body with full hips and legs. The fairest surface across the corner above the hip and the hollow behind the joint."""
    x, y, z = b.v.T; A = (b.L@sparse.diags(1/b.m)@b.L).tocsr(); out = {}
    for side, g in (('l', 1), ('r', -1)):
        free = (z > lo) & (z < hi) & (x*g > .075) & (y > -.085) & (y < .105); i, k = np.flatnonzero(free), np.flatnonzero(~free)
        q = full.copy(); q[i] = splu(A[i][:, i].tocsc()).solve(-(A[i][:, k]@full[k])); d = b.diffuse(q-full, 5.); d[x*g < .05] = 0; d[np.linalg.norm(d, axis=1) < 3e-5] = 0; out[f'hip_line_{side}'] = d
    return out
