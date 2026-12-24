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
