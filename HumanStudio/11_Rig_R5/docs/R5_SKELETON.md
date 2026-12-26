# Skeleton, skinning and poses: report

26 December 2026. Branch `r5-skeleton`, based on the approved model figure (tag `m1-approved`).

## Result

`HS_Character.blend` holds the whole character: body, R9 face, muscle, fat, skeleton, poses and a walk. New characters start as the model figure, ordered by the owner.

| Part | Status |
|---|---|
| Skeleton with 64 bones, joints computed from the skin, follows every slider | Completed, passed engineering validation |
| Skin weights, at most four bones per point | Completed, passed engineering validation |
| 11 corrective shapes on each side for hip, knee, elbow and shoulder, live by the pose | Completed, passed engineering validation |
| Head, neck piece, brows, lashes, hair and nails move along, neck closed in every pose | Completed, passed engineering validation |
| 9 poses and a walk by one button, feet planted | Completed, passed engineering validation |
| Handles for hands and feet, turning single bones by hand | Completed, passed engineering validation |
| Eyeballs turn | Completed. The lids do not follow |
| First export (GLB) with skeleton, corrective shapes and walk | Experimental. Loads and plays in Godot 4.4.1. Plain colours, no nails, brows, lashes or hair |
| Jaw, eyelids, facial expressions | Not completed. The R9 head has what is needed: teeth, a mouth cavity and first shapes for lids, smile and lips (`EXPR_` keys). They are not connected to the skeleton, and there is no jaw bone. How far the mouth can open was not tested |
| Moving breasts and other soft tissue | Not completed. The bones are there, the physics is stage R6 |
| Animations from other sources | Not completed. Name tables for Unreal and Mixamo are stored, nothing was tried |
| Manual artistic approval | **Open** |

## How it works

**Joints.** Each joint is a fixed mix of skin points around it. The body for this is made from the proportion sliders and the model figure, without muscle and fat, because bones do not move when a person gains weight.

**Weights.** They start from the owner's AccuRIG example, are made symmetric and smooth, and are new at neck, feet and breasts. They belong to vertex numbers, so they fit every body.

**Corrective shapes.** `build/flesh.py` fills the area around a joint with about 7,000 to 13,000 small cubes. Cubes near a bone follow the bone, the others keep shape and volume as well as they can and do not pass through the plane that halves the joint. The knee cap slides in front of the joint. The difference to plain skinning is stored as a shape in the T-pose. In Blender geometry nodes add the shapes, driven by the direction of the bones.

**Poses and walk.** Written as rules in `rig/motion.py`. Legs and arms are solved for the place of foot and hand. No recorded animation is used.

**Names.** Bones have the names of Godot's humanoid profile. `data/Rig_R5.json` also lists the usual names in Unreal and Mixamo.

## Checks

| Check | Result |
|---|---|
| Rig tests, Blender 4.3.0 and 5.2.2 | 25 of 25 in both |
| Character in a real Blender 4.3.2 window, some steps with the real mouse, with undo | 35 of 35 |
| Figure tests, Blender 4.3.0 and 5.2.2 | 31 of 31 in both |
| Figure in a real window | 20 of 20 |
| Tissue tests | 88 of 88 |
| Tissue Lab panel, Blender 4.3.0 and 5.2.2 | 67 of 67 in both |
| Tissue Lab in a real window | 34 of 34 |
| Add-on package in an empty Blender profile, 4.3.0 and 5.2.2 | passed |
| Python against JavaScript (tissue layer) | equal |
| Finished file opened in 5.2.2 against 4.3.0, three poses | no difference |
| Export in Godot 4.4.1 | loads, 54 of 56 humanoid bones found, 22 shapes, the walk plays. *Root* and *Jaw* do not exist in this skeleton |

| Measured | Value |
|---|---|
| T-pose with skeleton against the body without | 0.0002 mm |
| Gap at the neck, all poses, 14 random bodies | under 0.0003 mm |
| Lowest point of the feet against the floor | -3.2 to +3.5 mm |
| Left against right joints | up to 0.8 mm |
| Nails against finger and toe in poses | up to 0.2 mm |
| Volume lost at two bent elbows (135 degrees), without and with corrective shapes | 52 and 38 cubic centimetres |
| Two knees (130 degrees) | 145 and 121 |
| Two hips (95 degrees) | 598 and 406 |
| Two arms hanging down | 97 and 99, no gain |
| Walk | 1.21 m per double step on the start figure, foot speed even to 1.2 percent |

Pictures of the real window led to three faults that no test had seen. They came from earlier, approved stages and are repaired, see `../../08_R4_Tissue/docs/M1_MODEL_FIGURE.md`.

## Known limits

- The corrective shapes win back only a part of the lost volume. At the hanging arm they improve the form of the shoulder but win no volume.
- The corrective shapes were computed on the start figure. Other bodies use the same shapes.
- A very full body on the model figure (body fat above about 1) shows a crease at the waist. The fat shapes were made for the first body with its narrow waist.
- A fully bent knee has a small pit at its side.
- Wide turns that combine several directions, for example a raised leg turned outwards, are only covered by neighbouring shapes.
- The arms pass through the body or the breasts in some hand-made poses. Nothing stops them.
- The fingers have one relaxed shape. There is no fist yet.
- Bones with a name that an old review group of the master also had ("Chest") use a renamed copy of that group in this file only.
- Not tested: Windows, a real graphics card, Unreal, Unity.

## Licences

AccuRIG weights as a starting point: cleared for commercial use by the owner on 25 December 2026. Everything else in this folder was written or computed for the project. Godot was only used for the test and is not included.
