# Skeleton, poses, movements and moving face (R5)

The whole character with a skeleton and a moving face: body, R9 face, muscle, fat, nails, poses, a walk, expressions and speech in one file.

| Part | State |
|---|---|
| Skeleton, skin weights, corrective shapes, poses, walk, handles | **Approved by the owner on 2026-12-26** |
| Moving face: lids, gaze, jaw, 16 expressions, speech, fine lines | Passed the engineering checks. The owner went on to R6 on 2026-12-27, a word of approval is still open |
| Soft tissue, fuller chest, run, jump, turn, sportswear | Stage R6, see [../12_Soft_R6](../12_Soft_R6/README.md) |
| Export for game engines (GLB) | Experiment, played in Godot 4.4.1 |
| Animations from other sources, speech from a recording, face capture | Not started |

## Open it

1. Open `HS_Character.blend` in Blender 4.3 or newer from inside the project folder and allow the scripts.
2. Press N over the 3D view, tab **Figure**, panel **Pose**: eleven poses, **Walk**, **Run**, **Jump** and **Turn**. Space bar or the button stops the movement. Tab **Body motion**: how softly she moves, ready figures, sportswear. Tab **Clothes**: six outfits with cloth simulation, see `../14_Clothes_R9`.
3. All sliders for body, tissue and face work as before. The skeleton follows about a quarter of a second after a slider stops.
4. Tab **Expression**: ready expressions, **Look at the face**, eyes that are still, alive or look at you, a sentence to speak, and every single movement.
5. **Pull at a handle** moves a hand or foot like a puppet: select the handle in the view and press G. **Bones: show and turn** lets you turn single bones with R.

## Files

| File | What it is |
|---|---|
| `HS_Character.blend` | The character |
| `rig_panel.py` | The Pose panel, also inside the .blend |
| `rig/skeleton.py`, `rig/core.py` | Bones, joint rules, skinning, corrective weights. NumPy only |
| `rig/motion.py` | Poses and walk as rules |
| `rig/blend.py` | The same inside Blender |
| `face_panel.py` | The tab Expression, also inside the .blend |
| `rig/face.py` | Movements and lids, the reference. NumPy only |
| `rig/face_motion.py` | Ready expressions, live eyes, speech |
| `rig/face_blend.py` | The same inside Blender |
| `data/Face_Shapes_R5.npz`, `Face_Lids_R5.npz`, `Face_Lines_R5.png` | Movements, partners of the lid edges, fine lines |
| `data/Words_CMUdict.txt.gz`, `data/voice/` | Sounds of English words, one spoken sample |
| `data/Rig_R5.npz`, `Rig_R5.json` | Bones, joint rules, weights, names for Unreal and Mixamo |
| `data/Pose_Shapes_R5.npz`, `Pose_Rules_R5.json` | Corrective shapes, and the rule an engine needs to use them |
| `export/HS_Start_Figure_Walk.glb` | Export of the start figure with the walk, soft tissue and all face movements |
| `build/` | Scripts that make all of this |
| `tests/` | `test_rig.py`, `test_face.py`, `window_rig.py` and `window_face.py` (real window and mouse), `godot_check/` |
| `docs/R5_SKELETON.md`, `docs/R5_FACE.md` | Reports |
| `LICENSE_REGISTRY_R5.json`, `licenses/` | Licences and the notices that must be kept |

## Rebuild

| Command | Does |
|---|---|
| `python build/build_rig.py` | Joints and weights |
| `python build/build_psd.py` | Corrective shapes, about 4 minutes. Needed after every change of joints or weights |
| `python build/face/make.py ICT_FOLDER WORK OUT` | Data of the moving face, about 15 minutes. Needs ICT FaceKit |
| `blender HS_Figure.blend --python build/build_character.py` | The .blend, from `../10_Head_Body/HS_Figure.blend` |
| `python build/export_glb.py` | The GLB. With `OUT.glb Run Hourglass Evening` another movement, ready figure and look of the skin. It carries baked pictures since R7 |
| `python tests/test_rig.py` | Tests, half a minute |
| `python tests/test_face.py` | Tests of the face, about 3 minutes |
| `python review/make_sheets_face.py` | Sheets of the face, 12 minutes. With `film` the talking film, about an hour |
| `python review/make_sheets_r5.py` | Sheets and film, about 15 minutes |
