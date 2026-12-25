"""Render the R4.1 review sheets from the real model. python review/make_sheets.py [sheet ...]   (bpy wheel, about 15 minutes for all)
Nothing is retouched: every picture is a Cycles render of the body master with the stated slider values, labels are added below or above."""
import sys
import tempfile
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, str(Path(__file__).resolve().parent))
from stage import Stage, HERE                                                               # noqa: E402
OUT = HERE/'review/sheets'; OUT.mkdir(exist_ok=True); T = Path(tempfile.mkdtemp()); S = Stage(samples=24); M = S.m            # these sheets show the approved R4.1 controls only
MUS = [b for b in M.data.bases('muscle') if M.data.controls[b]['stage'] == 'R4.1']; FAT = list(M.data.bases('fat')); mix = lambda m, f: {k: a for k, a in {**{b: m for b in MUS}, **{b: f for b in FAT}}.items() if a}
FONT = lambda z, bold=False: ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans%s.ttf' % ('-Bold' if bold else ''), z)
BG, INK, SOFT = (38, 39, 41), (240, 240, 238), (170, 172, 174)
size = lambda t, s=None: {k: M.measure(s or {}, tissue=t)[v]*100 for k, v in dict(arm='upper_arm_circ', waist='waist_circ', hips='hip_circ', thigh='thigh_circ').items()}


def match(ks, g, cm):
    lo, hi = 0., 1.
    for _ in range(20):
        a = (lo+hi)/2; lo, hi = (a, hi) if size({k: a for k in ks})[g] < cm else (lo, a)
    return {k: round(a, 3) for k in ks}


def shot(state, view, center, height, cell, light='relief', cover=None):
    S.coverage(*(cover or (.755, .275))); S.state(*state); S.shot(T/'t.png', view, center, height, cell, light); return Image.open(T/'t.png').convert('RGB')


def sheet(name, title, sub, cols, rows, cell, light='relief', cover=None, rgb=None):
    """cols: (head, caption lines, state). rows: (row label, view, center, height)."""
    n = max(len(c[1]) for c in cols); top, head, gap = 104, 40+25*n, 8; W = len(cols)*(cell[0]+gap)+gap; im = Image.new('RGB', (W, top+head+len(rows)*(cell[1]+gap)+gap), BG); d = ImageDraw.Draw(im)
    d.text((22, 18), title, font=FONT(34, True), fill=INK); d.text((22, 64), sub, font=FONT(20), fill=SOFT)
    for i, (h, cap, st) in enumerate(cols):
        x = gap+i*(cell[0]+gap); d.text((x+12, top), h, font=FONT(24, True), fill=INK)
        for j, c in enumerate(cap):
            d.text((x+12, top+32+25*j), c, font=FONT(19), fill=SOFT)
        for r, (lab, view, center, height, *move) in enumerate(rows):
            S.field(rgb[i] if rgb else heat(np.linalg.norm(M.deform(*st)[0]-M.deform(st[0], {})[0], axis=1)*1e3/move[0]) if move else None); im.paste(shot(st, view, center, height, cell, light, cover), (x, top+head+r*(cell[1]+gap)))
            if lab and i == 0:
                d.text((x+12, top+head+r*(cell[1]+gap)+10), lab, font=FONT(18), fill=(225, 225, 222))
    S.field(None); im.save(OUT/f'{name}.jpg', quality=91); print(name, im.size, flush=True)


g = lambda t, *k, s=None: [f'{n} {size(t, s)[n]:.1f} cm' for n in k]; two = lambda t, s=None: [', '.join(g(t, 'arm', 'waist', s=s)), ', '.join(g(t, 'hips', 'thigh', s=s))]
kg = lambda t: '%+.1f kg muscle, %+.1f kg fat' % (lambda c: (c['muscle_kg'], c['fat_kg']))(M.composition({}, t))
pick = lambda ks, a: {k: a for k in ks}
ARM, LEG = ['muscle_deltoid', 'muscle_biceps', 'muscle_triceps'], ['muscle_quadriceps', 'muscle_hamstrings', 'muscle_adductors']


def s01():
    c = [('Default', {}), ('Athletic', mix(.6, -.3)), ('Strong', mix(1., 0.)), ('Soft', mix(0., .5)), ('Full', mix(.3, 1.))]
    sheet('R4_1_01_builds', 'Five builds from the same approved body', 'Only muscle and fat sliders change. Height, bones, face, hands and feet stay the same. Added mass is an estimate.', [(n, two(t)+[kg(t) if t else 'approved master, unchanged'], ({}, t)) for n, t in c],
          [('front', 'front', (0, 0, .87), 1.80), ('left side', 'left', (0, 0, .87), 1.80), ('back', 'back', (0, 0, .87), 1.80)], (430, 700))


def s02():
    q0 = size({}); a, t, h = q0['arm']+3, q0['thigh']+3.5, q0['hips']+3; ims = []
    for name, ks, fk, key, cm, rows, cover in (('arm', ARM[1:], ['fat_upper_arm'], 'arm', a, [('front', 'front', (.27, 0, 1.385), .20), ('back', 'back', (.27, 0, 1.385), .20)], (.755, .15)), ('thigh', LEG, ['fat_thigh'], 'thigh', t, [('front', 'front', (0, 0, .70), .54), ('left side', 'left', (0, 0, .70), .54)], (.84, .275)), ('hips', ['muscle_gluteal'], ['fat_gluteal'], 'hips', h, [('left side', 'left', (0, .02, .91), .42), ('back left', 'back_left', (0, .02, .91), .42)], None)):
        m, f = match(ks, key, cm), match(fk, key, cm); lab = dict(arm='upper arm', thigh='thigh', hips='hips')[name]
        cols = [('Default', [f'{lab} {q0[key]:.1f} cm'], ({}, {})), ('More muscle', [f'{lab} {size(m)[key]:.1f} cm, sliders at {m[ks[0]]:.2f}'], ({}, m)), ('More fat', [f'{lab} {size(f)[key]:.1f} cm, slider at {f[fk[0]]:.2f}'], ({}, f))]
        rows.append(('where the skin moved: blue 0, yellow 8 mm', *rows[1 if name != 'hips' else 0][1:], 8.)); sheet(f'R4_1_02_same_size_{name}', f'Same {lab} size, muscle or fat', 'Middle and right have the same tape measure.', cols, rows, (620, 330) if name == 'arm' else (620, 560), cover=cover)


def s03():
    c = [('Default', {}), ('Muscle 0.5', pick(ARM, .5)), ('Muscle 1', pick(ARM, 1.)), ('Fat 1', pick(['fat_upper_arm'], 1.)), ('Both 1', pick(ARM+['fat_upper_arm'], 1.)), ('Muscle and fat -1', pick(ARM+['fat_upper_arm'], -1.))]
    sheet('R4_1_03_shoulder_arm', 'Shoulder and upper arm', 'Shoulder, front and back of the upper arm.', [(n, g(t, 'arm'), ({}, t)) for n, t in c], [('front', 'front', (.255, 0, 1.385), .215), ('back', 'back', (.255, 0, 1.385), .215), ('from above', 'above', (.24, .03, 1.385), .23)], (520, 300), cover=(.755, .15))


def s04():
    c = [('Default', {}), ('Muscle 0.5', pick(LEG, .5)), ('Muscle 1', pick(LEG, 1.)), ('Fat 0.5', pick(['fat_thigh'], .5)), ('Fat 1', pick(['fat_thigh'], 1.)), ('Muscle and fat -1', pick(LEG+['fat_thigh'], -1.))]
    sheet('R4_1_04_thigh', 'Thigh', 'Front, back and inside of the thigh.', [(n, g(t, 'thigh'), ({}, t)) for n, t in c], [('front', 'front', (0, 0, .69), .56), ('left side', 'left', (0, 0, .69), .56), ('back', 'back', (0, 0, .69), .56)], (470, 520), cover=(.84, .275))


def s05():
    c = [('Default', {}), ('Abdominals 1', pick(['muscle_abdominal'], 1.)), ('Fat -1', pick(['fat_abdomen'], -1.)), ('Fat 0.5', pick(['fat_abdomen'], .5)), ('Fat 1', pick(['fat_abdomen'], 1.))]
    sheet('R4_1_05_belly_waist', 'Belly and waist', 'The belly ends below the bust and above the groin.', [(n, g(t, 'waist'), ({}, t)) for n, t in c], [('front', 'front', (0, 0, 1.10), .56), ('front left', 'front_left', (0, 0, 1.10), .56), ('left side', 'left', (0, 0, 1.10), .56)], (520, 480))


def s06():
    c = [('Default', {}), ('Muscle 0.5', pick(['muscle_gluteal'], .5)), ('Muscle 1', pick(['muscle_gluteal'], 1.)), ('Fat 0.5', pick(['fat_gluteal'], .5)), ('Fat 1', pick(['fat_gluteal'], 1.))]
    sheet('R4_1_06_glutes_hips', 'Glutes and hips', 'Muscle sits higher and rounder, fat sits lower and wider.', [(n, g(t, 'hips'), ({}, t)) for n, t in c], [('left side', 'left', (0, .02, .91), .44), ('back left', 'back_left', (0, .02, .91), .44)], (520, 520))


def tint(c, k=1.):
    return np.asarray(c, float)*k


def heat(w):
    s = np.array([[.10, .16, .29], [.20, .30, .57], [.08, .62, .64], [.65, .78, .34], [.99, .89, .38]]); x = np.linspace(0, 1, 5); c = np.stack([np.interp(np.clip(w, 0, 1), x, s[:, i]) for i in range(3)], 1); return np.where(c <= .04045, c/12.92, ((c+.055)/1.055)**2.4)


def hue(i, s=.62, v=.92):
    import colorsys
    return np.array(colorsys.hsv_to_rgb((i*.381966+.02) % 1, s, v))**2.2


def mixmap(pre):
    F = M.data.fields; names = sorted({k[:-2] for k in F if k.startswith(pre)}); num = np.zeros((len(M.base), 3)); den = np.zeros(len(M.base)); key = []
    for j, k in enumerate(names):
        w = np.maximum(F[k+'_L'], F[k+'_R']).astype(float)**2; num += w[:, None]*hue(j); den += w; key.append((k.split('__')[1].replace('_', ' '), hue(j)))
    a = np.clip(den, 0, 1)[:, None]; return num/np.maximum(den, 1e-6)[:, None]*a+.22*(1-a), key


def plain(on):
    """False colours are shown without the photographic tone curve, so that they match the legend."""
    v = S.s.view_settings; v.look = 'None'; v.view_transform = 'Standard' if on else 'AgX'; v.exposure = -1.75 if on else 0.
    if not on:
        v.look = 'AgX - Medium High Contrast'


def s07():
    plain(True)
    F = M.data.fields; t = lambda k: F['tissue__'+k].astype(float); top = 45.; vid = F['id__volume_group'].astype(int); vol = np.array([hue(k) for k in range(vid.max()+1)])[vid]
    c = [('Muscle areas', ['34 muscles per side'], mixmap('muscle__')[0]), ('Fat areas', ['16 areas per side'], mixmap('fat__')[0]), ('Bone influence', ['blue 0, yellow 1'], heat(t('skeletal_influence'))), ('Skin attachment', ['yellow: skin tied down'], heat(t('skin_attachment'))),
         ('Tissue mobility', ['yellow: moves most'], heat(t('mobility'))), ('Thickness to bone', [f'blue 0, yellow {top:.0f} mm or more'], heat(t('thickness_mm')/top)), ('Volume groups', ['20 groups that keep volume'], vol)]
    sheet('R4_1_07_tissue_data', 'Tissue data on the body', 'Engineering and art proxies, not medical data. Every field can be shown, painted and exported in the Tissue Lab.', [(n, k, ({}, {})) for n, k, _ in c], [('front', 'front', (0, 0, .87), 1.80), ('back', 'back', (0, 0, .87), 1.80)], (400, 700), light='studio', rgb=[r for *_, r in c]); plain(False)


def s08():
    rgb, key = mixmap('muscle__'); cell = (900, 980); plain(True); S.field(rgb); a = [shot(({}, {}), v, (0, 0, .87), 1.80, cell, 'studio') for v in ('front', 'back')]; S.field(None); plain(False); W = 2*cell[0]+520; im = Image.new('RGB', (W, 104+cell[1]+10), BG); d = ImageDraw.Draw(im)
    d.text((22, 18), 'Muscle areas on the skin', font=FONT(34, True), fill=INK); d.text((22, 64), 'Outline of each muscle as it can be seen from outside, placed by hand on this sculpt. Not a medical atlas.', font=FONT(20), fill=SOFT)
    for i, p in enumerate(a):
        im.paste(p, (i*cell[0], 104))
    v0 = np.asarray(M.base, float); tr = np.asarray(M.tri); fn = np.cross(v0[tr[:, 1]]-v0[tr[:, 0]], v0[tr[:, 2]]-v0[tr[:, 0]]); nm = np.zeros_like(v0)
    for j in range(3):
        np.add.at(nm, tr[:, j], fn)
    ny = nm[:, 1]/np.linalg.norm(nm, axis=1); px = cell[1]/1.80
    for i, (n, c) in enumerate(key):                               # number at the middle of each muscle, in the view that shows it best
        F = M.data.fields; ks = [f"muscle__{n.replace(' ', '_')}_{e}" for e in 'LR']; see = [(np.clip(-ny*k, 0, 1)*(F[ks[0]] > .5)).sum() for k in (1, -1)]; back = int(see[1] > see[0]); side = 0 if i % 2 else 1
        w = (F[ks[side]] > .5)*np.clip((ny if back else -ny)-.05, 0, 1); at = (v0*w[:, None]).sum(0)/w.sum(); q = v0[w > 0]; at = q[np.linalg.norm(q-at, axis=1).argmin()]
        x, y = cell[0]*(.5+back)+(-1 if back else 1)*at[0]*px, 104+cell[1]/2-(at[2]-.87)*px; d.ellipse((x-11, y-11, x+11, y+11), fill=(25, 26, 28)); d.text((x, y), str(i+1), font=FONT(13, True), fill=(255, 255, 255), anchor='mm')
    for i, (n, c) in enumerate(key):
        y = 112+i*28; d.rectangle((2*cell[0]+30, y+3, 2*cell[0]+52, y+22), fill=tuple(int(255*x**(1/2.2)) for x in c)); d.text((2*cell[0]+64, y), f'{i+1}  {n}', font=FONT(19), fill=INK)
    im.save(OUT/'R4_1_08_muscle_map.jpg', quality=91); print('08', im.size)


def s09():
    P = M.params; pickp = lambda q: {k: v for k, v in q.items() if k in P}; body = [('Tall, long legs', pickp(dict(height=.8, leg_length=.5))), ('Short', pickp(dict(height=-.9))), ('Broad frame', pickp(dict(body_width=.7, shoulder_width=.6, pelvis_width=.5, rib_width=.4))), ('Narrow frame', pickp(dict(body_width=-.7, shoulder_width=-.5, pelvis_width=-.5)))]
    print(body); cols = []
    for n, b in body:
        for tn, t in (('as is', {}), ('strong', mix(1., 0.)), ('soft', mix(0., .6))):
            cols.append((n if tn == 'as is' else '', [tn]+two(t, b), (b, t)))
    sheet('R4_1_09_other_bodies', 'The same tissue on other body types', 'Body Lab sliders and tissue sliders together.', cols, [('front', 'front', (0, 0, .87), 1.92), ('left side', 'left', (0, 0, .87), 1.92)], (300, 560))


def s10():
    c = [('All muscle 1, all fat 1', mix(1., 1.), {}), ('Everything -1', mix(-1., -1.), {}), ('Left only: muscle 1, thigh fat 0.5', {**{b+'_l': 1. for b in MUS}, 'fat_thigh_l': .5}, {})]
    sheet('R4_1_10_extremes', 'Slider ends', 'The far ends of the range. They pass the geometry check, but they are not meant as finished characters.', [(n, two(t, s), (s, t)) for n, t, s in c], [('front', 'front', (0, 0, .87), 1.80), ('back', 'back', (0, 0, .87), 1.80), ('left side', 'left', (0, 0, .87), 1.80)], (560, 700))


def s11():
    spots = [('Side of the chest, right', (-1, -.25, 0), (-.112, -.045, 1.285), .09), ('Armpit, left', (.35, -1, -.55), (.151, .001, 1.372), .09), ('Back, right of the spine', (-.2, 1, .1), (-.022, .063, 1.278), .09), ('Ankle, right', (-1, -.6, .3), (-.145, .02, .118), .13), ('Ankle, right, inside', (.6, 1, .3), (-.125, .03, .118), .13)]; cell = (420, 420); im = Image.new('RGB', (len(spots)*428+8, 104+44+428), BG); d = ImageDraw.Draw(im)
    d.text((22, 18), 'Small faults already in the approved master', font=FONT(34, True), fill=INK); d.text((22, 64), 'Default body, all tissue sliders at zero. Not caused by this stage and not changed. A repair moves a few vertices and needs your approval.', font=FONT(20), fill=SOFT)
    for i, (n, view, c, h) in enumerate(spots):
        im.paste(shot(({}, {}), view, c, h, cell), (8+i*428, 148)); d.text((20+i*428, 112), n, font=FONT(22, True), fill=INK)
    im.save(OUT/'R4_1_11_faults_in_master.jpg', quality=91); print('11', im.size)


if __name__ == '__main__':
    raise SystemExit('The approved sheets are kept as they are. To render them again, check out the Git tag r4.1-approved.')
    for k in (sys.argv[1:] or [f'{i:02d}' for i in range(1, 12)]):
        globals()['s'+k]()
