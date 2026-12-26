"""Default body, change of 2026-12-26: small dents and scratches in the upper neck are removed. Ordered by the project owner.

Moves 443 of 43,642 vertices by up to 0.96 mm in every active copy of the default body and renews the hash lists that protect those copies.
Topology, UVs, vertex order, materials, parameters and all other vertices stay as they are.

    python migrate.py            with the bpy wheel (Blender 4.3) and zstandard. Runs once; a second run finds nothing to do.

Archives keep the old body on purpose: 05_, 06_, 07_, everything named ARCHIVE, source_history, backups, older reports."""
import hashlib
import io
import json
import os
import re
import struct
import sys
from pathlib import Path
import numpy as np
import zstandard
HERE = Path(__file__).resolve().parent; R = HERE.parents[1]
M3 = R/'03_Body_Blender/HumanStudio_P23R_Batch5_Blender_INTERNAL'; E = R/'04_Runtime_Editor/HumanStudio_P23R_Batch5_R1_Editor_Portable_INTERNAL'; B1 = E/'R1_input/HumanStudio_R1/assets/bundle'; B3 = E/'R1_Batch3'
MASTER = M3/'Female_Integrated_Master_V2.blend'
BLENDS = [MASTER, M3/'Female_Integrated_Master_V2_Batch4_OptionalInternalNormal.blend', B1/'body/material/Body_Skin_And_Nails.blend']
CORES = [M3/'Human_Studio_Core', B1/'body/core/Human_Studio_Core']
sha = lambda b: hashlib.sha256(b if isinstance(b, (bytes, bytearray)) else Path(b).read_bytes()).hexdigest()
P = np.load(HERE/'points.npz'); I, OLD, NEW = P['vertex'], P['old'].astype('<f4'), P['new'].astype('<f4')


# ---- Blender files: only the moved points change inside, everything else stays byte for byte ---------------------------------
def unpack(p):
    return bytearray(zstandard.ZstdDecompressor().stream_reader(io.BytesIO(Path(p).read_bytes()), read_across_frames=True).read())


def pack(p, raw, frame=1 << 20):
    """Same container as Blender writes: zstd frames of 1 MB and a seek table."""
    c = zstandard.ZstdCompressor(level=9, write_content_size=True); out, table = bytearray(), []
    for i in range(0, len(raw), frame):
        q = c.compress(bytes(raw[i:i+frame])); table.append((len(q), len(raw[i:i+frame]))); out += q
    body = b''.join(struct.pack('<II', *t) for t in table)+struct.pack('<IBI', len(table), 0, 0x8F92EAB1); out += struct.pack('<II', 0x184D2A5E, len(body))+body; Path(p).write_bytes(out)


def identity(core):
    """The fingerprint Body Lab stores on the body object, computed the same way."""
    with np.load(core/'canonical/body.npz', allow_pickle=False) as d:
        return hashlib.sha256(b''.join(np.asarray(d[k]).tobytes() for k in ('v', 'flat', 'counts', 'uv'))).hexdigest()


def patch_blend(p, whole, tag):
    raw = unpack(p); at = [m.start() for m in re.finditer(re.escape(whole.tobytes()), raw)]
    if len(at) != 2:
        raise SystemExit(f'{p.name}: expected the points twice (position, HS_Skin_Rest), found {len(at)}')
    for a in at:
        for k, q in zip(I, NEW):
            raw[a+12*k:a+12*k+12] = q.tobytes()
    n = raw.count(tag[0].encode()); raw = bytearray(bytes(raw).replace(tag[0].encode(), tag[1].encode())); pack(p, raw); return n


def patch_f32(p, old=None):
    a = np.fromfile(p, '<f4').reshape(-1, 3); assert np.array_equal(a[I], OLD), p; a[I] = NEW; a.tofile(p)


def read_master():
    """Normals and tangents exactly as Blender sees them on the new default body."""
    import bpy
    bpy.ops.wm.open_mainfile(filepath=str(MASTER), load_ui=False); me = next(o for o in bpy.data.objects if o.name.startswith('Body Canonical')).data
    def get(c, n, name, w=3):
        a = np.empty(n*w, np.float32); c.foreach_get(name, a); return a.reshape(-1, w)
    v = get(me.vertices, len(me.vertices), 'co'); vn = get(me.vertex_normals, len(me.vertices), 'vector'); cn = get(me.corner_normals, len(me.loops), 'vector'); me.calc_tangents(uvmap='Body_UV_v14')
    return v, vn, cn, np.c_[get(me.loops, len(me.loops), 'tangent'), get(me.loops, len(me.loops), 'bitangent_sign', 1)]


def put(p, new, eps):
    """Write new rows only where the change is real, so that untouched parts of the file stay identical."""
    a = np.fromfile(p, '<f4').reshape(new.shape).copy(); k = np.abs(a-new).max(1) > eps; a[k] = new[k]; a.astype('<f4').tofile(p); return np.flatnonzero(k)


def patch_glb(p, corner_vertex, uv, cn_old, cn_new, moved_corners):
    b = bytearray(p.read_bytes()); n = struct.unpack('<I', b[12:16])[0]; J = json.loads(b[20:20+n]); base = 20+n+8; A = J['meshes'][0]['primitives'][0]['attributes']
    def view(name, w):
        a = J['accessors'][A[name]]; o = base+J['bufferViews'][a['bufferView']]['byteOffset']; return np.frombuffer(b, '<f4', a['count']*w, o).reshape(-1, w).copy(), o
    (pos, op), (nor, on), (tex, _) = view('POSITION', 3), view('NORMAL', 3), view('TEXCOORD_0', 2); z = lambda a: np.stack([a[..., 0], a[..., 2], -a[..., 1]], -1); full = np.fromfile(B3/'assets/body/positions.f32', '<f4').reshape(-1, 3)
    full[I] = OLD; look = {}
    for i, k in enumerate(np.c_[pos, tex].round(6).tolist()):
        look.setdefault(tuple(k), []).append(i)
    hit = 0
    for c in moved_corners:
        v = corner_vertex[c]; key = tuple(np.r_[z(full[v]), uv[c, 0], 1-uv[c, 1]].astype(np.float32).round(6).tolist()); g = look.get(key) or [i for i in np.flatnonzero(np.abs(np.c_[pos, tex]-np.array(key)).max(1) < 2e-6)]
        for i in g:
            if np.abs(nor[i]-z(cn_old[c])).max() < 2e-3:
                nor[i] = z(cn_new[c]); hit += 1
    for v, q in zip(I, NEW):
        k = np.abs(pos-z(full[v])).max(1) == 0; assert k.any(); pos[k] = z(q)
    b[op:op+pos.nbytes] = pos.astype('<f4').tobytes(); b[on:on+nor.nbytes] = nor.astype('<f4').tobytes(); p.write_bytes(b); return hit


def patch_fields(core):
    """Precomputed arrays of the JavaScript engine: recomputed at the moved points, all other numbers stay as they were."""
    sys.path.insert(0, str(core)); from deformation import engine_p22, bust_sculpt                       # noqa: E402
    m = engine_p22.load(core); f = B3/'runtime/base/data/fields.json'; J = json.loads(f.read_text(encoding='utf8')); b = bytearray((f.parent/'fields.bin').read_bytes()); x = m.base[:, 0]; lo, hi = bust_sculpt.endpoints(m.base); w = m.weights
    N = dict(base=m.base, fields=m._fields, bustMinus=lo, bustPlus=hi, bustWeight=w['bust'], waistWeight=w['waist'], pelvisWeight=w['pelvis'], thighWeight=w['thigh'], shoulderWeight=w['shoulder'], tanh055=np.tanh(x/.055), tanh075=np.tanh(x/.075)); rest = np.setdiff1d(np.arange(len(x)), I)
    for k, d in J['arrays'].items():
        if k == 'bodyRim':
            continue
        a = np.frombuffer(b, '<f8', d['count'], d['offset']).reshape(d['shape']).copy(); new = np.asarray(N[k], float); ax = 1 if k == 'fields' else 0
        assert np.abs(np.take(a, rest, ax)-np.take(new, rest, ax)).max() < 1e-12, k                    # proves that this is the same array
        if ax:
            a[:, I] = new[:, I]
        else:
            a[I] = new[I]
        q = a.astype('<f8').tobytes(); b[d['offset']:d['offset']+len(q)] = q; d['sha256'] = sha(q)
    (f.parent/'fields.bin').write_bytes(b); s = f.read_text(encoding='utf8'); O = json.loads(s)
    for k, d in J['arrays'].items():
        s = s.replace(O['arrays'][k]['sha256'], d['sha256'])
    f.write_text(s, encoding='utf8'); return O['arrays']['base']['sha256'], J['arrays']['base']['sha256']


# ---- hash lists -----------------------------------------------------------------------------------------------------------
def active_texts():
    skip = ('source_history', '/backups/', 'Previous_Release_Reports', 'Previous_Backups', 'ARCHIVE', 'archive', '/node_modules/', '/Validation/', '/R1_Batch6/tests/', 'PORTABLE_FILE_MANIFEST.json')
    for root in (M3/'Neck_Interface_V2.json', M3/'Human_Studio_Core', E):
        for p in ([root] if root.is_file() else sorted(root.rglob('*'))):
            q = '/'+p.relative_to(R).as_posix()
            if p.is_file() and p.suffix in ('.json', '.mjs', '.js', '.py') and not any(s in q for s in skip) and p.stat().st_size < 2e7:
                yield p


def cascade(first, state):
    """Replace old hashes and byte counts by the new ones, then do the same for every list that changed, until nothing is left."""
    todo = dict(first); log = {}
    for p, (h, n) in state.items():                              # lists that were already rewritten above
        if sha(p) != h:
            todo[h] = (sha(p), n, p.stat().st_size); state[p] = todo[h][0], todo[h][2]; log[p.relative_to(R).as_posix()] = state[p][0]
    while todo:
        for p in state:
            t = p.read_bytes(); u = t
            for h, (k, a, b) in todo.items():
                if h.encode() not in u:
                    continue
                if a and a != b:                                   # a record that also stores the file size
                    q = u.decode('utf8'); u = re.sub(r'\{[^{}]*'+h+r'[^{}]*\}', lambda m: re.sub(rf'("bytes"\s*:\s*){a}\b', rf'\g<1>{b}', m.group(0)), q).encode('utf8')
                u = u.replace(h.encode(), k.encode())
            if u != t:
                p.write_bytes(u)
        todo = {}
        for p, (h, n) in state.items():
            k, b = sha(p), p.stat().st_size
            if k != h:
                todo[h] = (k, n, b); log[p.relative_to(R).as_posix()] = k; state[p] = (k, b)
    return log


def main():
    pos = B3/'assets/body/positions.f32'; whole = np.fromfile(pos, '<f4').reshape(-1, 3)
    if np.array_equal(whole[I], NEW):
        print('The default body is already the new one.'); return
    assert np.array_equal(whole[I], OLD); mesh = B1/'body/mesh'; core0 = np.load(CORES[0]/'canonical/body.npz', allow_pickle=False); cv, uv = core0['flat'], core0['uv']
    binary = [*BLENDS, *(c/'canonical/body.npz' for c in CORES), mesh/'positions.f32', mesh/'HS_Skin_Rest.f32', mesh/'normals.f32', mesh/'cornerNormals.f32', mesh/'tangents.f32', mesh/'Body_GeometryOnly.glb', B3/'assets/body/positions.f32', B3/'assets/body/normals.f32', B3/'assets/body/cornerNormals.f32', B3/'runtime/base/data/fields.bin']
    was = {p: (sha(p), p.stat().st_size) for p in binary}
    texts = {p: (sha(p), p.stat().st_size) for p in active_texts()}; tag = [identity(CORES[0])]
    for c in CORES:
        with np.load(c/'canonical/body.npz', allow_pickle=False) as d:
            a = {k: d[k] for k in d.files}
        assert np.array_equal(a['v'][I], OLD); a['v'] = a['v'].copy(); a['v'][I] = NEW; np.savez_compressed(c/'canonical/body.npz', **a)
    tag.append(identity(CORES[0])); tags = {p.name: patch_blend(p, whole, tag) for p in BLENDS}
    for p in (mesh/'positions.f32', mesh/'HS_Skin_Rest.f32', pos):
        patch_f32(p)
    v, vn, cn, tan = read_master(); want = whole.copy(); want[I] = NEW; assert np.array_equal(v, want); cn_old = np.fromfile(mesh/'cornerNormals.f32', '<f4').reshape(-1, 3)
    near = put(mesh/'normals.f32', vn, 1e-7); put(B3/'assets/body/normals.f32', vn, 1e-7); corners = put(mesh/'cornerNormals.f32', cn, 1e-7); put(B3/'assets/body/cornerNormals.f32', cn, 1e-7); t = put(mesh/'tangents.f32', tan, 1e-5)
    g = patch_glb(mesh/'Body_GeometryOnly.glb', cv, uv, cn_old, cn, corners); f64 = patch_fields(CORES[0])
    first = {h: (sha(p), n, p.stat().st_size) for p, (h, n) in was.items() if sha(p) != h}; first[f64[0]] = (f64[1], 0, 0); first[sha(whole.tobytes())] = (sha(want.tobytes()), 0, 0); first[tag[0]] = (tag[1], 0, 0); log = cascade(first, texts)
    rep = dict(date='2026-12-26', ordered_by='project owner', vertices=I.tolist(), largest_move_mm=round(float(np.linalg.norm(NEW.astype(float)-OLD, axis=1).max()*1e3), 2), points_sha256=dict(old=sha(whole.tobytes()), new=sha(want.tobytes())), changed_vertex_normals=len(near), changed_corner_normals=len(corners), changed_tangents=len(t), changed_glb_normals=g, body_lab_fingerprint=dict(old=tag[0], new=tag[1], replaced_in=tags),
               files={p.relative_to(R).as_posix(): dict(old=was[p][0], new=sha(p)) for p in binary}, renewed_hash_lists=sorted(log))
    (HERE/'report.json').write_text(json.dumps(rep, indent=1)+'\n', encoding='utf8'); print(json.dumps({k: a for k, a in rep.items() if k not in ('files', 'vertices')}, indent=1)); print('Now run:  node rebuild-v2-manifest.mjs  in', E.name)


if __name__ == '__main__':
    main()
