# Human Studio — Complete engineering handoff to Opus
Date: 2026-12-24. Private internal development only.

## Start here
The project is an autonomous AAA-quality parametric human character system for commercial game development. The current bottleneck is **facial art quality and stable, broad identity customization**, not the body engine. R8 is the current face candidate; it has not yet passed R9 art acceptance. Do not replace the approved body, start a new body generator, or restart the failed MakeHuman face-fitting route.

Read docs/OPUS_NEXT_TASK_R9.md first. Read docs/MASTER_ROADMAP.md for later-stage context, not authorization to implement everything now. Read docs/ENGINEERING_HANDOFF.md for exact files, stable interfaces and known limits. FILE_MANIFEST.json records byte counts and SHA-256; verify before modifying. All nested archives are original delivered releases, deliberately kept byte-for-byte so their validation manifests and licenses remain valid. English handoff documentation and outer filenames are supplied; legacy original packages contain some localized Chinese labels, reports and UI strings. Do not replace or rename those inside frozen releases just to change language.

## Where to begin
1. Unpack 01_Face_R8/Opus_R8_Customizer.zip into a new working folder. Open HS_Face_Customizer_R8.blend. This is the candidate face evaluator and native morph workspace.
2. Unpack 02_Art_References/HumanStudio_Approved_Multiview_References.zip. It contains all 12 approved views of the four reference characters, including AI-inferred side/45-degree art guidance.
3. Unpack 03_Body_Blender/HumanStudio_P23R_Batch5_Blender_INTERNAL.zip separately. Open Female_Integrated_Master_V2.blend to inspect the accepted body and its **old** V2 head. Use the body and art master as locked inputs only. The old V2 head is an integration reference, NOT the face to continue.
4. Unpack 04_Runtime_Editor/HumanStudio_P23R_Batch5_R1_Editor_Portable_INTERNAL.zip separately. Keep its full directory layout. Node.js 20+; Windows Start_Human_Studio.bat or macOS/Linux start-human-studio.sh; local URL http://127.0.0.1:5849/R1_Batch5/editor/index.html. Offline integrity test: node R1_Batch5/launch.mjs --verify.
5. 05_Art_Master_Backups has the exact high-poly art reference, original body GLB, original P2.0R2 work, and P2.1 v14 body milestone. 06_Materials_Supplement includes optional P23M authoring records; textures are already present in the portable runtime. 07_Research_and_Tests preserves selected technical audit reports, the earlier English handoff and test source. Read failed face research only to avoid repeating mistakes.
6. Keep all three main workspaces independent. Work on a copy of R8. Do not modify archived assets or manifests.

All art assets are private research/internal evaluation until per-asset commercial rights are verified. The user asked for a full project handoff, not public redistribution. No Faceform Wrap, paid tooling, private Humanoit CharacterRuntime or unclear MetaHuman DNA/model data may enter the production pipeline. 
