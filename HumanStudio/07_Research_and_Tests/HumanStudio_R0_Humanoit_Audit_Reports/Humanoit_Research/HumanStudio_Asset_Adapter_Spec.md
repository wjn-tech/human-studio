# HS Autonomy of human assets（R0 Draft, no freeze）

## 1. Single True Source for Data Layers

- Body Art Master、Body Canonical、Head Art Master V2、Head Canonical V2 It’s all independent assets. body 43642 vertices、54627 polygons、86988 triangles；head 19740 vertices、19710 polygons、38882 triangles。Original UV、The original head is intentionally open to eye, lip, nostrils and neck interfaces, and the rendering of a lid is prohibited as an official eye.。
- Force inclusion of asset files schema_version、asset_id、canonical_version、units=m、axes、topology_sha256、vertex_index_hash、uv_hash、license_registry_revision、semantics_version。canonical Data positions (Float32 V×3)、face_counts/face_indices、corner_uv；source Not runtime overwrite。
- Rendering the spinach layer allows triangulation, algorithmic computation、UV Slitting and texture compression, but must be stored render_vertex_to_canonical_id，and triangle_to_canonical_face_id。The original four sides are not exported. GLB . Modified by canonical rest+Parameter resuscitation。GLB of __HS_CANONICAL_ID It’s done. Blender Round trip。
- Right-hand coordinates made of rice：Blender (X,Y,Z), Z-up/front−Y To Humanoit / Three (X,Z,−Y), Y-up/front+Z，det=+1；triangle winding No flipping。Blender UV V-up → glTF runtime V-down，Clear when exporting V=1−V。Actual Blender Redirect UV Maximum absolute error 2.98e−8，Coordinate Error 0。Not the same. canonical Duplicate Edit。

## 2. Parameters service

- Continue HS Body_Parameter_Registry_v02.json 92 IDs、Constraints, interlocking conditions, definition of physical dimensions, anatomy update and measurement feedback; input as known parameters ID:value JSON，Default All 0；Reject unknown ID、Non-value, over hard/conditional range。
- R0 of sampled sparse CSR：starts[V+1] Uint32、channels[K] Uint16、vectors[K×3] Float32、knobs[P] Float32。Call original morph()，Autogen engine provides positive and negative endpoints/Required intermediate form and combination correction。Test3 Three existing parameters stand alone±.5 Peer 6/6 Precision≤0.002 mm；The error of this mid-point and combination test is about 0.000133mm，Not all of them.92 The parameters are linear. Production is preferred. HS Engine authoritative evaluate，A thin preview of the front-end receiving and inspection error。
- Actual size mode by HS measure+solve Decision；Humanoit The solver can choose to transplant his linear algebra and the proposed binding policy, and not to follow Epic tape ID or range of parameters。
- Status Submission Version：ParameterState→anatomy snapshot/measurement→body mesh→neck interface→head/attachments→pose/cloth/hair proxy。Hold on. deterministic、undo、reset、validation；Modified when fully running canonical topology。

## 3. Face fit.

- FaceLandmark: semantic_id、canonical_vertex/barycentric triangle anchor、local basis (X/Y/Z)、rest, mirror_pair、pin_mask、Safety range、controls_id。FacePatch: vertex cluster and weight, thin or PCA Data, local rigidity/Form Limit、protected rims、Version。
- Rebuild the base of the independent face, using the original version createSculpt Math and gizmo；R0 Nose point./Mouth corner./The cheeks are at 3:00. POC，But not the original. head archive / 24049 point / 22 patch PCA / 870 joints。You have your own identity, your emotions./Emoticons data must be recreated. Import is forbidden. restricted DNA。
- Eye: Left and right, independent position/Centre/Radius/Axes, surfaces or ellipses, upper/The lower and the lower eye curve and barycentrics、Thinness, tearpoint parameters. lidSurface . The curve sample is in R0 Success; real independence eyeball、Blinking, eyeballs, wear-modulation constraints and optical parameters are: Batch3 - No, no, no. POC globe ♪ When the final eyeball ♪。
- Oral: Top and lower lip edges, internal mouth and contact, lower jaws pivot/Joint reference, toothbrush./Teeth local parameters, tongues/soft tungsten;programming dentition Function is reusable, but the actual new head mouth is not accepted。
- Neck Interface: Head 170、Body 294 boundaries;synthalms, continuous mapping of method and curve, different sampling numbers、body morph Synchronized update, head-column homogeneity (to be specified by the user ’ s authorized range), no scaling/Reshaping the core face. The two files are now independent and must be recombined with a high-profile seams test。

## 4. Extension of bones, skinners, attitude and physics

- RigSkeleton: joint_id, name, parent_id, rest_local/world_matrix, axis, anatomical_anchor, rotation_limit, skin influences CSR, inverse_bind, slot semantics; bind A/T pose explicit. User-approved autonomous skeleton and weight not completed；R0 57→52 Godot The temporary skeleton only proves the downgraded stairwell. LBS Algorithms fit.。
- Production Phase-building shoulder/Elbow/Humpty/Knees./Angs./Finger real joints, attitude correction and plug-in weights. Run at least 4 influences per vertex，Saves multiple weight accurate data, and game output decreases by engine. Force binding is forbidden. MetaHuman Bones Index。
- Hair: Legal Origin groom recipes、guide roots triangle_id+barycentric、rest curve、followers、topology version、source license; Every one of them. canonical Transform, base skin./Ears/Eyebrows/Cervical byline HS Create. Reservations source provenance、research-only Export alerts are subject to review; they cannot be simply deleted notice。
- Clothing: AutoPile 2D m、Border stitch IDs、seam pairs、panels material, attach pins barycentric、Human measurements/section semantic、collision proxy、Suture。2D meshPattern/anchor/weld There are already a live, dynamic simulations to be validated by the auditable local freescan solver。
- SoftTissue: Low-resolution quadrilateral grid, bone frame weight, skin mapping, impact objects and art parameters (non-medical values)）。XPBD stable Neo-Hookean Portable kernel. No change at this stage. S23 Organize the field, not static master. Validation of stability, local size, frame rate and dynamic fine arts after creating volume agents。
- Material: Use P2.3M Main material regulation, new head UV And the body. UV Maintain; unanimously semantic slots and units, original shaders Only post-audit transplants. provisional Geometry still needs to be perfected. UV And the material. Don’t put the outside. Epic skin optics/texture It’s a direct human body.。

## 5. API/Front end and asset security

- Blender/Python authoritative service（On-line, read-write a copy of the stand-alone project）；Web UI Read-only canonical packet，Modify SceneState Copy version, not written to master。Frontend Web Worker Cacheable CSR Morph、surface normals、BVH；body eval/measurement error We’ll add a preview after the receipt and inspection.。MCP Reusable Project Level permission challenge、Operation schema，But by default read-only，Write Items/Networking services are separately authorized, entered JSON Authentication。
- AssetRegistry: asset_id, hash, origin, type, license, commercial_modify, commercial_distribution, attribution, training_provenance, scope, status. A/B We can’t go in until we’re passed. build whitelist；C/D Must prevent the introduction of running。MIT Original code != Private Student/Epic/SAFE-Hair Weights/Specific fine arts documents. Taxes./Legal clearance is not technical. POC Alternative。
- Test Conditions：source hash / vertex counts / topology / UV exact；Each parameter 5 Status, Group/Reset, closed eyes, bone posture./Contact, clothing/Hair anchors change shape.、GLB Export report and return asset.。R0 It’s only independent now. test directories Implementation。
