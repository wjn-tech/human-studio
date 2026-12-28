# R7: skin and face colours

Date: 2026-12-28. The owner approved the soft tissue (R6) and the moving face (R5, second part) the same day and ordered this stage.

## What was wrong before

* The face maps of R9 were sampled from four reference pictures. Nobody had cleared the rights.
* Head and body had two different skins, matched at the neck by one slider.
* The red shade around the eyes and on the lips was painted into the maps, so no other makeup was possible.
* The pores of the body were tied to the room. They swam over the skin when she moved.

## How it works now

**Colour.** Two numbers, the share of melanin and the share of blood, give the colour. Light goes down through the melanin, is scattered in the layer with the blood and comes back. This is computed per wavelength from published measurements and stored in two small tables, one rosy, one golden. The undertone mixes them. The rosy table is a little less yellow than the physics gives, a choice of taste.

**Places.** Painted maps add or take away blood and melanin: cheeks, nose, ears, chin and lips are redder, forehead and eye corners calmer. The order follows a study that measured faces of many people (PMC5664382). The maps are painted by a script in millimetres on the face itself. No photo is involved.

**Body.** The same two numbers and the masks of the approved body: redder knuckles, knees and elbows, lighter palms and soles.

**Fine structure.** Face: a map with 4096 points per side with pores by region, a fine net of lines, creases on the lips. Body: the approved pores, now fixed to the skin.

**Makeup** lies on top of the skin colour, so skin tone, blush and lipstick can be changed one by one. The pieces around the eye that R9 had shaped for every face stay. Only their colour is free now.

**Feelings.** Laughing and anger raise the blood in cheeks, nose, ears and neck by themselves. The slider **Blushes with feeling** sets how much.

**Edges.** Light inside the skin cannot cross from one mesh to the next. Without care that draws a line at the neck. So the scattering fades out towards the edge, on both sides alike.

## Checks

| Check | Result |
|---|---|
| Colour of head and body at the edge, five skins | At most 0.32 steps of Lab. The eye sees about 1 to 2 |
| Every slider changes the picture | 29 of 29 for face and eyes |
| Every value reaches the materials | 34 of 34 |
| Pictures from the references in the character file | None |
| 500 random looks | All valid |
| Test in Blender 4.3 and 5.2 | 15 of 15 each |
| Tab with a real mouse in a Blender 4.3.2 window | 21 of 21 |
| Exported file in Godot 4.4.1 | Pictures, brows, lashes, blink and walk are there |

## Known limits

* **Colours** is Blender's fast view. With a hard light from above it can draw a faint line at the neck, because the body mesh is coarser than the finely divided head and casts small shadows on itself. The button uses a soft light where it does not show. The exact view (**Picture**) and Godot do not have the line.
* The start look is calmer than the painted look of the references: rose lips, soft copper on the lids. That is a matter of taste, one click changes it.
* The skin is still smoother than real skin in a photograph. See `docs/REAL_FACE_PLAN.md` in the main folder.
* The colours of the hair are still the ones of R9.
* From about 20 cm a closed lid shows some creases at its upper end and one stray lash at the outer corner. Both come from the shape of the lid, not from the skin.
* Freckles are only on the face. There are no scars and no tattoos. Skin does not turn pale where something presses.
* Teeth, gums and tongue kept their old material.
* The GLB carries no pores for the body. An engine adds them with a repeating detail map. Its body colour picture has 2048 points per side for the whole body.
* Not tried: Windows, a real graphics card, Unreal, Unity.

## Changed files outside this folder

* `11_Rig_R5/build/build_character.py`: puts the skin on, adds the tab, takes the sliders of the old skin out of Face Lab and Figure.
* `11_Rig_R5/build/export_glb.py`: baked pictures, brows, lashes, eye makeup.
* `11_Rig_R5/HS_Character.blend`, both GLB files: made again.

The approved shapes, topology, vertex order, texture layouts, morphs and sliders of face and body are untouched.
