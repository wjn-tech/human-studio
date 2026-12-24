# Technical decisions, R4.1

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
