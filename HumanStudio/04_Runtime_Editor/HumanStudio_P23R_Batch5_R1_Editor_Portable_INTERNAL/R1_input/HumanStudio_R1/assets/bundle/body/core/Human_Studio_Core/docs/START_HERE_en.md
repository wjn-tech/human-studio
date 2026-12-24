# Human Studio · P2.3 Batch 4 Static review

In the accepted Batch 3 Adding palm length, palm width, group finger length, cross-finger spread, foot length, front hand width, bow height, group toe length. 41 Parameters。**Not a single slider with fingers and toes, not a tie or animated.。** Default master, high-precision backup, old body form and puffing UV Hold on. Single finger./One toe and anonymized fine-tuning left for subsequent candidate。

## Operation
1. Open in full-scale project `Female_Parametric_Master_v02b4.blend`，Hold on. Core Next to the project. If you use an updated package, back up the old Core Then replace it with the old accepted and accepted. Blender Master。
2. Quits the old session, in Blender 4.3.2 Install from Disk `Body_Lab_Addon_v02b4.zip`。By **N → Human Studio → Body Lab**，Specify the corresponding version Core。Advanced controls can be expanded; hand and foot can be reset in a single area。
3. The hand length, hand width, foot width, front hand width supports input centimetres. The hand width and front hand width are cross-sections of material measured with a morphological measure, not the proportion of the box. The length retains the vector of the range from the heel to the front to the top toe. The rest of the slide is a partial form of fine arts, without any biological or medical toe conclusion.。
4. `Soft_Tissue` It’s the original. Tissue Lab tools and weights; actual weights tested do not run fabric, bones or software simulations。

## Focused film
- Hand: Look at the palms first. -1 Expand between fingers -1 Single, then look at the narrow hand combinations close to the permitted boundary. Protect the old fingernails and wrists; the fingernails follow the original triangle carrier with the finger.。
- Foot: First, look at the narrowest hand, the shortest toe and the lowest bow. Allow horizontal movement at the bottom of the foot and maintain vertical heights at reasonable ranges. All body is standing. The nearness is only shown on the left foot, removing other parts of the body that are hidden from the image; geometry of the original foot、UV No tailoring with the model file. There is also a bottom comparison。
- 20 Moved along the already-gravity coordinates of the surface of the piece of nail; accurate recovery of the benchmark status was possible, and no assurance was given when evidence of collisions under the motion position was lacking。
- The cross-section spacing report is a projection between separated local rings, not the minimum distance of the entire model, nor the gap in the animation. Blender BVH Inspect。
- Form reports are technical checks of automatic tools, not for seeing whether the endpoint is eye-to-eye.。Batch 5 Not started。

## Run again.
```sh
blender -b Female_Parametric_Master_v02b4.blend --python-exit-code 1 --python Repro/test_body_lab_batch4_blender.py -- New_UI_QA.json
python Repro/integration.py
python Repro/distal_clearance.py
blender -b --python-exit-code 1 --python Repro/render.py -- detail 0 1
blender -b --python-exit-code 1 --python Repro/render.py -- safety 0 1
blender -b --python-exit-code 1 --python Repro/render.py -- all 0 1
```
QA Attaches a rigorous report and a precise return evidence. Use the user’s original working version; no external foot template, payment software or new training data are introduced.。
