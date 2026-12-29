"""Pictures of the outfits for the review: python review/make_sheets.py FOLDER. Cycles renders of the real models from HS_Character.blend, always dressed. Pictures that exist are not made again.
R9_1 all outfits from the front and the back, R9_2 the same outfits on other figures, R9_3 movement and poses, R9_4 which part is cloth, soft armor, hard armor, and the light meshes."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from bench import *                                                                        # noqa: E402,F403

OUT = Path(sys.argv[1]); OUT.mkdir(parents=True, exist_ok=True); SHEETS = HERE/'review/sheets'; SHEETS.mkdir(exist_ok=True); FIG = {'Model': ({}, {}), 'Slim': (dict(bust_lift=-.6, body_fat=-.6), dict(waist=-.15)), 'Athletic curves': None, 'Full curves': None, 'Heavier': (dict(bust=.3, body_fat=.8, bust_lift=-.4), {}), 'Strong': (dict(body_muscle=.8, body_fat=-.2, bust_lift=-.6), {})}
TEAM = {'cloth': (.10, .30, .62), 'soft armor': (.85, .48, .10), 'hard armor': (.72, .05, .06)}


def person(n):
    if FIG.get(n) is None:
        look(n)
    else:
        figure(*FIG[n])


def job(name, make, view, size=(420, 760), samples=36):
    f = OUT/f'{name}.jpg'
    if not f.exists():
        s.render.resolution_x, s.render.resolution_y = size; s.cycles.samples = samples; make(); camera(*view); shot(f); print('PIC', name, flush=True)
    return f


def parts(name, on):
    """Colours that show what a part is made of, or the real materials."""
    from clothes.materials import CLOTH
    x = C.mesh_of(name); q = C.outfit(name); me = x.data
    if on:
        k = np.array([TEAM[CLOTH[q.spec['kinds'][int(i)]].soft] for i in q.kind])[q.on_nodes.index[:, 0]]; hard = q.z['part'] >= 0; k[hard] = [TEAM[CLOTH[q.spec['hard'][int(p)].get('kind', 'metal') if q.spec['hard'][int(p)].get('kind') in CLOTH else 'metal'].soft] for p in q.z['part'][hard]]; a = me.color_attributes.get('Parts') or me.color_attributes.new('Parts', 'FLOAT_COLOR', 'POINT'); a.data.foreach_set('color', np.c_[k, np.ones(len(k))].astype(np.float32).ravel()); m = bpy.data.materials.get('HC parts')
        if m is None:
            m = bpy.data.materials.new('HC parts'); m.use_nodes = True; n = m.node_tree.nodes.new('ShaderNodeVertexColor'); n.layer_name = 'Parts'; m.node_tree.links.new(n.outputs[0], m.node_tree.nodes['Principled BSDF'].inputs['Base Color']); m.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value = .6
        me.materials[0] = m
    else:
        me.materials[0] = C.material(name)


def wire(name):
    m = bpy.data.materials.get('HC wire') or bpy.data.materials.new('HC wire'); m.use_nodes = True; t = m.node_tree; w = t.nodes.new('ShaderNodeWireframe'); w.inputs[0].default_value = .0008; x = t.nodes.new('ShaderNodeMix'); x.data_type = 'RGBA'; x.inputs[6].default_value = (.62, .60, .57, 1); x.inputs[7].default_value = (.01, .01, .02, 1); t.links.new(w.outputs[0], x.inputs[0]); t.links.new(x.outputs[2], t.nodes['Principled BSDF'].inputs['Base Color']); C.mesh_of(name).data.materials[0] = m


def sheet(name, title, rows, gap=12):
    from PIL import Image, ImageDraw, ImageFont
    font = lambda z, b=False: ImageFont.truetype(f'/usr/share/fonts/truetype/dejavu/DejaVuSans{"-Bold" if b else ""}.ttf', z); page = []
    for h, cells in rows:
        page.append((h, [((lambda im: im.resize((round(im.width*h/im.height), h), Image.LANCZOS))(Image.open(f).convert('RGB')), t) for f, t in cells]))
    w = max(sum(i.width for i, _ in x)+gap*(len(x)+1) for _, x in page); H = 70+sum(h+38 for h, _ in page)+gap; im = Image.new('RGB', (w, H), (34, 35, 37)); d = ImageDraw.Draw(im); d.text((gap, 18), title, font=font(28, True), fill=(235, 235, 235)); y = 70
    for h, x in page:
        px = (w-sum(i.width for i, _ in x)-gap*(len(x)-1))//2
        for i, t in x:
            im.paste(i, (px, y)); d.text((px+3, y+h+6), t, font=font(17), fill=(205, 205, 205)); px += i.width+gap
        y += h+38
    im.save(SHEETS/f'{name}.jpg', quality=90); print('SHEET', name, im.size, flush=True)


if __name__ == '__main__':
    studio((420, 760), 36, True); T_ = C.TITLES; one = []; state = [None]

    def stand(n, fig='Model', p='Standing'):
        def f():
            if state[0] != (n, fig, p):
                n_ = n if isinstance(n, tuple) else (n,); wear(); person(fig); wear(*n_); pose(p); state[0] = (n, fig, p)
        return f

    def go(n, act, f, fig='Model'):
        def g():
            if state[0] != (n, fig, act):
                n_ = n if isinstance(n, tuple) else (n,); wear(); person(fig); wear(*n_); move(act); state[0] = (n, fig, act)
            s.frame_set(f)
        return g
    for n in T_:
        one.append((job(f'a_{n}_0', stand(n), (22, .93, 1.97)), job(f'a_{n}_1', stand(n), (200, .93, 1.97))))
    sheet('R9_1_Outfits', 'Stage R9: the six outfits, light meshes fitted on the character', [(640, [(a, T_[n]) for n, (a, _) in zip(T_, one)]), (640, [(b, 'from behind') for _, b in one])])
    F_ = ('Slim', 'Model', 'Athletic curves', 'Full curves', 'Heavier', 'Strong'); sheet('R9_2_Every_figure', 'The same outfits on six figures: nothing was adjusted by hand', [(600, [(job(f'b_{n}_{f}'.replace(' ', '_'), stand(n, f), (18, .93, 1.97)), f) for f in F_]) for n in ('qipao_armor', 'casual', 'qipao_flower')])
    V_ = (25, .92, 2.02); sheet('R9_3_Movement', 'Cloth simulation: walk, run, jump, poses', [(600, [(job(f'c_flower_{f}', go('qipao_flower', 'Walk', f), V_), f'Walk, picture {f}') for f in (3, 11)]+[(job(f'c_coat_{f}', go(('casual', 'coat'), 'Walk', f), (40, .92, 2.02)), f'Coat over jeans, picture {f}') for f in (1, 17)]+[(job('c_armor_5', go('qipao_armor', 'Walk', 5), (35, .96, 2.08)), 'Walk'), (job('c_armor_b', go('qipao_armor', 'Walk', 21), (150, .96, 2.08)), 'Walk, from behind')]),
        (600, [(job(f'c_rogue_{f}', go('rogue', 'Run', f), (60, .95, 2.05)), f'Run, picture {f}') for f in (4, 14)]+[(job('c_rogue_j', go('rogue', 'Jump', 26), (35, 1.02, 2.55)), 'Jump'), (job('c_sit', stand(('knit', 'coat'), 'Model', 'Sitting'), (40, .72, 1.85)), 'Coat over the knit dress, sitting'), (job('c_up', stand('casual', 'Model', 'Hands up'), (20, 1.08, 2.3)), 'Arms up'), (job('c_hip', stand('coat', 'Model', 'Hands on hips'), (25, .92, 2.02)), 'Hands on hips')])])
    rows = []
    for n in ('qipao_armor', 'rogue', 'coat'):
        rows.append((job(f'd_{n}_p', lambda: (stand(n)(), parts(n, True)), (22, .93, 1.97)), 'blue: cloth, orange: soft armor, red: hard armor')); rows.append((job(f'd_{n}_w', lambda: (stand(n)(), wire(n)), (22, .93, 1.97)), f'{len(C.outfit(n).tri):,} triangles')); state[0] = None; wear()
    sheet('R9_4_Parts_and_meshes', 'What is cloth, leather and metal, and the light meshes', [(720, rows)])
