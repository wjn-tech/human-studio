"""Step 1 of the R4.1 build: anatomical regions and the tissue data layer on the frozen body. Reads the core, writes nothing back."""
import numpy as np
from scipy.interpolate import PchipInterpolator
from scipy.spatial import cKDTree
from geo import Body, Patch, smooth, unit
from atlas import MUSCLES, REGION_FROM_MUSCLES
from atlas_layers import BONES, ADHERENCE, FAT

SIDES = ((1, 'L'), (-1, 'R'))
SKIN_MM = 1.6                       # nominal skin sheet inside the thickness sum
# Zones that a fat layer mostly covers over, with the share that still holds. All other zones hold with their full strength.
FAT_HOLD = dict(linea_alba=.04, lateral_rectus=0., iliac_crest=.16, umbilicus=.62, bicipital_groove=.10, lateral_leg=.1, greater_trochanter=.10,
                lateral_gluteal_depression=.28, mid_medial_thigh=.22, distal_posterior_thigh=.22, inferolateral_iliotibial_tract=.34, deltoid_insertion=.10, gastrocnemius_end=.1, inguinal_ligament=.55, inguinal_ligament_outer=.10)
ABDOMINAL_WALL_MM = 13.0            # muscle wall proxy where no bone lies behind (order of [U] in atlas_layers)
BONE_IDS = ['none', 'clavicle', 'scapula', 'humerus', 'forearm', 'hand', 'thorax', 'spine', 'pelvis', 'femur', 'patella', 'tibia', 'fibula', 'foot', 'abdominal_cavity']


def bump(x, peak, power=1.35):
    """0 at both ends, 1 at `peak`, flat at the ends (tendon like). x in 0..1."""
    peak = float(np.clip(peak, .02, .98)); g = np.log(.5)/np.log(peak)
    return np.sin(np.pi*np.clip(x, 0, 1)**g)**power


def dome(v, peak=.5, edge=0., power=.95):
    """Rounded cross-section of a muscle: `edge` is the height left at its outline."""
    s = np.where(v < peak, v/max(peak, 1e-6), (1-v)/max(1-peak, 1e-6))
    return edge+(1-edge)*np.clip(1-(1-np.clip(s, 0, 1))**2.2, 0, 1)**power


class Build:
    def __init__(self, log=print, current=False):
        self.b = b = Body(current=current); self.log = log; self.F = {}; self.meta = {}
        self.x, self.y, self.z = b.v.T
        self.P = {(k, s): Patch(b, k, c, sg) for k, c in MUSCLES.items() for sg, s in SIDES}
        self.FP = {(k, s): Patch(b, k, d['curves'], sg) for k, d in FAT.items() for sg, s in SIDES}
        log('sheets', len(self.P)+len(self.FP))
        self.left = smooth((self.x+.012)/.024)                      # soft midline split, sums to one with its mirror
        self.half = {'L': self.left, 'R': 1-self.left}
        self.coords(); self.groups(); self.muscles(); self.skeleton(); self.adherence(); self.fat(); self.tissue(); self.regions(); self.contact(); self.compression()

    def put(self, name, w, unit_, kind, text, clean=2e-3):
        w = np.asarray(w, float)
        if unit_ == '0..1':
            w = np.clip(w, 0, 1); w = np.where(w < clean, 0, w)
        self.F[name] = w.astype(np.float32); self.meta[name] = dict(unit=unit_, kind=kind, meaning=text)

    # -- limb coordinates ----------------------------------------------------------------------------------------------
    def coords(self):
        b, x, y, z = self.b, np.abs(self.x), self.y, self.z
        c = b.leg_axis(z); self.leg_a = np.degrees(np.arctan2(x-c[:, 0], -(y-c[:, 1])))        # 0 front, 90 outer, 180 back, -90 inner
        c = b.arm_axis(x); self.arm_a = np.degrees(np.arctan2(-(y-c[:, 0]), z-c[:, 1]))
        self.tor_a = np.degrees(np.arctan2(x, -(y+.02)))                                       # 0 front, 90 side, 180 back

    @staticmethod
    def around(a, knots, vals):
        k = np.array(knots, float); q = np.array(vals, float)
        return PchipInterpolator(np.r_[k-360, k, k+360], np.r_[q, q, q])(a)

    # -- volume groups: one-hot labels cut at the joints, then diffused. They always sum to one ------------------------
    def groups(self):
        b, x, y, z = self.b, np.abs(self.x), self.y, self.z
        hip = self.around(self.leg_a, [-90, -40, 0, 50, 90, 125, 150, 180, 210, 240], [.874, .905, .948, .962, .915, .868, .858, .857, .860, .866])
        self.hip_line = hip
        costal = np.interp(self.tor_a, [0, 40, 70, 100, 140, 180], [1.232, 1.186, 1.158, 1.150, 1.160, 1.172])
        crest = np.interp(self.tor_a, [0, 35, 60, 90, 130, 165, 180], [.985, .985, 1.000, 1.040, 1.046, 1.022, 1.010])
        self.costal, self.crest = costal, crest
        arm = (x > .165) & (z > 1.30); leg = (z < hip) & (x < .30) & (z < 1.0)
        lab = np.full(len(x), -1); names = ['neck', 'thorax', 'abdomen', 'pelvis']
        for g in ('breast', 'gluteal', 'upper_arm', 'forearm', 'hand', 'thigh', 'lower_leg', 'foot'):
            names += [g+'_L', g+'_R']
        I = {n: i for i, n in enumerate(names)}
        lab[:] = I['thorax']; lab[(z < costal)] = I['abdomen']; lab[z < crest] = I['pelvis']; lab[(z > 1.434) & (x < .072)] = I['neck']
        gp = {s: self.FP['gluteal', s] for _, s in SIDES}; core = np.load(b_core()/'Body_Region_Weights.npz', allow_pickle=False)
        bust = core['bust'].astype(float)*(z > 1.236)*(z < 1.345)
        for sg, s in SIDES:
            sd = self.x*sg > 0
            m = np.zeros(len(x), bool); m[gp[s].idx] = gp[s].dist > -.004; lab[m & sd & (z > hip) & (y > .02)] = I['gluteal_'+s]
            lab[(bust > .45) & sd & (y < -.045)] = I['breast_'+s]
            for g, m in (('upper_arm', arm & (x <= .432)), ('forearm', arm & (x > .432) & (x <= .634)), ('hand', arm & (x > .634)),
                         ('thigh', leg & (z >= .527)), ('lower_leg', leg & (z < .527) & (z >= .085)), ('foot', leg & (z < .085))):
                lab[m & sd] = I[g+'_'+s]
        H = np.zeros((len(x), len(names))); H[np.arange(len(x)), lab] = 1
        W = np.clip(b.diffuse(H, 17.), 0, None); W /= W.sum(1, keepdims=True); self.VW = W; self.vnames = names
        J = np.clip(b.diffuse(H, 25.), 0, None); J /= J.sum(1, keepdims=True); self.JW = {n: J[:, i] for n, i in I.items()}
        for i, n in enumerate(names):
            self.put('volume__'+n, W[:, i], '0..1', 'volume group', 'Share of this vertex in the volume-preservation group. All groups sum to 1.', 0)
        self.volume_id = W.argmax(1).astype(np.int16)

    # -- muscles -------------------------------------------------------------------------------------------------------
    BELLY = dict(  # (peak along the fibres, peak across, power along, softness mm)  shape of the bulge, artistic
        deltoid=(.46, .50, 1.05, 8), biceps=(.52, .50, 1.35, 6), brachialis=(.55, .5, 1.2, 7), triceps_lateral=(.50, .46, 1.35, 7), triceps_long=(.42, .46, 1.25, 7),
        triceps_tendon=(.4, .5, 1.2, 6), rectus_femoris=(.55, .5, 1.7, 11), vastus_lateralis=(.47, .52, 1.6, 16), vastus_medialis=(.62, .56, 1.2, 7),
        adductors=(.40, .5, 1.3, 10), biceps_femoris=(.50, .48, 1.7, 9), semitendinosus=(.47, .52, 1.6, 9), gluteus_maximus=(.42, .36, .95, 17), gluteus_medius=(.42, .5, 1.1, 15),
        gastrocnemius_lateral=(.46, .5, 1.1, 8), gastrocnemius_medial=(.52, .5, 1.1, 8), rectus_abdominis=(.62, .5, .7, 5), external_oblique=(.45, .5, .8, 10))
    SEGMENTS = (1.206, 1.166, 1.128)          # heights of the tendon lines across the rectus on this body

    def muscles(self):
        b = self.b; self.MW = {}; self.belly = {}; big = {'pectoralis_major', 'latissimus', 'trapezius_upper', 'trapezius_lower', 'gluteus_maximus', 'external_oblique', 'gluteus_medius'}
        cover = np.zeros(len(b.v)); best = np.zeros(len(b.v)); mid = np.full(len(b.v), -1, np.int16); fibre = np.zeros((len(b.v), 3)); self.mus_names = [f'{k}_{s}' for k in MUSCLES for _, s in SIDES]
        for (k, s), p in self.P.items():
            thin = np.median(p.width) < .032            # about three mesh edges: soften more, or the strap turns jagged
            w = np.clip(b.diffuse(p.member(*((13., 11.) if k in big else (12., 5.) if thin else (9., 9.))), 9. if thin else 6.), 0, 1)
            pu, pv, pw, soft = self.BELLY.get(k, (.5, .5, 1.1, 8)); soft = max(soft, 9.) if thin else soft
            t = np.clip(b.diffuse(p.full(bump(p.u, pu, pw)*dome(p.vv, pv, .16)*smooth((p.dist*1e3+(12. if thin else 8.))/(12. if thin else 8.))), soft), 0, None)
            if k == 'rectus_abdominis':
                for h in self.SEGMENTS:
                    t = t*(1-.42*np.exp(-.5*((self.z-h)/.0062)**2))
            self.MW[k, s] = w; self.belly[k, s] = t/t.max()
            self.put(f'muscle__{k}_{s}', w, '0..1', 'muscle region', 'Skin over this muscle. 0.5 lies on the outline.')
            cover = 1-(1-cover)*(1-w*(.3+.7*self.belly[k, s]))
            score = w*(.6+.4*self.belly[k, s]); j = (score > best) & (w > .25); best = np.where(j, score, best); mid[j] = self.mus_names.index(f'{k}_{s}')
            d = np.zeros((len(b.v), 3)); d[p.idx] = p.fibre; fibre[j] = d[j]
        self.muscle_cover = cover; self.muscle_id = mid; self.fibre = fibre.astype(np.float32)

    # -- skeleton proxies ----------------------------------------------------------------------------------------------
    def skeleton(self):
        b = self.b; C = []; R = []; I = []; self.tubes = []
        for name, side, bone, pts in BONES:
            for sg, s in (SIDES if side == 'B' else ((1, 'M'),)):
                c, r = [], []
                for p, rad in pts:
                    if p[0] == 'raw':
                        q = np.array([p[1]*sg, p[2], p[3]])
                    else:
                        a, n = b.point(p[1], sg); n = unit(b.n_soft[b.kd.query(a)[1]]*.5+n*.5); q = a-n*(p[2]+rad)*1e-3
                    c.append(q); r.append(rad*1e-3)
                c, r = np.array(c), np.array(r)
                if side == 'M':
                    c[:, 0] = 0
                L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(c, axis=0), axis=1))]; t = np.arange(0, L[-1]+.0015, .003)
                cc = PchipInterpolator(L, c)(np.minimum(t, L[-1])) if len(c) > 2 else np.stack([np.interp(t, L, c[:, k]) for k in range(3)], 1)
                rr = np.interp(t, L, r); C.append(cc); R.append(rr); I.append(np.full(len(t), BONE_IDS.index(bone)))
                self.tubes.append(dict(name=f'{name}_{s}' if side == 'B' else name, bone=bone, points=c.round(5).tolist(), radii=r.round(5).tolist()))
        # Rib cage shell: closed sections between breastbone and spine, inset from the measured trunk width.
        zs = np.linspace(1.165, 1.405, 33); half = np.interp(zs, [1.165, 1.20, 1.24, 1.28, 1.32, 1.36, 1.405], [.0765, .0835, .0915, .0985, .1010, .0930, .0640])
        for z, a in zip(zs, half):
            f = b.point(('fr', 0., float(z)))[0][1]+.0055; k = b.point(('bk', 0., float(z)))[0][1]-.014; cy, h = (f+k)/2, (k-f)/2
            th = np.radians(np.arange(0, 360, 4)); e = 2/2.25
            p = np.stack([a*np.sign(np.sin(th))*np.abs(np.sin(th))**e, cy-h*np.sign(np.cos(th))*np.abs(np.cos(th))**e, np.full(len(th), z)], 1)
            keep = z > np.interp(np.degrees(np.arctan2(np.abs(p[:, 0]), -(p[:, 1]-cy))), [0, 40, 70, 100, 140, 180], [1.232, 1.186, 1.158, 1.150, 1.160, 1.172])
            C.append(p[keep]); R.append(np.full(keep.sum(), .002)); I.append(np.full(keep.sum(), BONE_IDS.index('thorax')))
        C, R, I = np.concatenate(C), np.concatenate(R), np.concatenate(I)
        d = np.empty(len(b.v)); j = np.empty(len(b.v), int)
        for s in range(0, len(b.v), 3000):
            q = np.linalg.norm(b.v[s:s+3000, None]-C[None], axis=2)-R; j[s:s+3000] = q.argmin(1); d[s:s+3000] = q.min(1)
        d *= 1e3; bone = I[j]
        # Hands and feet: thin tissue, thicker on palm and sole.
        hand = self.JW['hand_L']+self.JW['hand_R']; foot = self.JW['foot_L']+self.JW['foot_R']
        palm = smooth((-b.n_soft[:, 2]+.25)/.9)*hand; sole = smooth((-b.n_soft[:, 2]+.15)/.8)*foot; self.palm, self.sole = palm, sole
        thin = 2.6+4.5*palm+7.5*sole; m = np.clip(hand+foot, 0, 1); d = d*(1-m)+thin*m
        bone = np.where(hand > .5, BONE_IDS.index('hand'), np.where(foot > .5, BONE_IDS.index('foot'), bone))
        # Belly: no bone behind the skin. The inner limit is the muscle wall.
        wall = np.clip(self.VW[:, self.vnames.index('abdomen')]+self.VW[:, self.vnames.index('pelvis')]*smooth((-self.y-.01)/.05)*smooth((self.z-.90)/.05), 0, 1)
        self.wall = wall*smooth((d-14.)/16.)
        bone = np.where(self.wall > .5, BONE_IDS.index('abdominal_cavity'), bone)
        self.d_bone = np.maximum(d, 1.2); self.bone_id = bone.astype(np.int16)
        self.SI = np.clip(b.diffuse(np.exp(-(np.maximum(self.d_bone-2.5, 0)/9.)**1.3)*(1-self.wall), 6.), 0, 1)

    # -- where the skin is tied down -----------------------------------------------------------------------------------
    def adherence(self):
        b = self.b; keep = np.ones(len(b.v)); soft = np.ones(len(b.v)); self.zones = []
        for name, src, code, side, pts, strength, rad in ADHERENCE:
            for sg, s in (SIDES if side == 'B' else ((1, 'M'),)):
                q = np.array([b.point(p, sg)[0] for p in pts]); L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))] if len(q) > 1 else np.array([0.])
                if len(q) > 1:
                    t = np.linspace(0, L[-1], max(int(L[-1]/.002), 2)); f = PchipInterpolator(L, q)(t) if len(q) > 2 else np.stack([np.interp(t, L, q[:, k]) for k in range(3)], 1)
                    q = np.array([b.closest(a)[0] for a in f])
                seed = np.zeros(len(b.v)); d, j = cKDTree(q).query(b.v); nn = b.n_soft[b.kd.query(q)[1]][j]
                ok = (nn*b.n_soft).sum(1) > .05; seed = np.exp(-.5*(d*1e3/rad)**2)*ok
                a = np.clip(b.diffuse(seed, 4.), 0, 1); keep *= 1-strength*a
                soft *= 1-FAT_HOLD.get(name, strength)*np.clip(b.diffuse(seed, 7. if name != 'umbilicus' else 3.), 0, 1); self.zones.append(dict(name=name+('' if side == 'M' else '_'+s), source=src, code=code, strength=strength, radius_mm=rad))
        bony = .55*self.SI**1.2; keep *= 1-bony
        A = 1-keep; A = np.maximum(A, .93*np.clip(self.palm*1.15, 0, 1)); A = np.maximum(A, .95*np.clip(self.sole*1.15, 0, 1))
        self.A = np.clip(b.diffuse(A, 4.), 0, 1)
        hip_bone = np.exp(-.5*((self.z-1.02)/.055)**2)          # fat rolls over the hip bone
        bone = np.clip(b.diffuse(self.SI**1.2, 14.), 0, 1)      # a soft edge below the ribs, or the belly gets a shelf there
        self.Af = np.clip(b.diffuse(np.maximum(1-soft*(1-.36*(1-.9*hip_bone)*bone), np.maximum(self.palm, self.sole)), 3.), 0, 1)   # what holds fat back

    # -- fat -----------------------------------------------------------------------------------------------------------
    def fat(self):
        b = self.b; self.FW = {}
        for k, d in FAT.items():
            part = {}
            for sg, s in SIDES:
                p = self.FP[k, s]; pu, pv = d['peak']
                along = np.sin(np.pi*np.clip(p.u, 0, 1)**(np.log(.5)/np.log(pu)))**.9
                across = np.cos(np.pi/2*p.vv)**1.15 if d.get('mid') else np.sin(np.pi*np.clip(p.vv, 0, 1)**(np.log(.5)/np.log(pv)))**.9
                edge = np.minimum(p.dist, 9.) if not d.get('mid') else np.where(p.vv < .5, np.maximum(p.dist, 0)+.02*(p.dist > -.004), p.dist)
                part[s] = p.full(along*across*smooth((edge*1e3+14.)/14.))
            if d.get('mid'):
                t = np.maximum(part['L'], part['R']); t = np.clip(b.diffuse(t, d['soft']), 0, None); t /= t.max(); part = {s: t*self.half[s] for s in part}
            else:
                for s in part:
                    t = np.clip(b.diffuse(part[s], d['soft']), 0, None); part[s] = t/t.max()
            for s in part:
                w = part[s]*(1-.92*self.Af); self.FW[k, s] = w
                self.put(f'fat__{k}_{s}', w, '0..1', 'fat area', 'Shape of this subcutaneous fat area after skin adherence is taken into account.')
        hf = np.clip(self.JW['hand_L']+self.JW['hand_R']+self.JW['foot_L']+self.JW['foot_R'], 0, 1); neck = self.JW['neck']
        base = 3.6*(1-.62*self.SI)*(1-.72*hf)*(1-.30*neck)+1.6*self.sole+.8*self.palm
        self.fat_mm = b.diffuse(base+sum(FAT[k]['base']*w for (k, _), w in self.FW.items()), 5.)
        self.fat_cap = sum(FAT[k]['gain']*w for (k, _), w in self.FW.items())

    # -- the tissue properties -----------------------------------------------------------------------------------------
    def tissue(self):
        b = self.b; total = self.d_bone*(1-self.wall)+(self.fat_mm+ABDOMINAL_WALL_MM+SKIN_MM)*self.wall
        total = np.maximum(b.diffuse(total, 7.), 2.0); fat = np.minimum(self.fat_mm, .62*np.maximum(total-SKIN_MM, .4)); fat = np.maximum(b.diffuse(fat, 4.), .2)
        mus = np.maximum(total-SKIN_MM-fat, 0)*np.clip(self.muscle_cover*1.35, .12, 1); mus = np.maximum(b.diffuse(mus, 4.), 0); self.fat_mm, self.mus_mm, self.total_mm = fat, mus, total
        A, SI = self.A, self.SI; pf = fat/total; pm = np.clip(mus/total, 0, 1); pr = np.clip(1-pf-pm, 0, 1)
        self.MI = np.clip(self.muscle_cover*np.clip(mus/12., 0, 1)**.45, 0, 1); self.FI = np.clip(self.fat_cap/self.fat_cap.max(), 0, 1)**.75
        q = (fat+.35*mus)/9.*(1-A)*(1-.7*SI); mob = q/(1+q); mob /= mob.max()
        st = .16*pf+.52*pm+.92*pr; st = st+(1-st)*(.55*A+.30*SI)
        damp = np.clip(.22+.62*pf*np.clip(total/26., 0, 1.3)+.16*A, 0, 1)
        T = 'tissue property'
        self.put('tissue__skeletal_influence', SI, '0..1', T, 'How strongly bone shapes the skin here. exp(-((d-2.5 mm)/9 mm)^1.3), d = distance from skin to the bone proxies.')
        self.put('tissue__muscle_influence', self.MI, '0..1', T, 'How strongly muscle shapes the skin here. Muscle coverage times thickness of the muscle layer.')
        self.put('tissue__fat_influence', self.FI, '0..1', T, 'How much subcutaneous fat can build up here, after skin adherence.')
        self.put('tissue__skin_attachment', A, '0..1', T, 'How firmly the skin is tied to deep fascia or bone. 1 = fixed. From the listed adherence zones, nearby bone, palm and sole.')
        self.put('tissue__mobility', mob, '0..1', T, 'How freely the soft tissue can slide or swing. q/(1+q), q = (fat + 0.35 muscle)/9 mm * (1-attachment) * (1-0.7 skeletal).')
        self.put('tissue__thickness_mm', total, 'mm proxy', T, 'Skin to bone proxy, or to the inner side of the muscle wall on the belly.')
        self.put('tissue__fat_thickness_mm', fat, 'mm proxy', T, 'Fat layer proxy on the default body.')
        self.put('tissue__muscle_thickness_mm', mus, 'mm proxy', T, 'Muscle layer proxy on the default body.')
        self.put('tissue__stiffness', st, '0..1', T, 'Relative resistance for a future solver: 0.16 fat share + 0.52 muscle share + 0.92 rest, raised by attachment and bone. No Pascal value.')
        self.put('tissue__damping', damp, '0..1', T, 'Relative damping for a future solver. Rises with the thickness and share of fat. No physical unit.')

    # -- the regions named in the handover ------------------------------------------------------------------------------
    def regions(self):
        b = self.b; K = 'body region'; self.region_list = {}
        def add(name, w, text):
            self.put('region__'+name, w, '0..1', K, text); self.region_list.setdefault(name[:-2] if name[-2:] in ('_L', '_R') else name, []).append('region__'+name)
        for r, ms in REGION_FROM_MUSCLES.items():
            for _, s in SIDES:
                w = 1-np.prod([1-self.MW[m, s] for m in ms], axis=0); add(f'{r}_{s}', w, 'Union of: '+', '.join(ms))
        def zone(mask, sig):
            return np.clip(b.diffuse(mask.astype(float), sig), 0, 1)
        z, x = self.z, np.abs(self.x); trunk = 1-sum(self.JW[g+'_'+s] for g in ('upper_arm', 'forearm', 'hand') for _, s in SIDES)
        rib = zone((z > self.costal) & (z < 1.408) & (x < .150), 13.)*np.clip(trunk*1.2, 0, 1); waist = zone((z > 1.088) & (z < 1.186), 15.); pel = zone((z < self.crest) & (z > self.hip_line), 13.)
        for _, s in SIDES:
            add('neck_'+s, self.JW['neck']*self.half[s], 'Neck down to its base.')
            add('rib_cage_'+s, rib*self.half[s], 'Skin over the rib cage, bounded below by the costal arch.')
            add('waist_'+s, waist*self.half[s], 'Band between the costal arch and the iliac crest.')
            add('pelvis_'+s, pel*self.half[s], 'Between iliac crest and groin / gluteal fold.')
        J = self.JW; joints = dict(shoulder=[('upper_arm', 'thorax')], elbow=[('upper_arm', 'forearm')], wrist=[('forearm', 'hand')], hip=[('thigh', 'pelvis'), ('thigh', 'gluteal')], knee=[('thigh', 'lower_leg')], ankle=[('lower_leg', 'foot')])
        for j, pairs in joints.items():
            for _, s in SIDES:
                g = lambda n: J.get(n+'_'+s, J.get(n)); w = np.clip(4*sum(g(a)*g(c) for a, c in pairs), 0, 1); w = np.clip(b.diffuse(w, 5.), 0, 1)*self.half[s]
                add(f'joint_{j}_{s}', w/w.max(), 'Transition around the joint, for blending morphs, skinning and correctives.')
        w = np.clip(4*J['neck']*J['thorax'], 0, 1); w /= w.max()
        for _, s in SIDES:
            add('joint_neck_base_'+s, w*self.half[s], 'Transition between neck and trunk.')

    # -- where the body can touch itself, and collision bodies ------------------------------------------------------------
    def contact(self):
        b = self.b; c = np.zeros(len(b.v)); n = b.n_soft
        t = unit(np.cross(n, np.where(np.abs(n[:, 2:]) < .8, [[0, 0, 1.]], [[1., 0, 0]]))); w = np.cross(n, t)
        for tilt, spin in [(0, 0)]+[(38, a) for a in range(0, 360, 60)]:
            q, a = np.radians(tilt), np.radians(spin); d = np.cos(q)*n+np.sin(q)*(np.cos(a)*t+np.sin(a)*w)
            for i in range(len(b.v)):
                h = b.ray(b.v[i]+n[i]*.004, d[i], .13)
                if h is not None and np.dot(h[1], d[i]) < -.2:
                    c[i] = max(c[i], 1-smooth((np.linalg.norm(h[0]-b.v[i])-.012)/.105))
        self.put('collision__self_contact', np.clip(b.diffuse(c, 9.), 0, 1), '0..1', 'collision region', 'Measured on the default pose by rays in a 38 degree cone: skin that faces other skin within 12 cm (inner thighs, armpit, gluteal fold, fingers).')
        self.collision_bodies = {n: i for i, n in enumerate(self.vnames)}

    # -- typical outside pressure ---------------------------------------------------------------------------------------
    def compression(self):
        b, z, y, x = self.b, self.z, self.y, np.abs(self.x); K = 'compression region'; trunk = np.clip(1-sum(self.JW[g+'_'+s] for g in ('upper_arm', 'forearm', 'hand') for _, s in SIDES), 0, 1)
        band = lambda c, h, sg=6.: np.clip(b.diffuse((np.abs(z-c) < h).astype(float), sg), 0, 1)*trunk
        back = smooth((b.n_soft[:, 1]-.05)/.6)
        seat = np.clip(b.diffuse(((z > .800) & (z < .905) & (b.n_soft[:, 1] > .30) & (y > .01) & (x < .16)).astype(float), 12.), 0, 1)
        lie = back*trunk*smooth((z-.90)/.05)*(1-smooth((z-1.42)/.05))
        strap = np.clip(b.diffuse(((np.abs(x-.088) < .016) & (z > 1.375) & (b.n_soft[:, 2] > .15)).astype(float), 6.), 0, 1)
        for n, w, t in (('seat', seat, 'Sitting: lower gluteal area and upper back of the thigh.'), ('back_support', lie, 'Leaning back or lying on the back.'), ('waistband', band(1.118, .016), 'Belt or waistband.'),
                        ('hip_band', band(1.000, .018), 'Low waistband on the hips.'), ('chest_band', band(1.226, .014), 'Band under the bust.'), ('shoulder_strap', strap, 'Bag or garment strap.'), ('sole', self.sole, 'Standing.'), ('palm', self.palm, 'Gripping and leaning on the hand.')):
            self.put('compression__'+n, w, '0..1', K, t+' Area only; how far it gives way follows fat thickness and stiffness.')
        cap = self.fat_mm*(1-self.A)*(1-self.F['tissue__stiffness'].astype(float))
        self.put('compression__capacity', cap/cap.max(), '0..1', K, 'Relative room to give way under pressure: fat thickness * (1-attachment) * (1-stiffness).')


def b_core():
    from geo import CORE
    return CORE
