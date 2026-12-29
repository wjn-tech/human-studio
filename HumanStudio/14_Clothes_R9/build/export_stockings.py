"""Stockings for a game engine: python build/export_stockings.py "Sheer black" [FIGURE [OUT.glb]]
One skinned mesh in the T-pose of this figure on the skeleton of the character, with one picture for colour and opacity. OUT.look.json has the formula for the real knit look (darker towards the edge), one line in a shader of the engine.
The full exporter is stage R10."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'review'))
from bench import *                                                                        # noqa: E402,F403
from clothes import stockings as S                                                         # noqa: E402
from soft.blend import get                                                                 # noqa: E402

smooth = lambda x, a, b: (lambda t: t*t*(3-2*t))(np.clip((x-a)/(b-a), 0, 1))


def knit(q, a, u, v, lace):
    """Yarn on the way of the eye, and what lies inside the cut edge. The same formula as the material in Blender. a: values at the points."""
    tights = q['kind'] == 'TIGHTS'; band = S.edge(q)[1]; tau = .0085*q['denier']**1.25*a['HC_Thin']; back = np.minimum(u % 1, 1-u % 1)*a['HC_Girth']; foot = smooth(a['HC_Toe'], -.0006, .0006)
    if q['pattern'] == 'RIBS':
        tau = tau*(1+.55*np.sin(2*np.pi*66*u))
    if q['reinforced']:
        tau = tau+1.15*np.maximum(smooth(a['HC_Heel'], -.0006, .0006), foot)
    if q['pattern'] == 'SEAM':
        tau = tau+3.2*(1-smooth(back, .0007, .0013))
    if q['pattern'] == 'NET':
        c = np.round(np.clip(30/q['size'], 8, 90)); w = v*c/.42; da, db = ((.5-np.abs((k % 1)-.5))*np.maximum(3.6/np.maximum(a[n], 1.2), .88) for k, n in ((u*c+w, 'HC_Lean_A'), (u*c-w, 'HC_Lean_B'))); wide = .05+.045*(1-smooth(np.maximum(da, db), .02, .13)); tau = (1-smooth(np.minimum(da, db), wide-.018, wide+.012))*7*(1-foot)+.95*foot
    if q['pattern'] == 'DOTS':
        r = v/.021; x = ((u*18+.5*(np.floor(r) % 2)) % 1-.5)*a['HC_Girth']/18; tau = tau+3.4*(1-smooth(np.hypot(x, ((r % 1)-.5)*.021), .0021, .0027))
    whole = np.ones_like(tau); top = a['HC_Top']
    if tights:
        tau = tau+.9*smooth(a['HC_Brief'], -.0007, .0007)
    if q['top'] == 'LACE' and not tights:
        import cv2
        low = np.clip(top/band, 0, 1); im = cv2.remap(lace, (((u*6) % 1)*lace.shape[1]-.5).astype(np.float32), (low*(lace.shape[0]-1)).astype(np.float32), cv2.INTER_LINEAR); m = 1-smooth(top/band, .996, 1.004); tau = tau*(1-m)+m*(im[..., 2]*4.2+.02); whole = 1-m+m*smooth(im[..., 1], .35, .65)
    elif q['top'] == 'BAND' or tights:
        m = 1-smooth(top, band-.0006, band+.0006); fold = 1-.3*(1-smooth(np.abs(top % .0135-.0068), .0004, .0016)); tau = tau*(1-m)+m*5*fold
    return tau, whole


def main(name='Sheer black', fig='Model', out=None, size=(2048, 4096)):
    import cv2
    from scipy.interpolate import LinearNDInterpolator
    q = S.look(name); key = name.lower().replace(' ', '_').replace('-', '_'); out = Path(out or HERE/f'export/HS_stockings_{key}_{fig.replace(" ", "_")}.glb'); out.parent.mkdir(exist_ok=True); figure({}, {}) if fig == 'Model' else look(fig); wear(); S.put(s, q); pose('T-pose'); o = S.on(); n = len(o.data.vertices); e = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).data; rest = get(e.vertices, 'co', 3)[:n].astype(float); thin = get(e.attributes['HC_Thin'].data, 'value', 1)[:n]
    A = {k: get(o.data.attributes[k].data, 'value', 1) for k in ('HC_Girth', 'HC_Heel', 'HC_Toe', 'HC_Top', 'HC_Brief', 'HC_Lean_A', 'HC_Lean_B')}; A['HC_Thin'] = thin; c = S.cut(S.edge(q)[0]); z = S.data()
    # weights of the bones from the skin points
    R = B.rig(); W_ = np.zeros((len(R.bone), len(R.names))); np.add.at(W_, (np.arange(len(R.bone))[:, None], R.bone), R.weight); t = c['t'][:, None]; w = W_[c['a']]*(1-t)+W_[c['b']]*t; cap = c['cap']; r = c['row'][cap]; w[cap] = np.einsum('nk,nkb->nb', z['caps'].share[r], W_[z['caps'].index[r]]); top4 = np.argsort(-w, 1)[:, :4]; w4 = np.take_along_axis(w, top4, 1); w4 /= w4.sum(1, keepdims=True)
    # picture: the values of the left leg laid out by round and along
    lo, hi = float(c['v'].min()), float(c['v'].max()); left = c['x'][:, 0] > 0; uu, vv = c['u'][left], c['v'][left]; K_ = ('HC_Girth', 'HC_Thin', 'HC_Heel', 'HC_Toe', 'HC_Top', 'HC_Brief', 'HC_Lean_A', 'HC_Lean_B'); V_ = np.stack([A[k][left] for k in K_], 1); f = LinearNDInterpolator(np.c_[np.r_[uu-1, uu, uu+1], np.tile(vv, 3)*2.5], np.tile(V_, (3, 1)), fill_value=0.); w_, h_ = size; X, Y = np.meshgrid((np.arange(w_//4)+.5)/(w_//4), lo+(np.arange(h_//4)+.5)/(h_//4)*(hi-lo)); g = f(np.c_[X.ravel(), Y.ravel()*2.5]).reshape(h_//4, w_//4, len(K_)); a = {k: cv2.resize(g[..., i].astype(np.float32), size, interpolation=cv2.INTER_LINEAR) for i, k in enumerate(K_)}; X, Y = np.meshgrid((np.arange(w_)+.5)/w_, lo+(np.arange(h_)+.5)/h_*(hi-lo)); lace = cv2.imread(str(HERE/'data/textures/stockings_lace.png')).astype(np.float32)/255.; tau, whole = knit(q, a, X, Y, lace); alpha = (1-np.exp(-tau/.85))*whole; col = np.asarray(q['colour'], float); col = np.where(col < .0031308, col*12.92, 1.055*col**(1/2.4)-.055)
    im = bpy.data.images.new(f'stockings_{key}', *size, alpha=True); px = np.empty((h_, w_, 4), np.float32); px[..., :3] = col; px[..., 3] = alpha; im.pixels.foreach_set(px.ravel()); im.alpha_mode = 'CHANNEL_PACKED'; im.pack()          # row 0 is the lowest row, as v
    me = bpy.data.meshes.new('Stockings'); flat = c['flat']; me.vertices.add(n); me.vertices.foreach_set('co', rest.astype(np.float32).ravel()); me.loops.add(len(flat)); me.loops.foreach_set('vertex_index', flat.astype(np.int32)); me.polygons.add(len(c['size'])); me.polygons.foreach_set('loop_start', np.r_[0, np.cumsum(c['size'])[:-1]].astype(np.int32)); me.update(calc_edges=True); me.polygons.foreach_set('use_smooth', [True]*len(me.polygons)); uv = get(o.data.uv_layers[0].data, 'uv', 2).copy(); uv[:, 1] = (uv[:, 1]-lo)/(hi-lo); me.uv_layers.new(name='UV').data.foreach_set('uv', uv.ravel()); ob = bpy.data.objects.new('Stockings', me); s.collection.objects.link(ob)
    m = bpy.data.materials.new('Stockings'); m.use_nodes = True; N, L = m.node_tree.nodes, m.node_tree.links; p = N['Principled BSDF']; i = N.new('ShaderNodeTexImage'); i.image = im; L.new(i.outputs[0], p.inputs['Base Color']); L.new(i.outputs[1], p.inputs['Alpha']); p.inputs['Roughness'].default_value = .66-.40*q['shine']; m.use_backface_culling = True; m.surface_render_method = 'BLENDED'; me.materials.append(m)
    for k, b in enumerate(R.names):
        j, d = np.where((top4 == k) & (w4 > .004))
        if len(j):
            g_ = ob.vertex_groups.new(name=b); [g_.add([x], y, 'REPLACE') for x, y in zip(j.tolist(), w4[j, d].tolist())]
    ob.parent = arm; ob.modifiers.new('Skeleton', 'ARMATURE').object = arm; tri = int((c['size']-2).sum())
    out.with_suffix('.look.json').write_text(json.dumps(dict(schema='human-studio-stockings/1', look=name, figure=fig, values=q, triangles=tri, material='blend, one-sided. Draw after the skin', opacity_in_the_picture='seen a little from the side (cos 0.85)', real_look='tau = -0.85*ln(1-alpha); opacity = 1-exp(-tau/max(0.13, dot(N, V)))', lies_on_the_skin='yes, 0.6 mm above it, no cloth simulation', band_dent='The dent of the band is in the skin of the character file. For an engine it belongs into the body mesh of the character'), default=float, indent=1))
    for x in s.objects:
        x.select_set(False)
    for x in (arm, ob):
        x.hide_set(False); x.hide_viewport = False; x.select_set(True)
    bpy.context.view_layer.objects.active = arm; bpy.ops.export_scene.gltf(filepath=str(out), export_format='GLB', use_selection=True, export_animations=False, export_def_bones=True, export_yup=True, export_apply=False, export_image_format='AUTO'); print('GLB', out, round(out.stat().st_size/1e6, 1), 'MB', tri, 'triangles'); return out


if __name__ == '__main__':
    main(*sys.argv[1:])
