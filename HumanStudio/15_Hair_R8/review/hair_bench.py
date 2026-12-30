"""The character file with hair, for tests and pictures without a window. Everything of the bench of the clothes, and: hair(name), comb(act)."""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]; sys.path[:0] = [str(HERE.parent/'14_Clothes_R9/review'), str(HERE)]; sys.dont_write_bytecode = True
from bench import *                                                                        # noqa: E402,F401,F403
from bench import B, C, K, O, V, X, bpy, np, s                                             # noqa: E402
import importlib                                                                           # noqa: E402
import hair.blend as H                                                                     # noqa: E402
from soft.blend import get                                                                 # noqa: E402,F401

HERE = Path(__file__).resolve().parents[1]; tab = panel('hs_hair_panel', HERE/'hair_panel.py'); tab.register(); tab.pack = lambda: (B, X, V, C, K, H)          # noqa: F405


def comb(act='', loose=1.):
    """Work out the hair for a movement, or for the pose at rest."""
    P, warm, loop = K.way(s, B, X, V, C, act); R = B.rig(); S = X.fitted(s, K.soft_choice(s)); w = K.worn(); sets = C.ground(s, K.choice(s.hs_clothes), R, S, P[0][0] if loop else C.matrices(R)) if w else []; j = H.Work(s, R, S, P, warm, loop, w, sets, [H.cloth_film(n) for n in w], loose=loose)
    while j.done < 1.:
        j.step()
    H.film(j.out, 1, 'x') if loop else H.rest(j.out[-1], 'x'); bpy.context.view_layer.update(); return j


def hair(name, act=None, full=False, **k):
    H.wear(s, name, full=full, **k); bpy.context.view_layer.update(); return comb(act) if act is not None and name else None
