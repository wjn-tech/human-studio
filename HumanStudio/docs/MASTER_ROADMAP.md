# Human Studio — Master roadmap (context, not a simultaneous assignment)

## Product
A standalone, modular character creator and game-production pipeline: appealing and diverse realistic/semirealistic adult characters, continuous face/body morphs, independent features, materials and accessories, character presets, export to games, later runtime editing. Female is the current validated body; male/other adult body and face families are subsequent art and engineering milestones, not assets already delivered. Preserve original art rather than relying on an unattractive generic template. Do not copy existing game character IP into a commercial product unless cleared; references establish art quality and design direction.

## Current state and gates
- P2.0R2/P2.1: original high-poly body and standard body mesh developed; accepted visible default; 43,642 vertices / 54,627 polygons, Body_UV_v14 UDIM 1001–1011, 20 nail plates. Preserve body mesh and vertex IDs.
- P2.2/P2.3: 92 body parameter IDs, 27 dimension aliases, 81 measurement metrics, symmetry and local controls, presets and corrections. Python is authoritative; matched JS implementation exists.
- P2.3M: procedural skin and body texture maps; authoring diagnostics and Material Lab. No claim of final material art signoff for every configuration. Existing body UV/bake confidence is preserved.
- P2.3R: V2 head, neutral eye/oral components and tested OLD V2 neck bridge; engineering reference/archive, superseded as face direction by R8. Body remains frozen.
- R0/R1: modular Humanoit-derived public MIT code where audited; offline asset schema/editor/JS runtime; static GLB export and test evidence. No private character runtime, no completed rig, production hair, cloth or dynamic physics.
- R8: Antonia-based 4-identity face candidate. Native shape keys, drivers, per-component selectors, makeup and hair. Good progress but not complete art acceptance. R9 followed; the owner declared the face stage (R3) complete on 2026-12-24.
- R4.1 tissue foundation: anatomical regions, tissue data, Blender Tissue Lab, static muscle and fat test shapes, matching JavaScript layer. Engineering checks passed, approved by the owner on 2026-12-25. See 08_R4_Tissue.
- R4.2 muscle shapes: chest, neck and trapezius, back, forearm, calf and shin, plus fine muscle lines as a height map. Engineering checks passed, approved by the owner on 2026-12-25.
- R4.3 fat for chest, back, forearm and lower leg, and a heavier stage for all fat areas. Engineering checks passed, approved by the owner on 2026-12-25.
- R4.4 coupling: four main sliders for muscle and fat, neighbouring areas and the body frame act on each other, weight estimate. Engineering checks passed, approved by the owner on 2026-12-25.
- R4.5 correctives: smooth transitions of the body sliders under muscle and fat, new line above full hips. The whole female range is validated. Approved by the owner on 2026-12-26.
- R4.5b breasts: size follows body fat, plus a slider of its own. Engineering checks passed, approved by the owner on 2026-12-26.
- H1 head and body joined: the R9 head sits on the frozen body with a neck piece that follows every slider. Engineering checks passed, approved by the owner on 2026-12-26 with head size 0.95. See 10_Head_Body.
- H2 face and neck follow body fat. Approved by the owner on 2026-12-26. The neck repair is part of the default body since that day.
- M1 model figure: one slider that leads the default body to the proportions and the clean skin of a fashion model. Approved by the owner on 2026-12-26. Every new character starts as the model figure. See 08_R4_Tissue/docs/M1_MODEL_FIGURE.md. The owner's priority since 2026-12-26: attractive, slim figures before extreme bodies.
- R5 skeleton, first part: 64 bones that follow every slider, skin weights, corrective shapes for hip, knee, elbow and shoulder, nine poses, a walk, handles, eyeballs. Engineering checks passed, approved by the owner on 2026-12-26. See 11_Rig_R5.
- R5 second part, moving face: 47 movements with ARKit names, lids that close on every face, gaze, 16 expressions, speech, fine lines. Engineering checks passed, approved by the owner on 2026-12-28. See 11_Rig_R5/docs/R5_FACE.md.
- R6 soft tissue: fuller bust with lift and closer together, soft parts that follow movement, gravity and touch, muscles that swell, run, jump, turn, five ready figures, sportswear. Engineering checks passed, approved by the owner on 2026-12-28. The owner's priority of 2026-12-27: the chest first. The first version of the chest was rejected by the owner the same day ("like two lumps of rubber"), the second was pointed and did not sag. The third hung by its own weight but swung like a cone. The fourth has the front of a ball at every size and travels as one mass, with the amounts measured on real women. Pictures of the project always show her dressed. See 12_Soft_R6.
- R7 skin and face colours: one skin for head and body, its colour computed from melanin and blood, own maps instead of the ones sampled from the references, eyes, brows, lashes, makeup, nails, ten ready looks, random looks, blushing with feeling, the tab Skin, GLB with baked pictures. Engineering checks passed on 2026-12-28. The owner missed skin detail, wanted freckles only on request, live pressing and squeezing, and flesh that is elastic everywhere. All four were built the same day, art review open. See 13_Skin_R7 and 12_Soft_R6/docs/R6_2_TOUCH_AND_ELASTIC.md. The owner asked the same day for a face as real as the browser demo "Nobody", still as a game asset. Proposal, not started: docs/REAL_FACE_PLAN.md.
- R9 clothes: six outfits supplied by the owner, five with about 500,000 triangles and one with 10,475, now 5,000 to 43,000, new UVs and textures, fitted on the character. They follow every figure, pose, movement and touch from nine places of the skin per carrier point. Own cloth solver with eleven materials: cloth, soft armor (leather), hard armor (metal, boxes). Tab Clothes. Ordered on 2026-12-28 before the hair (R8). Engineering checks passed on 2026-12-29, art review open. See 14_Clothes_R9. The right to sell the outfits is not cleared.
- R9 stockings: stockings, tights and socks as own work, eight looks, any length, thickness, pattern and colour, a band that presses into the thigh. They are the skin of the legs itself, so they follow everything without simulation. Ordered and engineering checks passed on 2026-12-29, art review open.
- R8 hair, 2026-12-30: thirteen own hairstyles out of 75,000 strands, sixteen colours and free ones, length, volume, curls. They follow face, head size, figure, pose and movement, lie on shoulders and clothes and swing (own solver, NumPy). Light version for games in three levels with own texture and export. The portrait hair with sampled colours left the character file. Engineering checks passed, art review open. Still to come: brows, lashes and fuzz out of single hairs, combing by hand.
- R9 second package of the owner, 2026-12-29: pilot armour with an own undersuit, evening gown with shawl and train, bow blouse with pleated skirt and cardigan. Light (31,045 to 44,857 triangles), new textures, following every figure and movement, each with its shoes. Engineering checks passed, art review open. The right to sell them is open.
- R9 high heels repaired on 2026-12-29 after a question of the owner: heel bone on a flatter seat, turn about the real ankle axis, bent arch, Achilles tendon, round heel counters. Art review open.
- R9 shoes: ten own designs from skate shoes to high heels, with four free colours, held by foot, toes and lower leg. In heels the foot stands on the ball in every pose, and walk and run are solved for the height. Ordered and engineering checks passed on 2026-12-29, art review open.
- R9 face added to the repository in 01_Face_R9 on 2026-12-25.

## R4 status
| Step | State |
|---|---|
| R4.1 Anatomical regions, tissue data, first muscle and fat shapes (shoulder, upper arm, thigh, belly, buttocks) | Approved by the owner on 2026-12-25 |
| R4.2 Muscle distribution and static muscle shapes for the rest of the body, with fine definition as a detail map | Approved by the owner on 2026-12-25 |
| R4.3 Fat distribution for the rest of the body, heavier figures | Approved by the owner on 2026-12-25 |
| R4.4 Coupling of muscle, fat and proportions | Approved by the owner on 2026-12-25 |
| R4.5 Combined correctives | Approved by the owner on 2026-12-26 |
| R4.5b Breasts follow body fat, own size slider | Approved by the owner on 2026-12-26 |
| R4.6, R4.7 Male body and male parameters | On hold by the owner's order of 2026-12-25, no reference yet |
| R4.8 Full validation | Female half passed on 2026-12-25. Male half waits for the male body |
| R9 face joined with the body | Approved by the owner on 2026-12-26 as H1, head size 0.95. Nothing was replaced |
| Face and neck follow body fat | Approved by the owner on 2026-12-26 as H2 |
| Model figure | Approved by the owner on 2026-12-26 as M1. New characters start with it |
| Neck repair as default body | Done on 2026-12-26 in all systems |
| Chest repair as default body | Done on 2026-12-25 in all systems |
| R9 face colours | Replaced by own maps in the character file on 2026-12-28 (R7). The hair colours too since 2026-12-30 (R8) |
| Tissue sliders in the web editor | JavaScript layer ready, including the fine lines, not connected |
| Skeleton (R5), body: joints, weights, corrective shapes, poses, walk, handles | Approved by the owner on 2026-12-26 |
| Moving face (R5, second part): jaw, eyelids, gaze, expressions, speech | Approved by the owner on 2026-12-28 |
| Speech from a recording, face capture | Not started. The movements have the names such tools use |
| Skeleton (R5), animations from other sources | Not started. Name tables are ready |
| Export to a game engine (part of R10) | Experiment: GLB with skeleton, corrective shapes, walk and 55 face shapes plays in Godot 4.4.1 |
| Fuller bust, soft tissue in motion, touch, muscles at work, run, jump, turn, sportswear (R6) | Built and tested on 2026-12-27, fourth version of the chest after three reviews by the owner. Approved by the owner on 2026-12-28 |
| Soft tissue in a game engine (part of R10) | Experiment: finished movements as 20 shapes play in Godot 4.4.1. No live physics in an engine |
| Live pressing, squeezing, pinching, a hand that takes hold, pale and red skin, ripples (R6) | Built and tested on 2026-12-28, waiting for the owner's art review |
| Elastic flesh on the rest of the body and the cheeks (R6) | Built and tested on 2026-12-28, waiting for the owner's art review |
| Live touch in a game engine (part of R10) | Not started |
| Skin sliding over muscle (R6) | Skin goes along with a finger and slides back. Sliding over a working muscle is not started |
| Skin, eyes, makeup, nails, ready looks (R7) | Built and tested on 2026-12-28, waiting for the owner's art review |
| Scars, tattoos, freckles below the neck, new mouth colours (R7) | Not started |
| Baked pictures for engines (R7, R10) | Experiment, opened in Godot 4.4.1. A repeating detail map for the body exists, not connected in the GLB |
| Nine outfits that fit every figure, cloth simulation, soft and hard armor (R9) | Built and tested on 2026-12-29, waiting for the owner's art review |
| Shoes, flat and with heels (R9) | Built and tested on 2026-12-29, waiting for the owner's art review |
| Stockings and tights (R9) | Built and tested on 2026-12-29, waiting for the owner's art review |
| Clothes that press into the body (R6, R9) | The band of stockings does. The outfits do not yet |
| Own designs, sewing patterns, free combination of pieces (R9) | Not started. Single pieces can be taken off, the coat goes over two other outfits |
| Export of an outfit for a game engine (part of R10) | Experiment: skinned mesh with textures, finished cloth movement as shapes, paint and values for live cloth |

## Phase sequence after explicit R9 approval
1. Head/body integration: adapt the approved new head to the existing body, not the other way around. Measure actual neck cross-sections, plan interface with a short dedicated connector where needed; preserve facial identity, body geometry/UVs/parameters and both source masters. Map boundary semantically, maintain continuous surface/normals/skin, avoid shelves at the nape or lateral protrusions, and test shape combinations including height, shoulder width, neck length/circumference and torso proportions. Refit individual eyes, brows, lashes and oral components as required. No blind index reuse. Validate against default and stress states. Stop for art acceptance.
2. Unified editor and evaluator: Blender remains asset factory and reference evaluator; Human Studio Core is versioned schema/param engine; standalone real-time editor consumes it. Preserve existing Body Lab and Material Lab, expose face/head system through modular UI and separate evaluation layers. Bake/serialize geometry and morph data with explicit evaluation order, correctives, constraints, component follow and legal ranges. Port only after comparing native Blender fixtures. Undo/redo, searchable sliders, visual presets, deterministic randomization, import/export configurations. Avoid embedding the entire product in one Blend script.
3. Face diversity and fine controls: after base quality gate, expand identities across a broad variety of adult facial appearances. Independent facial shape and placement, not ethnic stereotypes or cosmetically identical faces. Parameter names, legal ranges, dependencies, measurements where possible, semantic landmarks and correctives. Keep identity, fine traits, free sculpt and expression layers separate. Only add verified effective controls; preserve eye/oral closure, skull and neck. Test combinations and styles, not only endpoints.
4. Skeleton and skinning: art-approved static masters first; define one reference rig/skeleton schema, anatomical landmarks, robust automated weight transfer with actual deformation review. Pose corrections, shoulders, elbows, hips/knees, hands/feet, head-neck. Rig adapts to body morph and measurements. Validate in Blender and target engine. Body and face exist since 2026-12-26 in 11_Rig_R5.
5. Face expressions and animation: separate identity from expression and pose. Adaptive eye blink/gaze, lips/jaw/teeth/tongue and speech, expressive shape set, correctives and facial rig. Eyelids/eye rotations/occlusion must be tested across identities. Validate neutral reset and animation retargeting. Add idle/walk etc. only after rig gate.
6. Modular hair and wardrobe: hair scalp attachments, groom/card/mesh assets, eyebrows/eyelashes, hair and beard variants for future adult male family, independent colors and material; support LODs and optional physics. Garment panels, seams, authored clothing assets and collision-aware fitting across morphs and poses. No existing static training suit may be called a wardrobe fitting engine. Check actual fit, seams and penetration. Respect asset licenses; use original art.
7. Muscle/soft-tissue and cloth physics: build from existing tissue semantics and parameter fields. Independent layers: Static Morph, Skeletal Deformation, Pose Corrective, Muscle Deformation, Soft Tissue Simulation, Skin Deformation, Clothing Interaction. Static fat, muscle and tissue maps are artist parameters; no claim of medical biomechanics. Evaluate low-resolution physics proxy, attachments, XPBD constraints, volume, damping, collisions and mapping to render mesh; reserve FEM/musculoskeletal/surrogate interfaces. Do not simulate on dense render mesh; avoid applying static gravity sag twice. Expand after rig/clothing gates.
8. Game-engine pipeline: LOD, mesh/morph/skin/bone/material/performance validation and assets for Godot/other engines. Distinguish baked character export from live customizable runtime; glTF morph deltas/weights do not reproduce Blender custom drivers, constraints, nonlinear correctives or component graph. First verify one static character, then rigged character, then runtime morph editing. Test actual engine import and deformation; maintain versioned preset schema.
9. Broader character families and production: male and additional adult families, original licensed assets, robust presets and QA, build/deployment, documentation and performance. Keep consistent APIs without forcing identical topology when art suffers.

Each stage requires user art review and engineering evidence. Do not execute future tasks before requested. No paid core dependencies. Track code, models, morphs, textures, pretrained weights/AI sources and licenses individually. No public commercial distribution until clearance.
