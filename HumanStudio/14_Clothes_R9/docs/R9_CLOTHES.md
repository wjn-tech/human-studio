# R9: clothes

Six outfits from the owner's package of 2026-12-28, made light, fitted on the character, following every figure and every movement, with cloth simulation.

| Outfit | Original | Now | Cloth | Soft armor | Hard armor |
|---|---|---|---|---|---|
| Knit dress | 500,000 triangles | 5,144 triangles | Knit wool |  |  |
| T-shirt and jeans | 500,000 triangles | 14,125 triangles | Jersey, denim | Shoes |  |
| Trench coat | 500,000 triangles | 28,347 triangles | Gabardine |  | 6 buttons and buckles |
| Armoured dress | 499,952 triangles | 36,669 triangles | Embroidered silk, tassels | Gloves and boots of leather | 11 plates, buckles and boxes |
| Embroidered dress | 10,475 triangles | 24,054 triangles | Satin, tassels, cords |  |  |
| Hooded rogue | 499,906 triangles | 42,868 triangles | Canvas, jersey | Corset, gloves, boots, straps | 9 plates and buckles |

The embroidered dress was light already, but its triangles were long and uneven. It has more now, small enough for the cloth to fold.

## From the package to the character
1. **Unpack and sort.** Every file was one mesh. It was split into pieces: dress, boots, gloves, pouches, plates. An extra single glove of the hooded rogue was left out.
2. **Take off the inside.** The originals have walls 10 to 18 mm thick. Only the outer side is kept, a rim gives the edge its thickness.
3. **Bring it onto her.** The originals were made for other bodies. Smooth maps bring every piece to the right height, width and limb, then a grid of soft cells around the piece moves until everything lies outside the skin. Layers that lie on each other move together.
4. **Make it light.** Plain tight pieces (knit dress, T-shirt, jeans) have even quads. Pieces with layers, folds and buckles have triangles that are small where the shape needs it.
5. **New pictures.** Colour, relief, roughness and metal were transferred from the original onto new UVs, 4096 points for colour and relief. The tool for this was written for the project: every point of the picture looks for the surface that faces the same way, so there are no holes and no dark spots.
6. **Repairs.** The coat had its sleeves grown together with its sides, and they were too narrow for her arms. Sleeves and side walls were measured with rays and built again as clean surfaces: where the original was good they have its folds, where it was grown together they run on evenly. A gusset made from her own skin shape is hidden below the arm and closes the gap when the arm goes up. Shade that was painted into the light cloth was taken out. White places the original had left unpainted took the colour next to them.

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
| Walk, run and jump with moving flesh below: skin that comes through | At most 1.12 percent |
| Hard armor in walk, run and jump: largest change of a distance inside a plate or button | 0.126 mm |
| Hanging cloth in walk, run and jump: 98 of 100 threads are longer than cut by at most | 14 percent. In single pictures of the run and the jump up to 26 percent |
| Share of clear folds, coat in the walk | Limp 8.9, usual 5.4, stiff 1.9 percent |
| End of a loop against its beginning | A step like any other |
| Working out one movement on two slow processor cores | 19 to 39 seconds, soft tissue included |
| Blender shows what the solver worked out | Difference below 0.02 mm |
| Taking the clothes off | Body and all data as before |
| Character without clothes against the last delivery | The same to the last bit: 26 meshes, at rest, with bent limbs, with changed sliders |
| Exported outfit in Godot 4.4.1 | Loads with skeleton, textures and the cloth movement of the walk |
| Tests in Blender 4.3 and 5.2 | 18 of 18, 18 of 18 |
| Real window of Blender 4.3.2: outfit by mouse, pieces, sliders, walk, coat over jeans, live, undress | 12 of 12 |

## Known limits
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
