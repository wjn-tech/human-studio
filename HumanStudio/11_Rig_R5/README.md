# Skeleton, poses and walk (R5, first part)

The whole character with a skeleton: body, R9 face, muscle, fat, nails, poses and a walk in one file.

| Part | State |
|---|---|
| Skeleton, skin weights, corrective shapes, poses, walk, handles, eyeballs | Passed the engineering checks. **Waiting for the owner's art review** |
| Export for game engines (GLB) | Experiment, played in Godot 4.4.1 |
| Jaw, eyelids, facial expressions, animations from other sources | Not started |

## Open it

1. Open `HS_Character.blend` in Blender 4.3 or newer from inside the project folder and allow the scripts.
2. Press N over the 3D view, tab **Figure**, panel **Pose**: nine poses and **Walk**. Space bar or the button stops the walk.
3. All sliders for body, tissue and face work as before. The skeleton follows about a quarter of a second after a slider stops.
4. **Pull at a handle** moves a hand or foot like a puppet: select the handle in the view and press G. **Bones: show and turn** lets you turn single bones with R.

## Files

| File | What it is |
|---|---|
| `HS_Character.blend` | The character |
| `rig_panel.py` | The Pose panel, also inside the .blend |
| `rig/skeleton.py`, `rig/core.py` | Bones, joint rules, skinning, corrective weights. NumPy only |
| `rig/motion.py` | Poses and walk as rules |
| `rig/blend.py` | The same inside Blender |
| `data/Rig_R5.npz`, `Rig_R5.json` | Bones, joint rules, weights, names for Unreal and Mixamo |
| `data/Pose_Shapes_R5.npz`, `Pose_Rules_R5.json` | Corrective shapes, and the rule an engine needs to use them |
| `export/HS_Start_Figure_Walk.glb` | Export of the start figure with the walk |
| `build/` | Scripts that make all of this |
| `tests/` | `test_rig.py`, `window_rig.py` (real window and mouse), `godot_check/` |
| `docs/R5_SKELETON.md` | Report |
| `LICENSE_REGISTRY_R5.json` | Licences |

## Rebuild

| Command | Does |
|---|---|
| `python build/build_rig.py` | Joints and weights |
| `python build/build_psd.py` | Corrective shapes, about 4 minutes. Needed after every change of joints or weights |
| `blender HS_Figure.blend --python build/build_character.py` | The .blend, from `../10_Head_Body/HS_Figure.blend` |
| `python build/export_glb.py` | The GLB |
| `python tests/test_rig.py` | Tests, half a minute |
| `python review/make_sheets_r5.py` | Sheets and film, about 15 minutes |
