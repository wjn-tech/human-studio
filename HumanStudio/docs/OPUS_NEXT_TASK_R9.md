# R9 — Face customizer validation and production-readiness candidate

Execute this stage first and stop for the user's art review. Preserve all four R8 presets, default appearances, native topology, UV, shape keys, drivers, eye/oral assets, material and hair. Do not restart from a generic human template or unconstrained per-vertex fitting. Back up R8 before changing anything.

## Goal
Deliver a genuinely usable face editor that produces many distinct attractive adult female faces, not four static looks or the same face under different cosmetics. The visual target is the semi-realistic AAA game character quality demonstrated by the four reference sets. Respect real three-dimensional face structure, full natural cheeks where appropriate, eye/brow shape and position, balanced facial thirds, lips, nose, skull, chin and profile. The user specifically dislikes pinched cheeks, pointed or stretched faces, uncanny features, cavities, folds, twisted heads and generic MakeHuman aesthetics.

## Art and technical evaluation
- Compare each of the four R8 identities to its own three-view reference set: matching front, 45-degree and side angles; use consistent framing and lighting. Render both fully styled and neutral clay with hair/makeup removed. The reference auxiliary views are AI-inferred art guides, not calibrated measurements.
- Test all six pairwise identity blends at 0/25/50/75/100 percent, triple and four-way blends, independent eyes/nose/mouth/jaw/ears/face-outline switching, and supported fine sliders independently and in combinations. Generate at least 30 representative randomized characters. Make sure controls change structure rather than only appearance.
- Inspect eyelids and eye contact, iris/cornea, brows/lashes attachment, nostrils, lips/oral closure, cheeks, ears, jaw, skull, neck. Inspect front/profile/three-quarter, local wireframe, self-intersection, flips, strain and actual mesh quality. Check geometry and materials after any component switching. Validate continuity, precise reset, preset save/load and repeatability.
- Diagnose actual failure causes. Use bounded ranges, semantic correctives and component adaptation if necessary. Do not alter the accepted default face to hide a defect elsewhere. Do not inflate parameter count to appear productive. Numeric surface distances/QA do not replace art acceptance.

## Editor
Build a dedicated, visible Blender Face Lab panel (Blender 4.3+; user currently opens in Blender 5.2.2 on Windows). Group controls; include preset thumbnails/selection, normalized weights, facial part selection, fine sliders, symmetry and optional asymmetry, makeup/hair, camera presets, neutral clay inspection, reset, preset save/load, legal randomization, and meaningful warnings. Preserve the actual R8 evaluator and no fake static image editor. Fresh-open first-use test on Windows: open panel without hunting for custom properties, select preset, move eye/jaw control, see 3D result, reset, save/reload. If Windows is unavailable, explicitly report that; do not claim it ran.

## Interface preparation without body integration
Keep Blender evaluator authoritative; expose stable versioned control IDs, domains, defaults, evaluation order, shape/driver dependency graph, component semantics and sample outputs for neutral, single slider, mixed states. Store test fixtures with geometry, weights, transforms and evaluated normals where useful. No port of R8 to JavaScript yet. The R8 neck boundary is not the old V2 neck boundary: measure it later. Do not edit the existing body engine or reuse the old V2 mapping blindly.

## Deliverables
HS_Face_Customizer_R9.blend, dedicated Face Lab addon/panel, fresh-open instructions, actual Blender matched comparison renders, identity blend/feature substitution contact sheets, representative presets, test fixtures, geometry and component reports, complete reproducible scripts and license inventory. Provide English filenames and English new documentation. Explain missing R8 build inputs and any unfinished features honestly. Do not call this art-approved or production-ready without user acceptance.
