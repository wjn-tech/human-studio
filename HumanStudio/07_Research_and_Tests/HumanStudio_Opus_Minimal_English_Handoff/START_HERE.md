# Human Studio: face system handoff to Opus

This is a compact research handoff, not a complete game or a production-approved character asset. It includes actual reference geometry, art targets, observed face patches for four identities, previous solver code and evidence, a native MakeHuman Blender research asset, compact ICT mesh snapshots, and the frozen body/neck contract. All text is English.

Read in this order:
1. docs/OPUS_TASK.md - the desired outcome, acceptance criteria and next experiment.
2. docs/ART_TARGETS.md - desired reference faces and how to interpret them.
3. docs/TECHNICAL_STATUS.md - actual accomplishments, bottlenecks, and failures.
4. evidence/ - look at the actual rendered comparisons before coding.
5. docs/REPRODUCTION.md - exact asset versions and local rerun paths.
6. docs/LICENSING_AND_ARCHIVES.md - source rights and preserved full archives.

## Main bottleneck

The body engine is substantially built. The face problem is not a lack of sliders or an optimizer. It is inadequate or poorly controlled facial shape spaces, poor anatomical/semantic correspondence, and failure to achieve the requested semi-realistic game-character aesthetic. Previous face experiments failed visual review or remain unapproved.

Start from a high-quality, legally usable native parametric head with sound topology and anatomy. Reconstruct targets using its existing shape space. Do not force arbitrary scan topology into a deformable mother mesh; do not optimize individual target vertices. But MakeHuman's default and tested faces look generic and unattractive. Mature CC0 sliders do not establish a satisfactory art ceiling. ICT's 100 PCA modes and component topology also do not automatically constitute an attractive or independently controllable game face.

## Included files

- reference/Gold_Target_Exact_Geometry.glb: actual reconstructed target. Original positions and triangle indices byte-identical; only texture images, materials, normals and UVs are omitted for transport. Original full textured GLB preserved separately.
- reference/01_Gold_Restored_White.jpg: primary desired aesthetic. Three further restored image references show the intended identity range; all game-derived, internal research use only.
- reference/*_Observed_Skin_Patch.obj: four source-visible skin samples, no invented surfaces; partial observations, NOT complete usable heads.
- models/R3I_MH_Native_ReverseFit_RESEARCH.blend: previous native MakeHuman research asset with original topology/UV and selected original morphs; its fitted review failed art.
- out/: exact solver inputs, MakeHuman native basis, both coefficient vectors and fitting results, ICT original topology/default/fit snapshots, and QA. ICT full basis omitted for size and regenerated from pinned public source.
- body_interface/: frozen neutral geometries, metadata and neck contract, not production body runtime.

No file here authorizes replacing the established body or shipping a game-derived likeness.
