"""Joins a copy of the R9 head to the frozen body inside Blender. The R9 file, its mesh and the body mesh stay as they are.

`attach` changes only the object HS_Face that was appended to the new file: the bust below the neck ring goes, the neck piece comes in,
all shape keys and their drivers stay, and each of them gets its part on the neck. Head vertices keep their order and places."""
import json
from pathlib import Path

import bmesh
import bpy
import numpy as np

from .neck import Neck

HERE = Path(__file__).resolve().parents[1]
FACE_FILE = HERE.parent/'01_Face_R9/HS_Face_Customizer_R9.blend'
FACTS = HERE.parent/'01_Face_R9/reports/body_interface_facts.json'
ANCHOR, STAND, NECK_T, CONTROL = 'HS_Head_Anchor', 'HS_Face_Stage', 'HS_Neck', 'HS_FIGURE'
HEAD_SIZE = .95                                                    # keeps the head height of the approved figure (21 cm)


def co(block, n):
    a = np.empty(n*3, np.float32); block.data.foreach_get('co', a); return a.reshape(-1, 3).astype(float)


def rows_of(mesh):
    """The neck ring of the head (40 vertices, from the R9 facts) with the row above and the row below, and what belongs to the bust."""
    ring = next(l['mesh_vertex_ids'] for l in json.loads(FACTS.read_text())['loops'] if len(l['mesh_vertex_ids']) == 40); n = len(mesh.vertices)
    e = np.empty(len(mesh.edges)*2, int); mesh.edges.foreach_get('vertices', e); nb = [[] for _ in range(n)]
    for a, b in e.reshape(-1, 2).tolist():
        nb[a].append(b); nb[b].append(a)
    top = max(range(n), key=lambda i: mesh.vertices[i].co.z); s = set(ring); seen = {top}; todo = [top]
    while todo:                                                    # head skin = all that hangs together with the crown, up to the ring
        for j in nb[todo.pop()]:
            if j not in seen and j not in s:
                seen.add(j); todo.append(j)
    up = [[j for j in nb[i] if j in seen] for i in ring]; down = [[j for j in nb[i] if j not in seen and j not in s] for i in ring]
    if any(len(x) != 1 for x in up+down):
        raise ValueError('The neck ring of the head is not the one described in the R9 facts')
    down = [x[0] for x in down]; bust = set(down); todo = list(down)
    while todo:
        for j in nb[todo.pop()]:
            if j not in bust and j not in s:
                bust.add(j); todo.append(j)
    if bust & seen:
        raise ValueError('Head and bust are connected past the ring')
    return np.array([x[0] for x in up]), np.array(ring), np.array(down), np.array(sorted(bust))


def body_rim(base, tri, rim):
    """Rim of the body with its neighbours one ring lower and the skin normals there."""
    s = set(rim.tolist()); nb = {i: set() for i in s}
    for t in np.asarray(tri)[np.isin(tri, rim).any(1)].tolist():
        for i in range(3):
            a, c = t[i], t[i-1]
            if a in s and c not in s:
                nb[a].add(c)
            if c in s and a not in s:
                nb[c].add(a)
    under = np.array([min(nb[i], key=lambda j: np.linalg.norm((base[j]-base[i])[:2])) for i in rim.tolist()]); return base[rim], base[under]


def append_face(scene):
    """All of the R9 face with its rig helper, controls, hair, brows, lashes, camera and lamps, under two empties."""
    old = set(bpy.data.objects)
    with bpy.data.libraries.load(str(FACE_FILE)) as (a, b):
        b.objects = list(a.objects); b.texts = [t for t in a.texts if t != 'README']; b.worlds = list(a.worlds); b.materials = [m for m in a.materials if m.startswith('LAB_')]; b.images = [i for i in a.images if i.startswith(('HS_Char', 'HS_Thumb'))]
    for x in (*b.materials, *b.images, *b.worlds, *b.texts):
        if x:
            x.use_fake_user = True
    new = [o for o in bpy.data.objects if o not in old]; col = {}
    for name in ('HEAD', 'HAIR', 'FACE CAMERA AND LAMPS'):
        c = bpy.data.collections.new(name); scene.collection.children.link(c); col[name] = c
    anchor = bpy.data.objects.new(ANCHOR, None); stand = bpy.data.objects.new(STAND, None); anchor.empty_display_size = stand.empty_display_size = .02
    col['HEAD'].objects.link(anchor); col['FACE CAMERA AND LAMPS'].objects.link(stand)
    for o in new:
        k = 'HAIR' if o.name.startswith('HS_Hair') else 'FACE CAMERA AND LAMPS' if o.type in ('CAMERA', 'LIGHT') or o.name.startswith('CAMERA_TURN') else 'HEAD'; col[k].objects.link(o)
        if o.parent is None:
            o.parent = stand if k.startswith('FACE') else anchor
    return {o.name: o for o in new}, anchor, stand, col


def driven(face):
    """Shape key values as the drivers of the file give them now."""
    bpy.context.view_layer.update(); return {k.name: k.value for k in face.data.shape_keys.evaluated_get(bpy.context.evaluated_depsgraph_get()).key_blocks}


def place(cage, ring, rim, gap):
    """Where the head's own zero point goes, as l0 + l1*size: neck over neck, the lowest point of the ring `gap` above the rim."""
    r = cage[ring]; c = (rim[:, 1].min()+rim[:, 1].max())/2; return np.array([0., c-.0055, rim[:, 2].mean()+gap]), np.array([0., -(r[:, 1].min()+r[:, 1].max())/2, -r[:, 2].min()])


def head_keys(neck, l0):
    """Three more shape keys for size, neck length and position of the head. With the head at l0 + l1*size + move they are exact, not
    an approximation: places on the neck, seen from the head, are  A rows + a/size + b.  Values: 1/size - 1/default, move/size."""
    k = neck.sums()[:, None]; one = np.ones((len(neck.rim), 3)); up, fw = np.zeros(3), np.zeros(3); up[2] = 1; fw[1] = -1
    return {'HS_HeadSize': np.vstack([k*l0+neck.C-l0, neck.rim-l0]), 'HS_NeckLength': np.vstack([(k-1)*up, -one*up]), 'HS_HeadForward': np.vstack([(k-1)*fw, -one*fw])}


def attach(face, base, tri, rim_ids, normals, scale=.95, gap=.015, **shape):
    """Give the appended HS_Face its neck. Returns the neck maths, the place of the head and the vertex numbers of the new piece."""
    if face.data.users > 1:                                        # the rig helper shares the mesh in the R9 file and has to keep the original
        face.data = face.data.copy()
    me = face.data; n = len(me.vertices); up, ring, down, bust = rows_of(me); K = me.shape_keys.key_blocks; keys = {k.name: co(k, n) for k in K}; w = driven(face)
    if not any(w.values()):
        raise ValueError('The face controls are not connected')
    B = keys[me.shape_keys.reference_key.name]
    cage = B+sum(w[k]*(x-B) for k, x in keys.items() if w[k] and x is not B); rim, under = body_rim(base, tri, rim_ids); l0, l1 = place(cage, ring, rim, gap); loc = l0+l1*scale
    q = lambda x, i: x[i]*scale+loc; N = Neck(q(cage, up), q(cage, ring), q(cage, down), rim, under, normals[rim_ids], **shape); T = N.topo
    local = {k: np.vstack([(N.inner(q(x, up), q(x, ring), q(x, down))-loc)/scale, (rim-loc)/scale]) for k, x in keys.items()}
    bm = bmesh.new(); bm.from_mesh(me)
    for layers, name in ((bm.verts.layers, 'crease_vert'), (bm.edges.layers, 'crease_edge'), (bm.verts.layers, NECK_T)):
        layers.float.new(name)
    V = list(bm.verts); crease_v, crease_e, tl = bm.verts.layers.float['crease_vert'], bm.edges.layers.float['crease_edge'], bm.verts.layers.float[NECK_T]; L = {k: bm.verts.layers.shape[k] for k in keys}; uv = bm.loops.layers.uv['UVMap']; fl = {k: bm.verts.layers.float[k] for k in bm.verts.layers.float.keys()}; rest = {k: bm.verts.layers.float_vector[k] for k in bm.verts.layers.float_vector.keys()}
    # skin map: every column goes on straight down from its place at the ring, into the part of the map that belonged to the bust
    order = T.rows[0]; pos = {int(ring[i]): j for j, i in enumerate(order)}; ub = {}
    for v in ring.tolist():
        for l in V[v].link_loops:
            other = [x.vert.index for x in l.face.loops]; near = [pos[x] for x in other if x in pos and x != v]
            if near and down[order[pos[v]]] in other:
                ub[(pos[v], near[0])] = l[uv].uv.copy()
    cu = np.r_[N.ul[order], N.ul[order][:1]+1]; tall = N.gap.mean(); per = np.mean([abs(ub[(j, (j+1) % 40)].y-_uv_at(V, down[order[j]], uv)) for j in range(1, 39)])/np.mean(np.linalg.norm(cage[ring]-cage[down], axis=1)*scale)
    u_all = np.r_[np.zeros(40), N.u, N.ur]; t_all = np.r_[np.zeros(40), N.t, np.ones(len(rim))]; u_all[order] = N.ul[order]
    new = [V[i] for i in ring.tolist()]
    for i in range(T.count-40):
        v = bm.verts.new(local[me.shape_keys.reference_key.name][i])
        for k, x in local.items():
            v[L[k]] = x[i]
        c = np.searchsorted(cu, u_all[i+40] if u_all[i+40] >= cu[0] else u_all[i+40]+1, side='right')-1; f = (u_all[i+40]-cu[c]) % 1./(cu[c+1]-cu[c]); a, b = V[ring[order[c % 40]]], V[ring[order[(c+1) % 40]]]
        for k, y in fl.items():
            v[y] = a[y]*(1-f)+b[y]*f
        if 'plain' in fl:                                         # towards the body the painted skin gives way to the plain tone of the face
            z = min(t_all[i+40]/.6, 1.); v[fl['plain']] += (1-v[fl['plain']])*z*z*(3-2*z)
        v[tl] = t_all[i+40]; v[crease_v] = float(i+40 in SHARP(T)); new.append(v)
    skin = next(f.material_index for f in V[ring[0]].link_faces); faces = [f for f in {f for i in bust.tolist() for f in V[i].link_faces}]; flip = None
    for p in T.faces:
        if flip is None:                                          # same side out as the head
            a, b = new[p[0]], new[p[-1]]; e = bm.edges.get((a, b)); l = next(l for l in e.link_loops if l.face not in faces); flip = l.vert is b
            if p[0] >= 40 or p[-1] >= 40:
                raise ValueError('first face')
        f = bm.faces.new([new[i] for i in (p[::-1] if flip else p)]); f.smooth = True; f.material_index = skin; us = [u_all[i] for i in (p[::-1] if flip else p)]; m = _mean_u(us); c = int(np.searchsorted(cu, m if m >= cu[0] else m+1, side='right')-1) % 40
        for l, x, i in zip(f.loops, us, (p[::-1] if flip else p)):
            g = ((x-cu[c]+.5) % 1.-.5)/(cu[c+1]-cu[c]); a, b = ub[(c, (c+1) % 40)], ub[((c+1) % 40, c)]; l[uv].uv = (a.x+(b.x-a.x)*g, a.y+(b.y-a.y)*g-t_all[i]*tall*per)
    sharp = {new[i] for i in T.sharp()}
    for e in {e for v in sharp for e in v.link_edges}:
        e[crease_e] = float(e.verts[0] in sharp and e.verts[1] in sharp)
    bmesh.ops.delete(bm, geom=[V[i] for i in bust.tolist()], context='VERTS'); bm.verts.index_update(); ids = np.array([v.index for v in new]); keep = np.setdiff1d(np.arange(n), bust)
    bm.to_mesh(me); bm.free(); me.update(); ref = me.shape_keys.reference_key; base_co = co(ref, len(me.vertices))
    for k, d in head_keys(N, l0).items():
        b = face.shape_key_add(name=k, from_mix=False); x = base_co.copy(); x[ids[40:]] += d; b.data.foreach_set('co', x.astype(np.float32).ravel()); b.slider_min, b.slider_max = -1., 1.; b.value = 0.
    return Attached(N, loc, scale, ids, keep, local, (up, ring, down, bust), l0, l1)


def SHARP(T, _c={}):
    k = id(T)
    if k not in _c:
        _c.clear(); _c[k] = set(T.sharp())
    return _c[k]


def _uv_at(V, i, uv):
    return next(iter(V[i].link_loops))[uv].uv.y


def _mean_u(us):
    a = us[0]; return (a+np.mean([(x-a+.5) % 1.-.5 for x in us])) % 1.


def controls(scene, face, rig, anchor, stand, follow, attached, collection):
    """The object HS_FIGURE holds the sliders of the joint. Everything else is drivers, so the file works without any script."""
    A = attached; c = bpy.data.objects.new(CONTROL, None); c.empty_display_size = .02; collection.objects.link(c); c.hide_render = True
    for k, d, lo, hi, text in (('Head_Size', A.scale, .85, 1.1, 'Size of the head. 1 = size in the face file'), ('Neck_Length', 0., -6., 20., 'Millimetres more or less between head and body'), ('Head_Forward', 0., -8., 8., 'Millimetres forward or back'),
                               ('Skin_Match', 1., 0., 1., 'Body skin takes the tone of the face'), ('Fat_Soft', 0., -1., 1., 'Written by Tissue Lab: fullness of face and neck, first stage'), ('Fat_Heavy', 0., 0., 1., 'Written by Tissue Lab: fullness of face and neck, second stage')):
        c[k] = float(d); c.id_properties_ui(k).update(min=lo, max=hi, soft_min=lo, soft_max=hi, default=float(d), description=text)
    def drive(owner, path, expr, index=-1):
        f = owner.driver_add(path, index) if index >= 0 else owner.driver_add(path)
        for n, k in (('s', 'Head_Size'), ('n', 'Neck_Length'), ('w', 'Head_Forward'), ('f', 'Fat_Soft'), ('h', 'Fat_Heavy')):
            if n in expr.replace('max', ''):
                v = f.driver.variables.new(); v.name = n; v.targets[0].id = c; v.targets[0].data_path = f'["{k}"]'
        f.driver.expression = expr
    for o in (anchor, stand):
        o.parent = follow; o.matrix_parent_inverse = follow.matrix_world.inverted()
        drive(o, 'location', f'{A.l0[1]:.9f}+{A.l1[1]:.9f}*s-w*.001', 1); drive(o, 'location', f'{A.l0[2]:.9f}+{A.l1[2]:.9f}*s+n*.001', 2)
    for i in range(3):
        drive(anchor, 'scale', 's', i)
    K = face.data.shape_keys.key_blocks; drive(K['HS_HeadSize'], 'value', f'1/s-{1/A.scale:.12f}'); drive(K['HS_NeckLength'], 'value', 'n*.001/s'); drive(K['HS_HeadForward'], 'value', 'w*.001/s')
    for k in (*K, *rig.data.shape_keys.key_blocks):
        if k.name.startswith('HS_Fat'):
            v = 'f' if k.name.endswith('Soft') else 'h'; drive(k, 'value', f'{v}/s' if 'Rim' in k.name else v)
    return c


def fat_keys(face, rig, attached, data):
    """Shape keys for the fullness of face and neck, from data/Face_Fat_H2.npz: on the joined head and, for brows, lashes and hair, on the rig helper."""
    from .fat import JAW_EDGE, split
    A = attached; me = face.data; K = me.shape_keys; n = len(me.vertices); B = co(K.reference_key, n); edge = co(K.key_blocks['HS_JawEdge'], n)-B; RK = rig.data.shape_keys; rn = len(rig.data.vertices); RB = co(RK.reference_key, rn); redge = co(RK.key_blocks['HS_JawEdge'], rn)-RB
    if len(data['head_soft']) != rn or len(data['neck_soft']) != A.neck.topo.count-40:
        raise ValueError('data/Face_Fat_H2.npz belongs to another head. Run build/build_fat.py')
    for stage, e in zip(('Soft', 'Heavy'), JAW_EDGE):
        U = np.zeros((n, 3)); U[:len(A.keep)] = data[f'head_{stage.lower()}'][A.keep]; U[A.ids[40:]] = data[f'neck_{stage.lower()}']; F, R = split(U, A.neck, n, A.ids, U[A.ids[40+len(A.neck.t):]])
        for ob, name, d in ((face, f'HS_FatFace{stage}', F/A.scale+e*edge), (face, f'HS_FatRim{stage}', R), (rig, f'HS_FatFace{stage}', data[f'head_{stage.lower()}']/A.scale+e*redge)):
            k = ob.shape_key_add(name=name, from_mix=False); k.data.foreach_set('co', ((B if ob is face else RB)+d).astype(np.float32).ravel()); k.slider_min, k.slider_max, k.value = -1.5, 1.5, 0.


class Attached:
    def __init__(self, neck, loc, scale, ids, keep, local, rows, l0, l1):
        self.l0, self.l1 = l0, l1; self.neck, self.loc, self.scale, self.ids, self.keep, self.local, self.rows = neck, loc, scale, ids, keep, local, rows
