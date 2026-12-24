"""Human Studio / Body Lab, Blender 4.3+ internal test panel.

This bridge writes vertex coordinates only; the model and its anatomical data
live outside the addon. Nothing is executed automatically when opening a blend.
"""
bl_info = {
    "name": "Human Studio Body Lab", "author": "Human Studio", "version": (0, 2, 4),
    "blender": (4, 3, 0), "location": "3D View > N > Human Studio",
    "description": "Internal P2.3 Batch 5 body deformation and geometry QA", "category": "3D View",
}
import hashlib
import json
import random
import re
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Vector
from bpy.props import BoolProperty, CollectionProperty, EnumProperty, FloatProperty, IntProperty, PointerProperty, StringProperty
from bpy.types import Operator, Panel, PropertyGroup

PARAM_NAMES = {
    "height": ("Height", "Height"), "shoulder_width": ("Shoulder Width", "Shoulder Width"),
    "rib_width": ("Rib Cage Width", "Rib Width"), "rib_depth": ("Rib Cage Depth", "Rib Depth"),
    "bust_volume": ("Bust Fullness", "Bust Fullness · sculpted endpoints; review preview before approval"), "waist": ("Waist Girth", "Waist"),
    "pelvis_width": ("Pelvis Width", "Pelvis Width"), "glute_volume": ("Glute Fullness", "Glute Volume"),
    "leg_length": ("Leg Length", "Leg Length"), "arm_length": ("Arm Length", "Arm Length"),
    "thigh_circ": ("Thigh Girth", "Thigh Circ."), "calf_circ": ("Calf Girth", "Calf Circ."),
    "body_width": ("Overall Torso Width", "Overall Torso Width"), "body_depth": ("Overall Torso Depth", "Overall Torso Depth"),
    "torso_length": ("Torso Length", "Torso Length"), "neck_length": ("Neck Length", "Neck Length"),
    "neck_width": ("Neck Width", "Neck Width"), "neck_depth": ("Neck Depth", "Neck Depth"),
    "shoulder_slope": ("Shoulder Slope", "Shoulder Slope"), "rib_length": ("Rib Cage Length", "Rib Length"),
    "pelvis_depth": ("Pelvis Depth", "Pelvis Depth"),
    "bust_upper_fill": ("Up to the top.", "Upper Bust Fill"), "bust_lower_fill": ("Low chest abundance.", "Lower Bust Fill"),
    "waist_width": ("Waist Width", "Waist Width"), "abdomen_lower": ("Lower abdominal form", "Lower Abdomen"),
    "glute_projection": ("Surrounding hips.", "Glute Projection"), "glute_upper_fill": ("Full ass.", "Upper Glute Fill"),
    "upper_arm_length": ("Upper Arm Length", "Upper Arm Length"), "forearm_length": ("Forearm Length", "Forearm Length"),
    "thigh_length": ("Thigh Length", "Thigh Length"), "calf_length": ("Lower Leg Length", "Calf Length / Lower Leg Length"),
    "elbow_contour": ("Elbow Contour", "Elbow Contour"), "knee_contour": ("Knee Contour", "Knee Contour"),
    "palm_length": ("Palm Length", "Palm Length"), "palm_width": ("Palm Width", "Palm Width"),
    "finger_length": ("Finger Length", "Finger Length"), "finger_fan": ("Finger Fan", "Finger Fan"),
    "foot_length": ("Foot Length", "Foot Length"), "forefoot_width": ("Forefoot Width", "Forefoot Width"),
    "arch_height": ("Arch Height", "Arch Height"), "toe_length": ("Toe Length", "Toe Length"),
}
METRICS = {
    "height": "Height", "head_ratio": "Head-to-height count", "armspan": "Arm span",
    "shoulder_width": "Shoulder Width", "chest_circ": "Bust circumference", "underbust_circ": "Underbust circumference",
    "waist_circ": "Waist Girth", "waist_width": "Waist Width", "hip_circ": "Hip circumference", "pelvis_width": "Pelvis Width",
    "torso_length": "Torso Length", "arm_length": "Arm Length", "leg_length": "Leg Length",
    "upper_arm_length": "Upper Arm Length", "forearm_length": "Forearm Length",
    "thigh_length": "Thigh Length", "calf_length": "Lower Leg Length",
    "upper_arm_circ": "Upper-arm circumference", "forearm_circ": "Forearm circumference",
    "thigh_circ": "Thigh Girth", "calf_circ": "Calf Girth", "neck_circ": "Neck circumference",
    "hand_length": "Hand length", "foot_length": "Foot Length", "foot_width": "Foot breadth",
    "palm_length": "The palm.", "palm_width": "The hand is wide.", "forefoot_width": "Front foot width",
    "rib_width": "Rib Cage Width", "rib_depth": "Rib Cage Depth",
    "body_width": "Overall width", "body_depth": "Overall thickness", "neck_length": "Neck Length",
    "neck_width": "neck width", "neck_depth": "Quarter deep.", "rib_length": "Rib Cage Length",
    "pelvis_depth": "Pelvis Depth", "shoulder_slope": "Shoulder slope",
    "shoulder_waist_ratio": "Shoulder Width / Waist Width", "waist_hip_ratio": "Ass-ass ratio",
    "leg_height_ratio": "Leg Length / Height", "armspan_height_ratio": "Arm span / Height",
    "torso_height_ratio": "Long torso. / Height", "neck_width_depth_ratio": "neck width / Quarter deep.",
    "rib_width_depth_ratio": "Blanket / Deep",
}
SIZE_FIELDS = {
    "height": "height", "shoulder_width": "shoulder_width",
    "rib_width": "rib_width", "rib_depth": "rib_depth",
    "waist": "waist_circ", "pelvis_width": "pelvis_width", "leg_length": "leg_length",
    "arm_length": "arm_length", "thigh_circ": "thigh_circ", "calf_circ": "calf_circ",
}
_GROUPS = {
    "overall": ("Overall proportions", ("height", "body_width", "body_depth", "torso_length", "leg_length", "arm_length")),
    "neck": ("Neck and shoulders", ("shoulder_width", "neck_length", "neck_width", "neck_depth", "shoulder_slope")),
    "thorax": ("Rib cage", ("rib_width", "rib_depth", "rib_length")),
    "bust": ("Chest soft tissue", ("bust_volume", "bust_upper_fill", "bust_lower_fill")),
    "waist_zone": ("Waist and abdomen", ("waist", "waist_width", "abdomen_lower")),
    "pelvis": ("Pelvis", ("pelvis_width", "pelvis_depth")),
    "glute": ("Gluteal soft tissue", ("glute_volume", "glute_projection", "glute_upper_fill")),
    "arms_local": ("Upper limb parts (sub-section and elbows)）", ("upper_arm_length", "forearm_length", "elbow_contour")),
    "legs_local": ("Underhand parts (sub-sections and knees)）", ("thigh_length", "calf_length", "knee_contour")),
    "legs": ("Bottom leg engraving", ("thigh_circ", "calf_circ")),
    "hands": ("The hands and the fingers.", ("palm_length", "palm_width", "finger_length", "finger_fan")),
    "feet": ("Foot and toes.", ("foot_length", "forefoot_width", "arch_height", "toe_length")),
}
_BATCH2_STATIC = frozenset({"bust_upper_fill", "bust_lower_fill", "abdomen_lower", "glute_projection", "glute_upper_fill"})
_BATCH4_ART_ONLY = frozenset({"finger_length", "finger_fan", "arch_height", "toe_length"})
_ART_ONLY = _BATCH2_STATIC | _BATCH4_ART_ONLY | {"elbow_contour", "knee_contour"}
_BASIC = frozenset(SIZE_FIELDS) | {"bust_volume", "glute_volume"}
_LAST = "_hs_p23_live_sliders"
_SIZE_ENUM = []
_LOOKUP_ENUM = []
_MODELS = {}
_LOCKED = set()
_QUEUE = {}
_TIMER_RUNNING = False
_PRESET_ITEMS = []
_MEASUREMENTS = {}
_GUIDE_PREFIX = "HS Body Lab | Measuring Guides"
_REST_MATRIX = "_hs_p22_rest_world"
_BOUND_CANONICAL = "_hs_p22_canonical"
_GUIDE_MARKER = "_hs_p22_measurement_only"


def core_root(scene):
    cfg = scene.hs_body_lab.core_path
    options = [
        Path(bpy.path.abspath(cfg)).resolve() if cfg else None,
        Path(bpy.path.abspath("//Human_Studio_Core")).resolve() if bpy.data.filepath else None,
        Path(bpy.path.abspath("//")).resolve() if bpy.data.filepath else None,
        Path(__file__).resolve().parents[2],
    ]
    for root in options:
        if root and (root / "canonical" / "manifest.json").is_file():
            return root
    raise ValueError("Could not close temporary folder: %s canonical/manifest.json of Human_Studio_Core。")


def _runtime(scene):
    root = core_root(scene)
    key = str(root)
    if key not in _MODELS:
        if key not in sys.path:
            sys.path.insert(0, key)
        from deformation.engine import load
        model = load(root)
        manifest = json.loads((root / "canonical" / "manifest.json").read_text(encoding="utf8"))
        payload = np.load(root / "canonical" / "body.npz", allow_pickle=False)
        body = {name: payload[name] for name in payload.files}
        payload.close()
        payload = np.load(root / "canonical" / "nails.npz", allow_pickle=False)
        nails = {
            str(name): tuple(payload[str(name) + "_" + tag] for tag in ("tri", "bary", "rest"))
            for name in payload["names"]
        }
        payload.close()
        uv = np.asarray(body["uv"]).reshape(-1, 2)
        flat = np.asarray(body["flat"]).reshape(-1)
        counts = np.asarray(body["counts"]).reshape(-1)
        ident = hashlib.sha256(
            np.ascontiguousarray(model.base, dtype="<f4").tobytes()
            + np.ascontiguousarray(flat, dtype="<i4").tobytes()
            + np.ascontiguousarray(counts, dtype="<i4").tobytes()
            + np.ascontiguousarray(uv, dtype="<f4").tobytes()
        ).hexdigest()
        _MODELS[key] = model, manifest, body, nails, ident
    return _MODELS[key]


def _active_ids(scene):
    return tuple(_runtime(scene)[0].params)


def _names(k, registry):
    entry = registry.get(k, {})
    zh, en = PARAM_NAMES.get(k, (k, k.replace("_", " ").title()))
    return entry.get("zh", zh), entry.get("en", en)


def _is_side(row):
    return bool(row.get("parent") and str(row.get("side", "")).upper() in {"L", "R"})


def _side_ids(registry):
    return tuple(k for k, row in registry.items() if _is_side(row))


def _has_side(p, registry):
    return any(float(p.get(k, 0.)) != 0. for k in _side_ids(registry))


def _guard_mode(locked, p, registry):
    if locked and _has_side(p, registry):
        raise ValueError("Left-left offset is still not zero. Clear the left-right offset first and lock it back.。")


def _sync_dynamic(scene, registry):
    rows = scene.hs_body_lab.dynamic_sliders
    for key in registry:
        if key not in PARAM_NAMES and rows.get(key) is None:
            rows.add().name = key


def _control(q, key):
    if key in PARAM_NAMES:
        return q, key
    row = q.dynamic_sliders.get(key)
    return (row, "coefficient") if row is not None else (None, "coefficient")


def _write_control(q, key, value):
    row, field = _control(q, key)
    if row is not None:
        setattr(row, field, value)


def slider_values(scene):
    q = scene.hs_body_lab
    try:
        keys = _active_ids(scene)
    except (ValueError, RuntimeError, KeyError, ImportError, OSError):
        keys = _BASIC
    out = {}
    for key in keys:
        row, field = _control(q, key)
        out[key] = float(getattr(row, field)) if row is not None else 0.
    return out


def _groups(registry):
    groups = {k: (v[0], list(v[1])) for k,v in _GROUPS.items()}
    known = {m for _, ids in groups.values() for m in ids}
    aliases = {"Hands":"hands", "The hands and the fingers.":"hands", "Feet":"feet", "Foot and toes.":"feet",
               "Arms":"arms_local", "Upper limbs":"arms_local", "Lower limbs":"legs_local", "Neck and shoulders":"neck",
               "Rib cage":"thorax", "Pelvis":"pelvis", "Waist and abdomen":"waist_zone"}
    for key, row in registry.items():
        if key in known or _is_side(row):
            continue
        title = row.get("group") or "Independent local form"
        gid = aliases.get(title, "dynamic:"+title)
        if gid not in groups:
            groups[gid] = (title, [])
        groups[gid][1].append(key)
    return groups


def _metric(scene, key):
    r = _runtime(scene)[0].params.get(key, {})
    if _is_side(r) or r.get("paired") or key in _ART_ONLY or key == "shoulder_slope" or r.get("unit") in {"rad", "deg", "normalized", "ratio"}:
        return None
    return r.get("metric")


def _param_matches(key, desc, query):
    if not query.strip():
        return True
    zh, en = PARAM_NAMES.get(key, (key, key.replace("_", " ")))
    synonyms = {"neck_width": "neck width", "neck_depth": "Deep neck, deep neck.", "shoulder_slope": "Shoulder slope, shoulder slope."}
    synonyms.update({"bust_upper_fill": "Up to the chest, up to the top.", "bust_lower_fill": "Lower chest, lower chest.",
                     "waist_width": "Width of the waist", "abdomen_lower": "♪ Quick, low tummy ♪",
                     "glute_projection": "Ass projection, ass ass, hip ass concussion.", "glute_upper_fill": "Up ass, up ass.",
                     "upper_arm_length": "The upper arm, the upper limb, the hip. upper-arm", "forearm_length": "Long forearms, long forearms, upper limbs. fore arm",
                     "thigh_length": "Legs, legs, parts, legs.", "calf_length": "Long legs, legs, legs.",
                     "elbow_contour": "Elbows. Elbows. elbow shape", "knee_contour": "Knees, knee shape, knee joints. knee shape",
                     "palm_length": "The length of the palm, the palm, the palm.", "palm_width": "Handy wide, handy, handy wide.",
                     "finger_length": "Long fingers, long fingers.", "finger_fan": "Finger split, finger fanning, finger stitches. finger spread",
                     "foot_length": "Long feet, foot ministers, foot ministers.", "forefoot_width": "The front palms are wide, the front palms wide, the tiaras wide. ball width",
                     "arch_height": "The bow. The bow. instep", "toe_length": "Long toes. Long toes."})
    aliases = [key, key.replace("_", " "), zh, en, synonyms.get(key, "")]
    if _is_side(desc):
        aliases.extend(("Left, left. left L" if desc["side"].upper()=="L" else "Right, right. right R").split())
        aliases.append(desc["parent"].replace("_", " "))
    aliases.extend(str(desc.get(k, "")) for k in ("zh", "en", "description", "definition", "region", "regions", "category"))
    text = " ".join(aliases).casefold()
    return all(word in text for word in query.casefold().split())


def _param_details(scene, key, p=None):
    m = _runtime(scene)[0]
    p = slider_values(scene) if p is None else p
    e = m.params[key]
    ranges = getattr(m, "range_for", None)
    warn = getattr(m, "parameter_warnings", None)
    if ranges:
        r = ranges(key, p)
    else:
        rr = [e.get("minimum", -1.0), e.get("maximum", 1.0)]
        r = {"hard": rr, "soft": rr, "conditional": rr}
    e = dict(e)
    if ranges:
        from deformation import engine as loaded_engine
        e["conditional_pairs"] = [(b if a == key else a, cap)
                                  for a, b, cap in getattr(loaded_engine, "PAIRS", ())
                                  if key in (a, b)]
    # Batch 5 relations are linear bounds in paired values and offsets.
    equations={}
    for coeff, _a, bound in getattr(m,"rules_by_key",{}).get(key,()):
        labels=tuple(sorted(j for j in coeff if j != key))
        if labels:
            equations.setdefault(labels,bound)
    e["related_rule_groups"]=list(equations)
    return e, r, list(warn(p)) if warn else []


def _vertices(mesh):
    a = np.empty(len(mesh.vertices) * 3, dtype=np.float32)
    mesh.vertices.foreach_get("co", a)
    return a.reshape(-1, 3)


def _loop_vertices(mesh):
    a = np.empty(len(mesh.loops), dtype=np.int32)
    mesh.loops.foreach_get("vertex_index", a)
    return a


def _loop_sizes(mesh):
    a = np.empty(len(mesh.polygons), dtype=np.int32)
    mesh.polygons.foreach_get("loop_total", a)
    return a


def _uv(mesh):
    if mesh.uv_layers.active is None:
        raise ValueError("Master missing activity UV。")
    a = np.empty(len(mesh.loops) * 2, dtype=np.float32)
    mesh.uv_layers.active.data.foreach_get("uv", a)
    return a.reshape(-1, 2)


def _matrix(obj):
    return np.array(obj.matrix_world, dtype=np.float64)


def _world_to_local(a, obj):
    mat = _matrix(obj)
    if np.array_equal(mat, np.eye(4)):
        return np.ascontiguousarray(a, dtype=np.float32)
    b = np.linalg.inv(mat)
    return np.ascontiguousarray(a @ b[:3, :3].T + b[:3, 3], dtype=np.float32)


def _check_body(body, canonical, base, ident):
    if body is None or body.type != "MESH":
        raise ValueError("There’s no match in the scene. v14 Body。")
    mesh = body.data
    if mesh.shape_keys:
        raise ValueError("The active body is covered. Shape Keys。Please use independence. P2.2 Work Master。")
    if len(mesh.vertices) != len(base):
        raise ValueError("vertex number different, not written to any coordinates。")
    if not np.array_equal(_loop_vertices(mesh), canonical["flat"].reshape(-1)):
        raise ValueError("Unspecified face connection or vertex sequence, not written to any coordinates。")
    if not np.array_equal(_loop_sizes(mesh), canonical["counts"].reshape(-1)):
        raise ValueError("The face connection was not matched and no coordinates were written。")
    if not np.array_equal(_uv(mesh), canonical["uv"].reshape(-1, 2)):
        raise ValueError("Activities UV Unlike the master, no coordinates are written。")
    tag = body.get(_BOUND_CANONICAL)
    if tag and tag != ident:
        raise ValueError("The object has been bound to different versions of master。")
    if not tag:
        exact = np.array_equal(_vertices(mesh), _world_to_local(base, body))
        if not exact:
            raise ValueError("When you are bound for the first time, the body coordinates are not the same as the master. Please start with the original P2.2 Reopen Project。")


def _apply_geometry(scene, values):
    model, manifest, canonical, nails, ident = _runtime(scene)
    body = scene.objects.get(manifest["body_name"])
    _check_body(body, canonical, model.base, ident)
    v, head_dz = model.deform(values)
    v = np.asarray(v, dtype=np.float32)
    if v.shape != model.base.shape or not np.isfinite(v).all() or not np.isfinite(head_dz):
        raise ValueError("Geometrically invalid for the retrofit engine, not written to any coordinates。")
    if scene.hs_body_lab.live_quality:
        from validation.quality import check
        diag = check(model.base, v, model.tri, model.body_rim, model.head_rim, head_dz, strict=False)
        flags = diag.get("failures", [])
        scene.hs_body_lab.live_quality_status = ("Check the alarm.：" + "、".join(flags)) if flags else "Surge: no flipping, stretching or suture abnormal; no self-recovered"
    delta = v.astype(np.float64) - model.base.astype(np.float64)
    head_updates = []
    for name in manifest["head_objects"]:
        ob = scene.objects.get(name)
        if ob is None:
            raise ValueError(f"Missing frozen head component：{name}")
        if ob.parent:
            raise ValueError(f"Head component produces a parent, not directly applying the world coordinates：{name}")
        stored = ob.get(_REST_MATRIX)
        if stored is None:
            m = _matrix(ob)
        else:
            m = np.array(stored, dtype=np.float64).reshape(4, 4)
        target = m.copy()
        target[2, 3] += float(head_dz)
        head_updates.append((ob, m, target))
    nail_updates = []
    for name, (tri, bary, rest) in nails.items():
        obj = scene.objects.get(name)
        if obj is None or obj.type != "MESH" or len(obj.data.vertices) != len(rest):
            raise ValueError(f"Lack of toenails or fingernail components, or non-conformity：{name}")
        if obj.data.shape_keys:
            raise ValueError(f"The film is contained. Shape Keys，No coordinates written：{name}")
        w = rest + np.sum(delta[tri] * bary[..., None], axis=1)
        nail_updates.append((obj, _world_to_local(w, obj)))
    new_body = _world_to_local(v, body)
    # Prepare all transforms and test all indices before the first Blender write.
    if body.data.users > 1:
        body.data = body.data.copy()
    body.data.vertices.foreach_set("co", new_body.ravel())
    body.data.update()
    for obj, verts in nail_updates:
        if obj.data.users > 1:
            obj.data = obj.data.copy()
        obj.data.vertices.foreach_set("co", verts.ravel())
        obj.data.update()
    for ob, rest, target in head_updates:
        if _REST_MATRIX not in ob:
            ob[_REST_MATRIX] = rest.ravel().tolist()
        if manifest.get("v2_binding_status"):
            ob.location = Vector(target[:3, 3].tolist())  # V2 rigid translation; no rotation decomposition
        else:
            ob.matrix_world = Matrix(target.tolist())
    if manifest.get("v2_binding_status"):
        from . import neck_normal_sync
        normals = neck_normal_sync.synchronize(scene, core_root(scene))
        scene["_hs_v2_neck_max_normal_error_deg"] = max(x["max_deg"] for x in normals.values())
    body[_BOUND_CANONICAL] = ident
    return v, float(head_dz)


def _guides(scene, paths, measurements):
    recent = scene.collection.children.get(_GUIDE_PREFIX)
    if recent is None:
        recent = bpy.data.collections.new(_GUIDE_PREFIX)
        recent[_GUIDE_MARKER] = True
        scene.collection.children.link(recent)
    elif not recent.get(_GUIDE_MARKER):
        raise ValueError("Renames for the measurement support collection and existing users, not covered。")
    for ob in list(recent.objects):
        if ob.get(_GUIDE_MARKER):
            data = ob.data
            bpy.data.objects.remove(ob, do_unlink=True)
            if data.users == 0:
                bpy.data.curves.remove(data)
    recent.hide_render = True
    recent.hide_viewport = not scene.hs_body_lab.show_guides
    for name, contour in paths.items():
        c = np.asarray(contour, dtype=float)
        if c.ndim != 2 or c.shape[1] != 3 or len(c) < 2 or not np.isfinite(c).all():
            continue
        curve = bpy.data.curves.new("HS Measure / " + name, "CURVE")
        curve.dimensions = "3D"
        curve.bevel_depth = 0.0007
        curve.bevel_resolution = 1
        curve.resolution_u = 1
        spl = curve.splines.new("POLY")
        spl.points.add(len(c) - 1)
        spl.points.foreach_set("co", np.c_[c, np.ones(len(c))].ravel())
        ob = bpy.data.objects.new("HS Measure / " + name, curve)
        recent.objects.link(ob)
        ob.hide_render = True
        ob.hide_select = True
        ob.show_in_front = True
        ob.color = (0.10, 0.75, 0.90, 1.0)
        ob[_GUIDE_MARKER] = True
        if name in measurements:
            ob["centimeters"] = float(measurements[name]) * 100.0


def refresh_measurements(scene, guides=None):
    model, _, _, _, _ = _runtime(scene)
    values = slider_values(scene)
    requested = scene.hs_body_lab.show_guides if guides is None else guides
    if requested:
        m, p = model.measure(values, paths=True)
        _guides(scene, p, m)
    else:
        m = model.measure(values)
        recent = scene.collection.children.get(_GUIDE_PREFIX)
        if recent is not None and recent.get(_GUIDE_MARKER):
            recent.hide_viewport = True
    _MEASUREMENTS[scene.as_pointer()] = m
    return m


def _tick():
    global _TIMER_RUNNING
    pending = dict(_QUEUE)
    _QUEUE.clear()
    _TIMER_RUNNING = False
    for name in pending.values():
        scene = bpy.data.scenes.get(name)
        if scene and hasattr(scene, "hs_body_lab"):
            try:
                refresh_measurements(scene)
            except (ValueError, RuntimeError, KeyError) as error:
                scene.hs_body_lab.status = str(error)
    if bpy.context.window_manager:
        for window in bpy.context.window_manager.windows:
            if window.screen:
                for area in window.screen.areas:
                    if area.type == "VIEW_3D":
                        area.tag_redraw()
    return None


def _queue(scene):
    global _TIMER_RUNNING
    _QUEUE[scene.as_pointer()] = scene.name
    if bpy.app.background:
        _QUEUE.clear()
        return
    if not _TIMER_RUNNING:
        bpy.app.timers.register(_tick, first_interval=0.13)
        _TIMER_RUNNING = True


def set_params(scene, values, *, measure=False, symmetry_locked=None):
    """Public bridge entrypoint used by the render harness and the panel."""
    model, _, _, _, _ = _runtime(scene)
    ids = _active_ids(scene)
    unknown = set(values) - set(ids)
    if unknown:
        raise ValueError(f"Unknown parameter：{', '.join(sorted(unknown))}")
    q = {name: float(np.float32(values.get(name, 0.0))) for name in ids}
    if not np.isfinite(list(q.values())).all() or any(abs(v) > 1 for v in q.values()):
        raise ValueError("Parameters for Normalization must be [-1, 1] Internal。")
    state = scene.hs_body_lab
    target_lock = state.symmetry_locked if symmetry_locked is None else bool(symmetry_locked)
    _guard_mode(target_lock, q, model.params)
    ptr = scene.as_pointer()
    _LOCKED.add(ptr)
    try:
        _sync_dynamic(scene, model.params)
        result = _apply_geometry(scene, q)
        for key, value in q.items():
            _write_control(state, key, value)
        state.symmetry_locked = target_lock
        scene[_LAST] = q
        scene.hs_body_lab.status = "Applyd, from v14 master;unfreezed project。"
    finally:
        _LOCKED.discard(ptr)
    if measure:
        refresh_measurements(scene)
    else:
        _queue(scene)
    return result


def _slider_update(self, context):
    if context is None or context.scene is None:
        return
    scene = context.scene
    ptr = scene.as_pointer()
    if ptr in _LOCKED:
        return
    p = slider_values(scene)
    last = scene.get(_LAST, {})
    state = scene.hs_body_lab
    try:
        _guard_mode(state.symmetry_locked, p, _runtime(scene)[0].params)
        _apply_geometry(scene, p)
        scene[_LAST] = p
        state.status = "applied; size reading updates。"
        _queue(scene)
    except (ValueError, RuntimeError, KeyError, ImportError, OSError) as error:
        _LOCKED.add(ptr)
        try:
            for name in p:
                _write_control(state, name, float(last.get(name, 0.0)))
        finally:
            _LOCKED.discard(ptr)
        state.status = "Not applied, previous active status restored：" + str(error)


def _size_select(self, context):
    scene = context.scene
    out = _MEASUREMENTS.get(scene.as_pointer(), {})
    key = self.size_param
    value = out.get(_metric(scene, key)) if key and out else None
    if value is not None and np.isfinite(value):
        self.target_cm = float(value) * 100.0


def _mode_update(self, context):
    if context is None or context.scene is None:
        return
    scene = context.scene
    ptr = scene.as_pointer()
    if ptr in _LOCKED:
        return
    try:
        registry = _runtime(scene)[0].params
        _guard_mode(self.symmetry_locked, slider_values(scene), registry)
        _LOCKED.add(ptr)
        try:
            _sync_dynamic(scene, registry)
        finally:
            _LOCKED.discard(ptr)
        self.status = "Symmetry locked。" if self.symmetry_locked else "Left/ left unlocked; current form maintained, slider offsets relative double base value。"
    except (ValueError, RuntimeError, KeyError, ImportError, OSError) as error:
        # Lock-on is refused, not a destructive conversion or average.
        _LOCKED.add(ptr)
        try:
            self.symmetry_locked = not self.symmetry_locked
        finally:
            _LOCKED.discard(ptr)
        self.status = str(error)


def _size_options(self, context):
    global _SIZE_ENUM
    if context is None:
        return _SIZE_ENUM
    try:
        registry = _runtime(context.scene)[0].params
        _SIZE_ENUM = [(k, *_names(k,registry), i) for i,k in enumerate(registry)
                      if _metric(context.scene,k)]
    except (ValueError, RuntimeError, KeyError, ImportError, OSError):
        _SIZE_ENUM = [(k,zh,en,i) for i,(k,(zh,en)) in enumerate(PARAM_NAMES.items()) if k in SIZE_FIELDS]
    return _SIZE_ENUM


def _focus_options(self, context):
    global _LOOKUP_ENUM
    if context is None:
        return _LOOKUP_ENUM
    try:
        registry = _runtime(context.scene)[0].params
        locked = context.scene.hs_body_lab.symmetry_locked
        _LOOKUP_ENUM = [(k,*_names(k,registry), i) for i,k in enumerate(registry) if not (locked and _is_side(registry[k]))]
    except (ValueError, RuntimeError, KeyError, ImportError, OSError):
        _LOOKUP_ENUM = [(k,zh,en,i) for i,(k,(zh,en)) in enumerate(PARAM_NAMES.items())]
    return _LOOKUP_ENUM


class HSLiveParameter(PropertyGroup):
    coefficient: FloatProperty(name="Form Value", min=-1., max=1., default=0., update=_slider_update)


class HSBodyLabState(PropertyGroup):
    core_path: StringProperty(name="Core Data Directory", subtype="DIR_PATH", default="")
    size_param: EnumProperty(
        name="Target value parameters",
        items=_size_options,
        update=_size_select,
    )
    filter_text: StringProperty(name="Search Parameters", default="")
    advanced: BoolProperty(name="Show advanced local parameters", default=False)
    dependencies: BoolProperty(name="Scope, dependency and conflict", default=False)
    detail_key: EnumProperty(name="Check Parameters", items=_focus_options)
    symmetry_locked: BoolProperty(name="Lock the double symmetry", default=True, update=_mode_update)
    dynamic_sliders: CollectionProperty(type=HSLiveParameter)
    target_cm: FloatProperty(name="Target size (cm)", default=170.0, min=1., max=300., precision=2)
    show_guides: BoolProperty(name="Show measurement paths", default=False)
    live_quality: BoolProperty(name="Real-time Grid Suffix", default=False)
    live_quality_status: StringProperty(default="Resize the argument and refresh the fast check。",options={"SKIP_SAVE"})
    show_all_metrics: BoolProperty(name="Show all dimensions", default=False)
    preset_name: StringProperty(name="Preset Name", default="Body Lab 01")
    random_seed: IntProperty(name="Random Feeds", default=42, min=0, max=2147483647)
    status: StringProperty(default="Click Connection / Refresh Master。", options={"SKIP_SAVE"})


for _id, (_zh, _en) in PARAM_NAMES.items():
    HSBodyLabState.__annotations__[_id] = FloatProperty(name=_zh, description=_en, min=-1., max=1., default=0., update=_slider_update)


def _run(op, f):
    try:
        return f() or {"FINISHED"}
    except (ValueError, RuntimeError, KeyError, ImportError, OSError) as err:
        op.report({"ERROR"}, str(err))
        if getattr(bpy.context, "scene", None):
            bpy.context.scene.hs_body_lab.status = str(err)
        return {"CANCELLED"}


class HSBLRefresh(Operator):
    bl_idname = "hs_body_lab.refresh"
    bl_label = "Connect / Refresh Measurements"

    def execute(self, ctx):
        def job():
            set_params(ctx.scene, slider_values(ctx.scene), measure=True)
            _size_select(ctx.scene.hs_body_lab, ctx)
        return _run(self, job)


class HSBLReset(Operator):
    bl_idname = "hs_body_lab.reset"
    bl_label = "Reset"
    key: StringProperty(default="")

    def execute(self, ctx):
        def job():
            p = slider_values(ctx.scene)
            registry = _runtime(ctx.scene)[0].params
            groups = _groups(registry)
            if self.key == "__clear_side_offsets__":
                for name in _side_ids(registry):
                    p[name] = 0.
            elif self.key in p:
                p[self.key] = 0.
            elif self.key in groups:
                members = set(groups[self.key][1])
                for name, row in registry.items():
                    if name in members or row.get("parent") in members:
                        p[name] = 0.
            elif not self.key:
                p = {}
            else:
                raise ValueError("No such enabled arguments or partitions。")
            set_params(ctx.scene, p, measure=True)
        return _run(self, job)


class HSBLSolve(Operator):
    bl_idname = "hs_body_lab.solve"
    bl_label = "So solve the measurement dimensions"

    def execute(self, ctx):
        def job():
            scene = ctx.scene
            q = scene.hs_body_lab
            model, _, _, _, _ = _runtime(scene)
            param = q.size_param
            metric = _metric(scene, param)
            if not metric:
                raise ValueError("This parameter does not enable actual size solver。")
            sliders, actual = model.solve({param: q.target_cm / 100.0}, initial=slider_values(scene))
            set_params(scene, sliders, measure=True)
            achieved = actual.get(metric, actual.get(param))
            if achieved is None:
                achieved = _MEASUREMENTS[scene.as_pointer()][metric]
            q.status = f"{_names(param,model.params)[0]}：Objective {q.target_cm:.2f} cm；Actual {float(achieved)*100:.2f} cm"
        return _run(self, job)


def _preset_file(scene):
    if not bpy.data.filepath:
        raise ValueError("Save it first. Blender Project, save local presets。")
    name = scene.hs_body_lab.preset_name.strip()
    if not name or len(name) > 64 or name in {".", ".."} or re.search(r'[\\/:*?"<>|\x00-\x1f]', name):
        raise ValueError("Presets as empty, excessive or path characters。")
    return Path(bpy.path.abspath("//BodyLab_Presets")) / (name + ".json")


def _preset_payload(scene):
    model, _, _, _, ident = _runtime(scene)
    p = slider_values(scene)
    return {"schema": "human-studio-body-lab-v1", "canonical_id": ident,
            "sliders": p, "symmetry_locked": bool(scene.hs_body_lab.symmetry_locked),
            "measured_si": model.measure(p)}


def _apply_preset(scene, sliders, mode=None):
    registry = _runtime(scene)[0].params
    if mode is not None and not isinstance(mode, bool):
        raise ValueError("Preset symmetry patterns must be real or false。")
    locked = not _has_side(sliders, registry) if mode is None else mode
    return set_params(scene, sliders, measure=True, symmetry_locked=locked)


class HSBLSavePreset(Operator):
    bl_idname = "hs_body_lab.save_preset"
    bl_label = "Save Presets"

    def execute(self, ctx):
        def job():
            p = _preset_file(ctx.scene)
            if p.exists():
                raise ValueError("The same name is preset. Please change the name to avoid overriding。")
            data = _preset_payload(ctx.scene)
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf8")
            ctx.scene.hs_body_lab.status = f"Saved Presets：{p.stem}"
        return _run(self, job)


class HSBLLoadPreset(Operator):
    bl_idname = "hs_body_lab.load_preset"
    bl_label = "Loading Presets for Same Name"

    def execute(self, ctx):
        def job():
            p = _preset_file(ctx.scene)
            r = json.loads(p.read_text(encoding="utf8"))
            if r.get("schema") != "human-studio-body-lab-v1" or r.get("canonical_id") != _runtime(ctx.scene)[-1]:
                raise ValueError("Different preset or master fingerprints。")
            _apply_preset(ctx.scene, r["sliders"], r.get("symmetry_locked"))
            ctx.scene.hs_body_lab.status = f"Loaded preset：{p.stem}"
        return _run(self, job)


def _builtin_items(self, ctx):
    global _PRESET_ITEMS
    try:
        file = core_root(ctx.scene) / "presets" / "Body_Presets.json"
        data = json.loads(file.read_text(encoding="utf8"))
        if "presets" in data and isinstance(data["presets"], dict):
            data = data["presets"]
        _PRESET_ITEMS = [(k, k, "") for k, v in data.items() if isinstance(v, dict)]
    except (OSError, ValueError, AttributeError):
        _PRESET_ITEMS = []
    return _PRESET_ITEMS


class HSBLBuiltin(Operator):
    bl_idname = "hs_body_lab.builtin"
    bl_label = "Loading Internal Group"
    preset: EnumProperty(name="Group", items=_builtin_items)
    bl_property = "preset"

    def invoke(self, ctx, event):
        ctx.window_manager.invoke_search_popup(self)
        return {"RUNNING_MODAL"}

    def execute(self, ctx):
        def job():
            n = json.loads((core_root(ctx.scene) / "presets" / "Body_Presets.json").read_text(encoding="utf8"))
            if "presets" in n and isinstance(n["presets"], dict):
                n = n["presets"]
            p = n[self.preset]
            _apply_preset(ctx.scene, p.get("sliders", p), p.get("symmetry_locked") if "sliders" in p else None)
        return _run(self, job)


class HSBLRandom(Operator):
    bl_idname = "hs_body_lab.random"
    bl_label = "Generate random shapes"

    def execute(self, ctx):
        def job():
            scene = ctx.scene
            q = scene.hs_body_lab
            gen = random.Random(q.random_seed)
            model, _, _, _, _ = _runtime(scene)
            from validation.quality import check
            keep = slider_values(scene)
            for _ in range(9):
                p = {k: (keep.get(k,0.) if _is_side(row) else gen.uniform(-.42,.42)) for k,row in model.params.items()}
                try:
                    v, dz = model.deform(p)
                except ValueError:
                    continue
                report = check(model.base, v, model.tri, model.body_rim, model.head_rim, dz, strict=False)
                if report.get("pass", report.get("passed", report.get("ok", False))):
                    set_params(scene, p, measure=True)
                    q.status = f"Random torrents applied {q.random_seed}，Through rapid static checks。"
                    return
            raise ValueError("The random torrent did not find a quickly tested body. The scene was not changed。")
        return _run(self, job)


class HSBLValidate(Operator):
    bl_idname = "hs_body_lab.validate"
    bl_label = "Grid quality testing"

    def execute(self, ctx):
        def job():
            scene = ctx.scene
            model, manifest, canonical, _, ident = _runtime(scene)
            from validation.quality import check
            obj = scene.objects.get(manifest["body_name"])
            _check_body(obj, canonical, model.base, ident)
            _, dz = model.deform(slider_values(scene))
            v = _vertices(obj.data)
            M = _matrix(obj)
            world = v @ M[:3, :3].T + M[:3, 3]
            report = check(model.base, world, model.tri, model.body_rim, model.head_rim, dz, strict=True)
            report["scene_index_count_and_uv_match"] = True
            t = bpy.data.texts.get("BodyLab_Quality.json") or bpy.data.texts.new("BodyLab_Quality.json")
            t.clear()
            t.write(json.dumps(report, ensure_ascii=False, indent=2))
            ok = report.get("pass", report.get("passed", report.get("ok", False)))
            scene.hs_body_lab.status = ("Pass" if ok else "Unapproved items") + "；For more details, see text BodyLab_Quality.json"
        return _run(self, job)


class HSBLExport(Operator):
    bl_idname = "hs_body_lab.export"
    bl_label = "Export Parameters JSON"
    filepath: StringProperty(subtype="FILE_PATH")

    def invoke(self, ctx, event):
        if not self.filepath:
            self.filepath = bpy.path.abspath("//BodyLab_Parameters.json")
        ctx.window_manager.fileselect_add(self)
        return {"RUNNING_MODAL"}

    def execute(self, ctx):
        def job():
            p = Path(bpy.path.ensure_ext(bpy.path.abspath(self.filepath), ".json"))
            data = _preset_payload(ctx.scene)
            p.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf8")
            ctx.scene.hs_body_lab.status = f"Exported：{p.name}"
        return _run(self, job)


class HSVIEW3D_PT_BodyLab(Panel):
    bl_label = "Body Lab"
    bl_idname = "HSVIEW3D_PT_body_lab"
    bl_space_type = "VIEW_3D"
    bl_region_type = "UI"
    bl_category = "Human Studio"

    def draw(self, ctx):
        q = ctx.scene.hs_body_lab
        layout = self.layout
        layout.operator("hs_body_lab.refresh", icon="FILE_REFRESH")
        if q.core_path or ctx.scene.as_pointer() not in _MEASUREMENTS:
            layout.prop(q, "core_path")
        filters = layout.box()
        filters.prop(q, "filter_text", icon="VIEWZOOM")
        filters.prop(q, "advanced")
        try:
            model = _runtime(ctx.scene)[0]
            registry = model.params
        except (ValueError, RuntimeError, KeyError, ImportError, OSError):
            registry = {}
        lock_row = filters.row()
        lock_row.enabled = bool(_side_ids(registry))
        lock_row.prop(q, "symmetry_locked")
        if not q.symmetry_locked and _side_ids(registry):
            values = slider_values(ctx.scene)
            side_row = filters.row()
            side_row.enabled = _has_side(values,registry)
            side_row.operator("hs_body_lab.reset", text="Clear Left and Left Offset", icon="LOOP_BACK").key = "__clear_side_offsets__"
            filters.label(text="Left- and Right-Perfect Value = Double base value + Left-left Offset")
        shown = 0
        for group_id, (title, members) in _groups(registry).items():
            by_parent = {k:[child for child in _side_ids(registry) if registry[child].get("parent")==k] for k in members}
            visible = [k for k in sorted(members, key=lambda k: registry.get(k, {}).get("level", 1)) if k in registry
                       and (q.advanced or not registry[k].get("advanced", k not in _BASIC) or q.filter_text.strip())
                       and (_param_matches(k, registry[k], q.filter_text) or
                            (not q.symmetry_locked and any(_param_matches(side,registry[side],q.filter_text) for side in by_parent[k])))]
            if not visible:
                continue
            shown += len(visible)
            box = layout.box()
            header = box.row(align=True)
            header.label(text=title)
            header.operator("hs_body_lab.reset", text="Reset this sector", icon="LOOP_BACK").key = group_id
            for key in visible:
                owner, field = _control(q,key)
                row = box.row(align=True)
                zh,_ = _names(key,registry)
                if owner is None:
                    row.label(text=zh+"（Connect / Refresh to Initialise）")
                    continue
                row.prop(owner,field,slider=True,text=zh+(" · Double base value" if registry[key].get("paired") and not q.symmetry_locked else ""))
                if q.advanced:
                    row.label(text=f"L{registry[key].get('level', 1)}")
                row.operator("hs_body_lab.reset",text="",icon="LOOP_BACK").key=key
                if q.symmetry_locked:
                    continue
                for child in sorted(by_parent[key], key=lambda c:registry[c]["side"]):
                    if q.filter_text.strip() and not (_param_matches(key,registry[key],q.filter_text) or _param_matches(child,registry[child],q.filter_text)):
                        continue
                    side_owner, side_field = _control(q,child)
                    if side_owner is None:
                        continue
                    line=box.row(align=True)
                    side_zh="Left" if registry[child]["side"]=="L" else "Right"
                    line.prop(side_owner,side_field,slider=True,text=side_zh+"Offset")
                    line.label(text=f"It works. {getattr(owner,field)+getattr(side_owner,side_field):+.2f}")
                    line.operator("hs_body_lab.reset",text="",icon="LOOP_BACK").key=child
        if not shown:
            layout.label(text="No Match Parameters" if registry else "Please view the parameters after connecting to the core。")
        layout.prop(q, "dependencies")
        if q.dependencies and registry:
            box = layout.box()
            box.prop(q, "detail_key")
            if q.detail_key in _ART_ONLY or _is_side(registry.get(q.detail_key,{})) or registry.get(q.detail_key,{}).get("paired"):
                box.label(text="Static morphological integration; cmrcing is not supported。")
            if q.detail_key in registry:
                try:
                    desc, limits, warnings = _param_details(ctx.scene, q.detail_key)
                    for kind, title in (("soft", "Recommendations"), ("hard", "Hard Range"), ("conditional", "Current Available")):
                        vals = limits.get(kind)
                        if vals and len(vals) == 2:
                            box.label(text=f"{title}：{vals[0]:+.2f} to {vals[1]:+.2f}")
                    dep = next((desc[k] for k in ("dependencies", "depends_on", "coupled_with", "affects", "interactions", "coupling", "coupling_policy") if desc.get(k)), None)
                    pairs = desc.get("conditional_pairs", ())
                    if pairs:
                        for other, cap in pairs:
                            other_zh = _names(other,registry)[0]
                            box.label(text=f"{other_zh}：Total, same ≤ {cap:.2f}")
                    relations = desc.get("related_rule_groups", ())
                    if relations:
                        related = list(dict.fromkeys(j for group in relations for j in group))
                        for j in related[:8]:
                            box.label(text="Connect："+_names(j,registry)[0])
                        if len(related)>8:
                            box.label(text=f"And then there’s something else. {len(related)-8} Lines")
                    if dep:
                        dep_text = "、".join(_names(str(x),registry)[0] for x in dep) if isinstance(dep, (list, tuple)) else str(dep)
                        for start in range(0, len(dep_text), 24):
                            box.label(text=("Dependency：" if not start else "") + dep_text[start:start+24])
                    elif not pairs and not relations:
                        box.label(text="No declared dependency。")
                    for warning in warnings:
                        warning = str(warning)
                        for start in range(0, len(warning), 24):
                            box.label(text=warning[start:start+24], icon="ERROR" if not start else "NONE")
                    if not warnings:
                        box.label(text="No conflicts known to the current group。")
                except (ValueError, RuntimeError, KeyError, ImportError, OSError) as error:
                    box.label(text=str(error)[:48], icon="ERROR")
        layout.operator("hs_body_lab.reset", text="Reset All Parameters", icon="LOOP_BACK")
        box = layout.box()
        box.label(text="Enter actual body size")
        box.prop(q, "size_param", text="")
        row = box.row(align=True)
        row.prop(q, "target_cm")
        row.operator("hs_body_lab.solve", text="Solver")
        row = box.row()
        row.prop(q, "show_guides")
        row.operator("hs_body_lab.refresh", text="", icon="FILE_REFRESH")
        box.prop(q, "show_all_metrics")
        try:
            selected = METRICS if q.show_all_metrics else ("height", "shoulder_width", "chest_circ", "waist_circ", "waist_width", "hip_circ")
            current = _MEASUREMENTS.get(ctx.scene.as_pointer(), {})
            for key in selected:
                x = current.get(key)
                if x is not None and np.isfinite(x):
                    if key == "shoulder_slope":
                        size = f"{np.degrees(x):.2f}°"
                    elif key.endswith("_ratio"):
                        size = f"{x:.2f}" + (" Head." if key == "head_ratio" else "")
                    else:
                        size = f"{x*100:.2f} cm"
                    box.label(text=f"{METRICS[key]}：{size}")
        except TypeError:
            box.label(text="Reads are not available for now。")
        box = layout.box()
        box.prop(q, "preset_name")
        row = box.row(align=True)
        row.operator("hs_body_lab.save_preset", text="Save")
        row.operator("hs_body_lab.load_preset", text="Load")
        box.operator("hs_body_lab.builtin")
        row = box.row(align=True)
        row.prop(q, "random_seed")
        row.operator("hs_body_lab.random", text="Randomize")
        layout.prop(q,"live_quality")
        if q.live_quality:
            for i in range(0,len(q.live_quality_status),24):
                layout.label(text=q.live_quality_status[i:i+24])
        layout.operator("hs_body_lab.validate", text="Full Grid Check", icon="VIEWZOOM")
        layout.operator("hs_body_lab.export", icon="EXPORT")
        tissue = layout.box()
        tissue.label(text="Tissue Lab · Static soft-organization preview")
        if hasattr(ctx.scene, "hs_tissue_lab"):
            tissue.prop(ctx.scene.hs_tissue_lab, "runtime")
            row = tissue.row(align=True)
            row.operator("hs_tissue.visualize", text="Update heat map")
            row.operator("hs_tissue.clear", text="Clear")
        else:
            tissue.label(text="Enable Alone Tissue Lab Then you can update the heat map.。")
        for start in range(0, len(q.status), 25):
            layout.label(text=q.status[start:start + 25])


_CLASSES = (HSLiveParameter, HSBodyLabState, HSBLRefresh, HSBLReset, HSBLSolve, HSBLSavePreset, HSBLLoadPreset,
            HSBLBuiltin, HSBLRandom, HSBLValidate, HSBLExport, HSVIEW3D_PT_BodyLab)


def register():
    if hasattr(bpy.types.Scene, "hs_body_lab"):
        return
    for cls in _CLASSES:
        bpy.utils.register_class(cls)
    bpy.types.Scene.hs_body_lab = PointerProperty(type=HSBodyLabState)


def unregister():
    global _TIMER_RUNNING
    if bpy.app.timers.is_registered(_tick):
        bpy.app.timers.unregister(_tick)
    _TIMER_RUNNING = False
    _QUEUE.clear()
    _MODELS.clear()
    _MEASUREMENTS.clear()
    if hasattr(bpy.types.Scene, "hs_body_lab"):
        del bpy.types.Scene.hs_body_lab
    for cls in reversed(_CLASSES):
        if cls.is_registered:
            bpy.utils.unregister_class(cls)
