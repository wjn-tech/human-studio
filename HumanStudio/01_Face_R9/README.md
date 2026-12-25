# Human Studio R9: face customizer and Face Lab

**Status: waiting for the owner's art review. Not approved, not production.**

## Start here

1. Open `HS_Face_Customizer_R9.blend` in Blender 4.3. Allow scripts if asked.
2. Press **N** in the 3D View, open the tab **Face Lab**.
3. The file opens as the accepted R8 Face 1. Click **Refined** to see the R9 sculpt.

Details and the add-on route: `FACE_LAB_GUIDE.md`. Findings, tests and open problems: `R9_REPORT.md`.

## In this folder

| File | What it is |
|---|---|
| `HS_Face_Customizer_R9.blend` | The customizer. Contains the panel, the four faces and 12 starter characters |
| `hs_face_lab.py` | The panel as an installable add-on |
| `sheets/` | Nine picture sheets, all rendered from this file |
| `characters/` | The 12 starter characters as files for **Load file** |
| `reports/` | Test results as JSON |
| `BODY_INTEGRATION_INTERFACE.md` | How the head could join the body later. Proposal only |
| `LICENSE_REGISTRY_R9.json`, `Antonia_Polygon_license.txt` | Sources, licences, credits, file hashes |
| `R9_scripts.tar.gz` | All processing, test and render scripts |

## Must do before any public release

- Credit Antonia Polygon (text in the registry). The licence requires it.
- Get permission from the artists of the four reference pictures. Skin, make-up and hair colours were sampled from them.
