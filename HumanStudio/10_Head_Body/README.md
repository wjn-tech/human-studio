# Head and body, joined

The R9 face on the R4.5b body, as one figure with one set of controls. Nothing was replaced: the face file and the body files are unchanged.

| Step | State |
|---|---|
| H1: head and body joined, sliders for head size, neck length and head position, head size 0.95 | Approved by the owner on 2026-12-26 |
| H2: face and neck follow body fat | Approved by the owner on 2026-12-26 |
| M1: slider *Model figure*, the start of every new character | Approved by the owner on 2026-12-26 |

The same figure with a skeleton, poses and a walk is in `../11_Rig_R5`.

## Open it

1. Open `HS_Figure.blend` in Blender 4.3 or newer from inside the project folder and allow the scripts.
2. Press N over the 3D view. Tab **Figure**: head size, neck length, head forward, skin, how much the face follows body fat, model figure, hair, views, light.
3. Tab **Human Studio**: all body, muscle and fat sliders work as before. The file connects by itself. If it does not, press Connect.
4. Tab **Face Lab**: the four faces, all face sliders, the 12 starter characters.

The hair is hidden at the start. It was made for portraits and has no crown.

## Files

| File | What it is |
|---|---|
| `HS_Figure.blend` | The joined figure |
| `figure_panel.py` | The Figure tab, also inside the .blend |
| `headbody/neck.py` | The maths of the neck piece. NumPy only |
| `headbody/join.py` | Puts the neck on a copy of the face and adds the sliders |
| `headbody/skin.py` | Skin tone across the seam |
| `headbody/fat.py` | Fullness of face and neck with body fat |
| `headbody/dents.py` | Computed the neck repair that is part of the default body since 2026-12-26 |
| `data/Face_Fat_H2.npz` | The face shapes for it. The neck shapes are in `../08_R4_Tissue/data/Tissue_Neck_R4.npz` |
| `build/build_fat.py` | Builds both |
| `build/build_join.py` | Makes the .blend from the two source files |
| `tests/test_join.py` | Test suite, results in `reports/` |
| `tests/window_join.py` | Mouse test in a real window |
| `review/make_sheets_h1.py`, `make_sheets_h2.py` | Review sheets, in `review/sheets/` |
| `docs/HEAD_BODY_JOIN.md`, `docs/H2_FACE_FOLLOWS_FAT.md` | Reports |
| `LICENSE_REGISTRY_H1.json` | Licences |

## Rebuild

| Command | Does |
|---|---|
| `python build/build_fat.py` | Builds the fat shapes. Only after a change of `fat.py` or `dents.py` |
| `blender --python build/build_join.py` | Builds the file. With `-b` it works too, but then the file does not open on its tab |
| `python tests/test_join.py` | Runs the tests, about 12 minutes. Needs the bpy wheel and SciPy |
| `python review/make_sheets_h2.py` | Renders the H2 sheets |
| `python review/make_sheets_m1.py` | Renders the sheets of the model figure |
