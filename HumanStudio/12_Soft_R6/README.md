# Soft tissue, movement and sportswear (R6)

Chest, belly, hips, thighs, upper arms and calves follow movement, gravity and touch. Everything is in the tab **Body motion** of `../11_Rig_R5/HS_Character.blend`.

| Part | State |
|---|---|
| Fuller bust, lift, closer together (`../08_R4_Tissue`) | Passed the engineering checks. **Waiting for the owner's art review** |
| Soft tissue in poses and movements, touch, muscles | Passed the engineering checks. **Waiting for the owner's art review** |
| Run, Jump, Turn, two more poses, five ready figures, sportswear | Passed the engineering checks. **Waiting for the owner's art review** |
| Movement as shapes in the GLB export | Experiment, played in Godot 4.4.1 |
| Clothes that press into the body | Only the door for it: `strap`, `solid` and the contact pressure in `soft/solver.py`. Clothes are stage R9 |

## Use it

1. Open `HS_Character.blend`, press **Allow Execution**, put the mouse over the figure, press N, tab **Body motion**.
2. **Ready figures** set body and chest with one click. **Fuller bust**, **Lift** and **Closer together** shape the chest.
3. **Walk, Run, Jump, Turn** play at once. The soft parts are worked out while it plays, a bar shows how far. After that it runs at full speed and is stored in the file.
4. **Sports bra, Natural, Very soft** and the sliders below say how softly she moves.
5. **Live** reacts while you pull a handle or turn a bone. It needs more computing.
6. Put any convex object, a chair or a box, into the collection **HS Touch**. She sinks in where she touches it.
7. An animation of your own on this skeleton: press **Work out this animation**.

## Files

| File | What it is |
|---|---|
| `soft/solver.py` | The solver. NumPy only |
| `soft/clip.py` | Loops, and a movement as shapes for engines |
| `soft/moves.py` | Run, Jump, Turn, two poses, how hard the muscles work |
| `soft/cover.py` | Sportswear |
| `soft/blend.py`, `soft_panel.py` | The same inside Blender, and the panel |
| `data/Soft_R6.npz`, `Soft_R6.json` | Cage of the soft parts and its values |
| `data/Cover_R6.npz` | Cut of the sportswear, where it spans, where the skin steps back |
| `export/HS_Hourglass_Run.glb` | Export of the figure Hourglass with the run |
| `build/`, `tests/`, `review/`, `reports/` | Scripts that make the data, tests, sheets, results |
| `docs/R6_SOFT_TISSUE.md` | Report |
| `LICENSE_REGISTRY_R6.json` | Licences |

## Rebuild

| Command | Does |
|---|---|
| `python build/build_cage.py` | The cage, half a minute |
| `python build/build_cover.py` | The sportswear |
| `blender HS_Figure.blend --python ../11_Rig_R5/build/build_character.py` | The .blend |
| `python ../11_Rig_R5/build/export_glb.py OUT.glb Run Hourglass` | A GLB |
| `python tests/test_soft.py` | Tests, about 12 minutes |
| `python review/make_sheets_soft.py figures movement` | Sheets, 10 minutes. With `film` the film, about 40 |
