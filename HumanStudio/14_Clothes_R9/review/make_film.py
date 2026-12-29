"""Film of the outfits: python review/make_film.py FOLDER [only these parts]. Cycles renders of the real models from HS_Character.blend, always dressed. Needs ffmpeg. Pictures that exist are not made again.
Four parts, two views side by side: two walks, the run, and one figure that turns into others while the outfits follow."""
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import make_sheets as M                                                                    # noqa: E402
from bench import *                                                                        # noqa: E402,F403

OUT = Path(sys.argv[1]); SIZE = (500, 870); FPS = 30; T_ = ('Slim', 'Model', 'Full curves', 'Heavier')
VIEW = {'walk_a': (28, .95, 2.06), 'walk_b': (24, .92, 2.0), 'run': (52, .97, 2.12), 'figure': (20, .93, 1.98)}
CLIPS = {'walk_a': (('qipao_armor',), ('casual', 'coat')), 'walk_b': (('qipao_flower',), ('knit',)), 'run': (('rogue',), ('qipao_armor',)), 'figure': (('casual',), ('qipao_armor',))}


def values(n):
    if M.FIG[n] is None:
        _, t, b = next(x for x in W.LOOKS if x[0] == n); return t, b
    return M.FIG[n]


def between(u):
    """Sliders on the way from one figure to the next, u: 0 .. number of figures-1"""
    i = min(int(u), len(T_)-2); w = u-i; w = w*w*(3-2*w); (a, b), (c, d) = values(T_[i]), values(T_[i+1]); f = lambda p, q: {k: p.get(k, 0.)*(1-w)+q.get(k, 0.)*w for k in {*p, *q}}; return f(a, c), f(b, d)


def render(folder, n):
    f = folder/f'{n:03d}.jpg'
    if not f.exists():
        shot(f)


if __name__ == '__main__':
    studio(SIZE, 10, True); s.cycles.max_bounces = 4
    for c, who in CLIPS.items():
        if sys.argv[2:] and c not in sys.argv[2:]:
            continue
        for k, n in enumerate(who):
            d = OUT/f'{c}_{k}'; d.mkdir(parents=True, exist_ok=True); camera(*VIEW[c]); wear(); M.person('Full curves' if n == ('knit',) else 'Model'); wear(*n)
            if c == 'figure':
                P.play(s, 'Standing')
                for i in range(30):
                    if not (d/f'{i:03d}.jpg').exists():
                        figure(*between(i/29*(len(T_)-1))); wear(*n); pose('Standing'); render(d, i)
            else:
                act = 'Run' if c == 'run' else 'Walk'; m = V.LENGTH[act]
                if len(list(d.glob('*.jpg'))) < m:
                    move(act)
                    for i in range(m):
                        s.frame_set(i+1); render(d, i)
            print('CLIP', c, k, flush=True)
    if sys.argv[2:]:
        sys.exit()
    parts = []
    for c in CLIPS:                                                  # loops three times, the figure there and back
        n = len(list((OUT/f'{c}_0').glob('*.jpg'))); order = [*range(n), *range(n-2, 0, -1)] if c == 'figure' else [*range(n)]*(3 if c != 'run' else 5)
        for k in (0, 1):
            (OUT/f'{c}_{k}.txt').write_text(''.join(f"file '{OUT/f'{c}_{k}'/f'{i:03d}.jpg'}'\nduration {1/(15 if c == 'figure' else FPS)}\n" for i in order))
        f = OUT/f'{c}.mp4'; subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'concat', '-safe', '0', '-i', str(OUT/f'{c}_0.txt'), '-f', 'concat', '-safe', '0', '-i', str(OUT/f'{c}_1.txt'), '-filter_complex', f'[0][1]hstack,fps={FPS},format=yuv420p', '-c:v', 'libx264', '-crf', '20', '-preset', 'slow', str(f)], check=True); parts.append(f)
    (OUT/'all.txt').write_text(''.join(f"file '{p}'\n" for p in parts)); f = HERE/'review/sheets/R9_5_Clothes.mp4'; subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'concat', '-safe', '0', '-i', str(OUT/'all.txt'), '-c', 'copy', '-movflags', '+faststart', str(f)], check=True); print('FILM', f, f.stat().st_size)
