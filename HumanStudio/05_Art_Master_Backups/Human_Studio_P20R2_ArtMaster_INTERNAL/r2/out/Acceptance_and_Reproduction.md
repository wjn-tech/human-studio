# Human Studio P2.0R2 · Phase A/B The film was not accepted by art.

It’s an independent body that’s a direct evolution of the original art model, not a single one. hm08/Blender Default body. The document is for private review only, not commercial release of assets。P1.8、P2.0、P2.0R F01 All originals are retained. No new ones are available. Morph、Game skeleton, manufacture clothing or retrench；C/D Not started。

## Three. Blender Documentation

- Female_Body_ArtMaster_HighPoly.blend：221,800 Top Point、443,428 Triangular. The shell from the original. GLB Accurately spot, remove two separate shells and remove body; no general deformation, bodyinflection, global smoothing or global projection. ID、Visualization vertex group, reconstruction class。
- Neck_ArtMaster.blend：Organisation P1.8 Full neck, local shoulder chest of fixed head and original high model sources; this is a part of the review, not a closed print grid。
- Female_Integrated_ArtMaster.blend：170 cm Overall，P1.8 Keep your head, eyeball, teeth, tongue and mouth. 8 Frame, head and internal geometry, world transformations; no overall scaling。Blender Recon enabled Optional | gray training suit silhouette Gather and see the static grey suit based on the original training suit. It’s not a wearable asset.。

## Amendments and non-adoptions

- Arms show. 128.1 → 165.0 cm。Keep the original model position on the shoulder, extending along the upper arm, elbow, forearms, wrists. Blender Default body shape. The original model’s hands recognize the five fingers, the wheel corrects the wrists and arms, and it’s not assumed that the finger and toe have been professionally rebuilt.。
- The neck uses a continuous shoulder-crop structure of the original high-mode to replace earlier hm08 Whole transition from source; from collarbone/The slashing muscle is attached to the lower edge of the back brain and lower jaw. z≈1.488 m The original cut is to lock in the accepted. P1.8 The edge of the world, not the old loops. 294 Check points one by one, position is different. 0 mm，There are no candidates for the non-neighborship triangle in the neck area. QA，It doesn’t mean the carvings have met the requirements.。
- The lower part of the training suit is a shape hypothesis. Locally softened necks, armpits and high-tip lines, with large chests, waists, hips; the real structure of the body under clothing cannot be recovered from the data available, and parts of the line are still visible to the body./Crack marks. Please carving a human sculptor handle the bow, the lower chest./The armpit, groin, crotch and hip gutter, and hand-paste bones, finger root, nail bed and toes. C7、Slash and chest locks, strut.。
- Humans 8.22 Head, not reached. 7.5–8。If you keep 170 cm、Here. 8 The head is the target, and the theory is to compare the whole head with the other side. 2.7% You can re-adapt the neck; you only report it now, but you have not implemented any scaling.，8 Head-to-head match. 165.5 cm Total height。

## Pictures and Contrasts

The original reference chart is a two-dimensional reference board that already exists, with a self-hatted training suit, a light, a projection and a local attitude, and does not pretend to be re-rendering. 3D（Original, old F01、New master) uses a symmetrical, conjunctive camera and grey model light; each arm is long. Five whole-body angles, four neck angles, all-cap, all-cap, all-bone, all-legged, all-legged, all-legged, all-legged, all-legged, all-legged, all-legged, all-legged, all-legged, all-legged, all-bone, all-bone, all-brained, all-breathed, all-breed, all-brained, all-bone, all-bone, all-breed, all-bone, all-breed, all-brain, all-brain, all-breed, all-breed, all-brain, all-blast, all-blast, all-blast, all-breed, all-blast, all-blast, all-blast, all-breed, all-brain, all-b-b-b-b-b-b, all-b-b 1,600 px Wide and separate output. Add a front, left, back, first four view to the left, easy and reference panel view.。

## Rewind

Blender 4.3.2，Python NumPy、SciPy and Pillow。Keeps the package unpressed to the root of the item. f01/in Original GLB、Women ’ s reference boards and official_human_v141.blend、viseme/out of P1.8、And the last round. F01 .blend。If geometric cache does not exist, use the wheel from the root of the project f01/probe.py and f01/sculpt.py Generate f01/work Down source_geometry.npz and f01_vertices.npz。Including f01/geom.py For the current round。

In turn：
1. blender -b -P r2/src/ref_probe.py
2. python r2/src/source_analysis.py && python r2/src/check.py && python r2/src/reconstruct.py
3. blender -b -P r2/src/build.py -- BODY；Repeat command parameters NECK、B，Generate Files。
4. blender -b -P r2/src/qa.py；python r2/src/report.py。
5. blender -b -P r2/src/render.py -- New；Use separate F01、Source、Suit、Local Replay；python r2/src/boards.py。

The status of asset authorization is now available. LICENSE_REGISTRY.json。The commercial authorization for the original high-model and plate is not verified and the products do not enter the formal commercial pipeline。
