"""Small pictures for the buttons of the tab Clothes: python build/make_pictures.py [outfits] | shoes [names]"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"review"))
from bench import *                                                                      # noqa: E402,F403
from clothes import shoes as F                                                           # noqa: E402

OUT = HERE/"data/pictures"; OUT.mkdir(exist_ok=True); names = sys.argv[1:]
if names[:1] == ["shoes"]:                                                               # only the left shoe, without her
    studio((240, 200), 48); O["HC floor"].hide_render = False; O["HC floor"].data.materials[0].node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (.62, .62, .62, 1); wear()
    for n in names[1:] or F.LOOKS:
        shoes(n); pose("Standing")
        for o in O:
            if o.type in ("MESH", "CURVES", "CURVE"):
                o.hide_render = o.name not in (F.NAME, "HC floor")
        x = F.on(); x.data.attributes["HC_Right"]; m = x.modifiers.new("left only", "MASK"); g = x.vertex_groups.new(name="left"); g.add(list(range(len(x.data.vertices)//2)), 1., "REPLACE"); m.vertex_group = "left"; high = .235 if n in ("boots", "armor_boots") else .165 if n == "evening" else .185 if n == "high_top" else .13; near(62, (.105, -.040, high*.42), max(.20, high*1.32), .075); shot(OUT/f"shoe_{n}.jpg"); x.modifiers.remove(m); x.vertex_groups.remove(g)
else:
    studio((320, 320), 40, True); camera(20, 1.02, 1.62)
    for n in names or C.TITLES:
        dress(n); pose("Standing"); shot(OUT/f"{n}.jpg")
