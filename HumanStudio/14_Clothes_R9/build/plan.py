"""What every piece of the six outfits is made of, what holds on the body, what hangs, and which parts are hard. Decided by looking at the pieces and at their metal maps.
x: places in the fitting pose, d: distance to the skin, n: direction. Result of `what`: (kind, hold 0..1, distance of the carriers)"""
import cv2
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

KINDS = ('knit', 'jersey', 'denim', 'canvas', 'gabardine', 'satin', 'brocade', 'leather', 'metal', 'box', 'tassel')
ss = lambda x: np.clip(x, 0, 1)**2*(3-2*np.clip(x, 0, 1))
near = lambda d, a=.012, b=.045: 1-ss((d-a)/b)                        # holds where it lies on the skin


def _look(c, kind):
    """Metal (or the colour of bronze) at every point of a piece."""
    n, p = c['name'], c['piece']; F = c['low'][p+'.f']; L = F[F >= 0]; u = c['uv'][p]; N = len(c['low'][p+'.v'])
    if kind == 'metal':
        m = cv2.blur(cv2.imread(str(c['folder']/f'bake_{n}_metallic.png'), 0), (7, 7))/255.
    else:
        a = cv2.blur(cv2.imread(str(c['folder']/f'bake_{n}_color.png')), (25, 25)).astype(float); m = np.clip((a[:, :, 2]-a[:, :, 0]-14)/28, 0, 1)*(a[:, :, 2] > 70)
    s = m[np.clip(((1-u[:, 1])*m.shape[0]).astype(int), 0, m.shape[0]-1), np.clip((u[:, 0]*m.shape[1]).astype(int), 0, m.shape[1]-1)]; return np.bincount(L, s, N)/np.maximum(np.bincount(L, minlength=N), 1)


def plates(least=8., most=99, kind='metal', by='metal', limit=.45, **k):
    """Connected areas of metal, in square centimetres."""
    def f(x, d, c):
        m = _look(c, by); F = c['low'][c['piece']+'.f']; T = np.r_[F[:, :3], F[F[:, 3] >= 0][:, [0, 2, 3]]]; A = np.linalg.norm(np.cross(x[T[:, 1]]-x[T[:, 0]], x[T[:, 2]]-x[T[:, 0]]), axis=1)/2; e = T[(m[T] > limit).sum(1) >= 2]; a = A[(m[T] > limit).sum(1) >= 2]; _, l = connected_components(coo_matrix((np.ones(2*len(e)), (np.r_[e[:, 0], e[:, 1]], np.r_[e[:, 1], e[:, 2]])), shape=(len(x),)*2)); s = np.bincount(l[e[:, 0]], a, l.max()+1)*1e4; out = []
        for q in np.argsort(-s)[:most]:
            if s[q] > least and (l == q).sum() > 9:
                out.append(dict(points=np.flatnonzero(l == q), kind=kind, title='metal plate' if s[q] > 60 else 'buckle or button', **k))
        return out
    return f


def whole(title, kind='metal', where=None, **k):
    return lambda x, d, c: [dict(points=np.arange(len(x)) if where is None else np.flatnonzero(where(x, d)), kind=kind, title=title, **k)]


def several(*f): return lambda x, d, c: [q for g in f for q in g(x, d, c)]


def foot(side, top, out):
    """The foot steps back to the middle of the ankle, because the shoe has another shape. top: height of the opening, out: below this height everything goes in."""
    def f(skin, sn):
        m = (skin[:, 0]*side > 0) & (skin[:, 2] < top); a = np.flatnonzero((skin[:, 0]*side > 0) & (np.abs(skin[:, 2]-out) < .012)); return m, a[skin[a, 1].argmin()], a[skin[a, 1].argmax()], .92*ss((top-skin[:, 2])/(top-out))
    return f


def coat(x, d, n):
    z, a = x[:, 2], np.abs(x[:, 0]); arm = (a > np.interp(z, [.74, 1.075, 1.385], [.285, .225, .165])) & (z > .72); body = ss((z-.64)/.38); h = np.where(arm, .30+.65*ss((z-1.12)/.18), .97*body); return 'gabardine', h, .027


def armor(x, d, n):
    z = x[:, 2]; k = np.where(z > .98, 'leather', 'brocade'); h = np.where(z > .98, 1., .9*ss((z-.66)/.32)); return k, np.maximum(h*near(d, .03, .09), h*(z > 1.0)), np.where(z > .98, .026, .024)


def flower(x, d, n):
    z = x[:, 2]; return 'satin', np.maximum(ss((z-.86)/.13), .55*ss((z-.60)/.32)), .025


def sleeve(x, d, n):
    return 'satin', near(d, .010, .030)*ss((x[:, 2]-.80)/.16), .024


def trousers(x, d, n):
    return 'canvas', np.maximum(near(d, .018, .045), .15*(d < .05)), .025


def hood(x, d, n):
    z = x[:, 2]; return 'canvas', np.where(z > 1.47, .90, .95*near(d, .020, .05)*ss((z-1.30)/.08)), .026


def boots(x, d, n): return 'leather', 1., .024
def gloves(x, d, n): return 'leather', 1., np.where(x[:, 2] < .84, .012, .018)
def hang(top, length, kind='tassel', step=.014): return lambda x, d, n: (kind, ss((x[:, 2]-(x[:, 2].max()-top-length))/length), step)


loose = lambda x, d: 9.                                               # skirts and capes go where they like, tubes stay round their limb
bronze = dict(kind='metal', by='bronze', limit=.4)
PLAN = {
    'knit': dict(title='Knit dress', over=['coat'], pieces={'dress': dict(title='Dress', wide=True, most=lambda x, d: d+.05, what=lambda x, d, n: ('knit', 1-.72*ss((.93-x[:, 2])/.16), .024))}),
    'casual': dict(title='T-shirt and jeans', over=['coat'], pieces={
        'jeans': dict(title='Jeans', what=lambda x, d, n: ('denim', 1-.45*ss((d-.010)/.03)*(x[:, 2] < .85), .025)), 'shirt': dict(title='T-shirt', what=lambda x, d, n: ('jersey', 1-.75*ss((d-.009)/.022), .024)),
        'shoe_L': dict(title='Left shoe', what=boots), 'shoe_R': dict(title='Right shoe', what=boots)}, gather=[foot(1, .095, .062), foot(-1, .095, .062)]),
    'coat': dict(title='Trench coat', below=True, **{'arms only': True}, pieces={'coat': dict(title='Coat', wide=True, most=lambda x, d: d+.012 if x[2] > .72 and abs(x[0]) > np.interp(x[2], [.74, 1.075, 1.385], [.285, .225, .165]) else 9., sewn=lambda z: z < 1.06, what=coat, hard=plates(9., 24))}),
    'qipao_armor': dict(title='Armoured dress', pieces={
        'dress': dict(title='Dress', wide=True, most=loose, side=0, sewn=lambda z: z > .84, what=armor), 'boot_L': dict(title='Left boot', what=boots), 'boot_R': dict(title='Right boot', what=boots),
        'glove_L': dict(title='Left glove', side=1, hand=True, what=gloves, hard=plates(12., 4, **bronze)), 'glove_R': dict(title='Right glove', side=2, hand=True, what=gloves, hard=plates(12., 4, **bronze)),
        'pouch_L': dict(title='Left pouch', side=0, cut=0., most=loose, what=hang(.12, .06), hard=whole('pouch', 'box', lambda x, d: x[:, 2] > x[:, 2].max()-.125, hold=.62, hinge=True)), 'pouch_R': dict(title='Right pouch', side=0, cut=0., most=loose, what=hang(.12, .06), hard=whole('pouch', 'box', lambda x, d: x[:, 2] > x[:, 2].max()-.125, hold=.62, hinge=True)),
        'shoulder_L': dict(title='Left shoulder plate', side=1, what=boots, hard=whole('shoulder plate', hold=1.)), 'shoulder_R': dict(title='Right shoulder plate', side=2, what=boots, hard=whole('shoulder plate', hold=1.))}, gather=[foot(1, .150, .105), foot(-1, .150, .105)]),
    'qipao_flower': dict(title='Embroidered dress', pieces={
        'dress': dict(title='Dress', wide=True, most=loose, side=0, what=flower), 'sleeve_L': dict(title='Left sleeve', side=1, cut=0., most=lambda x, d: d+.02 if d < .025 else 9., what=sleeve), 'sleeve_R': dict(title='Right sleeve', side=2, cut=0., most=lambda x, d: d+.02 if d < .025 else 9., what=sleeve),
        'tassel_L': dict(title='Left shoulder tassel', side=0, seat='dress', cut=0., most=loose, what=hang(.05, .04)), 'tassel_R': dict(title='Right shoulder tassel', side=0, seat='dress', cut=0., most=loose, what=hang(.05, .04)), 'cord_a': dict(title='Cord', side=0, cut=0., most=loose, what=hang(.01, .03)), 'cord_b': dict(title='Cord', side=0, cut=0., most=loose, what=hang(.01, .03)), 'cord_c': dict(title='Cord', side=0, cut=0., most=loose, what=hang(.03, .05)), 'cord_d': dict(title='Cord', side=0, cut=0., most=loose, what=hang(.03, .05))}),
    'rogue': dict(title='Hooded rogue', hair=True, pieces={
        'trousers': dict(title='Trousers', most=lambda x, d: d+.018 if d < .035 else 9., side=0, sewn=lambda z: z > .80, what=trousers, hard=plates(9., 8)),
        'corset': dict(title='Corset', side=0, what=lambda x, d, n: ('leather', 1., .024)), 'boot_L': dict(title='Left boot', what=boots), 'boot_R': dict(title='Right boot', what=boots),
        'arm_L': dict(title='Left glove', side=1, hand=True, what=gloves, hard=plates(20., 4)), 'arm_R': dict(title='Right glove', side=2, hand=True, what=gloves, hard=plates(20., 4)),
        'pauldron_L': dict(title='Left shoulder plate', side=1, what=boots, hard=whole('shoulder plate', hold=1.)), 'pauldron_R': dict(title='Right shoulder plate', side=2, what=boots, hard=whole('shoulder plate', hold=1.)),
        'hood': dict(title='Hood', most=lambda x, d: .03 if x[2] > 1.45 else 9., what=hood), 'cape_side': dict(title='Hip cloth', most=loose, side=0, wide=True, what=lambda x, d, n: ('canvas', ss((x[:, 2]-.87)/.09), .024)), 'mask': dict(title='Mask', what=lambda x, d, n: ('jersey', 1., .016))}, gather=[foot(1, .165, .115), foot(-1, .165, .115)]),
}
