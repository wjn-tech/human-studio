"""R4 tissue layer on top of the frozen body engine. NumPy only, no Blender and no SciPy.

    from tissue import load
    model = load()                                  # wraps Human_Studio_Core, which stays untouched
    v, head_dz = model.deform({'height': .3}, {'muscle_deltoid': .6, 'fat_abdomen': .4})

Evaluation order: 1. the frozen engine makes the body from its 92 parameters. 2. the tissue shapes are added as plain offsets,
so they also work as ordinary morph targets in a game engine. 3. the thigh guard keeps the inner thighs from crossing. With all
tissue controls at zero steps 2 and 3 are skipped and the result is the engine's own array, bit for bit.
Fat controls go from -1 to 2. Up to 1 they use their own shape. From 1 to 2 a second, separately sculpted shape is added on top,
because a heavy figure is not a lean figure scaled up.

Coupling (R4.4) decides the weights of these shapes, it never edits a shape:
  resolve    main sliders (body fat, muscle, where they sit) plus local sliders, then neighbouring fat areas pull each other along
  frame      thickness follows the size of the frame: each weight is multiplied by the ring radius of this body over the default one
  covered    fat hides the edges of the body sliders at the waist: one corrective shape per slider, weight = slider x belly fat
  bridges    where a full area meets a lean one a corrective shape softens the slope, weight = their difference
The control 'plain' = 1 switches the four off and gives the plain addition of R4.3 back exactly.

Correctives for combinations (R4.5), again only small added shapes:
  edges      a body slider ends in an edge: where muscle or fat is used, the edge is faired. weight = slider x how much tissue is there
  hip_line   the corner above very full hips, weight = hip fat from .8 to 2
The control 'edges': -1 = off (R4.4 bit for bit), 0 = where muscle or fat is used, 1 = on the bare body too.

Breasts (R4.5b): the size follows the fat of the chest. 'breast_size' then moves it from there, -1 = smallest, 1 = largest, on every body.
'breast_fixed' = 1 stops the following, which gives R4.5 bit for bit.
Fuller breasts (R6): 'bust' grows round breasts up to about 1000 cc, 'bust_lift' lifts them or lets them hang, 'bust_close' brings them together. All zero = the approved shapes.

Neck (H2), for the figure with the R9 head only, off unless asked for:
  head_follow 0..1   the neck gets fuller with the fat of chest, back and upper arms. This moves the rim of the neck too, so the head has to
                     take the same movement: `neck_weights` gives the two weights for its shapes. The old V2 head cannot do that.

Model figure (M1): 'model_figure' 0..1 leads the default body to the proportions of a fashion model. One added shape, everything else works on top.

Turning the offsets with the skin normal of the changed body was tested and rejected: on a compressed waist the normals
converge and fold the mesh, while the existing parameters hardly rotate the skin in the tissue areas."""
from pathlib import Path
import hashlib
import json
import sys
import numpy as np

HERE = Path(__file__).resolve().parents[1]
CORE = HERE.parent/'03_Body_Blender/HumanStudio_P23R_Batch5_Blender_INTERNAL/Human_Studio_Core'
SCHEMA = 'human-studio-tissue-r4/7'
SIZES = ('breast_size', 'bust', 'bust_lift', 'bust_close')            # controls without a shape of their own name
BODY_DENSITY = 1.                                   # kg per litre of the whole body with air in the lungs, rounded
GUARD_MARGIN = .0008                                # metres kept free on each side of the midline between the thighs
FAT_DENSITY, MUSCLE_DENSITY = .90, 1.06             # g per cm3, common textbook values


class TissueError(ValueError):
    """Wrong data for this body, or a control outside its range."""


def topology_id(counts, flat):
    """Same identity as the P2.2 tissue files: polygon sizes, then vertex indices, both little-endian int32."""
    return hashlib.sha256(np.asarray(counts, '<i4').tobytes()+np.asarray(flat, '<i4').tobytes()).hexdigest()


def _sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def ramp(x, a, b):
    t = np.clip((x-a)/(b-a), 0., 1.); return t*t*t*(10.+t*(-15.+6.*t))


def _frozen(a):
    a.setflags(write=False)
    return a


class TissueData:
    """The stored fields and shapes. Refuses to load against another topology or a damaged file."""
    def __init__(self, data=None, counts=None, flat=None, points=None):
        self.root = Path(data) if data else HERE/'data'
        self.spec = json.loads((self.root/'Tissue_Spec_R4.json').read_text(encoding='utf8'))
        if self.spec.get('schema') != SCHEMA:
            raise TissueError(f"unknown tissue schema {self.spec.get('schema')!r}")
        for name, h in self.spec['files'].items():
            if _sha(self.root/name) != h:
                raise TissueError(f'{name} does not match its recorded hash. Restore it from the repository.')
        body = self.spec['body']
        if counts is not None and topology_id(counts, flat) != body['topology_sha256']:
            raise TissueError('this mesh has another topology than the tissue data')
        if points is not None and hashlib.sha256(np.ascontiguousarray(points, '<f4').tobytes()).hexdigest() != body['points_sha256']:
            raise TissueError('the default body differs from the one the tissue data was built on')
        self.controls = json.loads((self.root/'Tissue_Controls_R4.json').read_text(encoding='utf8'))['controls']
        self._fields = None; self.edited = {}; self._detail = None
        self.coupling = json.loads((self.root/'Tissue_Coupling_R4.json').read_text(encoding='utf8')); self.rings = {k: (_frozen(np.array(q['vertices'], np.int64)), [a for a in range(3) if a != q['axis']], q['radius']) for k, q in self.coupling['frame']['rings'].items()}
        with np.load(self.root/'Tissue_Coupling_R4.npz', allow_pickle=False) as d:
            self.cover = {k: (_frozen(d[f'{k}.i'].astype(np.int64)), _frozen(d[f'{k}.d'].astype(np.float64))) for k in [*self.coupling['covered']['sliders'], *(f'{n}{e}_{s}' for n in self.coupling['bridge']['shapes'] for e in ('', '_heavy') for s in 'lr')]}
        self.correct = json.loads((self.root/'Tissue_Correctives_R4_5.json').read_text(encoding='utf8')); self._edges = [(k, *k.partition('.')[::2]) for k in self.correct['edges']]
        with np.load(self.root/'Tissue_Correctives_R4_5.npz', allow_pickle=False) as d:
            self.cover.update({k: (_frozen(d[f'{k}.i'].astype(np.int64)), _frozen(d[f'{k}.d'].astype(np.float64))) for k in [*self.correct['edges'], 'hip_line_l', 'hip_line_r']})
        self.breast = json.loads((self.root/'Tissue_Breast_R4.json').read_text(encoding='utf8'))
        with np.load(self.root/'Tissue_Breast_R4.npz', allow_pickle=False) as d:
            self.cover.update({k: (_frozen(d[f'{k}.i'].astype(np.int64)), _frozen(d[f'{k}.d'].astype(np.float64))) for k in self.breast['shapes']})
        self.bust = json.loads((self.root/'Tissue_Bust_R6.json').read_text(encoding='utf8')) if (self.root/'Tissue_Bust_R6.json').is_file() else None
        if self.bust:
            with np.load(self.root/'Tissue_Bust_R6.npz', allow_pickle=False) as d:
                self.cover.update({k: (_frozen(d[f'{k}.i'].astype(np.int64)), _frozen(d[f'{k}.d'].astype(np.float64))) for k in self.bust['shapes']})
        self.neck = json.loads((self.root/'Tissue_Neck_R4.json').read_text(encoding='utf8'))
        with np.load(self.root/'Tissue_Neck_R4.npz', allow_pickle=False) as d:
            self.cover.update({k: (_frozen(d[f'{k}.i'].astype(np.int64)), _frozen(d[f'{k}.d'].astype(np.float64))) for k in self.neck['shapes']})
        self.model = json.loads((self.root/'Tissue_Model_R4.json').read_text(encoding='utf8'))
        with np.load(self.root/'Tissue_Model_R4.npz', allow_pickle=False) as d:
            self.cover.update({k: (_frozen(d[f'{k}.i'].astype(np.int64)), _frozen(d[f'{k}.d'].astype(np.float64))) for k in self.model['shapes']})
        self.shapes = {}; known = {f'{k}_{s}' for k, c in self.controls.items() if not c.get('parent') for s in 'lr'} | {f"{c['beyond']}_{s}" for c in self.controls.values() if c.get('beyond') for s in 'lr'}
        for f in self.spec['shape_files']:                       # R4.1 is approved and stays its own file; later stages add files
            with np.load(self.root/f, allow_pickle=False) as d:
                for k in d.files:
                    name, part = k.rsplit('.', 1)
                    if name == 'guard_inner_thigh':
                        self.guard = _frozen(d[k].astype(np.int64)); continue
                    if name not in known:                        # an approved file may hold shapes that are no longer used
                        continue
                    self.shapes.setdefault(name, {})[part] = _frozen(d[k].astype(np.int64 if part == 'i' else np.float64))

    @property
    def fields(self):
        """All per-vertex fields, loaded on first use. Hand-painted fields in data/edits replace the built ones."""
        if self._fields is None:
            with np.load(self.root/'Tissue_Fields_R4.npz', allow_pickle=False) as d:
                f = {k: d[k] for k in d.files}
            self.edited = self.read_edits()
            f.update({k: w for k, w in self.edited.items() if k in f}); self._fields = {k: _frozen(a) for k, a in f.items()}
        return self._fields

    @property
    def edits_file(self):
        return self.root/'edits/Tissue_Edits_R4.npz'

    def read_edits(self):
        if not self.edits_file.is_file():
            return {}
        with np.load(self.edits_file, allow_pickle=False) as d:
            if str(d['topology']) != self.spec['body']['topology_sha256']:
                raise TissueError('data/edits belongs to another topology')
            return {k: d[k] for k in d.files if k != 'topology'}

    def save_edit(self, name, values):
        """Store one painted field next to the built data. Pass None to drop the edit and return to the built field."""
        if name not in self.spec['fields']:
            raise TissueError(f'{name}: unknown field')
        e = self.read_edits()
        if values is None:
            e.pop(name, None)
        else:
            w = np.asarray(values, np.float32)
            if w.shape != (self.spec['body']['vertices'],) or not np.isfinite(w).all() or w.min() < 0 or (self.spec['fields'][name]['unit'] == '0..1' and w.max() > 1):
                raise TissueError(f'{name}: needs one finite value per vertex in the range of the field')
            e[name] = w
        self.edits_file.parent.mkdir(parents=True, exist_ok=True); np.savez_compressed(self.edits_file, topology=self.spec['body']['topology_sha256'], **e); self._fields = None

    def bases(self, *kinds):
        """The shared controls, all of them or only these kinds: 'muscle', 'fat', 'detail'. The main sliders are 'main_muscle' and 'main_fat'."""
        return tuple(k for k, c in self.controls.items() if not c.get('parent') and c['tissue'] in (kinds or ('muscle', 'fat', 'detail')))

    def resolve(self, values):
        """Check the controls and return {(base, side): effective value}.
        Effective = main slider + shared value + side offset, held inside the range, then neighbouring fat areas pull each other along."""
        p = {}
        for k, a in (values or {}).items():
            if k not in self.controls:
                raise TissueError(f'{k}: unknown tissue control')
            a = float(a)
            lo, hi = self.controls[k]['hard']
            if not np.isfinite(a) or a < lo-1e-9 or a > hi+1e-9:
                raise TissueError(f'{k}: outside [{lo:g}, {hi:g}]')
            p[k] = min(hi, max(lo, a))
        out = {}; main = self._main(p)
        for b in self.bases('muscle', 'fat', 'detail', 'breast'):
            g = main.get(b, 0.)
            for s in 'lr':
                e = p.get(b, 0.)+p.get(f'{b}_{s}', 0.)
                lo, hi = self.controls[b]['hard']
                if e > hi+1e-6 or e < lo-1e-6:
                    raise TissueError(f'{b}: shared value plus {"left" if s == "l" else "right"} offset is {e:.2f}, outside [{lo:g}, {hi:g}]')
                e = min(hi, max(lo, e+g))
                if e:
                    out[b, s] = e
        return self._link(out, 1-p.get('plain', 0.))

    def _main(self, p):
        """What the main sliders give each area. The pattern P moves tissue: M + |P| (share - 1) (M + 1) / 2, plus one common shift that
        keeps the total mass of an even body with the same M. Close to the top of the range the shift is limited, so mass drops a little there."""
        out = {}
        for kind, c in self.coupling['main'].items():
            m, q = p.get(c['amount'], 0.), p.get(c['pattern'], 0.); share, kg = c['share_plus' if q > 0 else 'share_minus'], c['kg']; lo, hi = c['range']
            if not q or not m+1:
                if m:
                    out.update(dict.fromkeys(share, m))
                continue
            e = {k: m+abs(q)*(x-1)*(m+1)/2 for k, x in share.items()}; mass = lambda k, a: kg[k][0]*min(a, 0.)+kg[k][1]*min(max(a, 0.), 1.)+kg[k][2]*max(a-1, 0.)
            total = lambda t: sum(mass(k, min(hi, max(lo, x+t))) for k, x in e.items()); want = sum(mass(k, m) for k in e); u, w = -c['shift'], c['shift']
            for _ in range(40):
                t = (u+w)/2
                if total(t) < want:
                    u = t
                else:
                    w = t
            out.update({k: x+(u+w)/2 for k, x in e.items()})
        return out

    def neck_weights(self, values, act=None):
        """How full neck and face are with these controls: weights of the soft and of the heavy stage. Lean bodies give a small negative soft."""
        a = float((values or {}).get('head_follow', 0.)); c = self.neck; act = (self.resolve(values) if act is None else act) if a else {}
        f = sum(act.get((k, s), 0.) for k in c['by'] for s in 'lr')/(2*len(c['by'])); return a*(c['lean']*min(f, 0.)+min(max(f, 0.), 1.)), a*max(f-1, 0.)

    def _link(self, act, on):
        """Fat does not stop at a border. Beyond a free difference the leaner neighbour is lifted and the fuller one gives a little."""
        c = self.coupling['link']; new = {}
        if on <= 0 or not any(k[0].startswith('fat_') for k in act):
            return act
        for s in 'lr':
            up, down = {}, {}
            for a, b, w in c['pairs']:
                x, y = act.get((a, s), 0.), act.get((b, s), 0.); hi, lo = (a, b) if x > y else (b, a); d = abs(x-y)-c['free']
                if d > 0:
                    d = on*w*d*d/(d+c['soft']); up[lo] = max(up.get(lo, 0.), c['lift']*d); down[hi] = max(down.get(hi, 0.), c['give']*d)
            for k in dict.fromkeys([*up, *down]):
                new[k, s] = act.get((k, s), 0.)+up.get(k, 0.)-down.get(k, 0.)
        return {k: e for k, e in {**act, **new}.items() if e} if new else act

    def frame(self, v, on=1.):
        """How large the frame of this body is at each ring, 1 = default body. Kept inside the tested range."""
        lo, hi = self.coupling['frame']['limits']; out = {}
        for k, (i, ax, r0) in self.rings.items():
            p = v[i][:, ax]; out[k] = 1+on*(min(hi, max(lo, float(np.sqrt(((p-p.mean(0))**2).sum(1)).mean())/r0))-1)
        return out

    def size(self, frame, b, s):
        k = self.coupling['frame']['of'].get(b); return frame.get(k, frame.get(f'{k}_{s}', 1.)) if frame else 1.

    @property
    def detail(self):
        """Soft area of each control and side for the fine definition map, loaded on first use."""
        if self._detail is None:
            with np.load(self.root/'Tissue_Detail_R4_2.npz', allow_pickle=False) as d:
                self._detail = {k[:-2]: (_frozen(d[k].astype(np.int64)), _frozen(d[k[:-2]+'.w'].astype(np.float64))) for k in d.files if k.endswith('.i')}
        return self._detail

    def detail_weight(self, values):
        """How visible the fine definition map is at each vertex, 0..1. More muscle shows more, fat hides it. None = map off."""
        act = self.resolve(values); d = act.get(('definition', 'l'), 0.)
        if d <= 0:
            return None
        r = self.spec['detail']['weight']; n = self.spec['body']['vertices']; num, den = np.zeros(n), np.zeros(n); fats = self.bases('fat')
        for s in 'lr':
            mean = sum(min(max(act.get((k, s), 0.), 0.), 1.) for k in fats)/len(fats)
            for b in (b for b in self.bases('muscle') if f'{b}_{s}' in self.detail):
                m = act.get((b, s), 0.); f = min(max(act.get((self.controls[b].get('covered_by'), s), 0.), .8*mean, 0.), 1.); i, w = self.detail[f'{b}_{s}']
                a = d*(r['base']+(1-r['base'])*m**r['power'] if m >= 0 else r['base']*(1+m))*(1-f)**2; num[i] += w*a; den[i] += w
        return num/np.maximum(den, 1e-6)*np.minimum(den, 1.)

    def displacement(self, active, n, only=None, frame=None):
        """Sum of the active shapes in the default-body frame, metres. frame: result of frame(), scales the thickness."""
        D = np.zeros((n, 3))
        for (b, s), a in active.items():
            c = self.controls[b]
            if f'{b}_{s}' not in self.shapes:              # 'definition' moves no vertex
                continue
            if only and c['tissue'] != only:
                continue
            z = self.shapes[f'{b}_{s}']; i = z['i']; g = self.size(frame, b, s)
            if a < 0:
                D[i] += -a*g*z['neg']; continue
            d = z['pos']
            fat = min(active.get((c.get('covered_by'), s), 0.), 1.) if c.get('covered_by') else 0.
            if fat > 0 and 'soft' in z:                # under a fat layer the muscle still adds volume but loses its outline
                d = d+c['cover_share']*fat*(z['soft']-d)
            D[i] += min(a, 1.)*g*d if c.get('beyond') else a*g*d
            if a > 1 and c.get('beyond'):
                h = self.shapes[f"{c['beyond']}_{s}"]; D[h['i']] += (a-1)*g*h['pos']
        return D


class TissueModel:
    """Drop-in for the Body Lab model. Everything not listed here is passed through to the frozen engine."""
    def __init__(self, model, data):
        self.body, self.data = model, data
        self.tissue = {}                                # the current controls; Body Lab calls deform(sliders) without them
        self._corners = tuple(np.ascontiguousarray(np.asarray(model.tri, np.int64)[:, k]) for k in range(3))

    def __getattr__(self, k):
        if k in ('body', 'data'):
            raise AttributeError(k)
        return getattr(self.body, k)

    def idle(self, tissue, sliders=None):
        """True when these controls leave the engine's own result as it is."""
        return not self.data.resolve(tissue) and not (tissue.get('edges', 0.) > 0 and any((sliders or {}).values())) and not tissue.get('model_figure', 0.)

    def apply(self, v, tissue=None, sliders=None, tissue_only=False):
        """v: the body made by the engine from these sliders. Without the sliders their edges stay as they are.
        tissue_only: leave out the shapes that only fair the body itself, used for the mass of muscle and fat."""
        t = self.tissue if tissue is None else tissue; every = self.data.resolve(t); act = {k: a for k, a in every.items() if f'{k[0]}_{k[1]}' in self.data.shapes or k[0] in SIZES}
        if not act and self.idle(t, sliders):
            return v
        d = self.data; on = 1-float(t.get('plain', 0.)); v = np.asarray(v, float); frame = d.frame(v, on) if on else None; q = v+d.displacement(act, len(v), frame=frame)
        new = 1-float(t.get('breast_fixed', 0.)); C = self._correctives(act, sliders, on, 0. if tissue_only else float(t.get('edges', 0.)), tissue_only)
        if new:
            C.update({f'knot.{k}': new*C[k] for k in d.breast['knots'] if k in C})
        for k, w in {**C, **self._breasts(act, on*new, frame)}.items():
            i, e = d.cover[k]; q[i] += w*e
        self._guard(v, q)
        q[self.body.body_rim] = v[self.body.body_rim]
        for k, w in zip(('neck_soft', 'neck_heavy', 'model_figure'), (*d.neck_weights(t, every), 0. if tissue_only else float(t.get('model_figure', 0.)))):
            if w:
                i, e = d.cover[k]; q[i] += w*e
        if not np.isfinite(q).all():
            raise TissueError('non-finite result')
        return q

    def _correctives(self, act, sliders, on=1., edges=0., tissue_only=False):
        """Weights of the corrective shapes. Covered edges: body slider x belly fat of both sides, full from 1 on. Bridges: how much fuller one area is."""
        c = self.data.coupling['covered']; f = min(1., max(0., (act.get((c['by'], 'l'), 0.)+act.get((c['by'], 'r'), 0.))/2)) if sliders and on else 0.
        out = {k: on*f*float(sliders[k]) for k in c['sliders'] if sliders.get(k)} if f else {}; c = self.data.coupling['bridge']
        for n, q in c['shapes'].items() if on else ():
            for s in 'lr':
                for stage, lo in (('', 0.), ('_heavy', 1.)):
                    part = lambda k: min(1., max(0., act.get((k, s), 0.)-lo)); d = sum(part(k) for k in q['full'])/len(q['full'])-part(q['lean'])
                    if d > 0:
                        out[f'{n}{stage}_{s}'] = on*d*d/(d+c['soft'])
        c = self.data.correct; on *= min(1., 1+edges)
        if not on:
            return out
        h = c['hip']; out.update({f'hip_line_{s}': on*h['top']*w for s in 'lr' if (w := min(1., (act.get((h['by'], s), 0.)-h['start'])/(h['end']-h['start']))) > 0})
        if tissue_only:
            return out
        amount = lambda a, s: max(abs(act.get((k, s), 0.)) for k in c['areas'][a]); full = lambda a: (x := min(1., a/c['full_at']))*(2-x)
        there = {a: full((amount(a, 'l')+amount(a, 'r'))/2) for a in c['areas'] if a not in c['split']} | {f'{a}_{s}': full(amount(a, s)) for a in c['split'] for s in 'lr'}
        for k, slider, area in self.data._edges if sliders else ():
            w = max(there[area], edges)-(f if area == 'waist' and slider in self.data.coupling['covered']['sliders'] else 0.)
            if w > 0 and sliders.get(slider):
                out[k] = on*w*float(sliders[slider])
        return out

    def _breasts(self, act, follow, frame):
        """Weights of the breast shapes: size from the fat of the chest, moved towards the smallest or largest size by the control."""
        c = self.data.breast; g = c['follow']; lo, hi = c['limits']; out = {}
        for s in 'lr':
            f = act.get((c['by'], s), 0.); e = act.get(('breast_size', s), 0.); a = follow*(g['lean']*min(f, 0.)+g['soft']*min(max(f, 0.), 1.)+g['heavy']*max(f-1, 0.)); a += e*((hi+c['room']*max(f, 0.)-a) if e > 0 else (a-lo)); k = self.data.size(frame, c['by'], s); u = act.get(('bust', s), 0.)
            if self.data.bust:
                if a > 0 and u:
                    a *= 1-(1-self.data.bust['old_size_left'])*u
                out.update({n: k*w for n, w in self._bust(u, act.get(('bust_lift', s), 0.), act.get(('bust_close', s), 0.), s).items()})
            if a:
                out.update({f'breast_{n}_{s}': k*w for n, w in (('small', -min(a, 0.)), ('full', min(max(a, 0.), 1.)), ('heavy', max(a-1, 0.))) if w > 0})
        return out

    def _bust(self, size, lift, close, s):
        """Weights of the grown breasts: straight lines between the sizes, and at every size its own way to lift, to hang and to come together."""
        n = self.data.bust['levels']; x = size*n; i = min(int(x), n-1); part = {i: 1-(x-i), i+1: x-i}; out = {f'bust_{j}_{s}': w for j, w in part.items() if j and w}
        for name, a in (('lift', max(lift, 0.)), ('hang', max(-lift, 0.)), ('close', close)):
            if a:
                out.update({f'bust_{name}_{j}_{s}': a*w for j, w in part.items() if w})
        return out

    def _guard(self, v, q):
        """Thighs press together at the midline instead of passing through each other. Inward travel i is eased into the
        room r that is left on this body: i / (1 + (i/r)^4)^(1/4). It changes nothing where tissue does not move the skin."""
        g = self.data.guard; s = np.sign(self.body.base[g, 0]); a = s*v[g, 0]; i = a-s*q[g, 0]; k = i > 0; g, s, a, i = g[k], s[k], a[k], i[k]
        r = np.maximum(a-GUARD_MARGIN, 1e-5); q[g, 0] = s*(a-i/(1+(i/r)**4)**.25)

    def deform(self, sliders=None, tissue=None):
        v, h = self.body.deform(sliders)
        return self.apply(v, tissue, sliders), h

    def measure(self, sliders=None, paths=False, tissue=None):
        t = self.tissue if tissue is None else tissue
        if self.idle(t, sliders):
            return self.body.measure(sliders, paths=paths)
        from measurements.engine import measure as m0
        from measurements.batch1 import augment as a1
        from measurements.batch3 import augment as a3
        from measurements.batch4 import augment as a4
        p = self.body.sliders(sliders); v, h = self.deform(p, t); d = m0(v, self.tri, self.landmarks, self.head_top+h, paths=paths); m, g = d if paths else (d, None)
        for f, r in ((a1, self.measurement_references), (a3, self.segment_refs), (a4, self.extremity_refs)):
            f(m, v, self.tri, self.landmarks, self.head_top+h, paths=g, refs=r)
        return (m, g) if paths else m

    def solve(self, targets, initial=None):
        if not self.data.resolve(self.tissue) and not self.tissue.get('edges', 0.) > 0 and not self.tissue.get('model_figure', 0.):
            return self.body.solve(targets, initial)
        return type(self.body)._solve_full(self, targets, self.body.sliders(initial))      # same solver, on the body with tissue

    def _volume(self, v):
        """Volume inside the skin. The neck is open; measured from the middle of its rim the missing lid counts zero."""
        x, y, z = (v-v[self.body.body_rim].mean(0)).T.copy(); a, b, c = self._corners; xb, xc, yb, yc, zb, zc = x[b], x[c], y[b], y[c], z[b], z[c]
        return float((x[a]@(yb*zc-zb*yc)+y[a]@(zb*xc-xb*zc)+z[a]@(xb*yc-yb*xc))/6)

    def composition(self, sliders=None, tissue=None):
        """Volume and mass added by the tissue controls. Muscle and fat are measured one at a time on the same body.
        weight_kg is an estimate of the whole figure: skin volume of the body without tissue, plus the head, plus added tissue."""
        t = self.tissue if tissue is None else tissue; v, _ = self.body.deform(sliders); v = np.asarray(v, float); V = self._volume(v); out = {}
        for kind in ('muscle', 'fat'):
            out[f'{kind}_cm3'], out[f'{kind}_kg'] = self._added(kind, v, V, t, sliders)
        out['added_kg'] = out['muscle_kg']+out['fat_kg']; out['weight_kg'] = (V*1e3+self.data.coupling['mass']['head_litres'])*BODY_DENSITY+out['added_kg']
        return out

    def _added(self, kind, v, V, t, sliders):
        part = {k: a for k, a in t.items() if self.data.controls[k]['tissue'] in (kind, f'main_{kind}', 'switch', *(('breast',) if kind == 'fat' else ()))}
        dv = (self._volume(self.apply(v, part, sliders, True))-V)*1e6 if self.data.resolve(part) else 0.; return dv, dv*(MUSCLE_DENSITY if kind == 'muscle' else FAT_DENSITY)*1e-3

    def keep_weight(self, target_kg, sliders=None, tissue=None, by='body_fat'):
        """The value of the main slider that brings the figure to this weight, for example after a change of muscle.
        Returns (value, weight). Stops at the end of the range when the weight cannot be reached."""
        t = dict(self.tissue if tissue is None else tissue); lo, hi = self.data.controls[by]['hard']; kind = self.data.controls[by]['tissue'][5:]; other = {'fat': 'muscle', 'muscle': 'fat'}[kind]
        v = np.asarray(self.body.deform(sliders)[0], float); V = self._volume(v); rest = (V*1e3+self.data.coupling['mass']['head_litres'])*BODY_DENSITY+self._added(other, v, V, t, sliders)[1]-target_kg; f = lambda x: rest+self._added(kind, v, V, {**t, by: x}, sliders)[1]
        a, b = lo, hi; fa, fb = f(a), f(b)
        if fa >= 0 or fb <= 0:
            x = a if fa >= 0 else b; return x, target_kg+(fa if fa >= 0 else fb)
        x, y = t.get(by, 0.), None
        for _ in range(24):                             # bracketed secant: always converges, usually in five steps
            y = f(x)
            if abs(y) < .005:
                break
            a, fa, b, fb = (x, y, b, fb) if y < 0 else (a, fa, x, y)
            x = a-fa*(b-a)/(fb-fa); x = min(b-.02*(b-a), max(a+.02*(b-a), x))
        return x, target_kg+y


def load(core=None, data=None):
    core = Path(core) if core else CORE
    if str(core) not in sys.path:
        sys.path.insert(0, str(core))
    from deformation.engine import load as load_body
    m = load_body(core)
    return TissueModel(m, TissueData(data, m.counts, m.flat, m.base))
