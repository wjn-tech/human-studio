# Visual target and owner feedback

## Primary reference: Gold

Open reference/01_Gold_Restored_White.jpg first. It is the closest expression of the owner's chosen visual taste, based on the blonde game screenshot (restored white background, not a new approved 3D model). The associated reconstructed source geometry is reference/Gold_Target_Exact_Geometry.glb. Full original textures are archived separately. Hair, lashes and brows are fused or relief-like, the lips are slightly open, eye and oral anatomy are not independent, and portions of the scalp/face are occluded. Do not make these scan defects permanent facial features.

Desired effect: a refined adult female, semi-realistic high-end game character, compact softly rounded lower face, full natural midface and fleshy cheeks, smoothly defined jaw/chin, almond eyes with deliberate eye/brow placement, refined balanced nasal and lip forms, and real 3D structure. Preserve identity and proportions across camera views, not just frontal likeness. Avoid a narrow long gaunt face, pinched cheeks, sharp chin, masculine coarse appearance, generic mannequin look, flat or bulbous eye areas, bad eye shape and distorted side views.

Hair, makeup, lights and armor are not the requested geometry. Do not confuse eye makeup with an eyelid contour. Compare bare clay first, then a neutral readable eye/skin material. The game-derived scan is an internal benchmark only, not a mandate to ship an existing copyrighted character.

## Other intended identity directions

- 02_SilverShort_Restored_White.jpg: cool, slender, distinct eye shape, short hair; the forehead and part of the eye region are obscured, and cybernetic decorations are not skin anatomy. Observed 3D patch has only 2,462 directly supported vertices after exclusions.
- 03_SilverLong_Restored_White.jpg: refined sharper structural proportions and a distinct side profile; preserve soft cheeks and natural side morphology. Do not treat this perspective view as an orthographic front constraint.
- 04_PurpleBlue_Restored_White.jpg: softer delicate semi-realistic face, different eyes, fuller midface, naturally tapering lower jaw. Avoid earlier sunken cheek artifacts.

All four are distinct facial structure directions, not hair presets. The intended system should be able to reach or approximate all four kinds of faces from reliable native controls and move continuously between them without grotesque intermediate shapes. The full game-derived references are not production assets. Test the primary Gold once first, then expand only after visual approval.

## Geometry reference interpretation

The four *_Observed_Skin_Patch.obj files are directly visible high-confidence sampled skin surfaces from actual reconstructed models. Holes and boundaries are intentional. They are not complete heads, and contain no guessed occluded geometry. World metres, Z up, front -Y. The five-parameter solver uses the more restrictive Gold_target_observed.npz dataset of exact observed points/normals/landmarks, in millimetres relative to the measured eye reference. Gold_Alignment_and_Landmarks.json contains the alignment and source landmark data. Compact full Gold geometry is in original scan coordinates, preserved exactly, and can be aligned using the prior measured transformation.

## Visual red lines

- MakeHuman and ICT can supply a mathematical structure, but their tested results are not the aesthetic goal. The old result is a different generic unattractive person despite a small distance error.
- Earlier explicit complaints: cranium twists, hollow/sucked-in cheeks, cavities, nose/mouth creases, jaw bumps, inaccurate eyes/brows, side views distorted. Each is an art failure even if no self-intersections are detected.
- No ethnicity restriction: realistic diversity should not rely on stereotypes or a homogeneous AI portrait style.
- Deliver a stable production component and a useful parametric shape space, not a face mask, fused hair/teeth scan, or one pretty immutable sculpt.
