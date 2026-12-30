# Human Studio — English engineering handoff

Current state (2026-12-30): the owner has declared the face stage R3 complete. The valid face is R9. The female half of R4 tissue is done, the current task is R8, hair (`15_Hair_R8`, thirteen styles, waiting for the art review), R9 clothes were delivered before it: R4.1 to R4.4 were approved by the owner on 2026-12-25 and R4.5 (corrective shapes for difficult combinations) on 2026-12-26. The breast shapes that follow body fat were approved the same day. The R9 face joined with the body (10_Head_Body, H1) and the head size 0.95 were approved the same day. Face and neck following body fat (H2) was approved the same day, and the neck repair became part of the default body. The model figure (M1) was approved the same day, and every new character starts as the model figure. The skeleton with poses and a walk (R5, first part, 11_Rig_R5) was approved the same day. The moving face with expressions, blinking, gaze and speech (R5, second part) was delivered the same day. The owner approved it on 2026-12-28. On 2026-12-27 a fuller chest, soft tissue that moves, run, jump, turn and sportswear (R6, 12_Soft_R6) were built and tested. The owner found the first version of the chest too firm. A second one moved softly but was pointed and did not sag. The third version, round and hanging by its own weight, looked right at rest but swung like a cone, and the large sizes were still pointed. In the fourth version every size has the front of a ball and the breast travels as one round mass. The owner approved it on 2026-12-28 and ordered skin and face colours (R7, 13_Skin_R7). They were built and tested the same day. The owner then ordered clothes before hair (R9, 14_Clothes_R9): six outfits that fit every figure, with cloth simulation. Stockings, tights and ten pairs of shoes followed on 2026-12-29. All of them wait for the art review. The female body range is validated. The male body is on hold. The default body has the chest repair since 2026-12-25. The standard body is frozen.

- New work: [Tissue Lab](08_R4_Tissue/README.md), [breast shapes](08_R4_Tissue/docs/R4_5b_BREASTS.md), [R4 report](08_R4_Tissue/docs/R4_REPORT.md), [R4.4 report](08_R4_Tissue/docs/R4_4_REPORT.md), [R4.3 report](08_R4_Tissue/docs/R4_3_REPORT.md), [R4.2 report](08_R4_Tissue/docs/R4_2_REPORT.md), [R4.1 report](08_R4_Tissue/docs/R4_1_REPORT.md)
- [Model figure](08_R4_Tissue/docs/M1_MODEL_FIGURE.md)
- New default body: [chest](docs/default_body_2026-12-25/README.md), [neck](docs/default_body_2026-12-26/README.md)
- [Whole figure: R9 face on the body](10_Head_Body/README.md)
- [Character with skeleton, poses, walk and moving face](11_Rig_R5/README.md), [report on the face](11_Rig_R5/docs/R5_FACE.md)
- [Soft tissue, movement, fuller chest, sportswear](12_Soft_R6/README.md), [report](12_Soft_R6/docs/R6_SOFT_TISSUE.md), [live touch and elastic flesh](12_Soft_R6/docs/R6_2_TOUCH_AND_ELASTIC.md)
- [Skin, eyes and makeup](13_Skin_R7/README.md), [report](13_Skin_R7/docs/R7_SKIN.md)
- [Clothes](14_Clothes_R9/README.md), [report](14_Clothes_R9/docs/R9_CLOTHES.md)
- [Example skeleton](09_R5_Rig_Example/EXAMPLE_SKELETON_CHECK.md)
- [R9 face](01_Face_R9/ADDED_TO_PROJECT.md)
- [Which asset is the valid one](docs/ASSET_INVENTORY.md)

The notes below describe the earlier R8 handoff and stay for reference. Where they differ from the lines above, the lines above count.

## Start here
1. Read [R9 assignment](docs/OPUS_NEXT_TASK_R9.md), [engineering handoff](docs/ENGINEERING_HANDOFF.md) and [master roadmap](docs/MASTER_ROADMAP.md).
2. Open **01_Face_R8/Opus_R8_Customizer/Opus_R8_Customizer/HS_Face_Customizer_R8.blend** in Blender. R8 is a head-and-shoulder model, not a new full body.
3. The twelve approved reference images are in **02_Art_References/HumanStudio_Approved_Multiview_References/**. They establish art direction, not calibrated 3D measurements.
4. Open **03_Body_Blender/HumanStudio_P23R_Batch5_Blender_INTERNAL/Female_Integrated_Master_V2.blend**. The accepted body, 92-parameter Python engine and old V2 head/interface are preserved. Do not use the old V2 head as the new face candidate.
5. Run the independent body editor under **04_Runtime_Editor/HumanStudio_P23R_Batch5_R1_Editor_Portable_INTERNAL/**. Node.js 20+ and a WebGL2 browser are required. Windows: double-click Start_Human_Studio.bat. Linux/macOS: run start-human-studio.sh. It opens http://127.0.0.1:5849/R1_Batch5/editor/index.html. Integrity check: node R1_Batch5/launch.mjs --verify.
6. **05_Art_Master_Backups/** contains the actual high-poly body, earlier reconstruction and final body topology archive. **06_Materials_Supplement/** contains body texture metadata and optional authoring materials. **07_Research_and_Tests/** contains selected old experiments and actual test results. No failed historical face model is a production candidate.

## English localization
All packaged filenames and scanned editable text have been localized. Parameter IDs and numerical values are not changed; compatibility fields such as `zh` retain their original keys and now carry English display strings. Legacy notes were machine-translated, with key user-facing labels corrected. Original historical Chinese screenshots are replaced by English evidence notes where applicable; their source images are retained in the preceding Git revision. The actual unannotated model renders and all geometry are preserved. The retained original manifest describes the preceding archive; new portable runtime hashes were regenerated and verified after localization.

## License and production scope
This is an engineering and art-review candidate, not a commercial release. Public visibility does not grant rights to reuse third-party assets. Preserve attribution and verify asset-specific rights before commercial distribution. Do not change the accepted body. (Until 2026-12-24 this line also blocked stages after R9; the owner has since ordered R4.)
