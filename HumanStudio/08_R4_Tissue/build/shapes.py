"""Step 2 of the R4.1 build: static muscle and fat shapes for a few test regions. One displacement field per control and side.

Muscle: every muscle swells on its own belly, along its own fibres, and stays put at tendon and outline.
Fat: broad continuous layer, thickest at the known fat areas, held back where the skin is tied down."""
import numpy as np
from scipy.interpolate import LinearNDInterpolator, RegularGridInterpolator
from scipy.ndimage import gaussian_filter1d
from geo import smooth, unit
from fields import SIDES
from atlas_layers import FAT

# mm at the fullest point of each muscle when the control stands at +1. 'ring' lifts the whole limb a little, because the
# grooves between grown muscles move outwards as well. 'atrophy' is the share removed at -1 (the default body is already slim).
MUSCLE = {
 'muscle_deltoid': dict(parts={'deltoid': 15.5}, ring=0., atrophy=.36),
 'muscle_biceps': dict(parts={'biceps': 11.0, 'brachialis': 4.0}, ring=1.6, atrophy=.32),
 'muscle_triceps': dict(parts={'triceps_lateral': 9.5, 'triceps_long': 10.5, 'triceps_tendon': 1.0}, ring=1.8, atrophy=.32),
 'muscle_quadriceps': dict(parts={'rectus_femoris': 9.0, 'vastus_lateralis': 14.0, 'vastus_medialis': 12.0}, ring=2.4, atrophy=.40),
 'muscle_hamstrings': dict(parts={'biceps_femoris': 11.0, 'semitendinosus': 10.5}, ring=2.0, atrophy=.40),
 'muscle_adductors': dict(parts={'adductors': 7.0, 'sartorius': 1.5}, ring=0., atrophy=.45),
 'muscle_gluteal': dict(parts={'gluteus_maximus': 15.0, 'gluteus_medius': 7.0}, ring=0., atrophy=.45),
 'muscle_abdominal': dict(parts={'rectus_abdominis': 5.0, 'external_oblique': 3.6}, ring=0., atrophy=.30),
}
FAT_CONTROL = {  # areas moved by each fat control, with a share of their stated gain; 'skin' = even layer in mm over the region;
              # 'waist_fill' = (height scale mm, share): fat settles in the hollow of the waist first
 'fat_abdomen': dict(areas={'abdomen_lower': 1., 'abdomen_upper': 1., 'flank': 1., 'lumbar': 1.}, skin=(6.0, 'belly'), waist_fill=(36., 1.0)),
 'fat_gluteal': dict(areas={'gluteal': 1., 'outer_thigh': .60}, skin=(1.5, 'hip')),
 'fat_upper_arm': dict(areas={'upper_arm_back': 1., 'upper_arm_front': 1., 'shoulder': .8}, skin=(2.6, 'arm')),
 'fat_thigh': dict(areas={'front_thigh': 1., 'outer_thigh': 1., 'inner_thigh': 1., 'back_thigh': 1., 'inner_knee': 1.}, skin=(2.6, 'thigh')),
}


def short_edges(b, mm=2.2):
    """Repair patches of this mesh hold triangles far below a millimetre. Their corners must move together."""
    t = b.t; e = np.unique(np.sort(np.concatenate([t[:, [0, 1]], t[:, [1, 2]], t[:, [2, 0]]]), 1), axis=0)
    d = np.linalg.norm(b.v[e[:, 0]]-b.v[e[:, 1]], axis=1)*1e3; k = d < mm; return e[k], np.exp(-(d[k]/(.45*mm))**2)


def settle(D, ties, rounds=60):
    e, w = ties; n = len(D); s = 1+np.bincount(e[:, 0], w, n)+np.bincount(e[:, 1], w, n)
    for _ in range(rounds):
        D = np.stack([(D[:, j]+np.bincount(e[:, 0], w*D[e[:, 1], j], n)+np.bincount(e[:, 1], w*D[e[:, 0], j], n))/s for j in range(3)], 1)
    return D


def trim(D, lo=.12, hi=.50):
    """Smoothing leaves tails of about a tenth of a millimetre far away from the area. Ease them to exactly zero."""
    return D*smooth((np.linalg.norm(D, axis=1)*1e3-lo)/(hi-lo))[:, None]


def waist_fill(b, p, size_mm, share, lo=.90, hi=1.34):
    """mm of extra depth where the vertical outline of the trunk is hollow. Works on radius(height, angle) around the trunk
    axis, because smoothing the surface itself would mainly shrink its girth."""
    x, y, z = p.T; m = (np.abs(x) < .20) & (z > lo-.02) & (z < hi+.02) & (np.abs(b.v[:, 0]) < .19)
    zs = np.arange(lo, hi+1e-9, .005); an = np.arange(-180, 181, 6.)
    yc = np.array([.5*(y[m & (np.abs(z-h) < .012)].min()+y[m & (np.abs(z-h) < .012)].max()) for h in zs]); yc = gaussian_filter1d(yc, 3)
    c = np.interp(z, zs, yc); a = np.degrees(np.arctan2(x, -(y-c))); r = np.hypot(x, y-c)*1e3
    pts = np.stack([np.r_[z[m], z[m], z[m]]*1e3, np.r_[a[m], a[m]+360, a[m]-360]*1.6], 1); f = LinearNDInterpolator(pts, np.r_[r[m], r[m], r[m]])
    Z, A = np.meshgrid(zs*1e3, an*1.6, indexing='ij'); R = f(Z, A); R = np.where(np.isfinite(R), R, np.nanmedian(R)); R = gaussian_filter1d(R, 1.0, axis=1, mode='wrap')
    d = gaussian_filter1d(R, size_mm/5., axis=0, mode='nearest')-R; d = np.where(d > 0, d, .65*d)          # also ease the shoulder next to the hollow
    g = RegularGridInterpolator((zs*1e3, an*1.6), d, bounds_error=False, fill_value=0.); out = np.zeros(len(z)); out[m] = g(np.stack([z[m]*1e3, a[m]*1.6], 1))
    return share*b.diffuse(out*smooth((z-lo-.05)/.06)*(1-smooth((z-1.180)/.055)), 2.5)     # ends below the bust


MIDLINE = {'fat_abdomen', 'muscle_abdominal'}             # these two meet at the middle of the belly and blend there


def build_shapes(q):
    b = q.b; n = b.n_soft; out = {}; x = np.abs(q.x); z = q.z; J = q.JW
    limb = lambda t, a, c, d, e: smooth((t-a)/(c-a))*(1-smooth((t-d)/(e-d)))
    arm = limb(x, .175, .270, .310, .418)*(z > 1.30); thigh = limb(z, .555, .690, .760, .880)
    gate = 1-.92*np.clip(q.A, 0, 1)**1.1                    # tendon, bone and creases hold the skin
    for name, d in MUSCLE.items():
        for _, s in SIDES:
            h = sum(a*q.belly[m, s] for m, a in d['parts'].items())
            if d['ring']:
                r = arm if 'ceps' in name and 'quad' not in name else thigh
                cover = np.clip(sum(q.MW[m, s] for m in d['parts']), 0, 1); h = h+d['ring']*r*np.clip(b.diffuse(cover, 12.), 0, 1)
            h = b.diffuse(h*(gate**.5), 4.)
            out[f'{name}_{s.lower()}'] = dict(pos=h[:, None]*n*1e-3, neg=-d['atrophy']*h[:, None]*n*1e-3)
    n2 = unit(b.diffuse(b.n, 22.)); G = q.JW
    area = dict(belly=np.clip(G['abdomen']+.55*G['pelvis']+.40*G['thorax']*(1-smooth((z-1.17)/.11)), 0, 1), hip=np.clip(G['gluteal_L']+G['gluteal_R']+.5*G['pelvis'], 0, 1),
                arm=np.clip(G['upper_arm_L']+G['upper_arm_R'], 0, 1), thigh=np.clip(G['thigh_L']+G['thigh_R'], 0, 1))
    for name, d in FAT_CONTROL.items():
        for _, s in SIDES:
            side = q.half[s]
            gain = sum(f*FAT[a]['gain']*q.FW[a, s] for a, f in d['areas'].items())+d['skin'][0]*area[d['skin'][1]]*side*(1-.92*q.Af)
            lean = sum(f*FAT[a]['lean']*q.FW[a, s] for a, f in d['areas'].items())+.30*d['skin'][0]*area[d['skin'][1]]*side*(1-.92*q.Af)
            gain, lean = b.diffuse(gain, 5.), b.diffuse(lean, 5.)
            if 'waist_fill' in d:
                gain = gain+waist_fill(b, b.v+gain[:, None]*n2*1e-3, *d['waist_fill'])*side*(1-.96*q.Af)*smooth(gain/6.)
            pos = gain[:, None]*n2*1e-3
            for a, f in d['areas'].items():                    # resting shape of a standing body: heavy pads hang a little
                if FAT[a].get('drop'):
                    pos[:, 2] -= f*FAT[a]['drop']*1e-3*b.diffuse(q.FW[a, s]*gate, 6.)
            out[f'{name}_{s.lower()}'] = dict(pos=pos, neg=-lean[:, None]*n2*1e-3)
    ties = short_edges(b)
    pin = np.clip(b.diffuse(np.isin(np.arange(len(b.v)), b.rim).astype(float), 10.)*6, 0, 1)
    for k in out:                                          # neck seam, hands and feet never move; limbs stay strictly on their side
        sx = q.x*(1 if k.endswith('_l') else -1); own = smooth((sx+.020)/.006) if k[:-2] in MIDLINE else smooth(sx/.012)
        m = own*(1-smooth(pin))*(1-np.clip(sum(J[g+'_'+t] for g in ('hand', 'foot') for _, t in SIDES), 0, 1))
        for e in ('pos', 'neg'):
            D = trim(settle(out[k][e]*m[:, None], ties)); D[b.rim] = 0; out[k][e] = D
    return out
