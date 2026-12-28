"""Elastic flesh and live touch as a film: python review/make_film_elastic.py FOLDER jump|touch [part of 2]. Cycles renders of HS_Character.blend, one per picture, no retouching. She wears the sportswear.
jump: the landing of a jump, the camera goes along with her back, with the eight soft parts of R6 only (a) and with the elastic layer on the whole body (b). touch: a finger or a hand presses, lets go, and the skin swings back."""
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]; ROOT = HERE.parent; sys.path[:0] = [str(HERE), str(ROOT/'13_Skin_R7'), str(ROOT/'13_Skin_R7/review'), str(ROOT/'11_Rig_R5')]; sys.dont_write_bytecode = True
import bpy                                                                                 # noqa: E402
import numpy as np                                                                         # noqa: E402
import studio as T                                                                         # noqa: E402
from mathutils import Vector                                                               # noqa: E402


def start(size, samples, look='Bare skin'):
    from skin import blend as K, values as V
    T.load(); T.setup(size, samples); K.put(V.look(look)); s = bpy.context.scene; bpy.data.objects['HS_Sportswear'].hide_render = False; assert not bpy.data.objects['HS_Sportswear'].hide_viewport; return s


def jump(out, part):
    from rig import blend as B, motion                              # noqa: F401
    from rig.core import Rig
    from soft import blend as X, clip, moves
    from soft.flesh import Whole
    s = start((420, 500), 10); body = next(o for o in bpy.data.objects if X.BACK in o.modifiers); v = X.get(body.data.vertices, 'co', 3).astype(float); R = Rig(); R.now = R.rest(v); a = bpy.data.objects['HS_Rig']; S = Whole(); S.fit(v, v); film = {}
    for n, live in (('a', 0.), ('b', 1.)):
        S.live_ = live; film[n], _ = clip.loop(S, R, moves.jump, 54)
    B.rig().now = R.now; B.key_walk(a, 'Jump', 54, moves.jump); T.lights(Vector((0, 0, 1.25)), 1.6)
    n = 'ab'[part]; X.film(film[n], 1, True)
    for f in range(FIRST, 50):
        p = out/f'jump_{n}_{f:02d}.jpg'
        if not p.exists():
            s.frame_set(f); m = a.pose.bones['UpperChest'].matrix.translation.copy(); m.z -= .04; T.camera(m, 152, 1.55, 85); T.shot(p); print('PIC', p.name, flush=True)


FIRST = 25
PLACES = (('cheek', 'face', None, 5., .40, -58), ('upper arm', 'LeftUpperArm', (.55, (.80, .60, 0)), 7., .50, 52), ('calf', 'LeftLowerLeg', (.30, (.75, .66, 0)), 8., .50, -55), ('waist', None, ((.10, .4, 1.10), (0, -1., 0)), 8., .55, 55))


def touch(out, part):
    from soft import touch as C
    from soft.press import Ball
    s = start((420, 420), 10); arm = bpy.data.objects['HS_Rig']; b = arm.pose.bones; skins = C.skins(s); dg = bpy.context.evaluated_depsgraph_get(); [k.read(dg) for k in skins]; T.lights(Vector((0, 0, 1)), 1.); lamps = [(bpy.data.objects['R7_'+k], bpy.data.objects['R7_'+k].location-Vector((0, 0, 1))) for k in 'KFR']
    m = bpy.data.materials.new('Finger'); m.use_nodes = True; k = m.node_tree.nodes['Principled BSDF'].inputs; k['Base Color'].default_value = (.30, .33, .37, 1); k['Roughness'].default_value = .55
    for j, (name, bone, where, newton, dist, turn) in enumerate(PLACES):
        if j % 2 != part:
            continue
        if bone == 'face':
            k = skins[1]; W = np.array(k.o.matrix_world); q = (W@[.034, -.02, -.044, 1])[:3]; d = np.array((.35, -.93, 0)); h = k.hit(q+d*.3, -d)
        else:
            k = skins[0]; d = np.array(where[1], float); d /= np.linalg.norm(d); q = np.array(b[bone].head.lerp(b[bone].tail, where[0])) if bone else None; h = k.hit(q+d*.4, -d) if bone else k.hit(np.array(where[0]), d)
        P = k.press; _, p, n = h; n = n/np.linalg.norm(n); R = max(.0105, 1.35*k.gap(p)); i = np.argmin(((P.P-p)**2).sum(1)); most = .78*P.T[i]+.001; ang = math.degrees(math.atan2(n[0], -n[1])); way = n*.95+np.array((0, 0, -.31)); way /= np.linalg.norm(way)          # seen from the side, so the finger hides nothing
        T.camera(Vector(p), ang+turn, dist, 85); yaw = math.radians(ang)
        for o, l in lamps:
            q = l.copy(); q.rotate(__import__('mathutils').Euler((0, 0, yaw))); o.location = Vector(p)+q; o.rotation_euler = (Vector(p)-o.location).to_track_quat('-Z', 'Y').to_euler()
        bpy.ops.mesh.primitive_uv_sphere_add(segments=48, ring_count=24, radius=1., location=(0, 0, 0)); f = bpy.context.object; f.name = 'Finger '+name; f.data.materials.append(m); f.data.polygons.foreach_set('use_smooth', [True]*len(f.data.polygons)); top = [q for q in f.data.vertices if q.co.z > .001]
        for q in top:
            q.co.z += 5.
        f.scale = (R*.985,)*3; f.rotation_euler = Vector(way).to_track_quat('Z', 'Y').to_euler(); deep, fps, N = 0., 30, 46; P.clear()
        for t in range(N):
            if t < 19:                                               # sinks in until the flesh pushes back as hard, holds
                g = newton*min(1., t/10); deep = float(np.clip(deep+(g-P.force)/newton*most*(1/fps)*(7. if P.force < g else 4.), 0, most)); at = p+n*(R-deep); P.step([Ball(at, R, 1., -n)] if t > 1 else [], 1/fps)
            else:                                                    # and is gone in a tenth of a second
                at = at+way*.045*min(1., (t-18)/3); P.step([], 1/fps)
            f.location = at if t > 1 else at+way*.02*(2-t)
            pic = out/f'touch_{j}_{t:02d}.jpg'
            if not pic.exists():
                k.write(); bpy.context.view_layer.update(); T.shot(pic)
            print('PIC', pic.name, round(P.force, 1), 'N', round(float(np.linalg.norm(P.d, axis=1).max()*1e3), 1), 'mm', flush=True)
        P.clear(); k.write(); bpy.data.objects.remove(f)


if __name__ == '__main__':
    o = Path(sys.argv[1]); o.mkdir(parents=True, exist_ok=True); {'jump': jump, 'touch': touch}[sys.argv[2]](o, int(sys.argv[3]) if len(sys.argv) > 3 else 0)
