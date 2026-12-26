# Engineering handoff and source-of-truth map

The current list of valid files is in [ASSET_INVENTORY.md](ASSET_INVENTORY.md). The valid face is R9 in [01_Face_R9](../01_Face_R9/ADDED_TO_PROJECT.md).

## Tissue — 08_R4_Tissue
R4.1 adds a layer on top of the frozen body engine and changes none of its files. It is bound to the body topology and default points by hash. The approved files of R4.1 to R4.5b are locked. The control `breast_fixed` = 1 gives R4.5 bit for bit. With it, `edges` = -1 gives R4.4 bit for bit. The switch `plain` in the tissue values turns the coupling off and gives R4.3 bit for bit. Do not edit `data/` by hand, paint in the Tissue Lab instead. `tissue/layer.py` (Python) and `runtime/tissue-runtime.mjs` (JavaScript) give the same result to rounding. Zero tissue returns the engine's own array. Read [README](../08_R4_Tissue/README.md), reports [breasts](../08_R4_Tissue/docs/R4_5b_BREASTS.md), [R4](../08_R4_Tissue/docs/R4_REPORT.md), [R4.4](../08_R4_Tissue/docs/R4_4_REPORT.md), [R4.3](../08_R4_Tissue/docs/R4_3_REPORT.md), [R4.2](../08_R4_Tissue/docs/R4_2_REPORT.md) and [R4.1](../08_R4_Tissue/docs/R4_1_REPORT.md) and [decisions](../08_R4_Tissue/docs/DECISIONS.md).

## Head and body — 10_Head_Body
The joined figure is built from the R4.5b lab file and the R9 face file; neither is changed. The neck piece is a fixed linear function of three rows of head vertices, so it is stored as shape keys with the face's own drivers and needs no script. Head size, neck length and head position are exact shape keys too. Read [README](../10_Head_Body/README.md) and [report](../10_Head_Body/docs/HEAD_BODY_JOIN.md).
Since H2 the tissue layer also moves the rim of the neck when `head_follow` is on. The lab panel then writes the two weights to the object HS_FIGURE and the shape keys of the head read them. Any other program that uses `head_follow` has to give `neck_weights` to its head in the same way. See [H2](../10_Head_Body/docs/H2_FACE_FOLLOWS_FAT.md).
Since M1 the tissue layer has the switch `model_figure` (0 to 1), one shape added after everything else. It moves the joints too: a skeleton made for the default body has to follow it. `build_join.clean_corners` lets a few stored normals at spine and armpit follow the skin again, in the figure file only.

The nails lie on hands and feet, which the model figure moves. `apply` in the lab add-on therefore also moves the nails when that slider changes. The engine keeps the current tissue values in `model.tissue`. They have to be set whenever sliders change without the panel: after connecting and after undo the add-on does it.

## Skeleton — 11_Rig_R5
Joints are not stored as places but as rules: fixed mixes of skin points, evaluated on the body from the proportion sliders and the model figure, without muscle and fat. Weights belong to vertex numbers. The corrective shapes were computed with exactly these joints and weights: after a change in `build_rig.py` run `build_psd.py`, then `build_character.py`. The T-pose is the body of the sliders to a micrometre, so nothing of the approved shapes changes. The rim of the neck belongs to the bone Neck alone on both sides of the seam. Read [README](../11_Rig_R5/README.md) and [report](../11_Rig_R5/docs/R5_SKELETON.md).

## Default body
Since 2026-12-25 the default body has no chest spike. Eleven vertices moved, topology, UVs and vertex order did not. What was renewed and how: [default_body_2026-12-25](default_body_2026-12-25/README.md).

## Face
01_Face_R8 contains the exact Opus return (not altered). Unpack HS_Face_Customizer_R8.blend and read the Antonia attribution. It is a head-and-shoulder/bust setup, **not a full body**. Existing HS_Face and FACE_PANEL property controls are the current working native evaluator. R8 scripts are provided exactly as returned; several reference missing /home/claude/hs/work inputs, so this is not a guaranteed full asset regeneration kit. The Blend itself opened and rendered in Blender 4.3.2. Earlier checks found 16,402 mesh vertices / 16,318 polygons, 120 shape keys, 90 FACE_PANEL properties and 165 drivers; see prior R8 renders. Actual 50/50 Face1/Face4 blend and reversible jaw test were run, but not full visual stress tests. Hair curves are per-face alternatives and do not follow all facial sliders. Eyelid/brow/lash riders are separate from full face animation. R9 must investigate and validate; not production approved.

02_Art_References contains the four original restored image directions plus eight approved generated angular views; keep hair and makeup when comparing styled reference, then inspect neutral clay. Original source cameras are not calibrated; generated side/profile geometry is inferred, not measured. The earlier English handoff in 07 contains exact geometry-only Gold target and three other observed skin patches, plus failed experiments. Other raw head GLBs remain separate source archives and are not required for R9. Do not assume all four complete high-poly head meshes are in the old minimal handoff.

## Body Blender baseline — 03_Body_Blender
Extract the full P23R Batch5 archive together. Female_Integrated_Master_V2.blend is the authoritative preserved previous integrated scene; DO NOT use V2 head appearance to replace R8. The file contains a hidden full-resolution body art reference (218,576 vertices / 436,888 faces) and Body Canonical (43,642 vertices / 54,627 polygons), independent nail geometry and 59 total meshes. Body canonical UV is Body_UV_v14. Neck and head parts are old V2 and kept as engineering reference. Use the body canonical reference (not render triangulated exports) for vertex-index-sensitive data. Do not modify default coordinates, topology, UV, body nail attachment, morphology, or archived art.

Open Human_Studio_Core/ in the same directory. It contains the Python source, NPZ canonical body/nails, morphology and weights, anatomy landmarks and symmetry mapping, 92-ID registry, ranges/dependency graphs/measurements/constraints, Blender Body Lab and Material Lab, tests, documentation, license registry. It also includes component/neck sync code and the prior reports. Drivers use canonical-base recalculation and local weight fields. Do not implement body sliders again. Install Body_Lab_V2_Integration.zip and Material_Lab_V2_Compatible.zip if needed; open the 3D View sidebar (N) > Human Studio. Python smoke test, from extracted project: blender -b Female_Integrated_Master_V2.blend --python-exit-code 1 --python Human_Studio_Core/tests/test_body_lab_blender.py -- Body_Lab_Smoke_Report.json. Historical tests require matching source and Blender versions; read test scripts for prerequisites.

Old V2: body rim 294 points, head rim 170, dedicated bridge. Old mapping is sampled at approved body states; it cannot apply to R8 topology. R8 boundary/scale/coordinate frame must be measured and adapted afresh. Body uses meters, Z up, front -Y, X center, sole at Z=0, approximately 1.70 m. No unapproved body edits or head scale making body proportion unnatural.

## Runtime — 04_Runtime_Editor
Use the matched P23R Batch5 R1 Editor release, NOT the earlier unintegrated R1 Batch5. Actual runtime file tree:
- R1_input/HumanStudio_R1/assets/bundle/body/mesh/ — canonical body exchange arrays, source indexed geometry, attributes and groups.
- R1_input/HumanStudio_R1/assets/bundle/body/core/Human_Studio_Core/ — original Python source and data baseline.
- R1_input/HumanStudio_R1/assets/bundle/body/material/ and textures/ — body material Blend and baked/procedural/base-color/roughness/masks.
- R1_Batch3/runtime/ — native JS numerical body evaluator, measurements, state, limits, presets, worker.
- R1_Batch4/ — assembly and audited adapters; bundled Three.js 0.181.2.
- R1_Batch5/editor/ and launch.mjs — portable offline UI/runtime.
- V2_assets/v2_bundle/ — previous V2 head components and interface assets only.
- tests/V2_Assembly_Runtime_Test.mjs — V2 assembly reference test.

Fresh verification of archive via node R1_Batch5/launch.mjs --verify succeeded: 45 source assets/752 source files, 27 V2 assets/366 V2 files, 1328 routes. See verification/editor_verify.json. Windows startup: Start_Human_Studio.bat; macOS/Linux start-human-studio.sh. Node 20+, WebGL2; no npm install, external CDN or public server needed. Browser materials approximate the authoritative Blender shader. Static GLB export is not a rigged or animated deliverable; GLB UV seam splits mean exported vertex counts are not canonical indices. R1 reports in 07 describe tests of the existing engine, not new R8 integration.

## Art master backups — 05_Art_Master_Backups
- Human_Studio_R9_Axilla_Final_INTERNAL.zip: final body high-poly reference (spot/out/Female_Integrated_Axilla_Final.blend), exact SHA-256 5e854211c43e71ed5b082a80be106cc41b7728dd11a20676fbe02adfc1bc2b1a as declared by canonical/Immutable_Art_Master.json. This R9 refers to the earlier BODY axilla revision, not the upcoming FACE R9.
- Human_Studio_P21_v14_Toe_Long_Arcs_INTERNAL.zip: last body topology/toe milestone before body parameterization. May retain a legacy head. Use only as body archive, not active master.
- Human_Studio_P20R2_ArtMaster_INTERNAL.zip: earlier original body reconstruction and tooling, not exact final axilla geometry.
- Original_Female_Source.glb: original uploaded source. Clothing is part of the source outer shell; known arm-length/anatomy defects and inferred under-clothing geometry; never blindly copy.
These are backups, not multiple competing active body candidates. The final exact art master is also included as the hidden high-resolution object inside the current Blender baseline.

## Materials supplement — 06_Materials_Supplement
All 44 original body bake PNG files and 39 surface texture PNG files match byte-for-byte the corresponding names in R1 portable asset bundle. To avoid duplicate data, the material supplement includes the optional baked-body Blend and original QA/registry/wiring records rather than another full texture archive. Reconstruct the original paths from runtime body/textures/ as needed (move legacy_face_archive Face_Micro files only when reproducing archived old-face work; never apply them to R8). Keep original authoring Blend untouched. No old head normal/displacement/texture may be applied blindly to the R8 face. Check source rights and re-bake identity-specific details if needed. 
## Earlier research — 07_Research_and_Tests
Prior English minimal Opus handoff, R0 audit and R1 reports/test sources are included for reference. Failed MakeHuman/ICT and local deformations are not active routes. Small numeric surface residuals did not achieve the user's desired facial art quality. Do not treat them as validated production assets. Humanoit public code and MIT attribution are in runtime, no proprietary CharacterRuntime included. Research audit identifies experimental, interface-only and verified functions separately.

## Licensing and privacy
Keep all originals within private internal development. Antonia figure release license text CC BY 3.0 credits Olaf Delgado-Friedrichs and contributors; separate MeshOnly CC0 grant is for two specific OBJ files, NOT automatically all embedded textures/morphs/hair. See original license and per-asset registries. The reference game-derived characters, AI reconstructions/texture sampling and any third-party data require separate clearance before commercial release. No blanket license claim. Use free/open source tooling permitting commercial use, no paid Faceform Wrap route, no unclear proprietary character data. Preserve attribution, verify each asset used, and record missing rights. 
