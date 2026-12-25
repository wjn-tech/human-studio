"""R4 tissue layer on top of the frozen body engine. NumPy only, no Blender and no SciPy.

    from tissue import load
    model = load()                                  # wraps Human_Studio_Core, which stays untouched
    v, head_dz = model.deform({'height': .3}, {'muscle_deltoid': .6, 'fat_abdomen': .4})

Evaluation order: 1. the frozen engine makes the body from its 92 parameters. 2. the tissue shapes are added as plain offsets,
so they also work as ordinary morph targets in a game engine. 3. the thigh guard keeps the inner thighs from crossing. With all
tissue controls at zero steps 2 and 3 are skipped and the result is the engine's own array, bit for bit.
Fat controls go from -1 to 2. Up to 1 they use their own shape. From 1 to 2 a second, separately sculpted shape is added on top,
because a heavy figure is not a lean figure scaled up.

Turning the offsets with the skin normal of the changed body was tested and rejected: on a compressed waist the normals
converge and fold the mesh, while the existing parameters hardly rotate the skin in the tissue areas."""
from pathlib import Path
import hashlib
import json
import sys
import numpy as np

HERE = Path(__file__).resolve().parents[1]
CORE = HERE.parent/'03_Body_Blender/HumanStudio_P23R_Batch5_Blender_INTERNAL/Human_Studio_Core'
SCHEMA = 'human-studio-tissue-r4/2'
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
        """The shared controls, all of them or only these kinds: 'muscle', 'fat', 'detail', 'repair'."""
        return tuple(k for k, c in self.controls.items() if not c.get('parent') and (not kinds or c['tissue'] in kinds))

    def resolve(self, values):
        """Check the controls and return {(base, side): effective value}. Effective = shared value + side offset."""
        p = {}
        for k, a in (values or {}).items():
            if k not in self.controls:
                raise TissueError(f'{k}: unknown tissue control')
            a = float(a)
            lo, hi = self.controls[k]['hard']
            if not np.isfinite(a) or a < lo-1e-9 or a > hi+1e-9:
                raise TissueError(f'{k}: outside [{lo:g}, {hi:g}]')
            p[k] = min(hi, max(lo, a))
        out = {}
        for b in self.bases():
            for s in 'lr':
                e = p.get(b, 0.)+p.get(f'{b}_{s}', 0.)
                lo, hi = self.controls[b]['hard']
                if e > hi+1e-6 or e < lo-1e-6:
                    raise TissueError(f'{b}: shared value plus {"left" if s == "l" else "right"} offset is {e:.2f}, outside [{lo:g}, {hi:g}]')
                if e:
                    out[b, s] = min(hi, max(lo, e))
        return out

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

    def displacement(self, active, n, only=None):
        """Sum of the active shapes in the default-body frame, metres."""
        D = np.zeros((n, 3))
        for (b, s), a in active.items():
            c = self.controls[b]
            if f'{b}_{s}' not in self.shapes:              # 'definition' moves no vertex
                continue
            if only and c['tissue'] != only:
                continue
            z = self.shapes[f'{b}_{s}']; i = z['i']
            if a < 0:
                D[i] += -a*z['neg']; continue
            d = z['pos']
            fat = min(active.get((c.get('covered_by'), s), 0.), 1.) if c.get('covered_by') else 0.
            if fat > 0 and 'soft' in z:                # under a fat layer the muscle still adds volume but loses its outline
                d = d+c['cover_share']*fat*(z['soft']-d)
            D[i] += min(a, 1.)*d if c.get('beyond') else a*d
            if a > 1 and c.get('beyond'):
                h = self.shapes[f"{c['beyond']}_{s}"]; D[h['i']] += (a-1)*h['pos']
        return D


class TissueModel:
    """Drop-in for the Body Lab model. Everything not listed here is passed through to the frozen engine."""
    def __init__(self, model, data):
        self.body, self.data = model, data
        self.tissue = {}                                # the current controls; Body Lab calls deform(sliders) without them
        self._tri = np.asarray(model.tri, np.int64)

    def __getattr__(self, k):
        if k in ('body', 'data'):
            raise AttributeError(k)
        return getattr(self.body, k)

    def apply(self, v, tissue=None):
        act = {k: a for k, a in self.data.resolve(self.tissue if tissue is None else tissue).items() if f'{k[0]}_{k[1]}' in self.data.shapes}
        if not act:
            return v
        v = np.asarray(v, float); q = v+self.data.displacement(act, len(v))
        self._guard(v, q)
        q[self.body.body_rim] = v[self.body.body_rim]
        if not np.isfinite(q).all():
            raise TissueError('non-finite result')
        return q

    def _guard(self, v, q):
        """Thighs press together at the midline instead of passing through each other. Inward travel i is eased into the
        room r that is left on this body: i / (1 + (i/r)^4)^(1/4). It changes nothing where tissue does not move the skin."""
        g = self.data.guard; s = np.sign(self.body.base[g, 0]); a = s*v[g, 0]; i = a-s*q[g, 0]; k = i > 0; g, s, a, i = g[k], s[k], a[k], i[k]
        r = np.maximum(a-GUARD_MARGIN, 1e-5); q[g, 0] = s*(a-i/(1+(i/r)**4)**.25)

    def deform(self, sliders=None, tissue=None):
        v, h = self.body.deform(sliders)
        return self.apply(v, tissue), h

    def measure(self, sliders=None, paths=False, tissue=None):
        t = self.tissue if tissue is None else tissue
        if not self.data.resolve(t):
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
        if not self.data.resolve(self.tissue):
            return self.body.solve(targets, initial)
        return type(self.body)._solve_full(self, targets, self.body.sliders(initial))      # same solver, on the body with tissue

    def _volume(self, v):
        a, b, c = v[self._tri[:, 0]], v[self._tri[:, 1]], v[self._tri[:, 2]]
        return float(np.einsum('ij,ij->i', a, np.cross(b, c)).sum()/6)

    def composition(self, sliders=None, tissue=None):
        """Volume and mass added by the tissue controls. Muscle and fat are measured one at a time on the same body."""
        t = self.tissue if tissue is None else tissue; v, _ = self.body.deform(sliders); v = np.asarray(v, float); V = self._volume(v); out = {}
        for kind, rho in (('muscle', MUSCLE_DENSITY), ('fat', FAT_DENSITY)):
            part = {k: a for k, a in t.items() if self.data.controls[k]['tissue'] == kind}
            dv = (self._volume(self.apply(v, part))-V)*1e6 if part else 0.
            out[f'{kind}_cm3'], out[f'{kind}_kg'] = dv, dv*rho*1e-3
        out['added_kg'] = out['muscle_kg']+out['fat_kg']
        return out


def load(core=None, data=None):
    core = Path(core) if core else CORE
    if str(core) not in sys.path:
        sys.path.insert(0, str(core))
    from deformation.engine import load as load_body
    m = load_body(core)
    return TissueModel(m, TissueData(data, m.counts, m.flat, m.base))
