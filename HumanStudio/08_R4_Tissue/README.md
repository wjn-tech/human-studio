# R4.1 Tissue Lab

Anatomical regions, tissue data and first static muscle and fat shapes for the frozen Human Studio body.
**Status: R4.1 passed its engineering checks and was approved by the owner on 2026-12-25.**

## Open it

1. Open `HS_Tissue_Lab_R4_1.blend` in Blender 4.3 or newer (tested in 4.3 and 5.2.2). Keep the file inside this folder.
2. Blender asks about scripts in the file: choose **Allow Execution**. If you prefer not to, install `blender/hs_tissue_lab_r4_1.zip` once in Edit > Preferences > Add-ons > Install from Disk.
3. Press **N** in the 3D view, open the tab **Human Studio**, press **Connect**.
4. Move the muscle and fat sliders, or press Default, Athletic, Strong, Soft or Full. All sliders at zero give the approved body exactly.
5. Under *Look at the data* pick a group and a field, then **Show on body**. **Hide** removes the colours.

Start with the pictures in `review/sheets/` and the report in `docs/R4_1_REPORT.md`.

## Painting a field

Choose one side, open *Paint and export*, press **Start painting**, paint, press **Keep**. The result is stored in `data/edits/` and used at once for views and export. The built data is never overwritten.
The slider shapes follow only after a rebuild (`build/build.py`, about one minute). The rebuild needs SciPy, which Blender does not include. Fat areas and skin attachment change the shapes directly, muscle areas change how strongly the muscle swells there.

## Folders

| Folder | Content |
|---|---|
| `data/` | 196 fields, 12 controls, 24 one-sided shapes, bone and collision proxies, specification with hashes |
| `tissue/` | Python layer on top of the body engine, NumPy only |
| `runtime/` | The same layer in JavaScript, plus exported files for a standalone runtime |
| `blender/` | The Tissue Lab add-on, as source and as zip |
| `build/` | Scripts that build all data from the frozen body |
| `tests/`, `reports/` | Automated tests and their results |
| `review/` | Review sheets and the script that renders them |
| `docs/` | Report and technical decisions |

## Use from code

```python
from tissue import load                     # with 08_R4_Tissue on the Python path
model = load()
points, head_offset = model.deform({'height': .3}, {'muscle_deltoid': .6, 'fat_abdomen': .4})
```

```js
const tissue = await loadTissue(readFile);  // runtime/tissue-runtime.mjs
const body = createTissueRuntime(bodyRuntime, tissue);
```

## Tests

| Command | Checks |
|---|---|
| `python tests/test_tissue.py report.json 300` | data, shapes, measurements, strict geometry, random bodies (bpy wheel and SciPy) |
| `python tests/parity_make.py OUT` then `node tests/parity_check.mjs OUT` | Python against JavaScript |
| `blender -b MASTER.blend --python tests/test_tissue_lab_blender.py -- report.json` | the add-on |
| `blender -b --python tests/test_installed_zip.py -- FILE.blend` | the installed zip with file scripts blocked |
| `tests/window_test.py` | real mouse and keyboard session (Linux with xdotool) |
