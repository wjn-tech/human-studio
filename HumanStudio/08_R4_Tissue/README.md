# R4 Tissue Lab

Muscle and fat for the frozen Human Studio body: anatomical regions, tissue data, static shapes and fine muscle lines.

| Stage | Status |
|---|---|
| R4.1: tissue data, first muscle and fat shapes | Approved by the owner on 2026-12-25. Locked |
| R4.2: muscles for the rest of the body, fine definition | Approved by the owner on 2026-12-25. Locked |
| R4.3: fat for the whole body, heavier figures | Approved by the owner on 2026-12-25. Locked |
| R4.4: muscle, fat and proportions act on each other | Approved by the owner on 2026-12-25 |
| R4.5: corrective shapes for difficult combinations | Approved by the owner on 2026-12-26 |
| R4.5b: breasts follow body fat, own size slider | Approved by the owner on 2026-12-26 |
| H2: neck follows body fat. Off here, used by the figure in `../10_Head_Body` | Approved by the owner on 2026-12-26 |
| M1: model figure, one slider and the build *Model*, see `docs/M1_MODEL_FIGURE.md` | Approved by the owner on 2026-12-26. New characters start with it |
| R6: fuller bust, lift, closer together, see `../12_Soft_R6/docs/R6_SOFT_TISSUE.md` | Passed the engineering checks. **Waiting for the owner's art review** |
| R4.8: validation of the whole female range | Passed |

## Open it

1. Open `HS_Tissue_Lab_R4_5b.blend` in Blender 4.3 or newer (tested in 4.3 and 5.2.2). Keep the file inside this folder.
2. Blender asks about scripts in the file: choose **Allow Execution**. If you prefer not to, install `blender/hs_tissue_lab_r4_5b.zip` once in Edit > Preferences > Add-ons > Install from Disk. An older version of the add-on is replaced.
3. Press **N** in the 3D view, open the tab **Human Studio**, press **Connect**.
4. The file opens as the model figure. Press one of the thirteen builds or move the four main sliders: body fat, where the fat sits, muscle, where the muscle sits. **Model (start)** gives the model figure back, **First body** the approved body of the master, exactly. Muscle goes from -1 to 1, fat from -1 to 2. Above 1 the figure gets heavy.
5. Open *Single muscles* or *Single fat areas* for the details. They add to the main sliders.
6. **Keep the weight** moves the body fat by itself so that the estimated weight stays the same. **Areas act on each other** switches the coupling of R4.4 off and on. Off is exactly the approved R4.3. **Smooth** hides the edges that some Body Lab sliders leave: where muscle or fat is, everywhere, or off (exactly R4.4). **Breast size** sets the size at the same body fat; at zero it follows the fat. The switch *Breasts follow body fat* is under *Single fat areas*. **Fuller bust** goes beyond the range of Breast size, **Lift** and **Closer together** shape it.
7. **Definition** shows the fine lines between the muscles. The view then changes to a neutral material with side light. The eye beside the slider switches it off.
8. Under *Look at the data* pick a group and a field, then **Show on body**. **Hide** removes the colours.

Start with the pictures in `review/sheets/` and the report in `docs/R4_REPORT.md` and `docs/R4_5b_BREASTS.md`.

## Painting a field

Choose one side, open *Paint and export*, press **Start painting**, paint, press **Keep**. The result is stored in `data/edits/` and used at once for views and export. The built data is never overwritten.

The slider shapes do not follow, because the approved shapes are locked. To try a painted field on the shapes, build into another folder: `python build/build.py OUT_FOLDER` (about one minute, needs SciPy).

## Folders

| Folder | Content |
|---|---|
| `data/` | 196 fields, 24 single and 4 main controls, shapes, coupling, correctives, breasts, neck, bone and collision proxies, specification with hashes. `data/detail/` holds the height map of the fine lines |
| `tissue/` | Python layer on top of the body engine, NumPy only |
| `runtime/` | The same layer in JavaScript, plus exported files for a standalone runtime |
| `blender/` | The Tissue Lab add-on, as source and as zip |
| `build/` | Scripts that build all data from the frozen body |
| `tests/`, `reports/` | Automated tests and their results |
| `review/` | Review sheets and the scripts that render them |
| `docs/` | Reports and technical decisions |

## Use from code

```python
from tissue import load                     # with 08_R4_Tissue on the Python path
model = load()
values = {'body_fat': .8, 'body_fat_place': -.5, 'muscle_calf': .6, 'definition': .5}
points, head_offset = model.deform({'height': .3}, values)
weight = model.data.detail_weight(values)   # one number per vertex, None when the lines are off
model.composition({'height': .3}, values)['weight_kg']               # estimate
fat, kg = model.keep_weight(55, {'height': .3}, {'body_muscle': 1})   # body fat for a wanted weight
```

```js
const tissue = await loadTissue(readFile);  // runtime/tissue-runtime.mjs
const body = createTissueRuntime(bodyRuntime, tissue);
const {v} = body.deform({height: .3}, values), weight = body.detailWeight(values);
```

Fine lines in any material: height in mm = (map value - 32768) / 32767 * 2, times the weight, as bump, normal or displacement on `Body_UV_v14`.

## Rebuild

| Command | Writes |
|---|---|
| `python build/build.py OUT_FOLDER` | A complete R4.1 data folder elsewhere. Refuses to write into `data/` |
| `python build/build_r42.py OUT_FOLDER`, then `python build/detail.py OUT_FOLDER` | The R4.2 shapes and lines elsewhere. Refuse to write into `data/` |
| `python build/build_r43.py OUT_FOLDER` | The R4.3 shapes elsewhere, copy `data/` there first. Refuses to write into `data/` |
| `python build/build_r44.py OUT_FOLDER` | The R4.4 coupling elsewhere, copy `data/` there first. Refuses to write into `data/` |
| `python build/build_r45.py OUT_FOLDER` | The R4.5 corrective shapes elsewhere, copy `data/` there first. Refuses to write into `data/` |
| `python build/build_r45b.py OUT_FOLDER` | The breast shapes elsewhere, copy `data/` there first. Refuses to write into `data/` |
| `python build/build_r6.py OUT_FOLDER` | The fuller bust. `build/bust_r6.py` is the simulation behind it |
| `python build/model_figure.py` | The model figure in `data/`. Needs SciPy |
| `python ../10_Head_Body/build/build_fat.py` | The neck shapes in `data/`, together with the face shapes of the figure |
| `python -m tissue.export_runtime` | `runtime/bundle/` |
| `python build/make_zip.py` | The add-on zip |
| `blender MASTER.blend --python build/make_blend.py` | The lab file |

## Tests

| Command | Checks |
|---|---|
| `python tests/test_tissue.py report.json 300` | data, shapes, lines, measurements, coupling, strict geometry, random bodies (bpy wheel and SciPy) |
| `python tests/test_bust_r6.py` | the fuller bust |
| `python tests/validate_female.py report.json` | the whole female range: all sliders, presets and random people with muscle and fat |
| `python tests/parity_make.py OUT` then `node tests/parity_check.mjs OUT` | Python against JavaScript |
| `blender -b MASTER.blend --python tests/test_tissue_lab_blender.py -- report.json` | the add-on |
| `blender -b --python tests/test_installed_zip.py -- FILE.blend` | the installed zip with file scripts blocked |
| `tests/window_test.py` | real mouse and keyboard session (Linux with xdotool) |
