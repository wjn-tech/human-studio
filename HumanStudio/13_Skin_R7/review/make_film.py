"""A short film of the sliders at work: python review/make_film.py FOLDER. Cycles renders of the finished character file, one per frame, no retouching. Bare skin through all tones, makeup piece by piece, four looks, a laugh that brings blood to the cheeks."""
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]; sys.path[:0] = [str(HERE), str(HERE/'review'), str(HERE.parent/'11_Rig_R5')]; sys.dont_write_bytecode = True
import studio as T                                                                         # noqa: E402
from mathutils import Vector                                                               # noqa: E402
from skin import blend as K, values as V                                                   # noqa: E402

SIZE = (400, 500); FPS = 12; bare, night = V.look('Bare skin'), V.look('Evening'); tone = lambda n: {**bare, **dict(zip(('tone', 'warmth', 'rosy'), V.TONES[n]))}
part = lambda *names: lambda a: {**a, **{k: night[k] for k in names}}
steps = [(0., bare), (.6, tone('Medium')), (1.2, tone('Brown')), (1.8, tone('Ebony')), (2.4, tone('Medium')), (3.0, bare)]; a = bare
for t, f in ((3.6, part('shadow', 'shadow_colour')), (4.0, part('liner')), (4.6, part('lipstick', 'lipstick_colour', 'gloss')), (5.1, part('blush', 'contour', 'glow'))):
    steps.append((t-.35, a)); a = f(a); steps.append((t, a))
for t, n in ((6.3, 'Rose'), (7.2, 'Sun kissed'), (8.1, 'Honey'), (9.0, 'Soft glam')):
    steps.append((t-.45, a)); a = V.look(n); steps.append((t, a))
steps.append((99., a)); LENGTH = 11.; SMILE = {**{f'mouthSmile{s}': .8 for s in ('Left', 'Right')}, **{f'cheekSquint{s}': .75 for s in ('Left', 'Right')}, 'jawOpen': .20, **{f'mouthUpperUp{s}': .3 for s in ('Left', 'Right')}}
ease = lambda x: (lambda q: q*q*(3-2*q))(min(max(x, 0.), 1.))


def at(t):
    i = max(j for j, (s, _) in enumerate(steps) if s <= t); (s, p), (e, q) = steps[i], steps[i+1]; w = ease((t-s)/(e-s)) if p is not q else 0.; mix = lambda x, y: tuple(x[k]*(1-w)+y[k]*w for k in range(3)) if hasattr(x, '__len__') else x*(1-w)+y*w; return {k: mix(p[k], q[k]) for k in p}


def main(out):
    from rig import face_blend as FB
    out.mkdir(parents=True, exist_ok=True); T.load(); T.setup(SIZE, 14); t0 = T.head()+Vector((0, .03, -.035)); T.lights(t0); T.person(1)
    for f in range(int(LENGTH*FPS)):
        p = out/f'{f:04d}.jpg'
        if p.exists():
            continue
        t = f/FPS; smile = ease((t-9.1)/.6)*(1-ease((t-10.4)/.5)); shut = max((1-abs(t-c)/.14 for c in (2.7, 5.5, 8.6)), default=0.); K.put({**at(t), 'feel': 1.}); FB.apply({**{k: x*smile for k, x in SMILE.items()}, **{f'eyeBlink{s}': max(shut, 0.) for s in ('Left', 'Right')}}); T.camera(t0, 22*math.cos(t/LENGTH*2*math.pi), .72, 85); T.shot(p); print('PIC', f, flush=True)


if __name__ == '__main__':
    main(Path(sys.argv[1]))
