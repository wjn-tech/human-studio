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
    "height": ("身高", "Height"), "shoulder_width": ("肩宽", "Shoulder Width"),
    "rib_width": ("胸廓宽度", "Rib Width"), "rib_depth": ("胸廓厚度", "Rib Depth"),
    "bust_volume": ("胸部体积", "Bust Fullness · sculpted endpoints; review preview before approval"), "waist": ("腰围", "Waist"),
    "pelvis_width": ("骨盆宽度", "Pelvis Width"), "glute_volume": ("臀部体积", "Glute Volume"),
    "leg_length": ("腿长", "Leg Length"), "arm_length": ("臂长", "Arm Length"),
    "thigh_circ": ("大腿围", "Thigh Circ."), "calf_circ": ("小腿围", "Calf Circ."),
    "body_width": ("躯干整体宽度", "Overall Torso Width"), "body_depth": ("躯干整体厚度", "Overall Torso Depth"),
    "torso_length": ("躯干长度", "Torso Length"), "neck_length": ("颈长", "Neck Length"),
    "neck_width": ("颈部宽度", "Neck Width"), "neck_depth": ("颈部厚度", "Neck Depth"),
    "shoulder_slope": ("肩部倾斜", "Shoulder Slope"), "rib_length": ("胸廓长度", "Rib Length"),
    "pelvis_depth": ("骨盆厚度", "Pelvis Depth"),
    "bust_upper_fill": ("上胸丰满度", "Upper Bust Fill"), "bust_lower_fill": ("下胸丰满度", "Lower Bust Fill"),
    "waist_width": ("腰宽", "Waist Width"), "abdomen_lower": ("下腹形态", "Lower Abdomen"),
    "glute_projection": ("臀部前后突出度", "Glute Projection"), "glute_upper_fill": ("上臀丰满度", "Upper Glute Fill"),
    "upper_arm_length": ("上臂长度", "Upper Arm Length"), "forearm_length": ("前臂长度", "Forearm Length"),
    "thigh_length": ("大腿长度", "Thigh Length"), "calf_length": ("小腿长度", "Calf Length / Lower Leg Length"),
    "elbow_contour": ("肘部轮廓", "Elbow Contour"), "knee_contour": ("膝部轮廓", "Knee Contour"),
    "palm_length": ("手掌长度", "Palm Length"), "palm_width": ("手掌宽度", "Palm Width"),
    "finger_length": ("手指长度", "Finger Length"), "finger_fan": ("手指张开度", "Finger Fan"),
    "foot_length": ("足长", "Foot Length"), "forefoot_width": ("前脚掌宽度", "Forefoot Width"),
    "arch_height": ("足弓高度", "Arch Height"), "toe_length": ("脚趾长度", "Toe Length"),
}
METRICS = {
    "height": "身高", "head_ratio": "头身比", "armspan": "臂展",
    "shoulder_width": "肩宽", "chest_circ": "胸围", "underbust_circ": "下胸围",
    "waist_circ": "腰围", "waist_width": "腰宽", "hip_circ": "臀围", "pelvis_width": "骨盆宽度",
    "torso_length": "躯干长度", "arm_length": "臂长", "leg_length": "腿长",
    "upper_arm_length": "上臂长度", "forearm_length": "前臂长度",
    "thigh_length": "大腿长度", "calf_length": "小腿长度",
    "upper_arm_circ": "上臂围", "forearm_circ": "前臂围",
    "thigh_circ": "大腿围", "calf_circ": "小腿围", "neck_circ": "颈围",
    "hand_length": "手长", "foot_length": "足长", "foot_width": "足宽",
    "palm_length": "掌长", "palm_width": "掌宽", "forefoot_width": "前足宽度",
    "rib_width": "胸廓宽度", "rib_depth": "胸廓厚度",
    "body_width": "整体宽度", "body_depth": "整体厚度", "neck_length": "颈长",
    "neck_width": "颈宽", "neck_depth": "颈深", "rib_length": "胸廓长度",
    "pelvis_depth": "骨盆厚度", "shoulder_slope": "肩部斜度",
    "shoulder_waist_ratio": "肩宽 / 腰宽", "waist_hip_ratio": "腰臀比",
    "leg_height_ratio": "腿长 / 身高", "armspan_height_ratio": "臂展 / 身高",
    "torso_height_ratio": "躯干长 / 身高", "neck_width_depth_ratio": "颈宽 / 颈深",
    "rib_width_depth_ratio": "胸廓宽 / 深",
}
SIZE_FIELDS = {
    "height": "height", "shoulder_width": "shoulder_width",
    "rib_width": "rib_width", "rib_depth": "rib_depth",
    "waist": "waist_circ", "pelvis_width": "pelvis_width", "leg_length": "leg_length",
    "arm_length": "arm_length", "thigh_circ": "thigh_circ", "calf_circ": "calf_circ",
}
_GROUPS = {
    "overall": ("整体比例", ("height", "body_width", "body_depth", "torso_length", "leg_length", "arm_length")),
    "neck": ("颈肩", ("shoulder_width", "neck_length", "neck_width", "neck_depth", "shoulder_slope")),
    "thorax": ("胸廓", ("rib_width", "rib_depth", "rib_length")),
    "bust": ("胸部软组织", ("bust_volume", "bust_upper_fill", "bust_lower_fill")),
    "waist_zone": ("腰腹", ("waist", "waist_width", "abdomen_lower")),
    "pelvis": ("骨盆", ("pelvis_width", "pelvis_depth")),
    "glute": ("臀部软组织", ("glute_volume", "glute_projection", "glute_upper_fill")),
    "arms_local": ("上肢局部（分段与肘部）", ("upper_arm_length", "forearm_length", "elbow_contour")),
    "legs_local": ("下肢局部（分段与膝部）", ("thigh_length", "calf_length", "knee_contour")),
    "legs": ("下肢围度", ("thigh_circ", "calf_circ")),
    "hands": ("手部与手指", ("palm_length", "palm_width", "finger_length", "finger_fan")),
    "feet": ("足部与脚趾", ("foot_length", "forefoot_width", "arch_height", "toe_length")),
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
    raise ValueError("找不到核心文件。请指定包含 canonical/manifest.json 的 Human_Studio_Core。")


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
        raise ValueError("左右偏移仍非零。请先明确清除左右偏移，再重新锁定。")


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
    aliases = {"手部":"hands", "手部与手指":"hands", "足部":"feet", "足部与脚趾":"feet",
               "手臂":"arms_local", "上肢":"arms_local", "下肢":"legs_local", "颈肩":"neck",
               "胸廓":"thorax", "骨盆":"pelvis", "腰腹":"waist_zone"}
    for key, row in registry.items():
        if key in known or _is_side(row):
            continue
        title = row.get("group") or "独立局部形态"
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
    synonyms = {"neck_width": "颈宽", "neck_depth": "颈深 颈部深度", "shoulder_slope": "肩部斜度 肩斜"}
    synonyms.update({"bust_upper_fill": "上胸量 上半胸", "bust_lower_fill": "下胸量 下半胸",
                     "waist_width": "腰部宽度", "abdomen_lower": "小腹 下腹部",
                     "glute_projection": "臀部投影 翘臀 臀部后凸", "glute_upper_fill": "上臀量 上半臀",
                     "upper_arm_length": "上臂长 上肢 肱部 upper-arm", "forearm_length": "前臂长 小臂长 上肢 fore arm",
                     "thigh_length": "大腿长 股部 腿段", "calf_length": "小腿长 胫段 腿段",
                     "elbow_contour": "肘形 肘关节 elbow shape", "knee_contour": "膝盖 膝形 膝关节 knee shape",
                     "palm_length": "手掌长度 掌部 手掌长", "palm_width": "手掌宽度 掌部 手掌宽",
                     "finger_length": "指长 手指长", "finger_fan": "手指分开 手指扇开 指缝 finger spread",
                     "foot_length": "脚长 脚部长度 足部长度", "forefoot_width": "前脚掌宽 前掌宽 跖骨宽 ball width",
                     "arch_height": "脚弓 足弓高 instep", "toe_length": "趾长 脚趾长"})
    aliases = [key, key.replace("_", " "), zh, en, synonyms.get(key, "")]
    if _is_side(desc):
        aliases.extend(("左侧 左 left L" if desc["side"].upper()=="L" else "右侧 右 right R").split())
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
        raise ValueError("母版缺少活动 UV。")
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
        raise ValueError("场景中没有对应 v14 身体。")
    mesh = body.data
    if mesh.shape_keys:
        raise ValueError("活动身体已包含 Shape Keys。请使用独立 P2.2 工作母版。")
    if len(mesh.vertices) != len(base):
        raise ValueError("顶点数量不同，未写入任何坐标。")
    if not np.array_equal(_loop_vertices(mesh), canonical["flat"].reshape(-1)):
        raise ValueError("检测到面连接或顶点顺序不符，未写入任何坐标。")
    if not np.array_equal(_loop_sizes(mesh), canonical["counts"].reshape(-1)):
        raise ValueError("检测到面连接不符，未写入任何坐标。")
    if not np.array_equal(_uv(mesh), canonical["uv"].reshape(-1, 2)):
        raise ValueError("活动 UV 与母版不同，未写入任何坐标。")
    tag = body.get(_BOUND_CANONICAL)
    if tag and tag != ident:
        raise ValueError("该对象已经绑定到不同版本的母版。")
    if not tag:
        exact = np.array_equal(_vertices(mesh), _world_to_local(base, body))
        if not exact:
            raise ValueError("首次绑定时，身体坐标不等于母版。请从原始 P2.2 工程重新打开。")


def _apply_geometry(scene, values):
    model, manifest, canonical, nails, ident = _runtime(scene)
    body = scene.objects.get(manifest["body_name"])
    _check_body(body, canonical, model.base, ident)
    v, head_dz = model.deform(values)
    v = np.asarray(v, dtype=np.float32)
    if v.shape != model.base.shape or not np.isfinite(v).all() or not np.isfinite(head_dz):
        raise ValueError("形变引擎返回的几何无效，未写入任何坐标。")
    if scene.hs_body_lab.live_quality:
        from validation.quality import check
        diag = check(model.base, v, model.tri, model.body_rim, model.head_rim, head_dz, strict=False)
        flags = diag.get("failures", [])
        scene.hs_body_lab.live_quality_status = ("快检警告：" + "、".join(flags)) if flags else "快检：无翻面、拉伸或接缝异常；未查自交"
    delta = v.astype(np.float64) - model.base.astype(np.float64)
    head_updates = []
    for name in manifest["head_objects"]:
        ob = scene.objects.get(name)
        if ob is None:
            raise ValueError(f"缺少已冻结的头部组件：{name}")
        if ob.parent:
            raise ValueError(f"头部组件产生父级，不可直接应用世界坐标：{name}")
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
            raise ValueError(f"缺少趾甲或手指甲组件，或拓扑不符：{name}")
        if obj.data.shape_keys:
            raise ValueError(f"甲片已包含 Shape Keys，未写入任何坐标：{name}")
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
        raise ValueError("测量辅助集合与现有用户集合重名，未覆盖。")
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
        raise ValueError(f"未知参数：{', '.join(sorted(unknown))}")
    q = {name: float(np.float32(values.get(name, 0.0))) for name in ids}
    if not np.isfinite(list(q.values())).all() or any(abs(v) > 1 for v in q.values()):
        raise ValueError("归一化参数必须在 [-1, 1] 内。")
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
        scene.hs_body_lab.status = "已应用，来自 v14 母版；未冻结审片。"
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
        state.status = "已应用；尺寸读数更新中。"
        _queue(scene)
    except (ValueError, RuntimeError, KeyError, ImportError, OSError) as error:
        _LOCKED.add(ptr)
        try:
            for name in p:
                _write_control(state, name, float(last.get(name, 0.0)))
        finally:
            _LOCKED.discard(ptr)
        state.status = "未应用，已恢复上个有效状态：" + str(error)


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
        self.status = "对称已锁定。" if self.symmetry_locked else "左右已解锁；保留当前形态，滑块使用相对双侧基值的偏移。"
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
    coefficient: FloatProperty(name="形态值", min=-1., max=1., default=0., update=_slider_update)


class HSBodyLabState(PropertyGroup):
    core_path: StringProperty(name="Core 数据目录", subtype="DIR_PATH", default="")
    size_param: EnumProperty(
        name="目标值参数",
        items=_size_options,
        update=_size_select,
    )
    filter_text: StringProperty(name="搜索参数", default="")
    advanced: BoolProperty(name="显示高级局部参数", default=False)
    dependencies: BoolProperty(name="范围、依赖与冲突", default=False)
    detail_key: EnumProperty(name="检查参数", items=_focus_options)
    symmetry_locked: BoolProperty(name="锁定双侧对称", default=True, update=_mode_update)
    dynamic_sliders: CollectionProperty(type=HSLiveParameter)
    target_cm: FloatProperty(name="目标尺寸 (cm)", default=170.0, min=1., max=300., precision=2)
    show_guides: BoolProperty(name="显示测量路径", default=False)
    live_quality: BoolProperty(name="实时网格快检", default=False)
    live_quality_status: StringProperty(default="调整参数后刷新快检。",options={"SKIP_SAVE"})
    show_all_metrics: BoolProperty(name="显示全部尺寸", default=False)
    preset_name: StringProperty(name="预设名", default="Body Lab 01")
    random_seed: IntProperty(name="随机种子", default=42, min=0, max=2147483647)
    status: StringProperty(default="单击连接 / 刷新读取母版。", options={"SKIP_SAVE"})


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
    bl_label = "连接 / 刷新测量"

    def execute(self, ctx):
        def job():
            set_params(ctx.scene, slider_values(ctx.scene), measure=True)
            _size_select(ctx.scene.hs_body_lab, ctx)
        return _run(self, job)


class HSBLReset(Operator):
    bl_idname = "hs_body_lab.reset"
    bl_label = "重置"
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
                raise ValueError("没有此已启用的参数或分区。")
            set_params(ctx.scene, p, measure=True)
        return _run(self, job)


class HSBLSolve(Operator):
    bl_idname = "hs_body_lab.solve"
    bl_label = "求解实测尺寸"

    def execute(self, ctx):
        def job():
            scene = ctx.scene
            q = scene.hs_body_lab
            model, _, _, _, _ = _runtime(scene)
            param = q.size_param
            metric = _metric(scene, param)
            if not metric:
                raise ValueError("该参数没有启用实际尺寸求解。")
            sliders, actual = model.solve({param: q.target_cm / 100.0}, initial=slider_values(scene))
            set_params(scene, sliders, measure=True)
            achieved = actual.get(metric, actual.get(param))
            if achieved is None:
                achieved = _MEASUREMENTS[scene.as_pointer()][metric]
            q.status = f"{_names(param,model.params)[0]}：目标 {q.target_cm:.2f} cm；实测 {float(achieved)*100:.2f} cm"
        return _run(self, job)


def _preset_file(scene):
    if not bpy.data.filepath:
        raise ValueError("请先保存 Blender 工程，再保存本地预设。")
    name = scene.hs_body_lab.preset_name.strip()
    if not name or len(name) > 64 or name in {".", ".."} or re.search(r'[\\/:*?"<>|\x00-\x1f]', name):
        raise ValueError("预设名为空、过长或含路径字符。")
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
        raise ValueError("预设对称模式必须是真或假。")
    locked = not _has_side(sliders, registry) if mode is None else mode
    return set_params(scene, sliders, measure=True, symmetry_locked=locked)


class HSBLSavePreset(Operator):
    bl_idname = "hs_body_lab.save_preset"
    bl_label = "保存预设"

    def execute(self, ctx):
        def job():
            p = _preset_file(ctx.scene)
            if p.exists():
                raise ValueError("已有同名预设。请改名以免覆盖。")
            data = _preset_payload(ctx.scene)
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf8")
            ctx.scene.hs_body_lab.status = f"已保存预设：{p.stem}"
        return _run(self, job)


class HSBLLoadPreset(Operator):
    bl_idname = "hs_body_lab.load_preset"
    bl_label = "加载同名预设"

    def execute(self, ctx):
        def job():
            p = _preset_file(ctx.scene)
            r = json.loads(p.read_text(encoding="utf8"))
            if r.get("schema") != "human-studio-body-lab-v1" or r.get("canonical_id") != _runtime(ctx.scene)[-1]:
                raise ValueError("预设版本或母版指纹不同。")
            _apply_preset(ctx.scene, r["sliders"], r.get("symmetry_locked"))
            ctx.scene.hs_body_lab.status = f"已加载预设：{p.stem}"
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
    bl_label = "加载内置组合"
    preset: EnumProperty(name="组合", items=_builtin_items)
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
    bl_label = "生成随机体型"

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
                    q.status = f"已应用随机种子 {q.random_seed}，通过快速静态检查。"
                    return
            raise ValueError("该随机种子未找到通过快速检测的体型。未改动场景。")
        return _run(self, job)


class HSBLValidate(Operator):
    bl_idname = "hs_body_lab.validate"
    bl_label = "网格质量检测"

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
            scene.hs_body_lab.status = ("通过" if ok else "有未通过项目") + "；详见文本 BodyLab_Quality.json"
        return _run(self, job)


class HSBLExport(Operator):
    bl_idname = "hs_body_lab.export"
    bl_label = "导出参数 JSON"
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
            ctx.scene.hs_body_lab.status = f"已导出：{p.name}"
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
            side_row.operator("hs_body_lab.reset", text="清除左右偏移", icon="LOOP_BACK").key = "__clear_side_offsets__"
            filters.label(text="左右有效值 = 双侧基值 + 左右偏移")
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
            header.operator("hs_body_lab.reset", text="本区重置", icon="LOOP_BACK").key = group_id
            for key in visible:
                owner, field = _control(q,key)
                row = box.row(align=True)
                zh,_ = _names(key,registry)
                if owner is None:
                    row.label(text=zh+"（连接 / 刷新以初始化）")
                    continue
                row.prop(owner,field,slider=True,text=zh+(" · 双侧基值" if registry[key].get("paired") and not q.symmetry_locked else ""))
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
                    side_zh="左" if registry[child]["side"]=="L" else "右"
                    line.prop(side_owner,side_field,slider=True,text=side_zh+"偏移")
                    line.label(text=f"有效 {getattr(owner,field)+getattr(side_owner,side_field):+.2f}")
                    line.operator("hs_body_lab.reset",text="",icon="LOOP_BACK").key=child
        if not shown:
            layout.label(text="无匹配参数" if registry else "请连接核心后查看参数。")
        layout.prop(q, "dependencies")
        if q.dependencies and registry:
            box = layout.box()
            box.prop(q, "detail_key")
            if q.detail_key in _ART_ONLY or _is_side(registry.get(q.detail_key,{})) or registry.get(q.detail_key,{}).get("paired"):
                box.label(text="静态归一化形态；不支持厘米反解。")
            if q.detail_key in registry:
                try:
                    desc, limits, warnings = _param_details(ctx.scene, q.detail_key)
                    for kind, title in (("soft", "建议"), ("hard", "硬范围"), ("conditional", "当前可用")):
                        vals = limits.get(kind)
                        if vals and len(vals) == 2:
                            box.label(text=f"{title}：{vals[0]:+.2f} 至 {vals[1]:+.2f}")
                    dep = next((desc[k] for k in ("dependencies", "depends_on", "coupled_with", "affects", "interactions", "coupling", "coupling_policy") if desc.get(k)), None)
                    pairs = desc.get("conditional_pairs", ())
                    if pairs:
                        for other, cap in pairs:
                            other_zh = _names(other,registry)[0]
                            box.label(text=f"{other_zh}：同向合计 ≤ {cap:.2f}")
                    relations = desc.get("related_rule_groups", ())
                    if relations:
                        related = list(dict.fromkeys(j for group in relations for j in group))
                        for j in related[:8]:
                            box.label(text="联动："+_names(j,registry)[0])
                        if len(related)>8:
                            box.label(text=f"另有 {len(related)-8} 项联动")
                    if dep:
                        dep_text = "、".join(_names(str(x),registry)[0] for x in dep) if isinstance(dep, (list, tuple)) else str(dep)
                        for start in range(0, len(dep_text), 24):
                            box.label(text=("依赖：" if not start else "") + dep_text[start:start+24])
                    elif not pairs and not relations:
                        box.label(text="无已声明的依赖项。")
                    for warning in warnings:
                        warning = str(warning)
                        for start in range(0, len(warning), 24):
                            box.label(text=warning[start:start+24], icon="ERROR" if not start else "NONE")
                    if not warnings:
                        box.label(text="当前组合无已知冲突。")
                except (ValueError, RuntimeError, KeyError, ImportError, OSError) as error:
                    box.label(text=str(error)[:48], icon="ERROR")
        layout.operator("hs_body_lab.reset", text="重置全部参数", icon="LOOP_BACK")
        box = layout.box()
        box.label(text="输入实际身体尺寸")
        box.prop(q, "size_param", text="")
        row = box.row(align=True)
        row.prop(q, "target_cm")
        row.operator("hs_body_lab.solve", text="求解")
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
                        size = f"{x:.2f}" + (" 头身" if key == "head_ratio" else "")
                    else:
                        size = f"{x*100:.2f} cm"
                    box.label(text=f"{METRICS[key]}：{size}")
        except TypeError:
            box.label(text="读数暂不可用。")
        box = layout.box()
        box.prop(q, "preset_name")
        row = box.row(align=True)
        row.operator("hs_body_lab.save_preset", text="保存")
        row.operator("hs_body_lab.load_preset", text="加载")
        box.operator("hs_body_lab.builtin")
        row = box.row(align=True)
        row.prop(q, "random_seed")
        row.operator("hs_body_lab.random", text="随机")
        layout.prop(q,"live_quality")
        if q.live_quality:
            for i in range(0,len(q.live_quality_status),24):
                layout.label(text=q.live_quality_status[i:i+24])
        layout.operator("hs_body_lab.validate", text="完整网格检查", icon="VIEWZOOM")
        layout.operator("hs_body_lab.export", icon="EXPORT")
        tissue = layout.box()
        tissue.label(text="Tissue Lab · 静态软组织预览")
        if hasattr(ctx.scene, "hs_tissue_lab"):
            tissue.prop(ctx.scene.hs_tissue_lab, "runtime")
            row = tissue.row(align=True)
            row.operator("hs_tissue.visualize", text="更新热图")
            row.operator("hs_tissue.clear", text="清除")
        else:
            tissue.label(text="单独启用 Tissue Lab 后可更新热图。")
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
