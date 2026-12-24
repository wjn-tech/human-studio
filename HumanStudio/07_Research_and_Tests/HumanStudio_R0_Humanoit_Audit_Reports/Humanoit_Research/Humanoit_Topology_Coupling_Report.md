# Humanoit General audit of the Takubo complex

## R0 Conclusions and concoction maps

Any glTF Grid can be used as a normal rendering object, but cannot directly replace the original Humanoit Editor Role，native runtime The source code is empirical.：

- src/head/index.js:85–86：body anchor 54412×3 Fixed check；src/head/archive.js:3–4：HEAD 24049、JOINTS 870、TEETH 4246、EYE 770、LASH 2144。
- private Student runtime And depend on it. model.json、calibration.bin With multiple fixed roles, old Epic pack It’s fixed. DNA、UV、Original role and structure. No forgery. private manifest。
- src/character/export-surface.js Assuming each triangle is on the same four-sided side.。HS Mixed the four sides./Triangular Grid cannot force the interface；R0 Independence static exportGeometry Supporting its own rendering triangle/UV split，No change. canonical。
- Original native solveFace Yeah. HS vertex count actually reported Invalid head points；native validateRig Reject custom engine；browser createStage Back Local character data unavailable。
- Module boundary evidence：morph、normals/topology/expand、exportGeometry、createSculpt、lidSurface、applySkin4/reduceGameRig、Original hair/cloth Some functions do run on their own data。

```mermaid
flowchart LR
 A[HS Art Master / Canonical Body + Head] --> B[HS independent asset adapter]
 B --> C[Own vertex IDs / UV / semantic regions / parameters]
 C --> D[Sparse morph + RBF + local solver]
 C --> E[Own skeleton, skin, face/eye/oral, neck mapping]
 D --> F[Render triangle, UV seam mapping]
 E --> F
 F --> G[WebGL editor + surface GLB export]
 C --> H[Hair roots / garment anchors / physical proxy]
 H --> G
 I[Private student and calibration packs] --> J[Humanoit native character loader]
 K[MetaHuman DNA + fixed 54412/24049/870] --> J
 J --> L[Native full editor / fixed face, rig, UV]
 K -. excluded as core under HS policy .-> A
```

Below is a list of evidence of the integration of core and tool modules with source code。
# Humanoit Human body/Head core extension co-audit

Version: Public Git commit 7c9c8984a696cb7cc65d9bc0a5bf421b79cc6da4，package 1.2.0。Actual source code and independent synthesis unit tests; missing human assets are not acquired. Source code exists. ≠ It’s been accepted by art. ≠ Can directly run on Human Studio (HS)。

## 1. Key findings

Humanoit It’s not the original body.“Enter any grid, automatically complete the human body”. Complete human parameters, composition, face form, bones and skin skins depend on Epic/MetaHuman Indexes and training results of counterpart assets. HS adapter，Not the general. HS Synthesis Epic Mesh。

- src/head/index.js:85–86 Check your body. welded body anchor Length is 54,412×3；src/head/archive.js:3–4 Fixed HEAD=24,049、JOINTS=870、TEETH=4,246、EYE=770、LASH=2,144。22 A local face area with fixed vertex and PCA Okay.。
- src/character/browser.js By manifest revision/hash Access data；src/character/session.js:4–18 The quarantine session needs model.json/calibration.bin/layout.bin/lining.bin and body/face/skinning/pose/detail Five sets. student layer；Can not get message: %s %s OBJ Auto Generate。
- src/character/direct.js:1–52 Private direct company component body/face/fitting.v8、skinning.f32、pose.f32、surface/layout Wait. Direct mode has a scenario for a larger layout, including closure. genus-zero quad Surface branch。src/character/isolated.js:9 Authentication 30 Outline、headCount、raw names、student Tie and joint structure。student It’s low-string linear prediction code and calibration, not a model for increased auto-learning.。
- src/head/coupling.js:5,68 Force 27 shared joints，Front 24,049 Head to head, next to the top. index≥HEAD To connect borders；src/head/weld.js:33、src/head/projection.js:6 Use a fixed alternative.4 A projection anchor（9958、15954、2949、2970）。HS The independent headline boundary cannot be replaced directly.。
- src/rig/combined.js:55 Adopt 27 shared / 843 unique facial joints；342 body + 870 face - 27 shared =1185 joints；src/posing/skin.js:8,31 Weight projection header field requirement 54,412 vertices /342 bones/243,038 entries/16 coeffs，and use 15 globals。Not general autobone.。
- src/conform/topology.js:27,53 Templates and UV Corresponding；src/conform/face.js:25、src/conform/fit.js:137 Combining geometry references to original templates；src/precision/solve/step.js:19 folded Default Native 24,049. Enter HS For reference purposes, this does not amount to a reservation HS canonical。

## 2. Figure: Primary data coupling and recommended adaptation paths

```mermaid
flowchart TD
  MAN["character manifest/archive"] --> SURF["Epic body 54412 welded vertices / quad / tri / UV layout"]
  MAN --> STUDENT["body face skinning pose detail / learned or sparse layers"]
  SURF --> TAPES["fixed tape anchors / 30 measures"]
  SURF --> MASK["Native mask / mirror / semantic IDs"]
  SURF --> FACE["prefix 24049 head / 22 PCA patches"]
  STUDENT --> MORPH["body shape / rig / skin"]
  TAPES --> MORPH
  MASK --> MORPH
  FACE --> RBF["Face landmark / sculpt / presets"]
  MASK --> RBF
  FACE --> EYES["Eye lid jaw teeth native slices"]
  FACE --> RIG["facial rig 870 joints"]
  MORPH --> RIG
  RIG --> WELD["27 shared joints / head weld"]
  RIG --> POSE["FK IK retarget corrections"]
  MORPH --> POSE
  POSE --> DYN["Soft tissue / contact / support"]
  MASK --> DYN
  HS["Independent HS body head UV morph neck"] --> ADAPTER["Own topology semantic joints mappings"]
  ADAPTER --> GENERIC["Extract sparse morph / section / RBF / IK / XPBD kernels"]
  GENERIC --> HSOUT["Preserved HS canonical and art"]
```

## 3. Specific coupling and de-listing options

| Concord | Code evidence | No change. HS Grid Handling |
|---|---|---|
| vertex number and index | head/archive; head/index; posing/skin header | Hold on. HS Each of them. vertex order/hash，Shift, weight, semantic reconstruction |
| Face connectivity and trigonometricization | character/surface.js:3,15,46；layout/quad diagonals；sampling | Self-drive and semi-neighborship, with originals; no transplants Epic triangle indices |
| UV/layout | character/surface.js of baseIndex、Exhibition UV Welding Source、layout tiles；conform/topology | Preserve HS UV；Reconstruction render row→canonical map，Independent processing of materials seam |
| Body syntax | epic/archive masks, sculpt/contour/torso, tapes | HS Region Map/Landmarks/measurements Authority; establishing conversion interfaces |
| Face semantics | head/landmarks.js Fixed ID、mirror；head/sculpt PCA；precision offsets | Rebuild Signpoints/Continuous Mask；RBF Algorithms can be reused；PCA、Data production for eye-to-eye purposes |
| Bones and morbid. | rig/combined；head/rig；posing/skin | Build yourself HS Bones name, local axes, joint reference, re-port FK/IK/LBS、Export step |
| Morph/Calibration | epic/shape；character/student；head/identity | Existing HS Complete Maintaining Parameter Systems，native Numericals cannot be reused directly |
| MetaHuman/Epic | character/session, direct, isolated；archives；face-fit-model digest | Do Not Include native Documentation; authorizing additional trials; extracting detached source codes |
| Scale and Coordinates | epic cm→m、Y-up; head/ocular mm y baseline1600 | HS Z-up/-Y front，Centralized authentication units and axle conversion without copying raw height and eye constant |
| Head-to-head. | head/coupling/weld/projection；prefix、shared joints | HS Individual neck interface; not available native welded range Alternative |
| physics | epic/tissue、soft-body；dynamics/engine | HS Self-represented, tied up./semantics;repeated solver；Avoid double gravity calculations |

## 4. Re-use category (technical judgement, non-commercial licence conclusion)）

- Prefer Extract：src/character/morph.js Slight Morph；src/epic/tapes.js/sampling.js Cross-section sampling core；src/epic/solve.js Constraints Cholesky；src/head/precision.js Wendland RBF；src/rig/game.js There’s a skeletal downgrade.；src/rig/reduce.js Weight optimization kernel；src/posing/contact-pose.js Posture Map of Contacts；src/epic/tissue.js Quadrilateral stable Neo-Hookean XPBD。
- Rebuild data and fit: facial sculpture/Smooth, identity management, expression channels/PSD、Programic Toothbar/Bite, bite, bite. IK/Movement Migration, Soft Organization proxy、Contact pressure. These codes are shared. native region、Skeleton、layout Or coordinates.。
- It has to be produced on its own.：HS canonical Head/Body, logo, semantics and identity/Emoticons, skeletons, skin skins, eye-skin and new neck suture mapping, tissue materials and physical proxy data, training weights dependent on original assets。
- Not fit: utilization native conform Confirmed HS Artistic asset synthesis Epic canonical；Do not repeat hm08 The art of the failed route.。

## 5. Recommendations HS Fitting protocol (design, not impersonated completed)）

Mesh：canonical hash，rest positions[N,3] Rice, run trigonometric, keep raw quad connectivity/loop UV，render vertex→canonical index。
Region：HS Continuous regional weights、landmark barycentric Description、symmetry map、Local frame；Tie up the puffs. hash。
Parameter：HS Parameter ID、Units、soft/hard/conditional range、Measuring feedback and reclassification; no exposure Epic raw Synchronising folder。
Face：HS landmark Maps, eye locks, neck. pin；RBF Use HS Unit, recheck eyeball after modification。
Rig：joint names/parents/bind transforms/weights CSR，Map Export profile；No, I’m not. skeleton Assets cannot be declared relocated。
Neck：HS neck mapping Authority, bilateral mapping, cutting lines./Altitude of method, recalculation of body parameters。
Physics：Independence proxy tets、attachment、artist material params、surface weights；Static settled rest Separate from dynamic increments。

## 6. Actual tests

Independence checkout Install Node Run after relying 10 A test file.45 Item：44 pass、1 fail。Failed in tests/survey/surface.test.mjs Import ENOENT /home/agent/Humanoit（native Epic Data-dependent) is not a geometrical assertion that it is a failure. core_algorithm_tests.log：

```sh
node --test --test-concurrency=1 tests/character-runtime/arrays.test.mjs tests/character-runtime/student.test.mjs tests/character-runtime/mesh.test.mjs tests/character-runtime/topology.test.mjs tests/dynamics/probe-volume.test.mjs tests/rig/game.test.mjs tests/posing/contact-pose.test.mjs tests/character-runtime/centered.test.mjs tests/survey/surface.test.mjs tests/head/precision-layer.test.mjs
```

Actual adoption packed mesh/typed arrays、student Forecasting, local precision transformation handles（Synth native-size fixture）、Mixamo/Godot/UE5 There are bones in the frame downscaling (synthetic bone naming input), attitude point transfer and probe volume conservation。It can’t be expanded to mean HS Entity high-quality face, body, skeleton or complete soft tissue simulation passed。15 Module source anchors, algorithms, data, dependence, maturity and test coverage are also available Core_Module_Inventory.json。

### Additional testing (independent execution)）

- node --test --test-concurrency=1 tests/head/dentition.test.mjs：15/15 PASS，This is more reusable evidence, but it does not mean that the body is not able to use it. HS Real mouthless. core_dentition_tests.log。
- node tools_test/tissue-synthetic.mjs（Run from the research directory）：1/1 PASS。Initial volume of single quintex 1.0，Compression to 0.6，30 Step and volume projection recovery 1.0 and minJ=1.0。Prove it. kernel - No, I’m not. native You can run human data, with a minimum mathematical test. core_tissue_synthetic.log。
- Total：59 PASS、1 native-data import FAIL，Other 1 Self-building Quadradecahedron claims PASS（60 pass, 1 fail）；Independence POC The results of the operation of human assets are reported separately.。


---

# Tool side independent contracting audit

# Humanoit R0：hair, clothing, materials, export and editing

Audit based on open warehouse commit `7c9c8984a696cb7cc65d9bc0a5bf421b79cc6da4`（package 1.2.0），Unchanged Human Studio The source document and the function, and the operational evidence, are detailed. Tools_Module_Inventory.json。

## Re-use Border

|Module|Reusable portion on its own|Key asset coupling|Integration recommendations|
|---|---|---|---|
|Hair.|Numerical curves, brushes, locks, shears, curls, game hairs/Alembic encoding;light dynamic previews|24,049 Top-point area, fixed height/Head, ear, agent.、16642 fallback、Dynamic follower of 4 A fixed vertex|Preserve HS；Create scalp/Ears/neck area, local coordinates of head, focus/Triangular anchoring and independent permit policy|
|Cut|Two-dimensional units./Conic, boundary sampling, triangulation, parameters and GUI Interactive|I’m sorry. 4 The neck./High waist special measures, arm semantic areas, fixed vertical cross-sections and neck_01|Will HS The size of the field is measured and the semantic region bridge is connected and the default cut position is calibrated|
|Suture|Independent tailoring, co-sampling, welding particles, retention UV Sew|It’s mainly a tailor-made index, not dependent on humans.|Prefer to end proof base stitches, complex wrinkles and tack Returning alone|
|The fabric.|Universal Triangle BVH、Light Preview, Native Simulation Request Format|Collision and collision collage coordinates system; original platform dependent and authorized|Self-crash agent, follow-up check complete original. solver；Preview does not equal quality cloth bake|
|Material|Microsurface, Paste assembly、SSS Algorithms, baking.|Fixed vertex .skin Optical Properties、Epic UV/Materials slot/Regional/LOD|Preserve P2.3M，Regenerated HS region/optics/UV Relevant data|
|Export|Three GLTF/OBJ、Universal mesh compaction The basis for weighting and weighting|stage.figure With Default rig、MetaHuman ARKit poses、baseIndex ..and the material structure.|HS Data Model → Universal exporter；Don’t fake compatibility. ARKit|
|UI|DOM/CSS Shell and specific widget|Project v3 engine Only epic/momentum，Default parameters, skeletal names, items schema|Mixed C，First, check your independence. HS backend+real time frontend; complete editor is not just replaced GLB Available|
|MCP/AI|Local bridge, command validation, authorization and progress|Default Engine enum / Command ID；Optional Remote API And special AI Model|Port local permission protocol, add HS Independence schema；Long-distance payments API No access to the free core.|

```mermaid
flowchart LR
  HS[HS Freezing Body/Head/UV] --> A[Independent asset matching interface]
  HS --> M[HS P2.3M Materials and measurements/Parameter]
  A --> S[Skin./Ears/Cervical and Triangular]
  A --> C[Low Resolution Collision Agent]
  M --> P[Real size and area fields]
  S --> H[Native hair guide/brush/follower]
  P --> D[The two-dimensional tailor and the stitches.]
  D --> W[Independent stitches/Welding/The fabric.]
  C --> H
  C --> W
  A --> X[Independence GLB/OBJ export]
  M --> UI[New HS Editor Status/Parameter schema]
  H --> UI
  W --> UI
  UI --> MCP[Local Authorization MCP]
  E[Private Epic Data/Fixed Index/Original engine assets] -. No integration .-> UI
```

## Accompanying contracts for necessary assets
1. In rice.。Blender Z-up/-Y front → Humanoit Y-up/+Z front：`(x,y,z)→(x,z,-y)`（Keep right-hand coordinates;top point ID No change, only a triangulated copy is exported. Blender Use reverse transformation; Hashi validates retained assets。
2. HS Body/Head canonical Each has a stand-alone version and a Hash triangle. ID、Weight of gravity、UV、Annex ID To archive with version, do not create default Epic Index control table。Hair root、cloth anchor Assets should be quoted ID+Triangular Index+Focus Coordinates+Local direction. follower 4 A hard-coding index must be used HS landmark Semantic Replace。
3. Real Measurement Output cm，HS Unit visible label. waistHeight Provides real HS A side of the waist; not to be used in silence stature*0.00615 Hypothetically high-level shoulder measurements./Arm./Humpty/The neck and the colliding synonyms are passed by independence. adapter fields;still fixed X/Y For threshold read local scale/Signpoint Definition。
4. Material semantics：HS - Yes, I do. skin、The area of the eye, the lips, the toothbrush, etc. HS Load Default `.skin`（n*2 bytes Accurate length dependent) or default geometry-related normal/displacement。UV Don’t move.。
5. UI/MCP Increase visibility of project status `human_studio` Engine Type and Parameters registry/version/conditional range、Annex manifest、models Hash and permissions;receiving remote upload default close。
6. Raw hair. recipe/The identity, authorization and source of the clothing author manifest。Original Code `researchHair` Yeah. strand-only Custom hair may be generated by default “research only” TERMS；Independent, verifiable original data should establish clear source classification and independent export norms, and should not directly remove information restricted by third parties or MIT Instead of actual asset licence。

## Run Evidence
- 18 Group upstream test files、52 Items：48 Pass，4 Importing failed（pattern-gathers、pattern-spacing、pattern-tacks、clothing/export）。Failures from `src/epic/tables.js:39 → services/epic-data.mjs` Private Directory ENOENT，Not the algorithm has been validated. See more about `logs/tools_modules_selected_tests.log`。It means even low-coup algorithms cut off static. import Cascade Dependence。
- Test7 Native algorithm independence POC：Actual HS UV refined New head. Blender 4.3.2 Export Triangular Copy（19,740 Top Point，38,882 Triangular side) Original synthetic locks，Unmodified native `authorHair/projector/fitShape/commitShape/children/scalpField/simulate` Generate 480 guides、20,000 followers；480/480 roots Maximum distance to actual grid 0.000118 mm，Original fallback ID16642 Hit. 0；Kwang 8%/Long 30 mm Adjust root position drift 0，Maximum point of guide 30.892 mm；160×96 scalp field，13,814 Non-zero，120 Step dynamics are limited. Source coordinates/Triangulation Hash. Scripts./See data. `tools_test`；Basic chain verification for hair editing in the original head only, not complete binding, real time UI or the valid finished product export authentication。
- Light cloth sheet Gravity, release, capture, dynamic collision body synthetic Test passed, normal stitches shared and maintained. UV of synthetic Test passed. Native. NeDO/Warp bake Not run-through validation yet.。
- material-layout and screen-diffusion Only mocked Process tests passed, not actual GPU skin Rendering. Hair. GLB/Alembic synthetic Package passed。MCP Local handshake, permissions、schema、busy Status、discovery and progress Passed, does not mean HS UI Accessed。

## Route judgement
The most useful value is hair core, 2D tailoring.+Sutures, general collisions and local MCP。The workload of purely universal algorithms can be significantly reduced, but editor The table below shows the number of items that are subject to verification.（A），Medium-term transition mix（C）；Not recommended for immediate replacement. editor（B）。Non-commercial SAFE-Hair Weights、USC HairSalon default assets with unknown content or source; original MIT The source code must still respect dependence. Apache2 Independent declaration。

- Test8 Original cut-off. POC：Actual HS P23 own body.npz 43,642 Top Point/86,988 triangles;old HS measurement engine The waist is clear.48.5987 cm、Up your waist.1.150m，Height 169.9937 cm。No original changes createPattern/meshPattern/weld/bodyColliders/updateAnchors，The skirt.2 Snippets 736 Top Point/1332 Triangle/36 Sew it right./26 anchors；- Your blouse.2 Snippets 547 Top Point/959 Triangle/32 Sew it right./12 anchors，All coordinates are limited and indexed.≤75mm No top point for sampling>0.1mm Into, minimum external gap 4mm，The skirt.65 vertex hyper-search range; anchors smooth with rigidity≤0.000042mm，The original coordinates and index of Hashi remain unchanged. No full triangle collisions, self-floating clothing, seam dynamics and professional fabric resolution have been verified and no arm area has been mapped masks，The original fixed cross-section threshold is still relied on. See evidence `tools_test/HS_Pattern_Native_POC.json`。
