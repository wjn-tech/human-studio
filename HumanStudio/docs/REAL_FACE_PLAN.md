# A face as real as "Nobody": what it takes, inside a game asset

2026-12-28. The owner showed the browser page "Nobody" by Ediz Ege Mercan (lab.edizegemercan.com/posts/nobody) and asked whether our face can become as good and still work as a game asset. **This is a proposal. Nothing of it is built yet but one trial picture.**

## What that page does

Looked at from outside: its text, its film, the names in the program the browser downloads. The live version did not start in the browser available here, so this rests on the film. Nothing was copied. There is no licence for reuse.

* One man, one shirt, seen from the front in the film, dark studio light. The page has the graphics card to itself.
* 3.3 MB to download, about 5 MB of program when unpacked, more than 1100 shader functions. No picture files: skin relief and colour are stored as compressed patterns and drawn on the card.
* The author says the face was measured from portraits made by an image generator.
* Skin colour is computed from the same published table for blood that our skin stage uses.
* What makes it look real, in this order: single hairs everywhere (hair, brows, stubble, fine fuzz), uneven skin with real relief, small asymmetries and folds in the shape, photo light with a dark room, wet eyes.

It is not a game asset: no body, no skeleton for a game, no other characters, no levels of detail.

## Where our face stands

Our first trial in the same kind of light: `13_Skin_R7/review/sheets/trial_portrait_light.jpg`. Colour and eyes hold up. Missing: hair, relief of the skin, small irregularities in the shape, soft hairline and brows.

## Proposal

| Step | What | Cost in a game |
|---|---|---|
| 1 Relief and unevenness | Own height map of pores, fine lines, folds and tiny bumps by region, plus one repeating detail map for face and body. Uneven blood and melanin | Two more pictures. No points |
| 2 Shape | A layer of small forms on top of the approved faces, as a slider from 0 to 1: folds at the lids, corners of the mouth, wings of the nose, slight asymmetry. 0 is today's face | A normal map, and one more face shape |
| 3 Hair (stage R8) | Real strands for hair, brows, lashes and fuzz as the master, made into hair cards for the game. Hairline out of single hairs | The largest part: a target of 25,000 to 40,000 triangles near, 5,000 far |
| 4 Shader | Skin with two reflections and soft light, wet eyes with real depth, written for Godot first. Unreal and Unity have their own | One skin shader |
| 5 Levels | Near (cut scene), middle (game), far. Measured in an engine on the owner's graphics card | Middle and far keep today's size |

Rules that stay: no photo and no picture of an image generator goes into the product without cleared rights, the approved faces stay as they are at slider 0, the look stays attractive and does not have to become plain.

The honest limit: near and in a cut scene we can come close to that page. In the middle of a game with several characters no engine shows that much hair and skin on every face at once. There the middle level counts.
