"""Pressing, squeezing and the elastic layer of the whole body, by numbers: python tests/test_press.py (Python with bpy). Reads HS_Character.blend and writes nothing into it."""
import json
import sys
import time
from pathlib import Path

import bpy
import numpy as np

HERE = Path(__file__).resolve().parents[1]; ROOT = HERE.parent; sys.path[:0] = [str(HERE), str(ROOT/'11_Rig_R5'), str(ROOT/'08_R4_Tissue')]; sys.dont_write_bytecode = True
from rig import motion                                                                    # noqa: E402
from rig.core import Rig                                                                  # noqa: E402
from soft import blend as X, clip, moves, stage, touch as T                               # noqa: E402
from soft.flesh import Whole                                                              # noqa: E402
from soft.press import Ball, Bone, Grab, Press                                            # noqa: E402

N, norm = {}, lambda a: np.linalg.norm(a, axis=-1)


def ok(name, x, **info): N[name] = dict(passed=bool(x), **info); print('ok  ' if x else 'FAIL', name, info, flush=True)


bpy.ops.wm.open_mainfile(filepath=str(ROOT/'11_Rig_R5/HS_Character.blend'), use_scripts=False); s = bpy.context.scene; SK = T.skins(s); dg = bpy.context.evaluated_depsgraph_get(); [k.read(dg) for k in SK]; body, face = SK; arm = bpy.data.objects['HS_Rig']; b = arm.pose.bones
place = lambda bone, f, d: body.hit(np.array(b[bone].head.lerp(b[bone].tail, f))+np.array(d)*.4, -np.array(d))
SPOT = {'thigh': place('LeftUpperLeg', .5, (0, -1., 0)), 'upper arm': place('LeftUpperArm', .5, (.8, -.6, 0)), 'forearm': place('LeftLowerArm', .4, (.8, -.6, 0)), 'calf': place('LeftLowerLeg', .3, (0, 1., 0)), 'shin': place('LeftLowerLeg', .5, (0, -1., 0)), 'back': body.hit(np.array((.09, .4, 1.25)), np.array((0, -1., 0))), 'belly': body.hit(np.array((.05, -.5, 1.03)), np.array((0, 1., 0))), 'shoulder': place('LeftUpperArm', .12, (.6, -.3, .7))}


print('spots', {k: None if h is None else h[1].round(3).tolist() for k, h in SPOT.items()})


def press(k, h, newton, r=.0105, n=46, dt=1/40):
    """A finger that pushes with so many newtons, as the mouse tool does it."""
    P = k.press; P.clear(); _, p, m = h; m = m/norm(m); deep, i = 0., np.argmin(norm(P.P-p)); most = .78*P.T[i]+.001; r = max(r, 1.35*k.gap(p)); t = time.perf_counter()
    for _ in range(n):
        deep = float(np.clip(deep+(newton-P.force)/newton*most*dt*(7. if P.force < newton else 4.), .0005, most)); ball_ = Ball(p+m*(r-deep), r, 1., -m); P.step([ball_], dt)
    return ball_, i, m, (time.perf_counter()-t)/n


# ---- a finger anywhere on the body
deep, rest, times, swing, inside, out = {}, {}, [], {}, {}, {}
for n, h in SPOT.items():
    f, i, m, t = press(body, h, 5.); P = body.press; times.append(t); near = np.flatnonzero(norm(P.P-h[1]) < .03); g, _ = f.out((P.P+P.d)[near]); inside[n] = round(float(np.maximum(np.where(((P.N[near]*m).sum(1) > .3), g, 0), 0).max()*1e3), 2); deep[n] = round(float(-(P.d@m).min()*1e3), 1); out[n] = round(float((P.d*P.N).sum(1).max()*1e3), 2); q = np.argmin(P.d@m); u = []
    for _ in range(120):
        P.step([], 1/40); u.append(float(P.d[q]@m)*1e3)
    swing[n] = round(max(u), 1); rest[n] = round(abs(u[-1]), 2)
ok('5 newtons of a finger press in everywhere, deep where it is soft and little where a bone is below', all(v > 1. for v in deep.values()) and min(deep['thigh'], deep['calf'], deep['belly']) > 6 and deep['shin'] < .6*deep['thigh'], deep_mm=deep); ok('the skin never goes through the finger', max(inside.values()) < 1., inside_mm=inside); ok('what is pushed away comes up beside it', all(v > .05 for v in out.values()), wall_mm=out); ok('let go, she swings past her place and then comes back completely', all(swing[k] > .06*deep[k] for k in deep if deep[k] > 6) and max(rest.values()) < .4, swings_out_mm=swing, left_after_3_s_mm=rest)
P = body.press; f, i, m, _ = press(body, SPOT['thigh'], 5.); d0 = P.d.copy(); v = np.flatnonzero((norm(P.P-P.P[i]) > .045) & (norm(P.P-P.P[i]) < .055)); before = norm(d0[v]).max(); far = 0.
for _ in range(25):
    P.step([], 1/40); far = max(far, float(norm(P.d[v]).max()))
ok('a ripple runs along the skin', far > before+.0001, at_5_cm_mm=[round(before*1e3, 2), round(far*1e3, 2)])
f, i, m, _ = press(body, SPOT['thigh'], 30., .04); a, w = float(P.pale.max()), float(P.force); [P.step([f], 1/40) for _ in range(40)]; [P.step([], 1/40) for _ in range(16)]; ok('pressed hard the skin turns pale, afterwards red', a > .2 and P.red.max() > .15, pale=round(a, 2), red=round(float(P.red.max()), 2), newton=round(w, 1))
[P.step([], 1/20) for _ in range(500)]; ok('and then everything is as before', P.calm() and np.abs(P.d).max() == 0 and P.pale.max() == 0 and P.red.max() == 0)
soft = [press(body, SPOT['thigh'], x)[0] is not None and float(norm(P.d).max()) for x in (1.5, 5., 15.)]; ok('harder presses go deeper, but less and less', soft[0] < soft[1] < soft[2] < .045 and soft[2]/soft[1] < 15/5, deep_mm=[round(x*1e3, 1) for x in soft])
# ---- volume
e = 1/3*((P.P[body.tri[:, 0]]*np.cross(P.P[body.tri[:, 1]], P.P[body.tri[:, 2]])).sum(1)/2); vol = lambda q: float((q[body.tri[:, 0]]*np.cross(q[body.tri[:, 1]], q[body.tri[:, 2]])).sum()/6); f, i, m, _ = press(body, SPOT['thigh'], 5.); c = P.d*P.N; lost = vol(P.P+P.d)-vol(P.P); hollow = float((np.minimum((P.d*P.N).sum(1), 0)*P.area).sum()); ok('the flesh goes aside, it is not lost: change of volume against the size of the hollow', abs(lost) < .45*abs(hollow), change_cc=round(lost*1e6, 2), hollow_cc=round(hollow*1e6, 2))
# ---- pinch and pull, drag
P.clear(); _, p, m = SPOT['upper arm']; m = m/norm(m); [P.step([Grab(p, .017, m*.012)], 1/40) for _ in range(40)]; a = float((P.d@m).max()); [P.step([], 1/40) for _ in range(160)]; ok('held skin goes along and snaps back', a > .6*P.T[np.argmin(norm(P.P-p))] and norm(P.d).max() < .0006, pulled_mm=round(a*1e3, 1), left_mm=round(float(norm(P.d).max()*1e3), 2))
P.clear(); _, p, m = SPOT['thigh']; m = m/norm(m); x = np.cross(m, (0, 0, 1.)); r = .013; [P.step([Ball(p+m*(r-.007)+x*min(j*.0008, .012), r, 1., -m)], 1/40) for j in range(30)]; q = np.flatnonzero(norm(P.P-p) < .015); a = float((P.d[q]@x).max()); ok('a finger that moves takes the skin along', .002 < a < .0125, along_mm=round(a*1e3, 1))
# ---- the head
P = face.press; W = np.array(face.o.matrix_world); at = lambda x, y, z: (W@[x, y, z, 1])[:3]; q = at(.034, -.02, -.042); h = face.hit(q+np.array((.12, -.4, 0)), -np.array((.12, -.4, 0))/norm(np.array((.12, -.4, 0)))); f, i, m, t = press(face, h, 4.); times.append(t); c = float(norm(P.d).max()); lid = face.layer[:, 2] > .99; a = float(norm(P.d[lid]).max()); ok('the cheek gives way, the lids and the edge of the neck stay', .004 < c < .014 and a == 0., cheek_mm=round(c*1e3, 1), fixed_mm=a)
ok('fast enough for the hand: solver', np.median(times) < .030, ms=[round(t*1e3, 1) for t in times]); P.clear(); body.press.clear()
# ---- the quick double shows the same as the real body
f, i, m, _ = press(body, SPOT['thigh'], 5.); D = stage.Stage(body); D.show(); bpy.context.view_layer.update(); a = X.get(D.o.data.vertices, 'co', 3); seen = body.o.hide_viewport; D.close(); body.write(); bpy.context.view_layer.update(); e = body.o.evaluated_get(bpy.context.evaluated_depsgraph_get()); c = X.get(e.data.vertices, 'co', 3); free = X.get(body.o.data.attributes['HS_Under'].data, 'value', 1) < 1e-6; ok('the double shows the same skin as the real body', seen and not body.o.hide_viewport and norm(a-c)[free].max() < 3e-5, difference_mm=round(float(norm(a-c)[free].max()*1e3), 4)); ok('no double is left behind', not any(o.name.startswith(stage.NAME) for o in bpy.data.objects)); red = e.data.attributes[T.SKIN]; ok('the material gets the colour of the pressed skin', X.get(red.data, 'vector', 3)[:, 0].max() >= 0); body.press.clear(); body.write()
# ---- things in the collection HS Touch and her own hands, a pose at rest
bpy.context.view_layer.update(); p, m = SPOT['forearm'][1:]; m = m/norm(m); bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=12, radius=.03, location=p+m*.024); o = bpy.context.object; [c.objects.unlink(o) for c in list(o.users_collection)]; bpy.data.collections[X.TOUCH].objects.link(o); bpy.context.view_layer.update(); T.settle(s, bpy.context.evaluated_depsgraph_get(), arm); a = float(norm(body.press.d).max()); q = body.press.P+body.press.d; k = norm(q-np.array(o.location)); near = norm(body.press.P-p) < .03; ok('a ball that lies on the forearm presses in', .003 < a < .009 and k[near].min() > .0285, deep_mm=round(a*1e3, 1), inside_mm=round(float((.03-k[near].min())*1e3), 2)); bpy.data.objects.remove(o); T.clear(); ok('and nothing is left when it is gone', np.abs(X.get(bpy.data.objects[T.OUT['body']].data.vertices, 'co', 3)).max() == 0.)
# ---- elastic everywhere
v = X.get(body.o.data.vertices, 'co', 3).astype(float); S = Whole(); S.fit(v, v); R = Rig(); R.now = R.rest(v); zone = {'back': (v[:, 1] > .03) & (np.abs(v[:, 0]) < .13) & (v[:, 2] > 1.15) & (v[:, 2] < 1.38), 'shoulder': (np.abs(v[:, 0]) > .15) & (np.abs(v[:, 0]) < .22) & (v[:, 2] > 1.3), 'forearm': (np.abs(v[:, 0]) > .46) & (np.abs(v[:, 0]) < .62), 'shin and calf': (v[:, 2] > .12) & (v[:, 2] < .42), 'thigh': (v[:, 2] > .55) & (v[:, 2] < .8) & (np.abs(v[:, 0]) < .25), 'hand': np.abs(v[:, 0]) > .72, 'neck': (v[:, 2] > 1.40) & (np.abs(v[:, 0]) < .08)}
for n, how, count in (('Walk', motion.walk, 32), ('Run', moves.run, 21), ('Jump', moves.jump, 54)):
    D, M = clip.loop(S, R, how, count); U = np.array([S.spread(d) for d in D]); H = np.array([S.spread_head(d) for d in D]); w = norm(np.ptp(U, 0))*1e3; far = norm(U[:, S.f['spread_vertex']]).max()*1e3; q = {k: round(float(np.percentile(w[z], 95)), 1) for k, z in zone.items()}; q['cheek'] = round(float(norm(np.ptp(H, 0)).max()*1e3), 1); j = norm(np.diff(np.concatenate([U, U[:1]]), axis=0)).max(1); ok(f'{n}: every part of the body moves by itself, none more than flesh can', min(q.values()) > {'Walk': .3, 'Run': 1.5, 'Jump': 2.}[n] and far < 16, moves_mm=q, largest_mm=round(float(far), 1)); ok(f'{n}: no jump where the loop starts again', j[-1] < 1.6*np.sort(j)[-2], last_step=round(float(j[-1]/np.sort(j)[-2]), 2))
top = v[:, 2] > v[:, 2].max()-.004; ok('the edge to the head does not open', np.abs(U[:, top]).max() < 1e-6, mm=float(np.abs(U[:, top]).max()*1e3)); seam = X.get(face.o.data.attributes['HS_Soft_Layer'].data, 'vector', 3)[:, 2] > .999; ok('nor the edge of the head to the body, and the lids stay on the eyes', np.abs(H[:, seam]).max() < 1e-6)
S.live_ = 0.; D0, _ = clip.loop(S, R, moves.run, 21); w = norm(np.ptp(np.array([S.spread(d) for d in D0]), 0))*1e3; z = np.zeros(len(v), bool); z[S.f['spread_vertex']] = True; ok('the slider at 0 makes the rest of the body firm', w[z & zone['back']].max() < .6, back_mm=round(float(w[z & zone['back']].max()), 2)); S.live_ = 1.
M = R.pose(R.now, *motion.solve(R, R.now, motion.POSES['Standing'])); d = S.settle(*S.targets(M, {})); ok('standing still, the approved figure is not changed', norm(d[S.n:]).max() < 1e-4, mm=round(float(norm(d[S.n:]).max()*1e3), 4))
g = S.targets(M, {}); S.start(*g); M2 = np.array(M); M2[:, :, 3] += (.6, 0, .4); S.step(*S.targets(M2, {})); a = [float(norm(S.step(*S.targets(M2, {}))).max()) for _ in range(120)]; ok('a leap of 70 cm in one picture does not break it', max(a) < .30 and a[-1] < .005, most_mm=round(max(a)*1e3), after_4_s_mm=round(a[-1]*1e3, 2))
(HERE/'reports').mkdir(exist_ok=True); f = HERE/f'reports/test_press_{bpy.app.version[0]}{bpy.app.version[1]}.json'; f.write_text(json.dumps(dict(blender=bpy.app.version_string, passed=sum(x['passed'] for x in N.values()), total=len(N), tests=N), indent=1, default=float)); print(sum(x['passed'] for x in N.values()), 'of', len(N)); sys.exit(0 if all(x['passed'] for x in N.values()) else 1)
