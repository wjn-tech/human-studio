"""Review sheets of the joined figure H1. Every picture is a render of the real models: python review/make_sheets_h1.py [names]"""
import sys
from pathlib import Path

import cv2
import numpy as np

HERE = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(HERE/'review')); sys.dont_write_bytecode = True
from stage_join import Figure                                                              # noqa: E402

OUT = HERE/'review/sheets'; TMP = Path('/tmp/h1'); OUT.mkdir(exist_ok=True, parents=True); TMP.mkdir(exist_ok=True); F = cv2.FONT_HERSHEY_SIMPLEX; n = [0]


def text(im, s, x, y, k=.62, c=(235, 235, 235), t=1):
    cv2.putText(im, s, (x, y), F, k, c, t, cv2.LINE_AA)


def sheet(name, title, note, rows, labels):
    """rows of pictures of equal height; labels[r][c] under the title of each picture"""
    R = []
    for r, l in zip(rows, labels):
        P = []
        for p, q in zip(r, l):
            im = cv2.imread(str(p)); b = np.full((34, im.shape[1], 3), 34, np.uint8); text(b, q, 10, 23, .56); P.append(np.vstack([b, im]))
        R.append(np.hstack(P))
    w = max(r.shape[1] for r in R); R = [cv2.copyMakeBorder(r, 0, 0, 0, w-r.shape[1], cv2.BORDER_CONSTANT, value=(34, 34, 34)) for r in R]; h = np.full((40+26*len(note)+14, w, 3), 24, np.uint8); text(h, title, 14, 32, .85, (255, 255, 255), 2)
    for i, s in enumerate(note):
        text(h, s, 14, 62+26*i, .56, (200, 200, 200))
    cv2.imwrite(str(OUT/f'{name}.jpg'), np.vstack([h, *R]), [cv2.IMWRITE_JPEG_QUALITY, 93]); print('H1', name, flush=True)


def shot(S, view, center, height, size, light='studio'):
    n[0] += 1; p = TMP/f'{n[0]:03d}.png'; S.shot(p, view, center, height, size, light); return p


def measure(S):
    v, _, _, k = S.surface(); top = v[:, 2].max(); m = v[(np.abs(v[:, 0]) < .006) & (k == 0)]; front = m[:, 1].min(); chin = m[m[:, 1] < front+.045][:, 2].min(); return top, top-chin


if __name__ == '__main__':
    want = sys.argv[1:]; do = lambda k: not want or k in want
    if do('sizes') or do('neck') or do('builds') or do('range'):
        S = Figure(clay=True, samples=28)
    if do('sizes'):
        rows, lab = [], []
        for s, t in ((.90, 'A'), (.95, 'B (start value)'), (1., 'C'), (1.05, 'D')):
            S.head(Head_Size=s); top, h = measure(S); rows += [shot(S, 'front', (0, 0, .885), 1.84, (400, 860)), shot(S, 'right', (0, 0, .885), 1.84, (330, 860))]; lab += [f'{t}: size {s:.2f}', f'{top*100:.0f} cm, {top/h:.1f} heads']
        S.head(); r2 = []
        for s in (.90, .95, 1., 1.05):
            S.head(Head_Size=s); r2.append(shot(S, 'front_right', (0, 0, 1.47), .62, (730, 560)))
        S.head(); sheet('H1_1_Head_Size', 'Choose the head size', ['Same body, same face, only the size of the head changes. The old head was as high as B.'], [rows, r2], [lab, ['A', 'B', 'C', 'D']])
    if do('neck'):
        r = [shot(S, v, (0, 0, 1.50), .20, (560, 520), 'relief') for v in ('front', 'front_right', 'right', 'back')]; old = []
        for x in S.names:
            S.s.objects[x].hide_render = False
        S.col['HEAD'].hide_render = True; import bpy; c = bpy.data.collections['OLD HEAD V2 (hidden, moved by Body Lab)']; c.hide_render = False
        old = [shot(S, v, (0, 0, 1.50), .20, (560, 520), 'relief') for v in ('front', 'front_right', 'right', 'back')]; c.hide_render = True; S.col['HEAD'].hide_render = False
        sheet('H1_2_Neck', 'The neck close up, in hard side light', ['Top: new head with the new neck piece. Bottom: old head. The small dents on the right side of the neck are in the body itself and are in both rows.'], [r, old], [['front', '45 degrees', 'side', 'back']]*2)
    if do('range'):
        r1, l1, r2, l2 = [], [], [], []
        for t, k in (('start', {}), ('neck 6 mm shorter (limit)', dict(Neck_Length=-6)), ('neck 10 mm longer', dict(Neck_Length=10)), ('neck 20 mm longer (limit)', dict(Neck_Length=20)), ('head 8 mm forward (limit)', dict(Head_Forward=8))):
            S.head(**k); r1.append(shot(S, 'right', (0, 0, 1.52), .42, (460, 520))); l1.append(t)
        S.head()
        for t, k in (('face: neck width -1', dict(Neck_Width=-1.)), ('face: neck width +0.8', dict(Neck_Width=.8)), ('lower face height -1', dict(Face_LowerHeight=-1.)), ('lower face height +1', dict(Face_LowerHeight=1.)), ('jaw taper +1', dict(Face_JawTaper=1.))):
            S.person(**k); r2.append(shot(S, 'front', (0, 0, 1.52), .42, (460, 520))); l2.append(t)
        S.person(); sheet('H1_5_Sliders', 'The neck follows the sliders by itself', ['Top: sliders of the new Figure tab. Bottom: sliders of Face Lab.'], [r1, r2], [l1, l2])
    if do('builds'):
        sys.path.insert(0, str(HERE.parent/'08_R4_Tissue/blender')); import hs_tissue_lab as T; pre = {a: c for a, b, c in T.PRESETS}; r1, r2, l = [], [], []
        for a in ('SLIM', 'ATHLETIC', 'MUSCULAR', 'SOFT', 'PEAR', 'HEAVY'):
            S.state({}, pre[a]); r1.append(shot(S, 'front', (0, 0, .885), 1.84, (470, 700))); r2.append(shot(S, 'right', (0, 0, .885), 1.84, (470, 700))); l.append(a.capitalize())
        S.state(); sheet('H1_4_Builds', 'The new head on other bodies', ['Known limit: face and neck stay slim on heavy bodies. They do not follow body fat yet.'], [r1, r2], [l, ['']*6])
    if do('faces') or do('characters') or do('hair'):
        S = Figure(clay=False, samples=40); S.s.view_settings.exposure = -.75
    if do('faces'):
        r1, r2, r3 = [], [], []
        for f in (1, 2, 3, 4):
            S.person(f); r1.append(shot(S, 'front', (0, 0, 1.55), .40, (560, 560))); r2.append(shot(S, 'front_right', (0, 0, 1.55), .40, (560, 560))); r3.append(shot(S, 'front', (0, 0, .885), 1.84, (560, 760)))
        S.person(); sheet('H1_3_Four_Faces', 'The four faces on the body', ['The body skin takes the tone of each face. Hair is off here, the colour on the scalp belongs to the hair.'], [r1, r2, r3], [[f'Face {i}' for i in (1, 2, 3, 4)], ['']*4, ['']*4])
    if do('characters'):
        names = sorted(p.stem for p in (HERE.parent/'01_Face_R9/characters').glob('*.json')); P = [shot(S.person(k), 'front', (0, 0, 1.55), .42, (400, 420)) for k in names]
        S.person(); sheet('H1_6_Characters', 'The 12 starter characters on the body', ['All 12 use the same body and the same neck piece.'], [P[:6], P[6:]], [names[:6], names[6:]])
    if do('hair'):
        S.hair(True); r1, r2 = [], []
        for f in (1, 2, 3, 4):
            S.person(f); r1.append(shot(S, 'front', (0, 0, 1.50), .56, (560, 560))); r2.append(shot(S, 'right', (0, 0, 1.50), .56, (560, 560)))
        S.hair(False); sheet('H1_7_Hair_Problem', 'The hair of the face file does not work on a full figure yet', ['It was made for portraits: the top is cut off flat and the crown is missing. The file therefore opens with the hair hidden.'], [r1, r2], [[f'Face {i}' for i in (1, 2, 3, 4)], ['']*4])
