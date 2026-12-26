"""Fullness of face and neck with body fat (H2), and the optional repair of the neck.
    python build/build_fat.py        needs the bpy wheel, about 20 seconds
Writes data/Face_Fat_H2.npz (head and neck piece) and, for the body, 08_R4_Tissue/data/Tissue_Neck_R4.npz and .json with two controls.
Reads the approved files and never rewrites their shapes."""
import hashlib
import json
import sys
from pathlib import Path

import bpy
import numpy as np

HERE = Path(__file__).resolve().parents[1]; T4 = HERE.parent/'08_R4_Tissue'; CORE = HERE.parent/'03_Body_Blender/HumanStudio_P23R_Batch5_Blender_INTERNAL/Human_Studio_Core'
sys.path[:0] = [str(HERE), str(HERE/'build'), str(CORE)]; sys.dont_write_bytecode = True
import build_join                                                                          # noqa: E402
from headbody import dents, fat                                                            # noqa: E402
from headbody.join import co, driven, rows_of                                              # noqa: E402

BY = ('fat_chest', 'fat_back', 'fat_upper_arm')
NEW = dict(tissue='switch', stage='H2', status='experimental', hard=[0., 1.], soft=[0., 1.], default=0.)
CONTROLS = dict(head_follow=dict(NEW, label='Face and neck follow body fat', role='how much the neck and its rim get fuller with body fat', range_note='only for the joined figure, the old head cannot follow'),
                neck_repair=dict(NEW, label='Repair the neck', role='takes away small dents and scratches in the upper neck of the default body', range_note='0 = default body'))
BREAST = ('Tissue_Breast_R4.json', 'Tissue_Breast_R4.npz')
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
write = lambda p, d: Path(p).write_text(json.dumps(d, indent=1)+'\n', encoding='utf8')


def normals(v, t):
    g = np.cross(v[t[:, 1]]-v[t[:, 0]], v[t[:, 2]]-v[t[:, 0]]); n = np.zeros_like(v)
    for i in range(3):
        np.add.at(n, t[:, i], g)
    return n/np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-20)


def main():
    from deformation.engine import load
    m = load(CORE); base, tri, rim = np.asarray(m.base, float), np.asarray(m.tri), np.asarray(m.body_rim); man = json.loads((CORE/'canonical/manifest.json').read_text(encoding='utf8'))
    bpy.ops.wm.open_mainfile(filepath=str(build_join.BASE), use_scripts=False); s = bpy.context.scene; body = s.objects[man['body_name']]; O, A, c, col = build_join.prepare(s, base, tri, rim, body, man['head_objects'], fat=False)
    rig = O['HS_FaceRig (helper, keep)']; n = len(rig.data.vertices); K = {k.name: co(k, n) for k in rig.data.shape_keys.key_blocks}; B = K[rig.data.shape_keys.reference_key.name]; w = driven(rig); cage = B+sum(w[k]*(x-B) for k, x in K.items() if w[k] and x is not B)
    rig.data.calc_loop_triangles(); t = np.empty(len(rig.data.loop_triangles)*3, int); rig.data.loop_triangles.foreach_get('vertices', t); t = t.reshape(-1, 3); up, ring, down, bust = rows_of(rig.data); link = [[] for _ in range(n)]
    for e in rig.data.edges:
        link[e.vertices[0]].append(e.vertices[1]); link[e.vertices[1]].append(e.vertices[0])
    skin = np.zeros(n, bool); todo = [int(cage[:, 2].argmax())]; skin[todo[0]] = True
    while todo:
        for j in link[todo.pop()]:
            if not skin[j]:
                skin[j] = True; todo.append(j)
    skin[bust] = False; part = {x: set() for x in ('HS_Skin', 'HS_Lips', 'HS_TearDuct', 'in')}
    for q in rig.data.polygons:                                    # eyes, teeth and the hollow of the mouth do not take part
        x = rig.data.materials[q.material_index].name.split('.')[0]; part[x if x in part else 'in'].update(q.vertices)
    share = np.zeros(n); share[list(part['HS_Skin'] | part['HS_TearDuct'])] = 1.; lips = np.array(sorted(part['HS_Lips']-part['HS_Skin']))
    near = lambda a, b: np.linalg.norm(cage[a][:, None]-cage[sorted(b)][None], axis=2).min(1)
    a, b = near(lips, part['HS_Lips'] & part['in']), near(lips, part['HS_Lips'] & part['HS_Skin']); share[lips] = a/np.maximum(a+b, 1e-9)      # the lips lead from the skin over to the hollow, which stays
    X, V = fat.handles(cage[skin], normals(cage, t)[skin], A.scale, A.loc, base, rim); f = fat.rbf(X, V)
    head = f(cage*A.scale+A.loc)*(fat.eyes(cage)*share)[:, None]
    me = O['HS_Face'].data; k = len(me.vertices); J = {x.name: co(x, k)[A.ids[40:]] for x in me.shape_keys.key_blocks}; Q = J['Basis']+sum(w.get(x, 0.)*(y-J['Basis']) for x, y in J.items() if x != 'Basis'); neck = f(Q*A.scale+A.loc)
    B4 = np.zeros((len(base), 6)); z = base[:, 2] > 1.38; B4[z] = f(base[z])*fat.fade(base[z])[:, None]; neck[len(A.neck.t):] = B4[rim]                              # the rim takes the numbers of the body
    (HERE/'data').mkdir(exist_ok=True); np.savez_compressed(HERE/'data/Face_Fat_H2.npz', head_soft=head[:, :3].astype(np.float32), head_heavy=head[:, 3:].astype(np.float32), neck_soft=neck[:, :3].astype(np.float32), neck_heavy=neck[:, 3:].astype(np.float32))
    S = {}
    for name, d in (('neck_soft', B4[:, :3]), ('neck_heavy', B4[:, 3:])):
        i = np.flatnonzero(np.abs(d).max(1) > 1e-6); S[name] = (i, d[i])
    S['neck_repair'] = dents.repair(base, tri, rim); out = T4/'data'; np.savez_compressed(out/'Tissue_Neck_R4.npz', **{f'{k}.{q}': (x.astype(np.uint16) if q == 'i' else x.astype(np.float32)) for k, y in S.items() for q, x in zip('id', y)})
    write(out/'Tissue_Neck_R4.json', dict(schema='human-studio-tissue-neck/1', status='experimental, H2', origin='computed from the project body and the joined head', shapes=list(S), by=list(BY), lean=fat.LEAN, handles=len(X), rule='f = mean of the fat areas; soft = lean*min(f,0) + clip(f,0,1); heavy = max(f-1,0); both times head_follow'))
    p = out/'Tissue_Controls_R4.json'; q = json.loads(p.read_text(encoding='utf8'))
    for x in q['controls'].values():
        if x['stage'] == 'R4.5b':
            x['status'] = 'approved by the owner on 2026-12-26'
    q['controls'].update(CONTROLS); q['schema'] = 'human-studio-tissue-r4/6'; write(p, q); p = out/'Tissue_Spec_R4.json'; q = json.loads(p.read_text(encoding='utf8')); have = {x['file'] for x in q['approved']}
    q['approved'] += [dict(stage='R4.5b', file=x, on='2026-12-26', by='project owner', sha256=q['files'][x]) for x in BREAST if x not in have]; q.update(schema='human-studio-tissue-r4/6', stage='H2 neck, static only')
    q['files'] = {x: sha(out/x) for x in dict.fromkeys([*q['files'], 'Tissue_Neck_R4.npz', 'Tissue_Neck_R4.json'])}; bad = [x['file'] for x in q['approved'] if q['files'].get(x['file'], x['sha256']) != x['sha256']]
    if bad:
        raise SystemExit(f'Approved files changed: {bad}')
    write(p, q); print('H2 fat:', len(X), 'handles,', {k: len(v[0]) for k, v in S.items()}, 'body vertices, largest move mm', {k: round(float(np.linalg.norm(v[1], axis=1).max()*1e3), 2) for k, v in S.items()})


if __name__ == '__main__':
    main()
