# R9: clothes

Stockings and shoes have their own chapters below. Six outfits are from the owner's package of 2026-12-28, three more from the package of 2026-12-29 (chapter "The second package"). They are made light, fitted on the character, following every figure and every movement, with cloth simulation.

| Outfit | Original | Now | Cloth | Soft armor | Hard armor |
|---|---|---|---|---|---|
| Knit dress | 500,000 triangles | 5,144 triangles | Knit wool |  |  |
| T-shirt and jeans | 500,000 triangles | 14,125 triangles | Jersey, denim | Shoes |  |
| Trench coat | 500,000 triangles | 28,347 triangles | Gabardine |  | 6 buttons and buckles |
| Armoured dress | 499,952 triangles | 36,669 triangles | Embroidered silk, tassels | Gloves and boots of leather | 11 plates, buckles and boxes |
| Embroidered dress | 10,475 triangles | 24,054 triangles | Satin, tassels, cords |  |  |
| Hooded rogue | 499,906 triangles | 42,868 triangles | Canvas, jersey | Corset, gloves, boots, straps | 9 plates and buckles |
| Pilot armour | 1,975,306 triangles | 44,857 triangles | Tight stretch fabric (own undersuit) | Harness, belt, straps, gloves | 22 plates and buckles |
| Evening gown | 49,618 triangles | 31,045 triangles | Satin, chiffon |  |  |
| Bow blouse and skirt | 499,110 triangles | 33,659 triangles | Cotton, pleated wool, knit wool |  |  |

The embroidered dress was light already, but its triangles were long and uneven. It has more now, small enough for the cloth to fold.

## From the package to the character
1. **Unpack and sort.** Every file was one mesh. It was split into pieces: dress, boots, gloves, pouches, plates. An extra single glove of the hooded rogue was left out.
2. **Take off the inside.** The originals have walls 10 to 18 mm thick. Only the outer side is kept, a rim gives the edge its thickness.
3. **Bring it onto her.** The originals were made for other bodies. Smooth maps bring every piece to the right height, width and limb, then a grid of soft cells around the piece moves until everything lies outside the skin. Layers that lie on each other move together.
4. **Make it light.** Plain tight pieces (knit dress, T-shirt, jeans) have even quads. Pieces with layers, folds and buckles have triangles that are small where the shape needs it.
5. **New pictures.** Colour, relief, roughness and metal were transferred from the original onto new UVs, 4096 points for colour and relief. The tool for this was written for the project: every point of the picture looks for the surface that faces the same way, so there are no holes and no dark spots.
6. **Repairs.** The coat had its sleeves grown together with its sides, and they were too narrow for her arms. Sleeves and side walls were measured with rays and built again as clean surfaces: where the original was good they have its folds, where it was grown together they run on evenly. A gusset made from her own skin shape is hidden below the arm and closes the gap when the arm goes up. Shade that was painted into the light cloth was taken out. White places the original had left unpainted took the colour next to them.

## The second package
![Three new outfits](../review/sheets/R9_9_New_outfits.jpg)

The owner supplied three more outfits on 2026-12-29 and asked for the same treatment. The way is the same as above. What was special:

**Pilot armour.** Sixteen separate parts of armour and boots, no suit below them. The undersuit is own work: her body shape, drawn tight, with ribbed panels at neck, waist, elbows and knees, seams and thin orange lines, all by formulas. Plates are one stiff piece each. Harness, belt and straps are soft leather, pouches on the belt swing a little. Gloves were matched finger by finger.

**Evening gown.** The seams of the bodice had cloth folded inwards that broke open in movement. It was cut away and both sides joined. The straps were brought down onto the shoulders. The train lies on the floor and follows. In a floor-length skirt, heel and sole of the shoes push the cloth too.

**Bow blouse and skirt.** Blouse and cardigan were one mesh. They were cut apart, sleeves were separated from the sides, holes were closed, and unpainted places took the knit from the back of the same garment. The skirt had deep folds inside its pleats that hung down as strips in movement. It was measured from outside and built again as one clean sheet. Carriers now sit on a plain sheet, and pleats and ribs are a relief on it. So pleats stay in order when she runs.

**Layers.** Where a piece lies hidden below another piece of the same outfit, it is left out while that piece is worn: the sleeves of the blouse in the cardigan, the suit below plates. Take the cardigan off and the whole blouse is there.

**Shoes.** Each new outfit brings shoes from the shoe system. They go when the outfit goes. Shoes that somebody chose stay.

| Outfit | Shoes |
|---|---|
| Pilot armour | The supplied boots, made light (10,400 triangles a pair), in the shoe system: she stands on their heels in every pose, four free colours |
| Evening gown | Own design "Evening sandals", modelled after the look of the supplied pair. The supplied pair has a doll's foot melted into it and cannot be used |
| Bow blouse and skirt | The own ballet flats in cream with a brown sole. The supplied pair looks almost the same |

Limits of the new outfits:
- The slit of the gown is as high as in the original. When she sits or takes long steps, the leg is free up to the thigh.
- The chiffon of the shawl is not see-through.
- Up close the cardigan shows small uneven places at the left armpit and above the left pocket, where the original was torn.
- Pleats do not open and close by themselves. They bend with the cloth.
- Pouches of the armour can touch the thigh when she sits.
- The mesh of the armour is at the upper end for a game: 44,857 triangles without boots.

## How an outfit follows the body
Every outfit has 600 to 3500 carrier points. A carrier knows nine places of her skin. From these nine places alone it works out where it is, which way it is turned and how much the skin below has grown. So it follows the sliders, the skeleton, the soft tissue and a touch at once, without any adjustment. The fine mesh follows the carriers in the same way. At the end every point is checked against the skin below it and pushed out if it is too near.

Skin that is covered steps back up to 22 mm, so nothing can shine through. Feet in shoes and nails in gloves are drawn in or hidden. She stands higher by the height of the sole: 7.8 cm in the high boots.

**Hard armor** is different: all carriers of a plate share the same nine places. The plate turns and grows as a whole and is never bent.

## Cloth simulation
Own solver, `clothes/cloth.py`, extended position based dynamics with 10 to 20 small steps per picture, a published method, written from scratch. Links keep the size of the cloth, further links resist folds, contact links keep layers apart, seams hold pockets and belts. Her skin, her arms, the floor and other clothes push back, with friction.

| Material | Behaves like | Moves |
|---|---|---|
| Knit wool, cotton jersey | Cloth | Stretches, lies on the skin, the hem swings |
| Denim, heavy canvas | Cloth | Little stretch, keeps its folds |
| Gabardine | Cloth | Heavy, keeps the cut of the coat |
| Satin, embroidered silk | Cloth | Light, flows, feels the air |
| Tassels, cords, straps | Cloth | Hang freely |
| Leather | **Soft armor** | Bends with the body, does not flutter |
| Metal plates, buckles, buttons | **Hard armor** | Never bend. Move with the limb or with the cloth they sit on |
| Boxes on the belt | **Hard armor** | Never bend, swing a little on the belt |

Which part is what was decided by looking at the pieces, and for buckles and plates by their metal and bronze colour. The numbers in `clothes/materials.py` are set for a believable look. They are not measurements of real cloth.

In the walk and the run she moves on the spot. The simulation adds the air that would meet her at that speed. A loop closes because the cloth is led, during the last pictures, onto the way it took before the first one. Nothing is stretched or faded for it.

## Checks
| Check | Result |
|---|---|
| 8 random figures, 6 outfits, standing and sitting: skin that comes through the cloth | At most 0.27 percent of the covered skin, on average 0.072 percent or less |
| The three new outfits: 4 random figures, standing and sitting | At most 0.2 percent, on average 0.078 percent or less |
| The three new outfits in walk, run and jump | At most 0.13 percent |
| Walk, run and jump with moving flesh below: skin that comes through | At most 1.12 percent |
| Hard armor in walk, run and jump: largest change of a distance inside a plate or button | 0.126 mm |
| Hanging cloth in walk, run and jump: 98 of 100 threads are longer than cut by at most | 17 percent. In single pictures of the run and the jump up to 32 percent |
| Share of clear folds, coat in the walk | Limp 8.9, usual 5.4, stiff 1.9 percent |
| End of a loop against its beginning | A step like any other |
| Working out one movement on two slow processor cores | 19 to 44 seconds, soft tissue included |
| Blender shows what the solver worked out | Difference below 0.02 mm |
| Taking the clothes off | Body and all data as before |
| Character without clothes against the last delivery | The same to the last bit: 26 meshes, at rest, with bent limbs, with changed sliders |
| Exported outfit in Godot 4.4.1 | Loads with skeleton, textures and the cloth movement of the walk |
| Bow blouse and skirt exported and opened in Godot 4.4.1 (the file is not in the project, `build/export_outfit.py bow Walk` makes it) | Loads with skeleton, textures and cloth movement. Hidden layers are left out |
| Tests in Blender 4.3, all nine outfits on 4 figures | 18 of 18 |
| Tests in Blender 5.2 | First six: 18 of 18. New three, figures and movements only: 8 of 8 |
| Real window of Blender 4.3.2: outfit by mouse, pieces, sliders, walk, coat over jeans, live, undress, stockings, shoes, new outfits with their shoes | 29 of 29 |

## Stockings and tights
Ordered by the owner on 2026-12-29. Own work from the first point to the last thread, no files of others.

![Stockings](../review/sheets/R9_6_Stockings.jpg)

A stocking is as tight as skin, so it is not simulated. Its mesh is the skin of her legs, cut at the wished height and lifted 0.6 mm. Every point sits on the finished skin of the picture. Therefore it follows every slider, pose, movement and touch at once, goes into shoes with the feet and lies below every outfit. Only the toes are different: a stocking does not go between them. There one smooth cap was built around all toes. Nine places of the skin carry each of its points, and it is pushed out where the bent toes come near.

| Look | Length | Knit |
|---|---|---|
| Sheer black | Thigh | 15 den, band of lace |
| Back seam | Thigh | 15 den, seam, darker heel and toe |
| Nude tights | Waist | 10 den |
| Opaque tights | Waist | 90 den |
| Fishnet | Waist | Net, closed toe |
| Dots | Waist | 12 den with dots |
| Ribbed over-knee | Above the knee | 95 den, ribs |
| White knee socks | Below the knee | 110 den |

Length, height of the edge, band, pattern, thickness, size of the net, shine, colour, darker heel and toe and the pressure of the band can be changed freely.

**The knit.** The picture is calculated: how much yarn lies on the way of the eye. So the legs look darker towards their edge, thick yarn is opaque, and the knit gets lighter where it is stretched over a knee or a wide thigh. The values were set by eye. They are not measurements of real yarn.

**The band presses into the soft flesh.** How deep depends on the soft layer below and on her body fat. A small bulge stands above it. At the tightest setting it is 5.4 mm on a slim, 7.7 mm on the model and 11.3 mm on a heavier figure.

| Check of the stockings | Result |
|---|---|
| Five figures, standing, sitting, crouching: skin that comes through | At most 0.04 percent of the points, 0.59 mm |
| Walk with moving flesh | At most 0.053 percent, 1.19 mm, at the bent toes |
| Run | 0.0 percent |
| Below all six outfits: stockings that come through the cloth | None |
| Weight of both legs together | 18,332 to 29,354 triangles |
| Taken off | Her skin is as before |
| Tests in Blender 4.3 and 5.2 | 12 of 12, 12 of 12 |
| Export in Godot 4.4.1 | Loads with skeleton and picture, bends with the knee |

Limits of the stockings:
- When the foot is strongly bent on the toes, a fine crease shows where the cap begins.
- The net gets wider round the heel, as real nets do, but its lines are not quite even there.
- There are no wrinkles, no runs and no garters.
- The dent of the band belongs to the character file. For a game engine it has to be put into the body mesh. That is part of the exporter, stage R10.
- An engine shows the usual opacity from the exported picture. For the darker edge its material needs one line, which is in the file next to the export.

## Shoes
Ordered by the owner on 2026-12-29. Own designs and own work, no files, marks, side stripes or patterns of others.

![Shoes](../review/sheets/R9_7_Shoes.jpg)

| Shoe | Made of | Heel | Triangles of the pair |
|---|---|---|---|
| Skate shoes | Suede and canvas, flat rubber sole, padded collar and tongue, wide laces | Flat | 29,872 |
| Running shoes | Knit with small holes, sculpted light sole, darker tread, pull tab | Flat | 32,464 |
| High sneakers | Leather, padded collar above the ankle, eight pairs of holes | Flat | 36,224 |
| House slippers | Curly plush with a fluffy edge, open at the back | Flat | 22,052 |
| Slides | Foam footbed with ribs, one wide strap | Flat | 13,384 |
| High heels | Patent leather, pointed, thin heel | 6.5 cm | 17,088 |
| Block heel sandals | Leather straps, buckle, heel of leather layers | 5 cm | 18,432 |
| Ballet flats | Soft leather, bound edge, small bow | Flat | 17,968 |
| Loafers | Polished leather, seam round the toe, saddle with a slot, low heel | 2 cm | 22,560 |
| Ankle boots | Grained leather, elastic at both sides, pull tab, block heel | 4 cm | 25,360 |
| Evening sandals | One wide band, heel cup, ankle strap with a gold buckle, satin | 6.5 cm | 19,024 |
| Armour boots | From the pilot armour, supplied | 7 cm | 10,400 |

Every shoe has four free colours: main, second, sole, laces with lining.

**How they are made.** A shoe has its own shape: a sole outline from above, a height from the side, rounded sections in between. This shape is joined with her foot, so it hugs heel and instep and always has room. The upper is an even net on it. Seams, holes, knit, leather, plush and treads are drawn by formulas and become colour and relief. Laces, eyelets, buckles, straps, tongues and heels are real geometry.

**How they stay on.** Three frames are read from her finished skin: back of the foot, toes and lower leg. Every point of the shoe takes the same share of each as the skin has there. So the sole bends at the ball exactly where she bends, and the shoe grows with length and width of her foot. No simulation.

**Heels.** The owner asked on 2026-12-29 whether something was wrong with the heel in the high heels. It was: the whole foot had been turned stiffly by 33 degrees like a wedge, about a joint that sits 3 cm too high. The heel stood too steep and too far out behind the leg, the skin folded behind the ankle, and the shoe had a corner there. The foot is now built in this order:

![High heels](../review/sheets/R9_8_Heels.jpg)

1. *Heel bone:* keeps its shape and lies on a seat that is much flatter than the rest of the foot: 19 degrees in the high heels, 13 in the sandals, 10 in the boots.
2. *Ankle:* the foot turns about an axis just below the tips of both ankle bones. These bones are the ends of tibia and fibula, so the skin over them stays with the leg.
3. *Arch:* the middle of the foot bends by 20 degrees between heel and ball, so the front half is steeper than the seat. The toes lie flat.
4. *Achilles tendon:* runs from the calf to the heel bone in a nearly straight line and holds the skin behind the ankle back. The hollows left and right of it stay.

The shape is worked out for every foot (`motion.foot_shape()`), lies in front of the skeleton and is only there while she wears such a shoe. It is added to every pose, also to one made by hand. The ready poses and movements are solved anew for the height of the heel: soles stay on the floor, she sets the foot down flatter and rolls less. Longer feet stand a little flatter in the same heel. The heel counters of the shoes are round and narrower at the seat.

Sources for the numbers: slope of the heel seat by heel height from a wear study with 32 women (doi 10.1080/00140130802419503) and from patents for heeled shoes, distance of the tendon from the ankle axis about 5 cm (PMC5792916), course of the tendon with the foot pointed (PMC5847516). They set the proportions of a drawing. This is no medical model.

**With other clothes.** Shoes take the place of the shoes or boots of an outfit and give the place back. Hems lie on high shoes in the cloth simulation. Stockings go inside.

| Check of the shoes | Result |
|---|---|
| Seven figures and sizes of feet, all twelve pairs: foot that comes through | At most 0.223 percent of the covered skin |
| Soles on the floor while standing | Within 1.5 mm |
| Walk, five shoes: lowest point of the foot that stands | Between -0.8 and 0.4 mm |
| Straps | At most 2.35 mm in the skin |
| Turn of the foot in Blender against the solver | At most 0.055 degrees |
| Hems of jeans and coat inside a high shoe | At most 1.1 percent of the lower edge |
| Taken off | Skin and bones as before |
| Tests in Blender 4.3 and 5.2 | 17 of 17, 17 of 17 |
| Export of two shoes in Godot 4.4.1 | Load with skeleton and pictures, stand on the ball |

Two faults were found on the way and repaired. The toes used to stretch at once when the foot left the floor in the walk, and dipped up to 32 mm into it. Now they stretch bit by bit. And after a change of the foot length alone, soft tissue and clothes still worked with the old place of the toes.

Limits of the shoes:
- While she sits, the soles dip up to 5.1 mm into the floor.
- The folds at the ball come from the bend alone, there are no fine wrinkles. In the deepest fold, while the foot leaves the floor, up to 1 percent of the lining crosses the upper (measured on the high sneakers). It was not visible in the pictures.
- Laces are fixed in their bow and do not swing.
- The plush is a relief, without single hairs.
- Not every shoe goes with every outfit by itself: very long hems touch the floor less in heels, and nothing is shortened.
- An engine has to add the turn and the small shift of foot and toes, the height and the shape of the foot. All numbers are in the file next to the export, the shape is a morph target. Only the mesh of the shoe has been loaded in Godot, not the shape of the foot.
- Ankle axis, arch and tendon only work in shoes with a heel. Barefoot on tiptoe and in flat shoes the foot still turns about the joint of the skeleton.

## Known limits of the outfits
- The clothes do not press into her body yet. Tight belts and straps lie on the skin.
- Clothes do not collide with themselves in detail. In fast movements layers of a skirt can pass through each other for a moment, mostly in the run.
- The coat has the weakest original. The sides below the arms and the pockets look a little crumpled, and with both arms raised the edges at the armpit are rough.
- Short sleeves of the T-shirt are left out below the coat.
- A piece only knows its own limb. Long loose sleeves can sweep through a leg or the other cloth for a moment.
- Hands can touch the skirt of the coat and push it, but the cloth does not wrap around a hand.
- The coat goes over the knit dress and over T-shirt and jeans. Other outfits cannot be combined.
- Very wide seats on the stool: the coat hangs over the stool but does not feel it.
- The hood hides the hair, because the hair is still the first version. That is stage R8.
- **Origin.** The files of the package look like the result of an AI generator for 3D models. Before anything is sold, the owner has to say which service and which plan made them. Small labels in the pictures (back patch of the jeans, sneakers with a well known shape) should be changed before a release.
- Live cloth in a game engine is not built. The export has finished movements and paint for the cloth tools of an engine.
