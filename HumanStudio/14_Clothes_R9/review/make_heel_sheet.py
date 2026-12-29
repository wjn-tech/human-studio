"""Pictures of the foot in high heels: python review/make_heel_sheet.py FOLDER. Cycles renders of the real models. The pictures old_* are made with the same script on the state r9-shoes-review of 2026-12-29 morning (another folder of
the repository), so both rows have the same camera and light. Pictures that exist are not made again."""
from make_sheets import *                                                                  # noqa: F403
from clothes import shoes as F                                                             # noqa: E402

NEW = hasattr(motion, 'arch'); tag = 'new' if NEW else 'old'; studio((460, 420), 40, True); O['HC floor'].hide_render = False; figure({}, {}); wear(); now = [None]


def shoe(n, p='Standing', bare=False, frame=None):
    if now[0] != (n, p, bare):
        F.change(s, n); F.on().hide_render = bare; play = pose if frame is None else move; play(p); now[0] = (n, p, bare)
        if bare:                                                                       # the covered skin steps back inside a shoe: here it stays
            b = C.body(); a = b.data.attributes['HC_T']; a.data.foreach_set('value', np.zeros(len(a.data), np.float32)); b.data.update()
    if frame is not None:
        s.frame_set(frame)
    bpy.context.view_layer.update()


def close(name, make, turn, at, high, up, size=(460, 420)):
    f = OUT/f'{name}.jpg'
    if not f.exists():
        make(); s.render.resolution_x, s.render.resolution_y = size; near(turn, at, high, up); shot(f); print('PIC', name, flush=True)
    return f


SIDE, BACK = (90, (.10, -.02, .088), .27, .0), (180, (.10, .0, .088), .27, .0)
close(f'{tag}_0', lambda: shoe('pumps'), *SIDE); close(f'{tag}_1', lambda: shoe('pumps'), *BACK); close(f'{tag}_2', lambda: shoe('pumps', bare=True), *SIDE); close(f'{tag}_3', lambda: shoe('pumps', bare=True), *BACK)
if NEW:
    F.change(s, None); now[0] = None; more = [(close('m_0', lambda: shoe('sandals'), 128, (.10, -.01, .085), .27, .03), 'Heel sandals, 5 cm'), (close('m_1', lambda: shoe('boots'), 128, (.10, -.01, .095), .30, .03), 'Ankle boots, 4 cm'), (close('m_2', lambda: shoe('pumps', 'Walk', frame=9), 90, (.0, .04, .13), .40, .0), 'Walking'), (close('m_3', lambda: shoe('pumps', 'Walk', frame=13), 90, (.0, .06, .13), .40, .0), 'Walking')]
    row = lambda t, w: [(OUT/f'{t}_{k}.jpg', f'{w}: {n}') for k, n in enumerate(('side', 'back', 'the foot inside', 'the foot inside'))]
    sheet('R9_8_Heels', 'High heels: the foot is built on heel bone, ankle axis, arch and Achilles tendon', [(400, row('old', 'Before')), (400, row('new', 'Now')), (400, more)])
