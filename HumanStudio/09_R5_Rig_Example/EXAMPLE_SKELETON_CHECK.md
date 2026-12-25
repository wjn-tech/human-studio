# Check of the example skeleton

25 December 2026. The owner rigged `HumanStudio_Body_For_Rigging.fbx` with AccuRIG 1.10 and returned `rigged.zip`. Status: **experimental, reference for R5, no finished product rig. Cleared for commercial use by the owner on 25 December 2026.**

## Result

It works. The weights fit the project body one to one, and the same weights also move the heavier and the muscular bodies of the Tissue Lab. See `Example_Skeleton_Poses.jpg`: real skinning of the project body with plain linear weights, no corrections.

| Check | Result |
|---|---|
| Vertices, faces, texture layout | 43,642 vertices in the same order, all 54,627 faces, all sampled UV corners |
| Shape | Same as the project body within 0.6 mm, after taking back a shift of 10 mm to the rear |
| Rest pose | The tool stores a slightly corrected T-pose as animation. Left out for the test |
| Bones | 101, joints exactly symmetric. 61 of them hold body vertices |
| Weights | Sum to one, up to 6 per vertex (a game engine often wants 4). Left and right differ by 0.8 percent on average |
| Breast and toe bones | Present, but no body vertex is attached to them. The toes move as one piece |
| Joint positions against our estimate by eye | Knee 1 cm, elbow, wrist, ankle 2 to 3 cm, shoulder 3 cm, hip 4 cm (further inside and further back), inner end of the collar bone 6 cm |

Seven poses were tried on the default body and on a body with all fat at 1.5: arms down, arms up, elbows 110 degrees, sitting, one knee up, bending forward, turning.

## Seen in the poses

1. Sitting and one knee up: the outer hip folds in too sharply and the thigh loses volume at the groin. Needs corrective shapes.
2. Bending forward: the breasts stay rigid with the ribs, as expected without breast bones.
3. Arms up: the skin between chest and arm is stretched, the shoulder keeps a good outline.
4. Skin passes through itself in the groin and behind the knee when sitting, and in the armpit with the arms down. This happens on the default body too and gets stronger with fat. Normal for plain skinning, a task for corrective shapes and the soft-tissue stage.

## What we take from it for R5

- Twist bones in upper arm, forearm, thigh and lower leg are worth having.
- Weights bound to vertex numbers work for every tissue setting, because the order never changes.
- The joints must move with the Body Lab sliders. A fixed skeleton fits the default proportions only.
- First corrective shapes: hip at 90 degrees, then knee, shoulder up, elbow.

## Licence

AccuRIG is a free tool. Reallusion staff say in their [forum](https://forum.reallusion.com/Topic551972.aspx) that it may be used for commercial projects. The [software licence](https://www.reallusion.com/Content/EULA/AP/EULA_AP.htm) (6 January 2026) does not name AccuRIG and does not say who owns the generated bones and weights. The owner decided on 25 December 2026 that AccuRIG is commercially usable, so the skeleton is part of the project from now on.

## Files

| File | Content |
|---|---|
| `Example_Skeleton_AccuRIG.npz` | The 101 bones and the weights, bound to the vertex numbers of the project body |
| `example_rig.py` | Small loader with poses. It moves any body of the Tissue Lab |
| `HumanStudio_Body_Posable_Example.blend` | The default body with the skeleton, ready to pose in Blender |

`rigged.zip` stays where the owner put it and is ignored by Git.
