# Human Studio P2.3R Batch 4 head semantics
This is independent engineering metadata for the exact approved V2 neck-seam-refined head, not a sculpt or a completed morph system.

## Canonical final files
- `Head_Landmarks_V2.json`: 59 named vertex landmarks, 29 traced/derived curves with actual approved coordinates, prior authored loop IDs, confidence/provenance, actual independent eyeball component axes/centres and existing approximate jaw reference empty.
- `Head_Region_Weights_V2.npz`: 37 `float32[19740]` finite 0..1 scalar arrays in preserved canonical index order. Semantic, material and unitless tissue-art fields; overlap intentional, not a partition of unity. Final SHA-256 e03b96596495edef611e3556ebe7759347ce0a48a31731de12a2fa4a7d9885de. The distinct `_RefinedBroad` file is byte-identical.
- `Head_Region_Weights_Spec_V2.json`: field definitions, exact topology signature and original indexed membership sets.
- `Head_Symmetry_Map_V2.json`: one-to-one involutive mirrored vertex pairing, actual residual, provenance and confidence. -1 means unmatched. Not a topology automorphism.
- `Head_Neck_Mapping_V2.json`: original approved 170 head / 294 body boundary donors and corresponding connector vertices, actual positional error both 0 mm.
- `Head_Semantic_Interfaces_V2.json`: identity, local deformation, expression, ocular/oral, neck and tissue interface schema; unimplemented features explicitly reserved.
- `Head_Semantic_Data_Report_V2.json`: actual QA and final mask source provenance.

The initial mask file remains in `Head_Region_Weights_V2_InitialBake.npz` (SHA-256 8a70befbcb78a196243d18cd5f42f25c86d778964118e9eb671006c018518d60); its spec is archived likewise. Broad cheek, forehead, temple, zygoma, jaw and chin supports were refined to ellipsoidal C1 fades on actual landmarks. All ten broad fields now have zero edges with weight delta >0.5; local eye/lip/nose/ear/neck fields remained byte-identical. Fine semantic/material boundaries can still be steep across the existing uneven mesh; no production displacement or skinning quality is claimed.

## Validation
Canonical topology kept 19,740 vertices, 19,710 faces, SHA-256 a72874d42279a14406eeb39f4dc893227436410054674788300fd745b436edc8. Positions, UV and source file remain unchanged. Symmetry maps 19,691 vertices, 49 unmatched; median reflection residual 0.376 mm, p95 1.451 mm; 36 flagged review vertices and 548 medium-confidence vertices explicitly identified. Edge-topology agreement 94.0%, not exact mirrored connectivity; uncertain areas need artist confirmation. Named anatomical interpretations outside existing traced loops remain manually reviewable surface proxies, not medical landmarks.

The tissue fields are explicitly normalized art references; no biological thickness, stiffness or physical simulation validity is asserted.

## Reproduce
The two source reference files in `source_reference/` are from the original V10 review package. The approved source .blend and existing Neck_Interface_V2.json remain untouched.
```sh
blender -b Neck_R4/revised/Female_Integrated_Master_V2_NeckSeamRefined.blend --python P23R_B4/semantics/extract_geometry.py
python P23R_B4/semantics/lip_masks.py
python P23R_B4/semantics/build_semantics.py
python P23R_B4/semantics/refine_broad_preview.py
python P23R_B4/semantics/finalize_semantics.py
blender -b Neck_R4/revised/Female_Integrated_Master_V2_NeckSeamRefined.blend --python P23R_B4/semantics/attach_head_fields_blender.py
blender -b Neck_R4/revised/Female_Integrated_Master_V2_NeckSeamRefined.blend -t 6 --python P23R_B4/semantics/render_semantics.py -- --output P23R_B4/semantics/renders_refined
```
The attach function adds only POINT/FLOAT attributes named `HS_V2_sem_...`, prevalidates exact topology/position/UV fingerprints and existing collisions; no save unless explicit separate output. Standalone test passed all 37 attributes. Actual Blender semantic color and landmark renders use a temporary duplicate head; the openings are intentional because individual anatomy components are hidden to show the canonical surface masks. Cyan landmarks are authored topology curves/extrema; amber landmarks are surface proxies requiring review. No texture or geometric change is represented by the color.

Color legend broad front: forehead blue, temple purple, cheek red, eye orbit cyan, nose yellow, perioral pink, chin green, jaw purple, ear amber, neck teal. Local: brow cyan, upper lid red, lower lid blue, alar yellow, upper vermilion pink, lower vermilion lilac. Heat maps: dark blue low to warm red high.
