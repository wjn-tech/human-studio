# Which asset is the valid one

Checked on 2026-12-25 by content and hash, not by file name. Paths start at `HumanStudio/` unless stated otherwise.

| Part | Valid version | Where | SHA-256 (start) |
|---|---|---|---|
| Body, default shape | Object `Body Canonical \| P2.1 v14 Long Arc Toe Ends`, 43,642 vertices, 54,627 polygons, UV `Body_UV_v14` | `03_Body_Blender/HumanStudio_P23R_Batch5_Blender_INTERNAL/Female_Integrated_Master_V2.blend` | file 050025f4 |
| Body, same shape as data | `canonical/body.npz` | `.../Human_Studio_Core/` | file 2314b25e, points 93b72862, topology 4ed7f336 |
| Body engine | 92 parameters, Batch 5 | `.../Human_Studio_Core/deformation/engine.py` | 10c834eb |
| High-poly body reference | `Female_Integrated_Axilla_Final.blend` | `05_Art_Master_Backups/`, also hidden in the body master | 5e854211 |
| Face | **R9**, `HS_Face_Customizer_R9.blend`, md5 b6f98171 | `01_Face_R9/`, added on 2026-12-25 | 9ec2948e |
| Face, previous | R8, `HS_Face_Customizer_R8.blend`, md5 944cce76, kept as backup | `01_Face_R8/` | 006fe2e6 |
| Web editor and JavaScript body runtime | R1 Batch 5, portable | `04_Runtime_Editor/HumanStudio_P23R_Batch5_R1_Editor_Portable_INTERNAL/` | protected by its own hash lists |
| Soft-tissue groundwork | P2.2, 34 channels | `.../R1_input/HumanStudio_R1/assets/bundle/body/soft_tissue/` | same topology 4ed7f336 |
| Tissue shapes, approved | **R4.1**, `data/Tissue_Shapes_R4.npz`, approved by the owner on 2026-12-25 | `08_R4_Tissue/` | 4d7f7cd6 |
| Tissue shapes and lines, in review | **R4.2**, `data/Tissue_Shapes_R4_2.npz`, `data/detail/` | `08_R4_Tissue/` | listed in `data/Tissue_Spec_R4.json` |

Not valid for new work: the V2 head inside the body master (size reference only), the older zips in `05_Art_Master_Backups/` other than the high-poly reference, and the experiments in `07_Research_and_Tests/`.

## Open points

- The skin maps and colours of the R8 and R9 faces were sampled from four reference pictures without cleared rights. Clear or repaint them before anything is published.
- The approved body has small mesh faults at the right side of the chest, the left armpit, the back beside the spine and the right ankle. See `08_R4_Tissue/review/sheets/R4_1_11_faults_in_master.jpg`. They are documented and not changed. An optional repair exists for the chest only, off by default. The ankle needs sculpting by hand.
