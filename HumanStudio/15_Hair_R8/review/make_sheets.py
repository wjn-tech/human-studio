"""Pictures for the review of the hair: python review/make_sheets.py styles|life|close OUT_FOLDER [only these styles] (bpy 4.3). Every picture is rendered from the project's own models, she is dressed in all of them."""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(HERE/'review'))
from hair_bench import *                                                                   # noqa: E402,F403
from hair_bench import C, H, O, bpy, clothes, comb, look, move, near, np, pose, s, studio, tab, wear      # noqa: E402

what, out = sys.argv[1], Path(sys.argv[2]); out.mkdir(exist_ok=True, parents=True); arm = O['HS_Rig']


def head(): m = np.array(arm.pose.bones['Head'].matrix)[:3, 3]; return m


def take(name, turn, height, drop=.0, up=.02, lens=70.):
    m = head(); near(turn, (m[0], m[1], m[2]+.055-drop), height, up, lens); s.render.image_settings.file_format = 'PNG'; s.render.filepath = str(out/f'{name}.png'); bpy.ops.render.render(write_still=True); print('PICTURE', name, flush=True)


def style(name, colour): bpy.ops.hsh.colour(name=colour); tab.put(s, name, True)


if what == 'styles':
    pose('Standing'); studio((440, 540), 48, True); s.view_settings.exposure = .35
    for n, c, *v in (('waves', 'Chestnut', 24), ('half', 'Honey', 22, 140), ('sleek', 'Black', -22), ('layers', 'Caramel', 16), ('fringe', 'Dark brown', 20), ('beach', 'Blonde', -24), ('bob', 'Burgundy', 28), ('curls', 'Copper', 18), ('pixie', 'Platinum', 30), ('ponytail', 'Brown', 60), ('twins', 'Rose', 16), ('bun', 'Auburn', 125), ('braid', 'Ash', -28, 150)):
        if sys.argv[3:] and n not in sys.argv[3:]:
            continue
        style(n, c); comb()
        for a in v:
            take(f's_{n}_{a}', a, .54, .065)
if what == 'life':
    studio((440, 540), 40, True); s.view_settings.exposure = .35; style('waves', 'Chestnut')
    only = sys.argv[3:]
    for a, f, t in (('Run', 8, 70), ('Jump', 26, 60), ('Turn', 40, 25)):
        if only and a not in only:
            continue
        move(a); comb(a); s.frame_set(f); bpy.context.view_layer.update(); take(f'l_{a}', t, .85, .16)
    s.frame_set(1)
    if not only or 'sitting' in only:
        pose('Sitting'); comb(); take('l_sitting', 40, .85, .16)
    pose('Standing')
    for n, c, h in (('coat', 'Honey', 'waves'), ('gown', 'Auburn', 'half'), ('pilot', 'Platinum', 'ponytail'), ('qipao_flower', 'Black', 'bun')):
        if only and n not in only:
            continue
        style(h, c); wear(n); pose('Standing'); comb(); take(f'l_{n}', dict(coat=150, gown=28, pilot=24, qipao_flower=30)[n], .80, .13)
if what == 'close':
    pose('Standing'); studio((1000, 1000), 64, True); s.view_settings.exposure = .35; style('waves', 'Chestnut'); comb(); take('c_waves', 32, .40, .005, .03)
