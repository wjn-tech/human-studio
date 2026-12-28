# Soft tissue, movement, touch and sportswear (R6)

The flesh of the whole body follows movement, gravity and touch. Chest, belly, hips, thighs, upper arms and calves have the full solver, everything else an elastic layer. Everything is in the tab **Body motion** of `../11_Rig_R5/HS_Character.blend`.

| Part | State |
|---|---|
| Fuller bust, lift, closer together (`../08_R4_Tissue`) | Passed the engineering checks. Approved by the owner on 2026-12-28 |
| Soft tissue in poses and movements, touch, muscles | Passed the engineering checks. Approved by the owner on 2026-12-28 |
| Run, Jump, Turn, two more poses, five ready figures, sportswear | Passed the engineering checks. Approved by the owner on 2026-12-28 |
| Movement as shapes in the GLB export | Experiment, played in Godot 4.4.1 |
| **Press and squeeze** with the mouse, pale and red skin, ripples | Passed the engineering checks. **Waiting for the owner's art review** |
| **Elastic flesh on the rest of the body and the cheeks** | Passed the engineering checks. **Waiting for the owner's art review** |
| Clothes that press into the body | Only the door for it: `strap`, `solid` and the contact pressure in `soft/solver.py`. Clothes are stage R9 |

## Use it

1. Open `HS_Character.blend`, press **Allow Execution**, put the mouse over the figure, press N, tab **Body motion**.
2. **Ready figures** set body and chest with one click. **Fuller bust**, **Lift** and **Closer together** shape the chest.
3. **Walk, Run, Jump, Turn** play at once. The soft parts are worked out while it plays, a bar shows how far. After that it runs at full speed and is stored in the file.
4. **Sports bra, Natural, Very soft** and the sliders below say how softly she moves.
5. **Press and squeeze**: choose Finger, Palm, Ball, Pinch or Hand, then hold the left mouse button on her skin. Move while holding, the skin goes along. Wheel: size. Esc: finish. **Strength** says how hard.
6. **Everything else** says how elastic back, shoulders, neck, forearms, shins, hands, feet and cheeks are.
7. **Live** reacts while you pull a handle or turn a bone. It needs more computing.
8. Put any closed object, a chair or a box, into the collection **HS Touch**. She sinks in where she touches it.
9. An animation of your own on this skeleton: press **Work out this animation**.

## Files

| File | What it is |
|---|---|
| `soft/solver.py` | The solver. NumPy only |
| `soft/flesh.py` | Elastic layer on the rest of the body and the head. NumPy only |
| `soft/press.py` | Pressing, squeezing, pinching. NumPy only |
| `soft/touch.py`, `tool.py`, `stage.py`, `grip.py` | The same inside Blender: skin as it is posed, mouse tool, quick double, the hand |
| `soft/clip.py` | Loops, and a movement as shapes for engines |
| `soft/moves.py` | Run, Jump, Turn, two poses, how hard the muscles work |
| `soft/cover.py` | Sportswear |
| `soft/blend.py`, `soft_panel.py` | The same inside Blender, and the panel |
| `data/Soft_R6.npz`, `Soft_R6.json` | Cage of the soft parts and its values |
| `data/Flesh_R7.npz` | Points of the elastic layer, made by `build/build_flesh.py` |
| `data/Cover_R6.npz` | Cut of the sportswear, where it spans, where the skin steps back |
| `export/HS_Hourglass_Run.glb` | Export of the figure Hourglass with the run |
| `build/`, `tests/`, `review/`, `reports/` | Scripts that make the data, tests, sheets, results |
| `docs/R6_SOFT_TISSUE.md` | Report on the soft parts |
| `docs/R6_2_TOUCH_AND_ELASTIC.md` | Report on touch and the elastic layer |
| `LICENSE_REGISTRY_R6.json` | Licences |

## Rebuild

| Command | Does |
|---|---|
| `python build/build_cage.py` | The cage, half a minute |
| `python build/build_flesh.py` | The elastic layer. Needs a finished HS_Character.blend |
| `python build/build_cover.py` | The sportswear |
| `blender HS_Figure.blend --python ../11_Rig_R5/build/build_character.py` | The .blend |
| `python ../11_Rig_R5/build/export_glb.py OUT.glb Run Hourglass` | A GLB |
| `python tests/test_soft.py` | Tests, about 12 minutes |
| `python tests/test_press.py` | Tests of touch and elastic layer, about 2 minutes |
| `python review/make_film_elastic.py FOLDER touch` | Pictures of the film of touch and landing |
| `python review/make_sheets_soft.py figures movement` | Sheets, 10 minutes. With `film` the film, about 40 |
