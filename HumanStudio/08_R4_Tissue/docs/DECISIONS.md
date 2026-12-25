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
| 19 | The chest spike can be repaired with a switch that is off by default. The same method was rejected at the ankle, the armpit and the spine. | Changing the approved default body is the owner's decision. In the other places it looked worse. | Owner decides |
| 20 | The view for the lines uses the object's own material slots and removes them afterwards. | Project materials must stay as they are. | Yes |
