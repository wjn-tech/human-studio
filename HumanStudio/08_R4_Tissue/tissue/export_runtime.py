"""Write the tissue data for the standalone runtime: one small manifest, two sparse little-endian binaries.

    python -m tissue.export_runtime [out_folder]        run from 08_R4_Tissue

Every per-vertex field is stored as vertex indices (u16) plus values (f32), so empty areas cost nothing."""
import hashlib
import json
import sys
from pathlib import Path
import numpy as np
from .layer import HERE, SCHEMA, GUARD_MARGIN, FAT_DENSITY, MUSCLE_DENSITY, TissueData


def export(data, out=None):
    out = Path(out) if out else HERE/'runtime/bundle'; out.mkdir(parents=True, exist_ok=True); sha = lambda b: hashlib.sha256(b).hexdigest()
    def pack():
        buf = bytearray(); table = {}
        def add(name, idx, val, **extra):
            a = np.asarray(idx, '<u2').tobytes(); a += b'\0'*(-len(a) % 4); b = np.asarray(val, '<f4').tobytes(); table[name] = dict(n=int(len(idx)), idx=len(buf), val=len(buf)+len(a), **extra); buf.extend(a+b)
        return buf, table, add
        # offsets are bytes; index block is padded to 4 bytes
    N = data.spec['body']['vertices']; fb, ft, add = pack()
    for k, w in data.fields.items():
        if k.startswith(('id__', 'vector__')):
            continue
        i = np.flatnonzero(w != 0); add(k, i, w[i], unit=data.spec['fields'][k]['unit'], kind=data.spec['fields'][k]['kind'])
    ids = {k[4:]: data.fields[k].tolist() for k in data.fields if k.startswith('id__')}
    sb, st, add = pack()
    for k, z in data.shapes.items():
        for e in ('pos', 'neg', 'soft'):
            if e in z:
                add(f'{k}.{e}', z['i'], z[e].astype(np.float32), width=3)
    g = data.guard; add('guard_inner_thigh', g, np.zeros(0, np.float32))
    (out/'tissue-fields.bin').write_bytes(fb); (out/'tissue-shapes.bin').write_bytes(sb)
    idb = np.concatenate([np.asarray(v, '<i2') for v in ids.values()]).tobytes(); (out/'tissue-ids.bin').write_bytes(idb)
    m = dict(format='humanstudio.tissue.r4', schema=SCHEMA, status='experimental', vertexCount=N, topologySha256=data.spec['body']['topology_sha256'], pointsSha256=data.spec['body']['points_sha256'],
             coordinateSystem=dict(up='Z', forward='-Y', handedness='right', unit='m'), guard=dict(kind='midline', margin=GUARD_MARGIN, formula='i/(1+(i/r)^4)^(1/4)'),
             density=dict(fat=FAT_DENSITY, muscle=MUSCLE_DENSITY), controls=data.controls, ids={k: dict(order=j, names=data.spec['ids'][{'volume_group': 'volume_group', 'nearest_bone': 'bone', 'muscle': 'muscle'}[k]]) for j, k in enumerate(ids)},
             fields=ft, shapes=st, limits=data.spec['limits'], files={n: dict(bytes=(out/n).stat().st_size, sha256=sha((out/n).read_bytes())) for n in ('tissue-fields.bin', 'tissue-shapes.bin', 'tissue-ids.bin')})
    (out/'tissue-bundle.json').write_text(json.dumps(m, separators=(',', ':'))+'\n', encoding='utf8')
    return m


if __name__ == '__main__':
    m = export(TissueData(), sys.argv[1] if len(sys.argv) > 1 else None); print(len(m['fields']), 'fields', len(m['shapes']), 'shape blocks', {k: v['bytes'] for k, v in m['files'].items()})
