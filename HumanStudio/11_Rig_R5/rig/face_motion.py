"""What the face does: ready expressions, blinking, eye movement, speech. Rules only, no recorded motion. NumPy only.
A take is {control: values per frame}; 'side' and 'up' are the gaze in degrees, 'head' has three turns of the head in degrees (nod, tilt, turn)."""
import gzip
import re
from pathlib import Path

import numpy as np

from .face import both

HERE = Path(__file__).resolve().parents[1]; FPS = 30
# strengths of single movements; a name without Left or Right means both sides. Small differences left and right keep a face alive
EXPRESSIONS = {
    'Neutral': {},
    'Soft smile': dict(mouthSmileLeft=.42, mouthSmileRight=.36, cheekSquint=.22, eyeSquint=.08, mouthDimple=.15, browOuterUp=.05),
    'Smile': dict(mouthSmileLeft=.72, mouthSmileRight=.68, mouthUpperUp=.32, mouthLowerDown=.22, jawOpen=.05, cheekSquint=.45, eyeSquint=.15, mouthStretch=.12, browOuterUp=.10),
    'Laugh': dict(mouthSmileLeft=.88, mouthSmileRight=.84, jawOpen=.36, mouthUpperUp=.42, mouthLowerDown=.30, cheekSquint=.78, eyeSquint=.32, noseSneer=.10, browInnerUp=.18, browOuterUp=.15),
    'Surprise': dict(browInnerUp=.85, browOuterUp=.80, eyeWide=.75, jawOpen=.34, mouthFunnel=.22, mouthUpperUp=.12),
    'Sad': dict(browInnerUp=.80, browDown=.18, mouthFrown=.55, mouthShrugLower=.35, eyeSquint=.18, eyeBlink=.12, mouthPress=.12, up=-7.),
    'Angry': dict(browDown=1.35, noseSneerLeft=.45, noseSneerRight=.38, eyeSquint=.30, eyeWide=.35, mouthFrown=.38, mouthPress=.60, mouthShrugLower=.35, jawForward=.20),
    'Disgust': dict(noseSneerLeft=.85, noseSneerRight=.70, browDown=.50, mouthUpperUpLeft=.42, mouthUpperUpRight=.28, mouthFrown=.35, cheekSquint=.45, eyeSquint=.30, mouthShrugLower=.25),
    'Fear': dict(browInnerUp=.95, browOuterUp=.35, browDown=.30, eyeWide=.95, jawOpen=.16, mouthStretch=.55, mouthLowerDown=.30, mouthFrown=.15),
    'Wink': dict(eyeBlinkLeft=1., cheekSquintLeft=.75, eyeSquintLeft=.40, mouthSmileLeft=.62, mouthSmileRight=.28, mouthDimpleLeft=.30, browDownLeft=.15, browOuterUpRight=.22),
    'Kiss': dict(mouthPucker=1.05, mouthShrugLower=.30, mouthPress=.15, eyeBlink=.32, cheekSquint=.12, browInnerUp=.12),
    'Doubt': dict(browOuterUpLeft=.80, browInnerUpLeft=.42, browDownRight=.62, eyeSquintRight=.38, mouthLeft=.18, mouthPress=.30, mouthDimpleRight=.35, side=-9.),
    'Thinking': dict(browDown=.32, browInnerUp=.22, mouthPress=.42, mouthPucker=.16, mouthRight=.22, eyeSquint=.15, side=14., up=9.),
    'Proud': dict(mouthSmileLeft=.40, mouthSmileRight=.10, mouthDimpleLeft=.45, mouthPress=.18, eyeBlink=.22, eyeSquint=.12, browOuterUpLeft=.25, mouthShrugLower=.12),
    'Dreamy': dict(eyeBlink=.36, mouthSmile=.18, jawOpen=.05, mouthUpperUp=.10, browInnerUp=.20, up=3.),
    'Eyes closed': dict(eyeBlink=1., mouthSmile=.10, browInnerUp=.05)}


def expression(name, strength=1.):
    return {k: a*strength for k, a in both(EXPRESSIONS[name]).items()}


# ---- eyes ---------------------------------------------------------------------------------------------------------------
def blink_curve(n, at, fps=FPS, depth=1.):
    """One blink: about 90 ms down, 40 ms closed, 170 ms up."""
    t = np.arange(n)/fps-at; s = lambda x: x*x*(3-2*x); return depth*np.where(t < -.09, 0, np.where(t < 0, s(np.clip((t+.09)/.09, 0, 1)), np.where(t < .04, 1., s(np.clip(1-(t-.04)/.17, 0, 1)))))


def alive(n, seed=1, fps=FPS, loop=True, calm=1.):
    """Blinks, small jumps of the eyes, tiny brow and head movement. With loop the end meets the beginning."""
    r = np.random.default_rng(seed); T = n/fps; o = {k: np.zeros(n) for k in ('eyeBlinkLeft', 'eyeBlinkRight', 'side', 'up', 'browInnerUpLeft', 'browInnerUpRight')}; t = np.arange(n)/fps; at, jumps = r.uniform(.8, 1.8), []
    while at < T-.5:
        for k, d in (('eyeBlinkLeft', 0.), ('eyeBlinkRight', .004)):
            o[k] = np.maximum(o[k], blink_curve(n, at+d, fps, r.uniform(.94, 1.)))
        if r.random() < .12 and at < T-1.2:                         # now and then two in a row
            for k in ('eyeBlinkLeft', 'eyeBlinkRight'):
                o[k] = np.maximum(o[k], blink_curve(n, at+.36, fps, .9))
        jumps.append(at-.03); at += r.uniform(2.2, 5.2)
    x, y, now = 0., 0., 0.; times, px, py = [0.], [0.], [0.]
    while now < T-.7:
        now += r.uniform(.45, 1.9); far = r.random() < .22; x, y = r.normal(0, 5.5 if far else 1.3)*calm, r.normal(0, 2.6 if far else .8)*calm; near = [j for j in jumps if abs(j-now) < .35]; now = near[0] if near and near[0] > times[-1]+.1 else now
        if now > T-.45:
            break
        times.append(now); px.append(np.clip(x, -14, 14)); py.append(np.clip(y, -8, 7))
    if loop:
        times.append(T-.35); px.append(0.); py.append(0.)
    for k, p in (('side', px), ('up', py)):                         # a jump takes about 45 ms, then the eye rests with a very slow drift
        for i in range(1, len(times)):
            o[k] += (p[i]-p[i-1])*np.clip((t-times[i])/.045, 0, 1)
        o[k] += wave(n, r, fps, .25)*calm
    o['browInnerUpLeft'] = o['browInnerUpRight'] = .05*np.clip(wave(n, r, fps, 1.), 0, 1); o['head'] = np.stack([wave(n, r, fps, .9), wave(n, r, fps, .7), wave(n, r, fps, 1.3)+.10*slow(o['side'], fps, .5)], 1)*calm; return o


def wave(n, r, fps, size):
    """Slow smooth noise that starts and ends at zero and repeats without a step."""
    t = np.arange(n)/n*2*np.pi; k = max(1, int(round(n/fps/5))); return size*sum(r.normal(0, 1)/(i+1)*(np.sin((k+i)*t+p)-np.sin(p)) for i, p in enumerate(r.uniform(0, 6.28, 3)))/1.6


def slow(x, fps, sec):
    w = np.hanning(max(3, int(sec*fps*2)|1)); w /= w.sum(); return np.convolve(np.pad(x, len(w)//2, mode='edge'), w, 'valid')


# ---- speech -------------------------------------------------------------------------------------------------------------
V = lambda jaw=0., up=0., low=0., **k: dict(jawOpen=jaw, mouthUpperUp=up, mouthLowerDown=low, **k)
SOUNDS = {
    'AA': V(.36, .14, .16), 'AE': V(.29, .22, .20, mouthStretch=.18, mouthSmile=.08), 'AH': V(.20, .15, .14), 'AO': V(.28, .06, .10, mouthFunnel=.34, mouthPucker=.14), 'EH': V(.21, .20, .18, mouthStretch=.14), 'ER': V(.12, .08, .08, mouthFunnel=.26, mouthPucker=.14),
    'IH': V(.12, .18, .16, mouthStretch=.12), 'IY': V(.07, .20, .18, mouthSmile=.20, mouthStretch=.20), 'UH': V(.13, .06, .08, mouthFunnel=.28, mouthPucker=.24), 'UW': V(.07, .02, .04, mouthPucker=.62, mouthFunnel=.18),
    'P': dict(jawOpen=.05, mouthClose=.05, mouthPress=.34, mouthRollLower=.13, mouthRollUpper=.08), 'F': V(.05, .26, .0, mouthRollLower=.40, mouthShrugLower=.12), 'TH': V(.11, .16, .16, tongueOut=.24), 'T': V(.07, .17, .17, HS_tongueUp=.8), 'L': V(.12, .15, .13, HS_tongueUp=1.),
    'S': V(.03, .20, .22, mouthStretch=.12, mouthSmile=.06), 'SH': V(.06, .14, .14, mouthFunnel=.44, mouthPucker=.16), 'K': V(.12, .12, .12), 'R': V(.07, .06, .08, mouthFunnel=.30, mouthPucker=.24), 'W': V(.04, .0, .03, mouthPucker=.68, mouthFunnel=.14), 'Y': V(.06, .16, .16, mouthSmile=.16, mouthStretch=.12), 'HH': V(.14, .12, .12), '_': {}}
SAME = {'B': 'P', 'M': 'P', 'V': 'F', 'DH': 'TH', 'D': 'T', 'N': 'T', 'Z': 'S', 'ZH': 'SH', 'CH': 'SH', 'JH': 'SH', 'G': 'K', 'NG': 'K', 'AX': 'AH'}
GLIDE = {'AW': ('AA', 'UW'), 'AY': ('AA', 'IY'), 'EY': ('EH', 'IY'), 'OW': ('AO', 'UW'), 'OY': ('AO', 'IY')}
STRONG = {'P': 6., 'F': 3.2, 'W': 2.8, 'UW': 2.2, 'AO': 1.3, 'SH': 2., 'S': 1.4, 'TH': 1.4, 'K': .45, 'HH': .3, 'T': .8, '_': .9}       # how much a sound insists on its shape against its neighbours
VOWEL = {'AA', 'AE', 'AH', 'AO', 'EH', 'ER', 'IH', 'IY', 'UH', 'UW', *GLIDE, 'AX'}
LETTERS = dict(a='AE', b='B', c='K', d='D', e='EH', f='F', g='G', h='HH', i='IH', j='JH', k='K', l='L', m='M', n='N', o='AA', p='P', q='K', r='R', s='S', t='T', u='AH', v='V', w='W', x='K S', y='IY', z='Z'); PAIRS = dict(sh='SH', ch='CH', th='TH', ph='F', oo='UW', ee='IY', ea='IY', ou='AW', ow='OW', ai='EY', ay='EY', ck='K', qu='K W', ng='NG')
DIGITS = 'zero one two three four five six seven eight nine'.split(); _words = {}


def words():
    if not _words:
        with gzip.open(HERE/'data/Words_CMUdict.txt.gz', 'rt', encoding='utf8') as f:
            for l in f:
                if l[0] != '#' and len(l) > 1:
                    k, _, p = l.partition(' '); _words[k] = p.split()
    return _words


def spell(w):
    """A word that is not in the dictionary, letter by letter."""
    o, i = [], 0
    while i < len(w):
        if w[i:i+2] in PAIRS:
            o += PAIRS[w[i:i+2]].split(); i += 2
        else:
            o += LETTERS.get(w[i], '').split(); i += 1
    return o


def sounds(text, rate=1.):
    """English text -> [(sound, start, end, stress)] in seconds, timed by rule."""
    D = words(); o, t = [], .12; text = re.sub(r'\d', lambda m: ' '+DIGITS[int(m[0])]+' ', text.lower())
    for w in re.findall(r"[a-z']+|[.,;:!?]", text):
        if not w[0].isalpha() and w[0] != "'":
            d = {',': .20, ';': .28, ':': .28}.get(w, .42)/rate; o.append(('_', t, t+d, 0)); t += d; continue
        p = D.get(w) or D.get(w.strip("'")) or spell(w)
        for i, x in enumerate(p):
            s = int(x[-1]) if x[-1].isdigit() else 0; x = x.rstrip('012'); d = ((.135 if s == 1 else .085)*(1.25 if x in GLIDE else 1.) if x in VOWEL else .062 if x in 'TDNLRG' else .078)/rate; d *= 1.18 if i >= len(p)-2 else 1.; o.append((x, t, t+d, s)); t += d
    return o


def speech(track, n=None, fps=FPS, energy=1.35, seed=3):
    """Mouth, brows, blinks and head for a list of sounds. Neighbouring sounds melt into each other: every sound has a bell of influence
    round its middle, after Cohen and Massaro. Lips that have to touch (p, b, m) or the lip on the teeth (f, v) win against the vowels."""
    parts = []
    for x, a, b, s in track:
        x = x.upper()
        if x in GLIDE:
            m = a+(b-a)*.55; parts += [(GLIDE[x][0], a, m, s), (GLIDE[x][1], m, b, 0)]
        else:
            x = SAME.get(x, x if x in SOUNDS else '_'); parts.append((x, a, b, s))
    end = parts[-1][2] if parts else 0.; n = n or int(np.ceil((end+.5)*fps)); t = np.arange(n)/fps; S = [both(SOUNDS[x[0]]) for x in parts]; keys = sorted({k for q in S for k in q}); num = {k: np.zeros(n) for k in keys}; den = np.full(n, 1e-6)
    for (x, a, b, s), q in zip(parts, S):
        c, h = (a+b)/2, max((b-a)/2, .03); w = STRONG.get(x, 1.)*np.exp(-np.abs((t-c)/(h*.95+.018))**1.8); den += w; g = energy*(1.18 if s == 1 else 1.) if x in ('AA', 'AE', 'AH', 'AO', 'EH', 'ER', 'IH', 'IY', 'UH', 'UW') else 1.
        for k, v in q.items():
            num[k] += w*v*(g if k in ('jawOpen', 'mouthUpperUpLeft', 'mouthUpperUpRight', 'mouthLowerDownLeft', 'mouthLowerDownRight') else 1.)
    rest = .10; o = {k: num[k]/(den+rest*np.exp(-den*8)) for k in keys}
    shut = np.zeros(n)
    for x, a, b, s in parts:                                       # closed lips are closed
        if x == 'P':
            c, h = (a+b)/2, max((b-a)/2, .035); shut = np.maximum(shut, np.clip(1.6-np.abs(t-c)/h, 0, 1))
    shut = shut*shut*(3-2*shut); o.setdefault('mouthClose', np.zeros(n))
    for k in o:
        if k.startswith(('mouthUpperUp', 'mouthLowerDown', 'mouthFunnel')):
            o[k] = o[k]*(1-shut)
    o['mouthClose'] = np.maximum(o['mouthClose']*0., o.get('jawOpen', np.zeros(n))*shut)
    r = np.random.default_rng(seed); brow, nod, turn = np.zeros(n), np.zeros(n), np.zeros(n); last = -1.
    for x, a, b, s in parts:                                       # stressed words lift the brows and nod the head
        if s == 1 and a-last > .55 and r.random() < .75:
            last = a; bell = np.exp(-((t-a-.05)/.16)**2); brow += r.uniform(.12, .34)*bell; nod += r.uniform(.6, 2.2)*np.exp(-((t-a-.08)/.20)**2); turn += r.normal(0, 1.6)*np.exp(-((t-a)/.55)**2)
    for k, f in (('browInnerUpLeft', 1.), ('browInnerUpRight', .96), ('browOuterUpLeft', .8), ('browOuterUpRight', .7)):
        o[k] = brow*f
    A = alive(n, seed, fps, loop=False, calm=.7); pauses = [a+.05 for x, a, b, s in parts if x == '_' and b-a > .15]; bl = np.zeros(n)
    for p in pauses:
        bl = np.maximum(bl, blink_curve(n, p, fps))
    for k in ('eyeBlinkLeft', 'eyeBlinkRight'):
        o[k] = np.maximum(A[k]*(slow(bl, fps, .8) < .02), bl)
    o['side'], o['up'] = A['side'], A['up']; o['head'] = A['head']*.8+np.stack([nod, .35*turn, turn], 1); e = np.clip((n/fps-t)/.35, 0, 1); return {k: (v*e[:, None] if v.ndim == 2 else v*e) for k, v in o.items()}


def mix(take, name='Neutral', strength=1., fade=.35, fps=FPS):
    """Lay a take over a ready expression. The mouth of the expression gives way while the mouth of the take is busy."""
    base = expression(name, strength); n = len(take['side']); o = {k: v.copy() for k, v in take.items()}; busy = np.clip(slow(np.maximum(take.get('jawOpen', np.zeros(n)), 0)*4, fps, .12), 0, 1)
    for k, a in base.items():
        b = np.full(n, float(a)); b = b*(1-.55*busy) if k.startswith('mouth') else b*(1-busy) if k == 'jawOpen' else b
        o[k] = np.maximum(o[k], b)+.25*np.minimum(o[k], b) if k in o and k not in ('side', 'up') else o[k]+b if k in o else b
    return {k: v if k in ('side', 'up', 'head') else np.clip(v, 0, 1.15) for k, v in o.items()}
