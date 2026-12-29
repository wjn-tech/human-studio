"""The skeleton inside Blender: bones, weights, live corrective shapes, head, nails, hand and foot controls. Works on the open figure file.
Nothing is written into the body mesh except vertex groups and attributes. Its points stay under the control of Body Lab and Tissue Lab."""
import json

import bpy
import numpy as np
from mathutils import Matrix, Vector

from . import motion
from .core import KEY_ANGLES, PATHS, Flesh, Rig, key_weights, path_direction

ARM, HOLD, SHAPES, SHOE, BEND = 'HS_Rig', 'HS_POSE', 'Pose shapes', 'HS_Shoe', 'Foot in the shoe'
IK = {'Arm': ('UpperArm', 'LowerArm', 'Hand'), 'Leg': ('UpperLeg', 'LowerLeg', 'Foot')}
SIDES = (('Left', 1.), ('Right', -1.))
_rig, _flesh = [None], [None]


def rig():
    if _rig[0] is None:
        _rig[0] = Rig()
    a = bpy.data.objects.get(ARM); q = a.get('hs_shoe', '') if a else ''
    if q != getattr(_rig[0], 'shoe_text', ''):
        _rig[0].shoe_text, _rig[0].shoe = q, json.loads(q) if q else None; _rig[0].arch = bool(_rig[0].shoe and _rig[0].shoe.get('arch'))
    return _rig[0]


def shoe_turns(arm):
    """Shoes with a heel turn foot and toes on top of every pose, also of one made by hand: four hidden objects hold the turns. Returns {bone: turn in its own axes}."""
    R = rig(); q = motion.shod(R, R.now) if hasattr(R, 'now') else None; out = {}
    for s, _ in SIDES:
        for n in ('Foot', 'Toes'):
            b = arm.pose.bones[s+n]; c = b.constraints.get(SHOE); o = bpy.data.objects.get(f'{SHOE} {s} {n}')
            if q is None:
                if c is not None:
                    c.influence = 0.
                continue
            B = np.array(arm.data.bones[s+n].matrix_local)[:3, :3]; T = Matrix((B.T@q['foot' if n == 'Foot' else 'toes']@B).tolist()).to_quaternion(); out[s+n] = T
            if o is None:
                o = bpy.data.objects.new(f'{SHOE} {s} {n}', None); (arm.users_collection[0] if arm.users_collection else bpy.context.scene.collection).objects.link(o); o.empty_display_size = .01; o.rotation_mode = 'QUATERNION'; o.hide_render = True; o.hide_select = True; o.hide_set(True)
            if c is not None and c.type != 'COPY_TRANSFORMS':       # from the first version of the shoes
                b.constraints.remove(c); c = None
            if c is None:
                c = b.constraints.new('COPY_TRANSFORMS'); c.name = SHOE; c.target = o; c.mix_mode = 'AFTER_FULL' if n == 'Foot' else 'BEFORE_FULL'; c.target_space = 'WORLD'; c.owner_space = 'LOCAL'          # a free object has no turn of its own in local space
            o.location = (B.T@q['step' if n == 'Foot' else 'slide']).tolist(); o.rotation_quaternion = T; c.influence = 1.
    foot_bend(R, q); return out


def foot_bend(R, q):
    """Write the bend of the middle foot into the body, as a step in front of the skeleton, and into the shapes the solvers use. Only when shoes or feet have changed."""
    k = (getattr(R, 'shoe_text', ''), tuple(np.round(R.now[0][[R.row['LeftFoot'], R.row['LeftToes']]], 5).ravel()) if q and q['arch'] else ()); b = next((o for o in bpy.data.objects if o.type == 'MESH' and SHAPES in o.modifiers), None); F = flesh()
    if b is None or (_bent.get('key') == k and _bent.get('body') == b.data.session_uid and (not k[1] or BEND in b.modifiers)):
        return
    _bent.update(key=k, body=b.data.session_uid); new = motion.foot_shape(R, R.now, R.body) if q and q['arch'] and getattr(R, 'body', None) is not None else {}
    for s, _ in SIDES:
        F.shape.pop(('shoe', s), None)
        if s in new:
            F.shape['shoe', s] = new[s]
    m = b.modifiers.get(BEND)
    if not new:
        if m is not None:
            m.show_viewport = m.show_render = False
        return
    a = b.data.attributes.get('HC_Arch') or b.data.attributes.new('HC_Arch', 'FLOAT_VECTOR', 'POINT'); d = np.zeros((len(b.data.vertices), 3), np.float32)
    for i, x in new.values():
        d[i] = x
    a.data.foreach_set('vector', d.ravel()); b.data.update()
    if m is None:
        g = bpy.data.node_groups.new('HS foot in the shoe', 'GeometryNodeTree'); g.interface.new_socket('Geometry', in_out='INPUT', socket_type='NodeSocketGeometry'); g.interface.new_socket('Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry'); N, L = g.nodes, g.links; i, o, p, v = N.new('NodeGroupInput'), N.new('NodeGroupOutput'), N.new('GeometryNodeSetPosition'), N.new('GeometryNodeInputNamedAttribute'); v.data_type = 'FLOAT_VECTOR'; v.inputs['Name'].default_value = 'HC_Arch'; L.new(i.outputs[0], p.inputs['Geometry']); L.new(next(x for x in v.outputs if x.type == 'VECTOR' and x.enabled), p.inputs['Offset']); L.new(p.outputs[0], o.inputs[0]); m = b.modifiers.new(BEND, 'NODES'); m.node_group = g; b.modifiers.move(len(b.modifiers)-1, b.modifiers.find('Skeleton'))
    m.show_viewport = m.show_render = True


_bent = {}


def flesh():
    if _flesh[0] is None:
        _flesh[0] = Flesh()
    return _flesh[0]


def get(c, name, w, t=np.float32):
    a = np.empty(len(c)*w, t); c.foreach_get(name, a); return a.reshape(-1, w) if w > 1 else a


class mode:
    """Work on the armature in this mode, then put mode, active object and selection back."""
    def __init__(self, arm, name):
        self.arm, self.name = arm, name

    def __enter__(self):
        v = bpy.context.view_layer; self.old = v.objects.active; self.was = self.old.mode if self.old else 'OBJECT'; self.sel = [o for o in v.objects if o.select_get()]
        if self.old and self.was != 'OBJECT':
            bpy.ops.object.mode_set(mode='OBJECT')
        self.hid = self.arm.hide_get(), self.arm.hide_viewport; self.arm.hide_viewport = False; self.arm.hide_set(False); v.objects.active = self.arm; bpy.ops.object.mode_set(mode=self.name); return self.arm.data

    def __exit__(self, *_):
        bpy.ops.object.mode_set(mode='OBJECT'); v = bpy.context.view_layer; self.arm.hide_set(self.hid[0]); self.arm.hide_viewport = self.hid[1]; v.objects.active = self.old
        for o in v.objects:
            if o.select_get() != (o in self.sel):
                o.select_set(o in self.sel)
        if self.old and self.was != 'OBJECT':
            bpy.ops.object.mode_set(mode=self.was)


def eyes(face, scene):
    """Centres of both eyeballs in the T-pose, from the head as it is shaped now."""
    arm = bpy.data.objects.get(ARM); was = arm.data.pose_position if arm else None
    if arm:
        arm.data.pose_position = 'REST'
    sub = [m for m in face.modifiers if m.type == 'SUBSURF' or m.name == 'Lids']; on = [m.show_viewport for m in sub]            # without the lids the eyes look straight ahead
    for m in sub:
        m.show_viewport = False
    bpy.context.view_layer.update(); ev = face.evaluated_get(bpy.context.evaluated_depsgraph_get()); me = ev.to_mesh(); W = np.array(ev.matrix_world); v = get(me.vertices, 'co', 3).astype(float)@W[:3, :3].T+W[:3, 3]; ev.to_mesh_clear(); out = [(v[i].min(0)+v[i].max(0))/2 for i in _balls(face)]
    for m, x in zip(sub, on):
        m.show_viewport = x
    if arm:
        arm.data.pose_position = was
    return out


def _eye_parts(face, parts=('HS_Sclera', 'HS_Iris', 'HS_Cornea')):
    """Vertices of the left and right eyeball. The helper object keeps the material names, also in a review scene with clay on the head."""
    names = [m.name for m in bpy.data.objects['HS_FaceRig (helper, keep)'].data.materials]; co = get(face.data.vertices, 'co', 3); i = [set(), set()]
    for p in face.data.polygons:
        if names[p.material_index].startswith(parts):
            i[0 if co[p.vertices[0], 0] > 0 else 1].update(p.vertices)
    return [np.array(sorted(x)) for x in i]


_ball = {}


def _balls(face):
    k = face.data.session_uid
    if k not in _ball:
        _ball[k] = _eye_parts(face, ('HS_Sclera',))
    return _ball[k]


def roll(name):
    """Direction of the bone's own z axis, so that both sides mirror each other."""
    return Vector((0, 0, 1)) if any(k in name for k in ('Arm', 'Hand', 'Shoulder', *('Index', 'Middle', 'Ring', 'Little', 'Thumb'))) else Vector((0, 1, 0)) if 'Foot' not in name and 'Toes' not in name and 'Eye' not in name and 'Breast' not in name else Vector((0, 0, 1))


def fit(scene, body, face, points):
    """Put the joints where they belong on this body. points: the body from its proportion sliders and the model figure, without muscle and fat."""
    R = rig(); arm = bpy.data.objects[ARM]; J, E = R.rest(points, eyes(face, scene)); R.now = (J, E)
    with mode(arm, 'EDIT') as d:
        for i, n in enumerate(R.names):
            b = d.edit_bones[n]; b.head, b.tail = J[i], E[i] if np.linalg.norm(E[i]-J[i]) > .004 else J[i]+(0, 0, .02); b.align_roll(roll(n))
        for kind, (a, b_, c) in IK.items():
            for s, m in SIDES:
                h, k, e = (J[R.row[s+x]] for x in (a, b_, c)); q = d.edit_bones[f'{s}{c}Control']; f = E[R.row[s+c]]-e; q.head, q.tail = e, e+f*1.15; q.align_roll(roll(s+c)); p = d.edit_bones[f'{s}{kind}Pole']; o = np.array((0, .45, 0)) if kind == 'Arm' else np.array((0, -.50, 0)); p.head, p.tail = k+o, k+o+(0, 0, .05)
    if getattr(R, 'shoe', None):
        shoe_turns(arm)
    return J, E


def _group(ob, names, bone, weight):
    for n in names:
        old = ob.vertex_groups.get(n)
        if old:
            old.name = 'QA_'+n                                     # an old review group of the master with the same name as a bone
        ob.vertex_groups.new(name=n)
    g = [ob.vertex_groups[n] for n in names]
    for k in range(bone.shape[1]):
        w = weight[:, k]; b = bone[:, k]; on = np.flatnonzero(w > 0); full = on[w[on] >= .99999]; part = on[w[on] < .99999]
        for i in np.unique(b[full]):
            g[i].add(full[b[full] == i].tolist(), 1., 'REPLACE')
        for i, x, y in zip(part.tolist(), b[part].tolist(), w[part].tolist()):
            g[x].add([i], y, 'ADD')


def _shape_nodes(body, keys):
    """Geometry nodes in front of the armature: moves every point by the sum of stored shape times weight. The weights are driven."""
    F = flesh(); n = len(body.data.vertices); side = body.data.attributes.new('HS_Side', 'FLOAT', 'POINT'); side.data.foreach_set('value', (np.array([v.co.x for v in body.data.vertices]) > 0).astype(np.float32)); g = bpy.data.node_groups.new('HS pose shapes', 'GeometryNodeTree'); N, L = g.nodes, g.links; I = g.interface
    I.new_socket('Geometry', in_out='INPUT', socket_type='NodeSocketGeometry'); I.new_socket('Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry')
    for k in keys:
        for s, _ in SIDES:
            I.new_socket(f'{k} {s}', in_out='INPUT', socket_type='NodeSocketFloat')
    gi, go, sp = N.new('NodeGroupInput'), N.new('NodeGroupOutput'), N.new('GeometryNodeSetPosition'); L.new(gi.outputs[0], sp.inputs['Geometry']); L.new(sp.outputs[0], go.inputs[0]); sd = N.new('GeometryNodeInputNamedAttribute'); sd.data_type = 'FLOAT'; sd.inputs['Name'].default_value = 'HS_Side'; so = next(o for o in sd.outputs if o.type == 'VALUE' and o.enabled); total = None
    for k in keys:
        d = np.zeros((n, 3), np.float32)
        for s, _ in SIDES:
            i, x = F.shape[k, s]; d[i] += x
        a = body.data.attributes.new('HS_Pose_'+k, 'FLOAT_VECTOR', 'POINT'); a.data.foreach_set('vector', d.ravel()); q = N.new('GeometryNodeInputNamedAttribute'); q.data_type = 'FLOAT_VECTOR'; q.inputs['Name'].default_value = a.name; mx = N.new('ShaderNodeMix'); mx.data_type = 'FLOAT'; mx.clamp_factor = False; L.new(so, mx.inputs[0]); L.new(gi.outputs[f'{k} Right'], mx.inputs[2]); L.new(gi.outputs[f'{k} Left'], mx.inputs[3])
        m = N.new('ShaderNodeVectorMath'); m.operation = 'SCALE'; L.new(next(o for o in q.outputs if o.type == 'VECTOR' and o.enabled), m.inputs[0]); L.new(mx.outputs[0], m.inputs['Scale'])
        if total is None:
            total = m.outputs[0]
        else:
            p = N.new('ShaderNodeVectorMath'); p.operation = 'ADD'; L.new(total, p.inputs[0]); L.new(m.outputs[0], p.inputs[1]); total = p.outputs[0]
    L.new(total, sp.inputs['Offset']); md = body.modifiers.new(SHAPES, 'NODES'); md.node_group = g; return md


def _var(d, name, target, path=None, bone=None, channel=None, how='AUTO'):
    v = d.variables.new(); v.name = name
    if bone:
        v.type = 'TRANSFORMS'; t = v.targets[0]; t.id = target; t.bone_target = bone; t.transform_type = channel; t.transform_space = 'LOCAL_SPACE'; t.rotation_mode = how
    else:
        t = v.targets[0]; t.id = target; t.data_path = path


def _input(body, socket):
    """Path of an input of the corrective shapes. Newer Blender versions keep it in another place."""
    m = f'modifiers["{SHAPES}"]'; return f'{m}.properties.inputs.{socket}.value' if hasattr(getattr(body.modifiers[SHAPES], 'properties', None), 'inputs') else f'{m}["{socket}"]'


def build(scene, body, face, attached, nails, points, collection=None):
    """Make the whole rig once. attached: objects that sit on the head. nails: {object name: (triangles, mix, rest)}."""
    R = rig(); c = collection or bpy.data.collections.new('SKELETON')
    if c.name not in scene.collection.children:
        scene.collection.children.link(c)
    d = bpy.data.armatures.new(ARM); arm = bpy.data.objects.new(ARM, d); c.objects.link(arm); hold = bpy.data.objects.new(HOLD, None); c.objects.link(hold); hold.empty_display_size = .01; d.display_type = 'STICK'; arm.show_in_front = True; bpy.context.view_layer.update()
    with mode(arm, 'EDIT'):
        for i, n in enumerate(R.names):
            b = d.edit_bones.new(n); b.head, b.tail = (0, 0, i*.01), (0, 0, i*.01+.05); b.use_deform = True; b.parent = d.edit_bones[R.names[R.parent[i]]] if R.parent[i] >= 0 else None; b.use_connect = False
        for kind, (_, _, e) in IK.items():
            for s, _ in SIDES:
                for n in (f'{s}{e}Control', f'{s}{kind}Pole'):
                    b = d.edit_bones.new(n); b.head, b.tail = (0, 0, 0), (0, 0, .05); b.use_deform = False
    J, E = fit(scene, body, face, points); keys = [k for p in PATHS.values() for q in p for k in q]
    for n in ('Bones', 'Twist', 'Fingers', 'Controls'):
        d.collections.new(n)
    for b in d.bones:
        d.collections['Controls' if not b.use_deform else 'Twist' if 'Twist' in b.name or 'Breast' in b.name else 'Fingers' if any(f in b.name for f in ('Thumb', 'Index', 'Middle', 'Ring', 'Little')) else 'Bones'].assign(b)
    d.collections['Twist'].is_visible = d.collections['Fingers'].is_visible = d.collections['Controls'].is_visible = False
    for b in arm.pose.bones:
        b.rotation_mode = 'QUATERNION'
    # body
    _group(body, R.names, R.bone, R.weight); md = _shape_nodes(body, keys); am = body.modifiers.new('Skeleton', 'ARMATURE'); am.object = arm; am.use_deform_preserve_volume = False
    # how far each limb is on its way, and from that the weight of each shape
    socket = {x.name: x.identifier for x in md.node_group.interface.items_tree if getattr(x, 'in_out', '') == 'INPUT'}
    for bone, paths in PATHS.items():
        for s, m in SIDES:
            i = R.row[s+bone]; a = (E[i]-J[i])/np.linalg.norm(E[i]-J[i]); B = np.array(d.bones[s+bone].matrix_local)[:3, :3]
            for q in paths:
                f = [path_direction(a, (r[0], m*r[1], m*r[2])) for r in (KEY_ANGLES[k] for k in q)]; p = B.T@f[0][0]; name = f'{s} {q[0].rsplit("_", 1)[0] if len(q) > 1 else q[0]}'; hold[name] = 0.; w = hold.driver_add(f'["{name}"]').driver
                for v, ch in (('x', 'ROT_X'), ('z', 'ROT_Z')):       # in this mode Blender gives the swing as axis times angle
                    _var(w, v, arm, bone=s+bone, channel=ch, how='SWING_TWIST_Y')
                w.expression = f'({p[2]:.5f})*x-({p[0]:.5f})*z'; k_ = [0., *(x[1] for x in f)]
                for j, key in enumerate(q):
                    w = body.driver_add(_input(body, socket[f"{key} {s}"])).driver; _var(w, 't', hold, f'["{name}"]'); lo, at = k_[j], k_[j+1]; w.expression = f'max(0,min((t-{lo:.5f})/{at-lo:.5f},({k_[j+2]:.5f}-t)/{k_[j+2]-at:.5f}))' if j+2 < len(k_) else (f'max(0,min(1.15,t/{at:.5f}))' if j == 0 else f'max(0,t-{lo:.5f})/{at-lo:.5f} if t<{at:.5f} else min(1.15,t/{at:.5f})')
    # forearm and upper parts of the limbs
    for i, n in enumerate(R.names):
        s = next((q for q, _ in SIDES if n.startswith(q)), ''); kind = R.spec['twist'].get(n[len(s):])
        if kind:
            b = arm.pose.bones[n]; b.rotation_mode = 'YXZ'; w = b.driver_add('rotation_euler', 1).driver; _var(w, 'r', arm, bone=R.names[R.parent[i]] if kind == 'cancel' else s+kind, channel='ROT_Y', how='SWING_TWIST_Y'); w.expression = '-r' if kind == 'cancel' else '.75*r'
    # the gaze is part of the lids, see face_blend. The eye bones stay for posing by hand and for engines
    for s, _ in SIDES:
        arm.pose.bones[s+'Eye'].rotation_mode = 'XYZ'
    # head: the neck piece leads from the neck to the head
    t = get(face.data.attributes['HS_Neck'].data, 'value', 1); f = t*t*(3-2*t); n = len(t); b = np.zeros((n, 2), int); b[:, 0], b[:, 1] = R.row['Neck'], R.row['Head']; w = np.c_[f, 1-f]
    for s, i in zip(('Left', 'Right'), _eye_parts(face)):
        b[i, 1] = R.row[s+'Eye']; w[i] = (0, 1)
    _group(face, ['Neck', 'Head', 'LeftEye', 'RightEye'], np.searchsorted([0], [0])[0]*b+np.vectorize({R.row['Neck']: 0, R.row['Head']: 1, R.row['LeftEye']: 2, R.row['RightEye']: 3}.get)(b), w); am = face.modifiers.new('Skeleton', 'ARMATURE'); am.object = arm; face.modifiers.move(len(face.modifiers)-1, 0)
    for o in attached:
        x = o.constraints.new('ARMATURE'); x.name = 'Follow the head bone'; q = x.targets.new(); q.target = arm; q.subtarget = 'Head'; q.weight = 1.
    for name, (tri, bary, _) in nails.items():
        o = scene.objects.get(name)
        if o is None:
            continue
        W = np.zeros((len(tri), len(R.names)))
        for k in range(3):
            np.add.at(W, (np.repeat(np.arange(len(tri))[:, None], 4, 1), R.bone[tri[:, k]]), R.weight[tri[:, k]]*bary[:, k, None])
        q = np.argsort(-W, axis=1)[:, :4]; w = np.take_along_axis(W, q, 1); w /= w.sum(1, keepdims=True); use = sorted(set(q[w > 1e-6].tolist())); look = {u: i for i, u in enumerate(use)}; _group(o, [R.names[u] for u in use], np.vectorize(lambda x: look.get(x, 0))(q), np.where(w > 1e-6, w, 0.)); o.modifiers.new('Skeleton', 'ARMATURE').object = arm
    # hands and feet as handles
    for kind, (a, b_, e) in IK.items():
        for s, _ in SIDES:
            p = f'{s} {kind.lower()} by handle'; hold[p] = 0.; hold.id_properties_ui(p).update(min=0., max=1., description='0 = turn the bones, 1 = pull at the handle'); x = arm.pose.bones[s+b_].constraints.new('IK'); x.target = arm; x.subtarget = f'{s}{e}Control'; x.pole_target = arm; x.pole_subtarget = f'{s}{kind}Pole'; x.chain_count = 2; x.use_stretch = False; y = arm.pose.bones[s+e].constraints.new('COPY_ROTATION'); y.target = arm; y.subtarget = f'{s}{e}Control'
            for z in (x, y):
                w = z.driver_add('influence').driver; _var(w, 'v', hold, f'["{p}"]'); w.expression = 'v'
            x.pole_angle = _pole(arm, s, a, b_, e, kind)
    calibrate(arm, hold); arm['pose'] = 'T-pose'; bpy.context.view_layer.update(); return arm


def _pole(arm, s, a, b, e, kind):
    """Pole angle that leaves the T-pose alone: angle between the bone's x axis and the direction to the pole, about the bone."""
    d = arm.data.bones; p = d[f'{s}{kind}Pole'].head_local-d[s+a].head_local; y = (d[s+b].tail_local-d[s+a].head_local).normalized(); x = d[s+a].matrix_local.to_3x3().col[0]; p = (p-p.dot(y)*y).normalized(); x = (x-x.dot(y)*y).normalized(); return float(np.arctan2(x.cross(p).dot(y), x.dot(p)))*-1.


def take_over(arm, hold, s, kind):
    """Switch a handle on without a jump: it starts where hand or foot is, and the pole angle is tuned until elbow or knee stay in place."""
    P = arm.pose.bones; l = IK[kind][1]; k = f'{s} {kind.lower()} by handle'; c = next(x for x in P[s+l].constraints if x.type == 'IK'); bpy.context.view_layer.update(); at = np.array(P[s+l].head); snap(arm, s, kind); hold[k] = 1.; hold.update_tag(); mid, step = c.pole_angle, np.radians(12)
    def miss(a):
        c.pole_angle = a; bpy.context.view_layer.update(); return float(np.linalg.norm(np.array(P[s+l].head)-at))
    for _ in range(11):
        mid = min((mid-step, mid, mid+step), key=miss); step *= .55
    c.pole_angle = mid; bpy.context.view_layer.update()


def calibrate(arm, hold):
    apply_pose(arm, {k: v for k, v in motion.POSES['Sitting'].items() if k != 'floor'})
    for kind in IK:
        for s, _ in SIDES:
            take_over(arm, hold, s, kind); hold[f'{s} {kind.lower()} by handle'] = 0.; hold.update_tag()
    apply_pose(arm, {}); bpy.context.view_layer.update()


def local(L, B):
    """Turn L about world axes -> quaternion in the bone's own axes."""
    return Matrix((B.T@L@B).tolist()).to_quaternion()


def pose_turns(arm, pose):
    """({bone: quaternion}, place of the hips) of a pose of rig/motion.py on this figure."""
    R = rig(); ang, root = motion.solve(R, R.now, pose); lift = 0.; added = shoe_turns(arm); out = {}
    if pose.get('floor'):
        M = R.pose(R.now, *motion.solve(R, R.now, pose, bare=True)); lift = -min(float((R.skin(R.body, M))[:, 2].min()), 9.)
    for n in R.names:
        s = next((q for q, _ in SIDES if n.startswith(q)), ''); B = np.array(arm.data.bones[n].matrix_local)[:3, :3]
        if n[len(s):] in R.spec['twist'] or n.endswith('Eye'):
            continue
        q = local(ang.get(n, np.eye(3))[:, :3], B); out[n] = q if n not in added else q@added[n].inverted() if n.endswith('Foot') else added[n].inverted()@q          # the shoe adds its turn by itself
        if n == 'Hips':
            place = Vector((B.T@(root+np.array([0, 0, lift]))).tolist())
    return out, place


def holds(arm, pose, much=.002):
    """True if she stands in this pose now and nothing was turned by hand."""
    q, _ = pose_turns(arm, pose); return all(1-abs(arm.pose.bones[n].rotation_quaternion.normalized().dot(t)) < much*much for n, t in q.items())


def apply_pose(arm, pose, frame=None):
    """Set a pose of rig/motion.py on the bones. With a frame number it is keyed."""
    turns, place = pose_turns(arm, pose)
    for n, q in turns.items():
        b = arm.pose.bones[n]
        if frame is not None and b.rotation_quaternion.dot(q) < 0:
            q.negate()
        b.rotation_quaternion = q; b.location = place if n == 'Hips' else (0, 0, 0)
        if frame is not None:
            b.keyframe_insert('rotation_quaternion', frame=frame)
            if n == 'Hips':
                b.keyframe_insert('location', frame=frame)


def snap(arm, side, kind):
    """Put the handle where hand or foot is now, so that nothing jumps when it takes over."""
    a, b, e = IK[kind]; P = arm.pose.bones; bpy.context.view_layer.update(); P[f'{side}{e}Control'].matrix = P[side+e].matrix.copy(); h, k, w = P[side+a].head, P[side+b].head, P[side+e].head; m = h+(w-h)*((k-h).dot(w-h)/max((w-h).length_squared, 1e-9)); d = k-m; d = d.normalized() if d.length > .004 else (P[side+a].matrix.to_3x3()@(arm.data.bones[side+a].matrix_local.to_3x3().inverted()@Vector((0, 1 if kind == 'Arm' else -1, 0)))).normalized()
    x = P[f'{side}{kind}Pole']; q = x.matrix.copy(); q.translation = k+d*.45; x.matrix = q; bpy.context.view_layer.update()


def curves(a):
    """All curves of an action, in Blender 4 and in Blender 5, which keeps them in layers."""
    return list(a.fcurves) if hasattr(a, 'fcurves') else [c for l in a.layers for t in l.strips for b in t.channelbags for c in b.fcurves]


def key_walk(arm, name='Walk', frames=32, how=None, **k):
    """One loop of the walk as an action, frame 1 to frames + 1 (the last equals the first). how: another movement, a function 0..1 -> pose."""
    old = bpy.data.actions.get(name)
    if old:
        bpy.data.actions.remove(old)
    arm.animation_data_create(); a = bpy.data.actions.new(name); a.use_fake_user = True; arm.animation_data.action = a
    for f in range(frames+1):
        apply_pose(arm, (how or motion.walk)((f % frames)/frames, **k), f+1)
    for c in curves(a):
        c.modifiers.new('CYCLES')
        for q in c.keyframe_points:
            q.interpolation = 'LINEAR'
    a.use_frame_range = True; a.frame_start, a.frame_end = 1, frames+1; a.use_cyclic = True; return a
