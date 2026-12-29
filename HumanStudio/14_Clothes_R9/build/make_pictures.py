"""Small pictures for the buttons of the tab Clothes: python build/make_pictures.py [outfits]"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"review"))
from bench import *                                                                      # noqa: E402,F403

OUT = HERE/"data/pictures"; OUT.mkdir(exist_ok=True); studio((320, 320), 40, True); camera(20, 1.02, 1.62)
for n in sys.argv[1:] or C.TITLES:
    wear(n); pose("Standing"); shot(OUT/f"{n}.jpg")
