# Which asset is the valid one

Checked on 2026-12-27 by content and hash, not by file name. Paths start at `HumanStudio/` unless stated otherwise.

| Part | Valid version | Where | SHA-256 (start) |
|---|---|---|---|
| Body, default shape (since 2026-12-25 without the chest spike, since 2026-12-26 without the dents in the neck, see `docs/default_body_2026-12-26/`) | Object `Body Canonical \| P2.1 v14 Long Arc Toe Ends`, 43,642 vertices, 54,627 polygons, UV `Body_UV_v14` | `03_Body_Blender/HumanStudio_P23R_Batch5_Blender_INTERNAL/Female_Integrated_Master_V2.blend` | file 9eb3245e |
| Body, same shape as data | `canonical/body.npz` | `.../Human_Studio_Core/` | file 9328fc58, points 2d6a0616, topology 4ed7f336 |
| Body engine | 92 parameters, Batch 5 | `.../Human_Studio_Core/deformation/engine.py` | 10c834eb |
| High-poly body reference | `Female_Integrated_Axilla_Final.blend` | `05_Art_Master_Backups/`, also hidden in the body master | 5e854211 |
| Face | **R9**, `HS_Face_Customizer_R9.blend`, md5 b6f98171 | `01_Face_R9/`, added on 2026-12-25 | 9ec2948e |
| Face, previous | R8, `HS_Face_Customizer_R8.blend`, md5 944cce76, kept as backup | `01_Face_R8/` | 006fe2e6 |
| Web editor and JavaScript body runtime | R1 Batch 5, portable | `04_Runtime_Editor/HumanStudio_P23R_Batch5_R1_Editor_Portable_INTERNAL/` | protected by its own hash lists |
| Soft-tissue groundwork | P2.2, 34 channels | `.../R1_input/HumanStudio_R1/assets/bundle/body/soft_tissue/` | same topology 4ed7f336 |
| Tissue shapes, approved | **R4.1**, `data/Tissue_Shapes_R4.npz`, approved by the owner on 2026-12-25 | `08_R4_Tissue/` | 4d7f7cd6 |
| Tissue shapes and lines, approved | **R4.2**, `data/Tissue_Shapes_R4_2.npz`, `data/Tissue_Detail_R4_2.npz`, `data/detail/`, approved by the owner on 2026-12-25 | `08_R4_Tissue/` | 7a0d5c76, 91604e2f |
| Tissue shapes, approved | **R4.3**, `data/Tissue_Shapes_R4_3.npz`, approved by the owner on 2026-12-25 | `08_R4_Tissue/` | af8cd079 |
| Tissue coupling, approved | **R4.4**, `data/Tissue_Coupling_R4.json` and `.npz`, approved by the owner on 2026-12-25 | `08_R4_Tissue/` | c3cb9c92, 03a76948 |
| Corrective shapes, approved | **R4.5**, `data/Tissue_Correctives_R4_5.json` and `.npz`, approved by the owner on 2026-12-26 | `08_R4_Tissue/` | 4f078191, 8f32add4 |
| Whole figure | `HS_Figure.blend`, R9 face on the body, face and neck follow body fat (H2), starts as the model figure (M1), made by `build/build_join.py`. Earlier states: Git tags `h1-approved`, `h2-approved`, `m1-approved` | `10_Head_Body/` | 0b840369 |
| Whole character with skeleton, moving face, soft tissue, sportswear, skin, makeup, tab for clothes | **R5, R6, R7 and R9**, `HS_Character.blend`, made by `build/build_character.py` from the whole figure. Skeleton approved by the owner on 2026-12-26 (Git tag `r5-body-approved`). Moving face and soft tissue approved on 2026-12-28 (tag `r6-approved`). Skin in review | `11_Rig_R5/` | 3d4944f5 |
| Skeleton and weights, approved | `data/Rig_R5.npz` and `.json` | `11_Rig_R5/` | 2a2e1165, 2fa81819 |
| Corrective shapes for bent joints, approved | `data/Pose_Shapes_R5.npz`, `data/Pose_Rules_R5.json` | `11_Rig_R5/` | f04c35fe, 5ac54e57 |
| Export for game engines, experiment | `export/HS_Start_Figure_Walk.glb` | `11_Rig_R5/` | 94f82609 |
| Export with the run, experiment | `export/HS_Hourglass_Run.glb`, `export/HS_Hourglass_Run.rules.json` | `12_Soft_R6/` | 6e370012, c36e3865 |
| Fuller bust, approved on 2026-12-28 | **R6**, `data/Tissue_Bust_R6.json` and `.npz` | `08_R4_Tissue/` | 29d360b0, 3c6243a3 |
| Cage of the soft tissue, approved on 2026-12-28 | **R6**, `data/Soft_R6.npz` and `.json` | `12_Soft_R6/` | 51114ac4, 969f6028 |
| Elastic layer of the whole body, in review | **R7**, `data/Flesh_R7.npz` | `12_Soft_R6/` | 36c57b5c |
| Cut of the sportswear, approved on 2026-12-28 | **R6**, `data/Cover_R6.npz` | `12_Soft_R6/` | 0a937a5c |
| Movements of the face, approved on 2026-12-28 | `data/Face_Shapes_R5.npz`, `data/Face_Lids_R5.npz`, `data/Face_Lines_R5.png` | `11_Rig_R5/` | 26d439dc, f37140fc, 6707f030 |
| Sounds of English words, spoken sample | `data/Words_CMUdict.txt.gz`, `data/voice/Sample_sentence.wav` | `11_Rig_R5/` | 499be871, ed70944b |
| Maps of skin, lips, eyes, in review | **R7**, `data/Face_*.png`, `data/Skin_Tile*.png`, `data/Eye_*.png`, `data/HS_Skin_Table_*.png`, made by `build/` | `13_Skin_R7/` | 79efa130, b2a754c2, da01c13a, 55045db8, 508582af, 49f30f12, 4b7ebc84, 10ddfe00, eaad0579, f987fca5, 320fd5c1, 1f0695a8 |
| Ten pairs of shoes, in review, own work | **R9**, `data/shoes/<name>.npz`, `data/textures/shoes_*`, made by `build/build_shoes.py` | `14_Clothes_R9/` | c9d10a7c, 399fd048, 436077ba, 723bf184, d2b943ff, daca9fb5, cbe6fd90, 1517df2a, 8ca8db9c, 4b61d725 |
| Stockings and lace, in review, own work | **R9**, `data/stockings.npz`, `data/textures/stockings_lace.png`, made by `build/build_stockings.py` and `build/make_lace.py` | `14_Clothes_R9/` | 779c2b37, 2526fc3f |
| Six outfits, in review, **rights not cleared** | **R9**, `data/<outfit>.npz`, `data/textures/`, made by `build/` from files of the owner | `14_Clothes_R9/` | 57fb7f8d, 6097d86d, cf38eb53, 82f237cc, d5bd3542, 4b38622c |
| Three outfits of the second package with boots, in review, **rights not cleared** | **R9**, `data/{pilot,gown,bow}.npz`, `data/shoes/armor_boots.npz`, `data/textures/`, made by `build/` from files of the owner. The undersuit in `pilot.npz` is own work | `14_Clothes_R9/` | b33e7b86, c62a8533, 8139464c, 6400f386 |
| Thirteen hairstyles, in review, own work | **R8**, `data/*.npz`, made by `build/build_hair.py`, own designs, no material of others | `15_Hair_R8/` | af8fa788, ca13c410 |
| Evening sandals, in review, own work | **R9**, `data/shoes/evening.npz`, made by `build/build_shoes.py` | `14_Clothes_R9/` | 32631cd3 |
| Tissue Lab file | `HS_Tissue_Lab_R4_5b.blend`, starts as the model figure | `08_R4_Tissue/` | 4be04bb8 |
| Neck shapes, approved | **H2**, `data/Tissue_Neck_R4.json` and `.npz`, approved by the owner on 2026-12-26 | `08_R4_Tissue/` | f7eda39b, 6f956cab |
| Model figure, approved | **M1**, `data/Tissue_Model_R4.json` and `.npz`, approved by the owner on 2026-12-26, start of every new character | `08_R4_Tissue/` | 389137c0, d270c972 |
| Breast shapes, approved | **R4.5b**, `data/Tissue_Breast_R4.json` and `.npz`, approved by the owner on 2026-12-26 | `08_R4_Tissue/` | b44522f1, 4891dca8 |
| Example skeleton, reference for R5 | `Example_Skeleton_AccuRIG.npz`, `HumanStudio_Body_Posable_Example.blend`, cleared by the owner on 2026-12-25 | `09_R5_Rig_Example/` | a689acec, 457ec38a |
| Body copy for rigging | `HumanStudio_Body_For_Rigging.blend` and `.fbx` | `09_R5_Rig_Example/` | b99216f5, aca7b918 |

Not valid for new work: the old default body (points 93b72862) in the archives, the V2 head inside the body master (size reference only), the older zips in `05_Art_Master_Backups/` other than the high-poly reference, and the experiments in `07_Research_and_Tests/`.

## Open points

- The hair of the R9 file has no crown, it was made for portraits. Since R8 (2026-12-30) the character file has own hairstyles instead, see `15_Hair_R8`.
- The skin maps and colours of the R8 and R9 faces were sampled from four reference pictures without cleared rights. Since R7 the character file and the exports use own maps instead. Since R8 (2026-12-30) the hair too. The old maps stay in `01_Face_R8` and `01_Face_R9` as history and must not go into a release.
- The approved body has small mesh faults at the left armpit, the back beside the spine and the right ankle. See `08_R4_Tissue/review/sheets/R4_1_11_faults_in_master.jpg`. They are documented and not changed. The spike at the right side of the chest is repaired in the default body. The ankle needs sculpting by hand. Two small dents and some scratches in the upper neck show in hard side light, see `10_Head_Body/review/sheets/H2_6_Neck_Dents.jpg`. A switch repairs them, the default body is unchanged.
- The nine outfits and the armour boots: the owner has to name the service and the plan that made them. See `14_Clothes_R9/LICENSE_REGISTRY_R9.json`.
- AccuRIG: cleared for commercial use by the owner on 2026-12-25.
