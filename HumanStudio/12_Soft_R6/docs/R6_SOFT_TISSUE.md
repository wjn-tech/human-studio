# Soft tissue, movement and a fuller chest: report

27 December 2026. Branch `r6-soft`, based on the moving face (`r5-face`).

## Result

| Part | Status |
|---|---|
| Fuller bust, up to about 1000 cc on each side, with Lift and Closer together | Completed, passed engineering validation |
| Soft tissue of chest, belly, hips and thighs, upper arms, calves: inertia, gravity by pose, touch | Completed, passed engineering validation |
| Muscles that swell when they work | Completed, passed engineering validation. A rule from joint angles, not a muscle simulation |
| Run, Jump, Turn and the poses Leaning and Lying | Completed, passed engineering validation. Made by rules, no recorded animation |
| Five ready figures | Completed, passed engineering validation |
| Sportswear that fits every figure, pose and movement | Completed, passed engineering validation. No clothing simulation |
| Movement as shapes in the GLB | Experimental. Tried in Godot 4.4.1 |
| Clothes pressing into the body | Localized test of a band around the thigh. The clothes themselves are stage R9 |
| Skin sliding over muscle | Not completed |
| Manual artistic approval | **Open** |

## Second version of the chest

The owner's verdict on the first version, 27 December: not soft enough, like two lumps of rubber on the chest. Measuring showed three causes. All three are changed.

| Cause in the first version | Change |
|---|---|
| The tissue was equally firm in both directions. On real breasts a study found 74 N/m upwards and 658 N/m downwards (Cai and others 2018) | Soft inside, held downwards and outwards by skin and ligaments. Skin that was stretched gives back only a part, so it catches the weight and does not throw it up |
| The movement stopped at the edge of the breast | The soft area reaches up to the collarbone, the armpit and the breastbone and fades out |
| The outline bulged above the tip, 1.9 to 3.0 cm over a straight line. The ribs alone bulge 1.5 cm | Straight slope above, round and fuller below, thin edges (proportions after Mallucci and Branford). Now 1.4 cm |

**Third version, the same day.** The owner found the second version pointed, and saw no sag at all. Both were true: a straight slope that runs into a small tip is a cone, and the tip sat about 6 cm above the crease at every size. Now the breast has a broad round front and hangs by its own weight, more with size, and the lower half rests over the crease. The outlines were found by a search for these measures. Around the tip the chest moves as one body, so that no point runs ahead of the rest.

| On this figure of 170 cm, crease at 122 cm | Second version | Now |
|---|---|---|
| Fuller bust 0.25: tip, underside, radius at the tip | 128.1, 123.5, 3.9 cm | 127.1, 122.2, 5.4 cm |
| Fuller bust 0.5 | 128.1, 122.7, 3.8 cm | 126.1, 120.2, 5.1 cm |
| Fuller bust 0.75 | 127.9, 122.0, 3.8 cm | 125.5, 119.0, 5.1 cm |
| Fuller bust 1.0 | 127.8, 120.7, 3.8 cm | 124.8, 117.7, 5.4 cm |
| Ready figure Hourglass | 128.6, 122.7, 3.8 cm | 126.0, 120.0, 5.0 cm |

The approved model figure has a radius of 5.0 cm. In a study of Mexican women the nipple sat at 41 percent of the height of the breast on average. The ready figures have no lift built in any more. The slider **Lift** holds the chest up as in a bra to the right and lets it hang more to the left. The file opens with Lift at -0.6, a slight sag of 4 mm on the small breast of the model figure. Lift 0 is the approved figure, bit for bit.

**Fourth version, the same evening.** Two more remarks of the owner: at rest it looks fine, but in motion like two rubber cones and not like two balls, and the large sizes are too pointed in themselves. Both were true and could be measured.

*Shape.* A ball is still wide just behind its tip, a cone is narrow there. The ruler: which ball is as wide as the breast 2 and 3 cm behind its tip?

| Fuller bust | Each side | Half ball of this volume | Third version | Now |
|---|---|---|---|---|
| 0.25 | 450 cc | 6.0 cm | 5.8 cm | 6.1 cm |
| 0.5 | 640 cc | 6.8 cm | 5.6 cm | 7.0 cm |
| 0.75 | 830 cc | 7.3 cm | 5.5 cm | 7.4 cm |
| 1.0 | 1010 cc | 7.8 cm | 5.3 cm | 7.8 cm |

The third version even became more pointed with size. The two large sizes are now built from a real ball that hangs from the upper chest and melts into the ribs. Their lower half follows the ball within about 2 mm in the search.

*Movement.* The skin moved in proportion to how far it stood out from the ribs. That is what a cone does whose base is glued on. Three things held the base: thin tissue was stiffer than thick tissue, the allowed way was a share of the local thickness, and the soft area ended at the crease. Now the breast slides on the ribs in a loose layer, the thick middle keeps together, the skin below the crease and over the breastbone goes along.

| Running, share of the way of the tip | Third version | Now | Women, 10 km/h (24 women, study linked below) |
|---|---|---|---|
| Skin at a quarter of the height, medium size | 0.42 | 0.66 | |
| Skin at half of the height, medium size | 0.63 | 0.79 | |
| Underside, 60 percent of the height, Hourglass | 0.66 | 0.78 | 0.87 to 0.92 at the lower edge |
| Smallest ball during the run, Hourglass | 4.4 cm | 6.2 cm | |

The study with markers on 24 women: https://ojs.ub.uni-konstanz.de/cpa/article/view/6486/5853. The upper edge moves only about a fifth of the way there. That is why the upper slope still swings and does not travel.

The top now spans from one breast to the other as stretched fabric does, and the run has true free fall between the steps.

## How much she moves

Up and down movement of the tip against the trunk, in centimetres.

| Figure | Each side | Walk | Run | Run, sports bra |
|---|---|---|---|---|
| Model figure | 220 cc | 0.5 | 2.4 | |
| Fuller bust 0.5 | 640 cc | 2.7 | 6.7 | 2.4 |
| Fuller bust 1.0 | 1010 cc | 4.2 | 9.5 | |
| 39 women without a bra, 728 cc on average (PMC7365429) | | 3.6 | 6.7 | |

| Running, 690 cc | Up and down | Sideways | Forwards |
|---|---|---|---|
| Here | 7.0 | 3.1 to 3.6 | 1.2 to 1.3 |
| The same 39 women | 6.7 | 3.3 | 2.2 |

In the walk the chest falls twice as fast as it rises. The study found the same relation for running (0.91 against 0.47 m/s). In our run the fall is only a little faster, 0.8 against 0.7 m/s: the rise is still too fast. These numbers set the default. Nothing was measured on a person for this project.

## How it works

**The fuller chest** follows an outline with measured proportions, laid over the ribs of this body. The two large sizes are a ball with a slope to the collarbone and to the armpit. The points of the skin then slide so that they stay even. Lift, hanging and closer together are worked out as forces on this shape, as a volume of elastic cells held by the ribs. All three sliders at zero give the approved body, bit for bit.

**The soft tissue** is a cage of about 2,100 nodes on the skin with two layers below, cut into 15,700 cells. Every cell wants to keep the shape it has in the approved pose. So a figure at rest does not change, and gravity is not counted twice: the solver adds only what a pose alone cannot know. That is inertia, a new direction of gravity, muscle work and touch. Skin and ligaments of the chest are one-sided: they pull only when the chest sinks or leaves the ribs. Between breast and ribs lies a loose layer that slides but does not squeeze. The method is projective dynamics, second order in time, own code, NumPy only.

**In Blender** the cage is a small hidden object. Geometry nodes behind the skeleton carry its movement to the skin. A finished movement is stored as keys of this object, so a file plays and renders without any script.

**The sportswear** is cut from the skin of the project's own body. It lies on what stands out, spans hollows and the space between the breasts, and hugs the ribs below them. The skin below steps back by 11 mm while it is worn. Switched off, the skin is as before.

## Tests

| Check | Result |
|---|---|
| `tests/test_soft.py`, Blender 4.3 and 5.2 | 27 of 27 in both |
| `tests/window_soft.py`, real window with real mouse | 22 of 22 |
| Skeleton again | 25 of 25 in both versions, 35 of 35 with the mouse |
| Moving face again | 16 of 16 in both versions, 22 of 22 with the mouse |
| Tissue Lab again | 67 of 67 in both versions, 36 of 36 with the mouse |
| Joined figure again | 31 of 31 in both versions, 20 of 20 with the mouse |
| Walk and run in Godot 4.4.1 | Both play, 20 soft shapes each |
| Tissue tests with the fuller bust | 88 of 88 |
| Standing against the approved figure | 0.04 mm at most |
| Overlap of hands, arms and legs with soft parts, eleven poses | from 19.1 mm to 0 |
| Skin that comes through the sportswear, five figures, five poses, 24 directions | none |
| The same from 34 directions, about 150,000 looks for each figure and pose | none, except one single look: the heaviest figure, sitting, at the waistband |
| Blender against the reference code | 0.0001 mm |

Speed on two processor cores without a graphics card: about 0.21 seconds for one picture. A loop of the walk takes about 16 seconds once, then it plays from the store.

## Changes to approved parts

| Part | Change |
|---|---|
| Body, faces, skeleton, poses, walk | Not changed |
| Tissue Lab | Three more sliders. The builds now also set them back |
| Panel Pose | More buttons: Run, Jump, Turn, Leaning, Lying |
| `HS_Character.blend` | Opens with the sportswear on |

## Known limits

- In creases the skin folds over for single pictures of the run and the jump, at most 0.36 square centimetres in all.
- For one picture of a hard landing the chest loses up to 9 percent of its volume, in walk, run and turn at most 4.5 percent. Inside, cells of the sliding layer turn over for a moment. The skin above them stays whole.
- Forwards the chest moves 1.2 to 1.3 cm in the run, on women 2.2 cm. Sideways and forwards Blender 4.3 and 5.2 differ by up to 5 mm, up and down by 1 mm.
- In the run the chest rises as fast as it falls. On real women it falls twice as fast as it rises.
- The solver is too slow for a game. Engines get the movement as shapes, with up to 2.4 mm deviation, or their own spring bones.
- The two halves of the chest and the thighs touch each other approximately, at the nodes of the cage.
- Things in **HS Touch** have to be convex. A chair is built from several boxes.
- Muscles follow simple rules from the angles of the joints.
- The sportswear shows no folds and does not press into the skin.
- Not tested: Windows, a real graphics card, Unreal, Unity.
