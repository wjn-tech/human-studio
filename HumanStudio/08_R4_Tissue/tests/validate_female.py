"""R4.8, female half: validation of the whole female body range, body sliders times muscle and fat. Writes only the report.
    python tests/validate_female.py report.json        about twelve minutes on two cores (--short skips the sweeps), needs NumPy, SciPy and the bpy wheel
A fault is a reversed triangle, new contact between body parts or skin stretched beyond the limit that the body sliders alone do not have.
Engineering checks only. They say nothing about beauty."""
import hashlib
import json
import os
import subprocess
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT)); sys.dont_write_bytecode = True
STATES = dict(lean=dict(body_fat=-1., body_muscle=-.5), athletic=dict(body_muscle=1., body_fat=-.4, definition=.5), full=dict(body_fat=1.), hips=dict(body_fat=1.8, body_fat_place=-1.), belly=dict(body_fat=1.8, body_fat_place=1.), powerful=dict(body_muscle=1., body_fat=1.4, body_muscle_place=.6, breast_size=-.5), large=dict(body_fat=1.2, breast_size=1.), small=dict(body_fat=.6, breast_size=-1.))
LIMIT, CORE = 2., ROOT.parent/'03_Body_Blender/HumanStudio_P23R_Batch5_Blender_INTERNAL/Human_Studio_Core'


def work(job):
    """One share of the checks in its own process. Returns counts, faults and the largest stretch."""
    import bpy                                                                              # noqa: F401
    from tissue import load
    kind, part, of = job; m = load(); from validation.quality import check
    B = m.data.bases('muscle', 'fat'); top = {b: m.data.controls[b]['hard'][1] for b in B}; n, bad, already, worst = 0, [], 0, 0.
    def strict(s, t):
        v, h = m.deform(s, t); r = check(m.base, v, m.tri, m.body_rim, m.head_rim, h, strict=True); return {x for x in r['failures'] if not x.startswith('edge_strain')}, r['edge_length_ratio_P01_P50_P95_P99'][-1]
    def judge(name, s, t):
        nonlocal n, already, worst
        f, e = strict(s, t); n += 1; worst = max(worst, e)
        if f or e > LIMIT:
            own, e0 = strict(s, {})
            if f-own or e > max(LIMIT, e0):
                bad.append([name, sorted(f-own), round(e, 2), s, t])
            else:
                already += 1
    def legal(s):
        try:
            m.body.sliders(s); return True
        except ValueError:
            return False
    if kind == 'sliders':
        for k in list(m.params)[part::of]:
            for a in (-.85, .85):
                if legal({k: a}):
                    for name, t in STATES.items():
                        judge(f'{k} {a:+} {name}', {k: a}, t)
    elif kind == 'presets':
        P = {}
        for f in sorted((CORE/'presets').glob('*.json')):
            P |= json.loads(f.read_text(encoding='utf8'))
        for k in list(P)[part::of]:
            for name, t in STATES.items():
                judge(f'{k} {name}', P[k], t)
    else:
        r = np.random.default_rng(480+part+(50 if kind == 'edge' else 0)); ids = list(m.params); u = lambda lo, hi: round(float(r.uniform(lo, hi)), 3)
        for i in range((1200 if kind == 'random' else 240)//of):
            while True:
                s = {str(k): (u(-.85, .85) if kind == 'random' else float(r.choice((-1., 1.)))) for k in r.choice(ids, r.integers(2, 14 if kind == 'random' else 5), replace=False)}
                if legal(s):
                    break
            t = dict(body_fat=u(-1, 2), body_fat_place=u(-1, 1), body_muscle=u(-1, 1), body_muscle_place=u(-1, 1)) if kind == 'random' else dict(body_fat=float(r.choice((-1., 2.))), body_fat_place=float(r.choice((-1., 0., 1.))), body_muscle=float(r.choice((-1., 1.))), body_muscle_place=float(r.choice((-1., 0., 1.))))
            if i % 3 == 0:
                t |= {str(b): u(-1, top[b]) for b in r.choice(B, 8, replace=False)}
            judge(f'{kind} {part}.{i}', s, {**t, 'edges': float(i % 2), 'breast_size': u(-1, 1) if kind == 'random' else float(r.choice((-1., 0., 1.)))})
    return kind, n, bad, already, worst


def digest():
    from tissue import load
    m = load(); h = hashlib.sha256()
    for t in STATES.values():
        for s in ({}, dict(rib_depth=.7, waist=-.6, thigh_circ=.5, height=.4)):
            h.update(np.ascontiguousarray(m.deform(s, t)[0], '<f8').tobytes())
    return h.hexdigest()


def main(report=None):
    t0 = time.time(); R, NUM = {}, {}
    def ok(name, cond, **num):
        R[name] = bool(cond); NUM.update(num); print(('ok   ' if cond else 'FAIL ')+name, num or '', flush=True)
    jobs = [(k, p, 4) for k in ('sliders', 'random') for p in range(4)]+[(k, p, 2) for k in ('presets', 'edge') for p in range(2)]
    jobs = [] if '--short' in sys.argv else jobs
    with ProcessPoolExecutor(min(16, os.cpu_count() or 1)) as ex:
        got = list(ex.map(work, jobs))
    for kind, text in () if not jobs else (('sliders', 'every body slider at both ends with eight kinds of muscle and fat'), ('presets', 'every stored body preset with eight kinds of muscle and fat'), ('random', 'random people from all sliders'), ('edge', 'sliders at the very end of their range, muscle and fat too')):
        q = [g for g in got if g[0] == kind]; bad = [b for g in q for b in g[2]]; print(bad[:5]) if bad else None
        ok(text, not bad, **{kind: dict(bodies=sum(g[1] for g in q), new_faults=len(bad), faults_of_the_body_sliders_alone=sum(g[3] for g in q), stretch_p99=round(max(g[4] for g in q), 2), list=bad[:12])})
    import bpy                                                                              # noqa: F401
    from tissue import load
    m = load(); base = np.asarray(m.base, float); norm = lambda a: np.linalg.norm(a, axis=1)
    e = subprocess.run([sys.executable, __file__, '--digest'], capture_output=True, text=True, env={**os.environ, 'PYTHONHASHSEED': '7'}).stdout.split()[-1]; ok('another process gives the same bodies bit for bit', e == digest())
    # -- same height, same weight, different people
    goal = m.composition({}, dict(body_fat=.95, body_muscle=.1))['weight_kg']; people = {}
    big = dict(body_width=.6, rib_width=.5, shoulder_width=.6, pelvis_width=.4, waist=.5); lean = {k: -x for k, x in big.items()}
    for n, s, t in (('muscular', {}, dict(body_muscle=1.)), ('soft', {}, dict(body_muscle=-.4)), ('hips', {}, dict(body_muscle=-.4, body_fat_place=-1.)), ('belly', {}, dict(body_muscle=-.4, body_fat_place=1.)), ('broad', big, {}), ('narrow', lean, {})):
        x, kg = m.keep_weight(goal, s, t); t = {**t, 'body_fat': x}; people[n] = (m.deform(s, t)[0], m.composition(s, t)['weight_kg'], m.measure(s, tissue=t))
    T = np.asarray(m.tri); q = base[T]; area = np.zeros(len(base)); np.add.at(area, T.ravel(), np.repeat(norm(np.cross(q[:, 1]-q[:, 0], q[:, 2]-q[:, 0]))/6, 3)); area /= area.sum()      # by skin area: half of all vertices sit in hands and feet
    v = [p[0] for p in people.values()]; far = [float(np.sqrt(area@norm(a-b)**2))*1e3 for i, a in enumerate(v) for b in v[:i]]; most = [float(norm(a-b).max())*1e3 for i, a in enumerate(v) for b in v[:i]]; h = [p[2]['height_total'] if 'height_total' in p[2] else float(np.ptp(p[0][:, 2])) for p in people.values()]
    ok('six people of the same height and weight are clearly different', max(abs(p[1]-goal) for p in people.values()) < .02 and np.ptp(h) < 1e-3 and min(far) > 4.5 and min(most) > 14, same_weight=dict(kg=round(goal, 1), most_alike_pair_mm_mean=round(min(far), 1), most_alike_pair_mm_largest=round(min(most), 1), waist_cm={k: round(p[2]['waist_circ']*100, 1) for k, p in people.items()}, hips_cm={k: round(p[2]['hip_circ']*100, 1) for k, p in people.items()}))
    # -- muscle and fat are independent, bones stay
    c = {k: m.composition({}, t) for k, t in dict(f=dict(body_fat=1.), m=dict(body_muscle=1.), both=dict(body_fat=1., body_muscle=1.)).items()}; ok('muscle and fat mass do not change each other', abs(c['both']['fat_kg']-c['f']['fat_kg']) < 1e-9 and abs(c['both']['muscle_kg']-c['m']['muscle_kg']) < 1e-9 and c['f']['muscle_kg'] == c['m']['fat_kg'] == 0)
    bones = [k for k in ('leg_length', 'arm_length', 'torso_length', 'thigh_length_left', 'calf_length_left', 'upper_arm_length_left', 'forearm_length_left', 'hand_length', 'foot_length', 'neck_length')]; a = m.body.measure({}); d = {n: max(abs(q[k]-a[k])*1e3 for k in bones if k in q) for n, t in STATES.items() for q in [m.measure({}, tissue=t)]}; ok('bone lengths hold, only surface points shift a little', max(d.values()) < 6, largest_length_shift_mm={k: round(x, 1) for k, x in d.items()})
    # -- left and right
    pair = [(k, k.replace('left', 'right')) for k in a if 'left' in k and k.replace('left', 'right') in a and 'slope' not in k]; own = {l: a[l]-a[r_] for l, r_ in pair}; worst = max((abs((q[l]-q[r_])-own[l])*1e3, l, n) for n, t in STATES.items() for q in [m.measure({}, tissue=t)] for l, r_ in pair); ok('equal settings keep left and right equal', worst[0] < 3, left_right=dict(pairs=len(pair), largest_extra_difference_mm=round(worst[0], 1), at=f'{worst[1]}, {worst[2]}'))
    # -- the solver of the Body Lab works on every build
    err = []
    for n, t in STATES.items():
        m.tissue = t; now = m.measure({})
        for k, f in (('height', 1.03), ('waist_circ', .99), ('thigh_circ', 1.02), ('calf_circ', .98), ('rib_width', 1.02), ('leg_length', 1.01)):
            goal_ = now[k]*f
            try:
                s = m.solve({k: goal_}); s = s[0] if isinstance(s, tuple) else s; s = s.get('parameters', s) if isinstance(s, dict) else s; err.append((abs(m.measure(s)[k]-goal_)*100, k, n))
            except ValueError as x:
                err.append((9., k, f'{n}: {x}'))
    m.tissue = {}; ok('measurement targets are reached on every build', max(err)[0] < .1, solver=dict(targets=len(err), largest_error_cm=round(max(err)[0], 3), at=str(max(err)[1:])))
    # -- from any person to any other
    r = np.random.default_rng(9); steps = []
    for _ in range(6):
        p = [{**{k: float(r.uniform(-.6, .6)) for k in ('height', 'waist', 'rib_width', 'pelvis_width', 'thigh_circ', 'rib_depth')}} for _ in 'ab']; q = [dict(body_fat=float(r.uniform(-.8, 1.8)), body_fat_place=float(r.uniform(-1, 1)), body_muscle=float(r.uniform(-1, 1)), body_muscle_place=float(r.uniform(-1, 1))) for _ in 'ab']; g = []
        for k in (40, 80):
            w = [m.deform({j: (1-x)*p[0][j]+x*p[1][j] for j in p[0]}, {j: (1-x)*q[0][j]+x*q[1][j] for j in q[0]})[0] for x in np.linspace(0, 1, k+1)]; g.append(max(float(norm(b-a_).max()) for a_, b in zip(w, w[1:])))
        steps.append(g[1]/g[0])
    ok('the way from any person to any other has no jump', max(steps) < .62, half_step_ratio=round(max(steps), 2))
    rep = dict(passed=sum(R.values()), total=len(R), seconds=round(time.time()-t0), date='2026-12-26', scope='female body, static, T-pose. The male half of R4.8 is on hold', note='Engineering checks only. Artistic approval is separate.', tests=R, numbers=NUM)
    if report:
        Path(report).write_text(json.dumps(rep, indent=1)+'\n')
    print(rep['passed'], 'of', rep['total'], 'in', rep['seconds'], 's', flush=True); os._exit(0 if all(R.values()) else 1)


if __name__ == '__main__':
    print(digest()) if '--digest' in sys.argv else main(next((a for a in sys.argv[1:] if not a.startswith('-')), None))
