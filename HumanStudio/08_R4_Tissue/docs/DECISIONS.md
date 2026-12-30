# Technical decisions, R4

| No. | Decision | Reason | Can it be changed later |
|---|---|---|---|
| 1 | Tissue lives in its own folder and wraps the body engine. No existing file is edited. | The body, face, editor and materials are approved or frozen. | Yes |
| 2 | Data is bound to the topology and to the default body by SHA-256, with the same identity as the P2.2 tissue files. | A changed mesh must be refused, not silently misread. | A new version number |
| 3 | Each muscle is a sheet laid along its fibres on the real skin, then smoothed on the surface. No distance spheres. | Muscles have length, direction and an outline. Spheres look like balloons. | Yes |
| 4 | Shapes are plain offsets on the default body. | They then also work as ordinary morph targets in game engines. Turning them with the skin was tested and folded the mesh on narrow waists. | Yes, with new correctives |
| 5 | Muscle loses 85 percent of its outline under full fat, but keeps its volume. | Fat hides definition. | One number per control |
| 6 | A guard at the midline lets the thighs press together and not pass through each other. | Muscle and fat at full strength met at the middle. | Yes |
| 7 | Limb controls are strictly one-sided. Belly controls blend over 2 cm at the middle. | Left and right must be independent. A hard line on the belly would be visible. | Yes |
| 8 | Four controls beyond the request: glute muscle, abdominal muscle, upper arm fat, thigh fat. | Without them, muscle and fat could not be compared in the same place. They are marked as counterparts. | They can be removed |
| 9 | Fat shapes already contain the look of a standing body at rest. | A later soft-tissue solver must start from them as its rest shape and must not add gravity again. | R6 decides |
| 10 | The existing web editor is not changed. The JavaScript layer is delivered next to it. | Its files are protected by hash lists. Connecting it is a small step after art approval. | Yes |
| 11 | `.gitattributes` keeps all files byte exact. | Windows line ending conversion breaks the editor's hash check. | No reason to |
| 12 | No new paid tool, model, texture or data set. | Project rule. Everything new is made by script from the project's own body. | |
| 13 | The approved R4.1 shapes stay in their own file. New shapes go into a second file. `build.py` refuses to write into `data/`, and a test compares the approved file with its recorded hash. | Approved shapes must not change by accident. | After a new approval |
| 14 | Fine muscle lines are a height map on the existing UVs, not moved vertices. | Limb edges are about 10 mm long and the topology is frozen, so the mesh cannot show narrow lines. | Yes |
| 15 | One map for the whole body plus one number per vertex, instead of one map per muscle. | Muscle, fat and the slider Definition decide area by area what is visible. Costs one texture, not sixteen. | Yes |
| 16 | The chest muscle carries the breast forward as one piece. Beside the breastbone the skin moves straight forward. | The muscle lies under the breast. Growth along the skin normal deformed the breast and left an uneven edge at the breastbone. | Yes |
| 17 | Neck muscles fade out before the neck seam. The seam itself never moves. | The head-body connection is protected. | With the head-body integration |
| 18 | Around old mesh faults the growth is averaged, and points on very flat triangles stay on their edge. | Otherwise hidden faults of the approved body open up when the back muscles grow. | Not needed after a repair of the master |
| 19 | (Replaced by 21.) The chest spike can be repaired with a switch that is off by default. The same method was rejected at the ankle, the armpit and the spine. | Changing the approved default body is the owner's decision. In the other places it looked worse. | Owner decides |
| 20 | The view for the lines uses the object's own material slots and removes them afterwards. | Project materials must stay as they are. | Yes |
| 21 | The chest repair is the default body everywhere (owner, 2026-12-25). Eleven vertices moved, everything bound to the old points was renewed. | Order of the owner. One default for all systems, no switch that can be forgotten. | Tag `r4.2-approved` has the old body |
| 22 | Fat goes to 2. From 1 to 2 a second sculpted shape is added on top of the approved one. | Doubling the approved shape would exaggerate its details. The approved half stays exactly as it was. | Yes |
| 23 | The heavy figure is sculpted as a whole and then divided among the eight sliders so that the parts add up to it. | Eight separately made shapes would leave ditches or ridges where they meet. | Yes |
| 24 | Fat grows from thickness landmarks in mm through the smoothest surface between them, in small steps. | It follows this body and has no visible borders. One growth in a single step folded the flanks. | Yes |
| 25 | Values above 1 have their own limit for stretched edges (1.95 instead of 1.35). All other checks stay. | A belly of twice the size cannot keep a 35 percent limit. | Yes |
| 26 | The knots of needle-thin triangles beside the spine move as rigid pieces. | Any bending there shows as specks. | Not needed after a retopology |
| 27 | Neck, face, hands and feet get no fat in R4.3. | The neck seam is protected until the head-body integration. | With that stage |
| 28 | (Changed on 2026-12-25.) The owner cleared AccuRIG for commercial use. The example skeleton is in the repository and is the starting point for R5. | Decision of the owner. Bone names, joints that follow the Body Lab sliders and corrective shapes are still R5 work. | R5 decides on the final bone list |
| 29 | Male body (R4.6, R4.7) on hold. | Order of the owner, no reference yet. | Owner decides |
| 30 | R4.4 keeps every approved shape. Coupling only changes how strongly each shape is used, and adds small corrective shapes. | Everything stays an ordinary morph target for game engines, and nothing approved is touched. | Yes |
| 31 | One switch turns the coupling off and gives R4.3 bit for bit. Tests compare it with recorded states. | The approved state can always be reached and checked. | Yes |
| 32 | Four main sliders on top of the single ones: how much and where, for fat and for muscle. Moving tissue around keeps its mass. | One slider for the amount and one for the place are easier than 24, and the place must not change the weight. | Shares are plain numbers |
| 33 | Neighbouring fat areas influence each other only when they differ by more than about 1. | Small, deliberate differences must stay as set. | Yes |
| 34 | Tissue thickness follows the size of the frame at that place, between 0.80 and 1.20, not the height. | A tall slender body does not get thicker fat by itself. | Yes |
| 35 | Under belly fat the edges of the rib, waist and pelvis sliders are covered. The waist slider keeps about two thirds of its effect there. | Fat hides the edges of the frame. The old result had steps at the flank. | Yes |
| 36 | The slope between hip and waist is its own corrective shape, for both fat stages. | Changing the approved hip or belly shape was not an option. | Yes |
| 37 | Weight is estimated as model volume times 1.0 kg per litre plus the added tissue. | Good enough to compare figures. The default figure is stylised and comes to about 41 kg at 1.70 m. | With measured data |
| 38 | The stretch limit for values above 1 is 2.0 instead of 1.95. | A full figure on a small frame needs a little more. The highest value found is 1.97. | Yes |
| 39 | R4.4 is approved. R4.5 adds shapes on top and touches none of its files. One control (`edges` = -1) gives R4.4 bit for bit. | Approved states must stay reachable and checkable. | Yes |
| 40 | The edges of the body sliders are smoothed only where muscle or fat is used. The bare body library stays as approved, smoothing it is a switch. | Changing the approved library is the owner's decision. | Owner decides |
| 41 | Smoothing uses a thin-plate filter on the skin, 26 to 36 mm wide depending on the area. | It removes narrow bends and keeps the wide form and the girths. A plain blur shrank the slider's effect. | One number per area |
| 42 | Natural creases (cleft, fold under the buttocks, navel, knee, between the legs) are left out of the smoothing. | They belong to the body. | Yes |
| 43 | The new line above full hips starts at hip fat 0.8 and is full at 2. | Up to about 1 the approved figure stays practically as it was. | Yes |
| 44 | R4.8 is done for the female body now. The male half follows with the male body. | The male body is on hold by the owner's order. | With R4.6 and R4.7 |
| 45 | The breasts get their own shapes on top of the approved fat. | In R4.3 they moved with the ribs and hardly grew. The owner noticed it. | One switch gives R4.5 bit for bit |
| 46 | Size follows the fat of the chest, and one slider moves it from there to the smallest or largest size. | Women of the same weight differ a lot here. The whole range of the slider works on every body, with no dead end. | Numbers in one file |
| 47 | Growth has a long slope from below the collarbone and fills the lower half. A plain enlargement was tried first and rejected. | It looked like balls stuck to the chest. | Yes |
| 48 | Breast tissue counts as fat in the weight. | It keeps muscle mass clean. | Yes |
| 49 | Tests now compare the chest with the girth under the bust and measure the projection. | The chest girth alone hid the fault. | No |
| 50 | Two knots of needle triangles beside the spine stay stiff under the R4.4 shapes too. | One of 3,264 test bodies showed a reversed triangle of 0.05 square millimetres. | Off together with the breast switch |
| 51 | The approval of the breast shapes is recorded in the documents only. Data files keep the word `experimental` until they are written again. | Changing one word would change the hashes of approved files. | No |
| 52 | The neck gets fuller with the fat of chest, back and upper arms (H2). The rim of the neck moves with it, which nothing did before. Off unless a file has the joined figure. | A heavy body with a slim neck looked wrong, and the new head can follow the rim exactly. The old V2 head cannot. | `head_follow` = 0 |
| 53 | Neck, neck piece and face use one displacement field in space, not three shapes. | Both sides of the seam get the same movement by construction. | |
| 54 | Small faults in the upper neck of the default body are repaired by a switch, not in the default body. | The default body is approved. Changing it is the owner's decision. | Ended on 2026-12-26: the owner ordered the repair as default, the switch is gone |
| 55 | A model figure is one new shape (M1), not a slider recipe. | A search over 21 sliders reached the measures of a model, but not the shape. | `model_figure` = 0 |
| 56 | The shape is designed as curves of width and depth over the height, and compared with real measures and a CC0 reference body. | Curves can be read, changed and built again. A hand-sculpted mesh cannot. | |
| 57 | The model figure may move points along the skin at folded triangles. | The faults of the default body would stay visible otherwise. | Together with the slider |
| 58 | Every new character starts as the model figure. The first body stays as a build of its own. | Ordered by the owner on 2026-12-26. | Build *First body* |
| 59 | A file without a stored value for the model figure keeps the figure that it shows. | Files from before the change would jump otherwise. | |
| 60 | The skeleton uses Godot's humanoid bone names, with name tables for Unreal and Mixamo. | One schema, and Godot is the first engine of the plan. | Renaming by table |
| 61 | Joints are rules on skin points, not stored places. | They follow every slider without a script for each. | |
| 62 | Weights start from the owner's AccuRIG example instead of an automatic method. | It was good at trunk and limbs. Neck, shin, foot and breast are new. | |
| 63 | Corrective shapes come from a volume simulation of the flesh, not from sculpting by hand. | Same quality on both sides, repeatable after a change of the rig. | `Pose shapes` modifier off |
| 64 | Poses and walk are written as rules. No recorded motion. | No licence question, and the feet stay on the floor for every body. | |
| 65 | Face movement comes from ICT FaceKit (MIT) by deformation transfer, not from sculpting by hand. | Measured movement of real faces, licence for commercial use, the only such source found. Only the movement is kept, on the project's own vertices. | |
| 66 | A blink closes the gap that is there. It is not a stored shape. | One mechanism closes the eyes of all faces and of every mix. | |
| 67 | Names of Apple's ARKit list for the movements. | Capture tools, speech plug-ins and engines know them. | |
| 68 | No jaw bone. The jaw is a movement of the face, teeth turn as one solid piece inside it. | Skin, lips and teeth stay together. Engines get it as one shape. | |
| 69 | Fine expression lines are a height picture in the skin material. | The mesh of the head is too coarse for them and is frozen. | |
| 70 | MetaHuman and Humanoit were only looked at. | Nothing of them may enter the project. | |
| 71 | Sizes above the approved breast range are grown by a volume simulation, not scaled. **Replaced by 79 on the same day.** | Growth still gave a ball: the slope above the tip bulged. | `bust` = 0 is the approved body bit for bit |
| 72 | Projective dynamics for the soft tissue, own code, instead of XPBD. | Same family. It is stable at 30 pictures a second with few turns and needs no compiled library in Blender. | The cage and all values serve an XPBD solver too |
| 73 | The approved pose is the rest state. Gravity acts only as a change. | The static shapes already contain gravity. Counting it twice would let everything hang. | |
| 74 | Default softness is set by published measurements of real movement. | Nothing else says what natural is. | Three presets and sliders |
| 75 | A finished movement is stored in the file as keys of a hidden cage. | It plays and renders without scripts and at full speed. | Switch *Soft tissue* |
| 76 | Engines get the movement as at most 20 shapes. | Every engine can play them. A solver in the engine belongs to R10. | |
| 77 | The character wears sportswear cut from the project's own body, and every picture of the project shows her dressed. | Ordered by the owner on 2026-12-27. | Switch in the panel |
| 78 | Run, jump and turn are written as rules, like the walk. | No licence question, and they fit every body. | |
| 79 | The outline of the fuller sizes follows measured proportions: it hangs by its own weight, more with size, with a wide round front, a calm slope above and thin edges. The simulation only does lift, hang and closer together. | The owner saw two lumps stuck on the chest. The first version had a sudden edge and a bulge above the tip. | `bust` = 0 is the approved body bit for bit |
| 80 | The chest is soft upwards and held downwards. | Real breasts are about nine times firmer downwards. Equal firmness swings like rubber. | `sling` = 0 gives the first version |
| 81 | The targets of the movement are numbers from motion capture studies, not footage. | Exact, no rights question, no pictures of people. | |
| 82 | The top spans from one breast to the other. | Stretched fabric does. A top that wraps each breast shows two balls. | `BRIDGE` in `soft/cover.py` |
| 83 | Lift 0 means hanging by its own weight on the fuller sizes. The file opens with Lift -0.6. | The owner found no sag in the default state unrealistic. | Lift 0 on the start figure is the approved body |
| 84 | Roundness is measured against the half ball that holds the same volume: width 2 and 3 cm behind the tip. The two large sizes are built from a ball, not from the outline by formula. | The owner found the large sizes pointed. The old test looked only at the radius right at the tip and missed it. | Radius within 10 percent of the half ball, a test |
| 85 | The breast slides on the ribs in a loose lower layer, and the soft area reaches below the crease and over the breastbone. | Glued to the ribs it swings like a rubber cone: every point moves as far as it stands out. | Share of the skin at a quarter and half of the height, a test |
| 86 | The colour of skin is computed from melanin and blood, not chosen as a colour. | Every tone stays believable, blushing and pale skin come from the same two numbers, and no photo is needed. | `optics.py` and the two tables can be replaced by any others of the same size |
| 87 | The face maps are painted by a script on the shape of the face. | The old ones were sampled from pictures without cleared rights. A script can be run again after every change of the head. | The old maps stay in 01_Face_R9 |
| 88 | Skin tone goes over the whole body, there is no slider any more that matches the neck. | Two skins that are matched never fit in every light. | |
| 89 | The start look is Soft glam: fair, rosy, light makeup. | The owner wants an attractive start figure. The orange eyes and lips of R9 came out of the references. | Any look can be the start, one line in `values.py` |
| 90 | The painted pieces around the eyes from R9 stay, only their colour became free. | They were shaped for every face and follow the lids. | |
| 91 | Exports carry baked pictures, one for the whole body. | Colours per point are read differently by different engines. | `skin/bake.py` |
| 92 | Freckles, moles and beauty mark belong to the user. No look and no random look sets them. | Order of the owner, 2026-12-28. | `OWN` in `skin/values.py` |
| 93 | The relief of the face is stored as directions, the skin of the body as a repeating piece laid on in the resting pose. | Heights in 8 bits lose the fine pores. A picture of the whole body cannot be sharp enough. | The painting script writes both |
| 94 | Pressing has its own solver, the answer of a soft layer to a push, and not the cage of the soft parts. | The cage has points every 2 to 3 cm, a fingertip is 1.5 cm wide. It works on the head and everywhere else, and in a few milliseconds. | `soft/press.py` can be replaced alone |
| 95 | A finger presses with a force, not with a depth. | So thick and thin places give way differently by themselves. | |
| 96 | While she is touched, plain copies are shown instead of the real body. | Blender needs 0.2 to 0.3 seconds for one change of the real body on this computer, 5 milliseconds for the copy. | `soft/stage.py` |
| 97 | The rest of the body gets damped springs over the thickness of its flesh, not more cells in the cage. | Back, forearm and shin move by millimetres. Cells there would triple the work and the approved soft parts would have to be tuned again. | Slider at 0 gives the state before |
| 98 | Clothes come before hair. | Order of the owner, 2026-12-28. | Hair (R8) is next |
| 99 | Clothes hang on the skin itself, nine places per carrier point, and not on the skeleton or on the sliders. | So one binding covers sliders, skeleton, soft tissue and touch. A new slider needs no work on the clothes. | Tied to the frozen vertex order |
| 100 | Skin below clothes steps back up to 22 mm. The body data are not touched, it is a modifier. | Cheaper and safer than pushing thin cloth outwards everywhere, and usual in games. | Undressed she is exactly as before |
| 101 | Even quads only for plain tight pieces, adaptive triangles for pieces with layers, folds and buckles. | Quads of the same size lost lapels and folds. | A second quad pass is possible per piece |
| 102 | Own cloth solver in NumPy instead of Blender's cloth. | It has to know leather and metal, follow every figure without settings, close loops and go into an engine later. | `clothes/cloth.py` can be replaced alone |
| 103 | Leather is soft armor: it bends with the body and does not flutter. Metal and boxes are hard armor: they never bend and grow only as a whole. | Order of the owner to separate both, decided by looking at the pieces and by the metal in the pictures. | `build/plan.py`, `clothes/materials.py` |
| 104 | The originals of the outfits stay out of the repository, only names and checksums are recorded. | 325 MB, and their rights are not cleared. | `LICENSE_REGISTRY_R9.json` |
| 105 | Stockings are the skin of the legs, lifted 0.6 mm, and not a simulated cloth. | They are always tight. So they cannot slip or poke through, cost little and follow every slider at once. | Wrinkles would need an own step |
| 106 | One smooth cap around the toes, built from a distance field. | A stocking does not go between the toes. Smoothing the skin itself left creases and toes that came through. | `build/build_stockings.py` can be run again |
| 107 | The band makes its dent as a step in the modifier, from the soft layer and the body fat. | The body data stay untouched. The same door is ready for tight belts and straps. | Switch it off with the slider at 0 |
| 108 | The knit is a formula, the lace is drawn by formulas. | Sharp at any distance, free settings, no licence questions. | An engine gets a baked picture |
| 109 | The tab in the character file renews itself from the folder. | A change of the tab does not need a new file of 72 MB. | One function, `newest()` |
| 110 | Shoes are own designs, modelled by code around her foot. | No licence questions, one kit makes many shoes, and a changed foot only needs a new run. | `build/shoes/designs.py` |
| 111 | Shoes hang on three frames of the skin with the shares of the skin, and not on cloth simulation. | A sole must not stretch or flutter, and it has to bend exactly where the foot bends. | The same shares serve as bone weights in an engine |
| 112 | The turn of the foot in heels is added to the skeleton on top of every pose, and the ready movements are solved for the heel. | Poses made by hand keep working, and no foot hovers or sinks in walk and run. | Without shoes nothing changes |
| 113 | The toes stretch bit by bit after the foot has left the floor. | In the approved walk they dipped into the floor for two pictures. | One line in `motion.walk` |
| 114 | In heels the heel bone turns about an axis below the ankle bones, not about the ankle joint of the skeleton. The joint itself stays where it is. | The joint of the skeleton sits about 3 cm too high for this turn, so the heel stood out behind the leg. Moving it would change every approved pose. | A small shift goes with the turn of foot and toes |
| 115 | The foot in heels has its own shape: flat heel seat, bent arch, skin over the ankle bones with the leg, Achilles tendon. It lies in front of the skeleton and is only there in the shoe. | One stiff turn cannot make a natural heel. The approved body and its shapes are not touched. | `motion.foot_shape()`, 3,400 points a foot |
| 116 | The right shoe has its own numbers for the three frames. | The marks of both feet are no exact mirror images, up to 25 degrees in the ring round the leg. | `shoes.mirrored()` |
| 117 | Points of a piece that lie well hidden below another piece of the same outfit are left out while that piece is worn. | Two or three layers of cloth within a few millimetres pass through each other in fast movement, and nobody sees the lower one. | `behind` in the data, edges stay 2 to 3 cm wide |
| 118 | Pleats and ribs are a relief on a plain sheet. The solver moves the sheet. | Carriers 2.5 cm apart cannot follow pleats of 1 cm. They hit the front of one fold and the back of the next, and strips came loose. | `relief` in `plan.py` |
| 119 | The pleated skirt is built again from what is seen from outside. | The original has deep folds inside the pleats. They cost triangles, are never seen, and hung out in the run. | `lower2.cone()` |
| 120 | The pilot armour gets an own undersuit. | The package has none, and armour on bare skin is not what the design shows. | Own work, `build/prepare/second/suit.py`, `suit_paint.py` |
| 121 | The supplied armour boots are taken into the shoe system. The supplied sandals and flats are replaced by own shoes. | In the shoe system the foot stands properly in the heel. The sandals have a foot melted into them, and the flats look like the own ones. | `build/import_shoes.py` |
| 122 | Hairstyles are made by an own generator, not by the JavaScript of Humanoit and not from hair data sets. | The styles, weights and data sets that exist are not cleared for commercial use. The method (guides, followers, small steps) is published. | `15_Hair_R8/hair`, own work without open clearances |
| 123 | Strands are stored as about 4,000 leading strands per style. Blender fills in 75,000. | A full head is 29 MB, a style file 1.4 MB. Length, volume and curls work on the leading strands and take part of a second. | The shipped file has only the ribbons of the window |
| 124 | The window shows ribbons as a mesh, pictures show curves. | The plain grey view draws curves white and cannot show their colour. Ribbons update in 30 ms. | `blend.ribbons()` and `blend.curves()` |
| 125 | Only the middle line of the waves is worked out, the waves go along. | With waves in the guides the pull along the strand pushed them sideways and hair flew off. | `data.Style.guides()` smooths 14 times |
| 126 | Where the start figure comes to rest is taken off every result. | Standing she shows the design as it was made, and only what is different moves the hair. | `blend.still()` |
| 127 | Hair lies on the uppermost layer of what she wears: points with another surface within 5 cm above them do not count. | Without this, hair went below collars and shawls. | `blend.top_layer()` |
| 128 | The light version is made from the same locks as the strands, with a texture painted by the project in the chosen colours. | One source for film and game, no foreign texture. | `hair/cards.py` |
| 129 | The four portrait hairs of R9 leave the character file. | They have no crown and their colours came out of reference pictures. | They stay in `01_Face_R9` as history. The button Hair in the tab Figure now shows and hides the new hair |
