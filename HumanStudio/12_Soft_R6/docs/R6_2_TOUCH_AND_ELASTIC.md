# R6, second part: live touch, and flesh that is elastic everywhere

Date: 2026-12-28. The owner found two gaps after stage R7: pressing and squeezing in real time was missing, and the body felt like rubber, stiff everywhere outside chest, belly, hips, thighs, upper arms and calves.

## What is new

**Press and squeeze**, in the tab **Body motion**. Choose **Finger, Palm, Ball, Pinch** or **Hand** and hold the left mouse button on her skin, anywhere on body and head.

* Finger, Palm, Ball sink in until the flesh pushes back as hard. The panel shows the force in newtons and the depth. Moving the mouse takes the skin along.
* Pinch takes hold of the skin and pulls it. Hand is a grey glove that closes around an arm, a thigh or a calf.
* **Strength** and **Size** are sliders, the mouse wheel changes the size while you press. Esc or the right button ends the tool. Nothing of it stays in the approved shape.
* Skin under pressure turns pale. Afterwards it turns red for a few seconds.
* Let go, she springs back past her place, swings a few times, and a ripple runs along the skin.

**Elastic everywhere.** Back, shoulders, neck, forearms, shins, hands, feet and the cheeks have their own soft layer now. It lags behind a movement, swings back and passes its swing on. How much, follows the thickness of fat and muscle at that place: a lot on the shoulder, little on the shin bone, nothing at the lids and at the edge between head and body. It works in Walk, Run, Jump, Turn, in the live mode and in animations of your own. Slider **Everything else**, 0 makes it firm.

**Hands and things press in finely.** When she rests in a pose, her own hands and every object in the collection HS Touch press dents into the skin itself, in the size of the mesh. Before, only the coarse cage of the soft parts did that.

## How it works

`soft/press.py`: the answer of soft flesh to a push at one place is a hollow with a low wall around it, so hardly any volume is lost. The pushes are found that keep the skin outside everything that touches it, and nothing is glued: a point that would have to pull is let go. No grid of cells is needed, so it works on the head too. Behind it stands a damped spring per point with neighbours that pull along.

`soft/flesh.py`: 660 more points on the body and 464 on the head, about 2 to 3 cm apart, each a damped spring that is solved exactly from picture to picture, so it cannot run away. The solver of the eight soft parts is unchanged.

`soft/stage.py`: while a finger presses, Blender would work through sliders, skeleton and clothes again after every small change. So the finished surface is copied once, shown instead and moved directly. When the tool ends, the real body is back.

This is made for the eye. The numbers follow the usual order of size of measurements, but it is not a medical model.

## Checks

| Check | Result |
|---|---|
| A fingertip with 5 newtons, depth in mm | thigh 13, upper arm 8, forearm 9, calf 13, shin 4, back 14, belly 11, shoulder 10 |
| The skin goes through the finger | Never, 8 places |
| Swing past the resting place after letting go, mm | thigh 4, upper arm 3, forearm 3, calf 2, back 3, belly 2, shoulder 3. After 3 seconds everything is back |
| Flesh lost under a finger | 29 percent of the hollow, the rest comes up around it |
| Pale and red skin, then as before | Yes |
| Own movement in the run, mm | back 9, shoulder 9, forearm 10, shin and calf 14, thigh 19, hand 5, neck 6, cheek 5 |
| Own movement in the jump, mm | back 12, shoulder 13, forearm 12, shin and calf 16, thigh 26, hand 5, neck 7, cheek 10 |
| Standing still | The approved figure is not changed |
| Edge between head and body, lids on the eyes | Do not move |
| Solver of touch, one step | 7 milliseconds on the body, 15 on the head |
| Tests in Blender 4.3 and 5.2 | 29 of 29, 29 of 29 |
| Tests of the soft parts (R6) again | 27 of 27 |
| Real mouse in a Blender 4.3.2 window: finger on thigh and cheek, hand on the arm | 10 of 10 |

## Known limits

* Live touch works in Blender. The exported file carries the movement of the flesh as shapes, but no live touch. In a game engine that needs its own small module, planned for the exporter (R10).
* The mesh of the body is about 6 to 10 mm wide per face. A dent smaller than that is not possible, so a fingertip is never smaller than 1.35 times the distance of the points at that place.
* The hand closes by rules. On thick places such as the upper thigh the thumb cannot reach around and lies beside.
* While you press, she holds still. Pressing during a running animation is not possible, the animation stops at the first touch.
* The exported head does not carry the movement of the cheeks.
* At both wrists the approved body has a few dented points, seen while building the hand. They are not changed. See the question to the owner.
* Not tried: Windows and a real graphics card. All speeds were measured on two processor cores without a graphics card.
