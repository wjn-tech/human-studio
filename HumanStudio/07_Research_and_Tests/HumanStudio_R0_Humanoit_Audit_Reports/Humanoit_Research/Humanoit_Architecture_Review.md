# Human Studio R0｜Humanoit Audit of actual source code and integrated feasibility

**Conclusion: Recommended programme C（Blender Professional backend + (in stand-alone real-time frontend) by programme A . Do not recommend that we simply re-use the original Humanoit Replace Editor Role with Human Studio。** The two project objectives are re-integrated, with the original version having a considerable amount of practical algorithms; the card points are role data, caps and skeleton specifications。R0 Completed 9 Entries, of which 6 Item in separate module/Static fit range passed.，3 Partially adopted; not equal to complete production stage humans, automatic bones, fabric and primary editor operating directly commercial。

## 0. Baseline and evidence

- Open Source：[azakhary/humanoit](https://github.com/azakhary/humanoit/tree/7c9c8984a696cb7cc65d9bc0a5bf421b79cc6da4)，1.2.0，commit 7c9c8984a696cb7cc65d9bc0a5bf421b79cc6da4。Full Open File Tree 2,370 A tracking file has been cloned; no tracking files have been changed. Path, byte and SHA256 See you on the list. Humanoit_Public_Source_Manifest.json。
- Run：Linux x64，Node v24.24.0、npm 11.21.3、Python 3.12、Blender 4.3.2、Three.js 0.181.2、three-mesh-bvh 0.9.5、React 19.2.7、Vite 7.3.8、MCP SDK 1.32.2。npm ci（The life cycle script is disabled. Browser Chromium 158 Actual WebGL2 SwiftShader（Software Rendering, F GPU Performance benchmarks）。
- Human Studio Freeze：P2.3R V10 UV Refined，Body 92 Parameters and raw materials. body43,642 vertices、head19,740 vertices Restore only read from existing user working papers. body.npz and P23M archive SHA256 Consistency with historical integrity; head coordinates and UV hash The head, body and body are separated. No changes to the neck interface, no forgeries, no relocations. HumanStudio_Frozen_Baseline_R0.json。
- Not Private CharacterRuntime、Epic Human body、SAFE-Hair (a) Non-commercial weight or unknown licence of art packages; POC Browser limits the host to not upload roles to external services. Codes and asset clearances are separately cleared。

## 1. Real Run

|Item|Actual Status|
|---|---|
|npm ci / public web build|Pass：132 Package、4732 modules transformed，580 Documentation|
|npm test:public|298 in item 286 pass、3 fail、9 skip。3 Failed as Environment Father Path exists Git Mark triggers private output protection；9 Skip Missing fixture。No protection, retest or false reporting passed.。|
|Role-Run-Specific|60 Item 59 Pass、1 Failed to lack a private birth watch|
|Mandates and source/web audit|Adopted; official catalogued private assets Checks do not reveal private assets.。|
|npm run dev / test:web / Browser Original|Failed/Blockage: not available PrivateAssets/CharacterRuntime；Old packages:check 0/15。Static HTTP 200 No Role。|
|Companion|HTTP、Origin Rejects the real test without matching permission；native cloth / garment / voice Not Available。|
|It’s a body. WebGL adapter|Real load of two autonomous grids; actual call to original Morph、normal/topology、lighting、wire、export geometry。Try original createStage Back Local character data unavailable。|

Selected tests were independently performed by other module audits (core)60 Pass/1 Lack of primary data, tools 48 Pass/4 Original watch import block, face./Bones.12 Open test passed, hair./Cut 29- Yes, yes, yes, yes.11 Passed; these tests may overlap, prohibiting the addition of total tests or system-wide pass rates. Runtime_Environment_Report.md、Runtime_Test_Report.json、Lists and logs。

## 2. Actual structure

- Start：editor.html → src/start.js / app UI → src/character Load、session and surface。Latest Petite The entrance. scripts/start-editor.mjs Force scripts/character-runtime/isolated.mjs Checks the private Hash file. legacy Epic pack Converting process. Public build Provides separately from private actors。
- Body：src/character/student.js、direct.js、morph.js（Slight per-vertex Channels) and src/epic Measurement, restraint, vertebrae, attitude. Private models./Calibrate role data；solver Math can be broken, but it’s not. tape、Default rate, area ID Weights cannot be moved hard。
- Head：src/head/index.js and archive.js Fixed HEAD=24049、JOINTS=870、TEETH=4246、EYE=770、LASH=2144，and body.anchor Fixed 54412×3；Original face conform Actual rejection HS 19740 Points。R0 - Yes, I do.9 Modular patch By the original version createSculpt Three points control, prove solver and asset to be undiscoverable.。
- Render：src/studio/stage.js / figure.js → fabric、portrait、wardrobe、hair Wait, depend on specific profile skin optics、Watch and skeleton.；lighting、wire、normal、topology Relatively independent. Use original functions to reduce WebGL adapter。Future shader Yes HS Semantics, Opticals/Skin channel fit, keep raw material。
- Skeleton：src/rig/combined.js、game.js、surface.js、reduce.js、animation.js。Original body/head rig、Skinning、ARKit pose/shape Data and MetaHuman Convergence; general LBS/Rare weight/Decline/Coordinates Reuseable。
- Local dynamics：src/epic/tissue.js Achieved Stable Neo-Hookean XPBD Quadrilateral volume binding，soft-body.js - Chest ass. proxy；Independent monotagonal compression post-heavy ratio 0.6→1.0，Not done HS The whole body is a simulation. It’s not medical.。
- Hair, cut.：src/hair-studio guides/followers Curve Edit、guide XPBD；src/clothing Two-dimensional paper, sewn edge, human anchor./Collision；Companion native solver Independent. Current hair, distilled geometry, non-dynamic fabric complete.。
- Export：src/studio/bake.js:exportGeometry Run original direct，Three GLTFExporter Writing path for the same paragraph; complete rig-export Reliance on private watch. GLB Back Blender Keep the triangle, the sequence.、UV、canonical ID（Rendering suture splits, coordinates./V Fit in the direction.）。
- Local protocol/AI：src/automation、mcp、companion；Actual Origin/The pairing is effective for license protection.。Google/Tripo/SAFE-Hair The external service or model does not fit the free autonomous core or requires another permission.。

## 3. Nine. POC

|Test|Result|Specific measurements|
|---|---|---|
|1 Body Load|Fit through.|43642 vertices / 86988 triangles，Browser WebGL2 With original normals、wire、lighting|
|2 Head Load|Fit through.|19740 vertices / 38882 triangles，I’m a self-sufficient man.；V10 Eyelashes and trial eyelids are still not new.|
|3 Three Body Parameters|The fit algorithm is passed.|Shoulders wide, waists, legs long.，HS engine Real sample, original. morph Request；6 End pass, grouping the maximum error margin 0.0001333mm，Zero.0，Not all 92 Control|
|4 Three facial dots.|The fit algorithm is passed.|Nose, mouth, cheek; original createSculpt，Max. error around 0.0011mm，Four fixed points and 170 The neck rings are still, the zero-parting is restored, no new flippings are added./Degradation|
|5 Eyeballs.|Part|Original lidSurface，Actual Curve 27 sample;extra-extra-extra-exposure 0mm，Ball Front 1mm Shell Responsive 0.05878mm；Full closed, rotated/Plug in.|
|6 Skeleton|Part|Self-building temporary 57 Joint, original. applySkin4/reduceGameRig → Godot 52 Colleague, silence./Reset the approximate 0.000121mm，Forearms.20°Test；native validateRig Reject custom engine，Non-production bones|
|7 Original hair editor|Module passes|Actual Head 480 guides、20000 followers，HAI5 Decoding, combing./Cut, cut, contract.5.76e−8m，48 Step guide dynamic;not completed full UI/Material/Role Posture，scalpField Fixed 24049 To match|
|8 Cutting and clothing|Part|Original Double-Dip 1306v/2422tri、46 seam pairs、38 anchor, original. mesh/weld/contact；The anchor follows the body.20mm Move error 1.9e−8m，Native Dynamics Seek Resolution Warp，NeDO Not Run|
|9 GLB Static round-trip|Pass|Original exportGeometry，GLB→Blender Redirect，body53320/head20544 render vertices、tri=86988/38882，Coordinates 0mm、Index exact、UV Max. Error 2.98e−8、canonical ID exact；No official bones exported/Animation|

Check the details and find out. Integration_POC_Report.json and poc/。By limiting it to independent testing，5/6/8 Partially passed; complete primary editor still blocked and two autonomous assets not linked to the neck。

## 4. Article-by-article decision-making

1. **Directly re-apply candidate**：Slight Morph、normals/topology/expand、2D tailoring grids, stitches and anchors、BVH、Basic Curve Editing, Export Surface Processing、MCP protocols; further integration as permitted by the module。
2. **Fit**：RBF landmarks、Eyelids. follower And the teeth and the skeletons./shape-dependent Weight, headline, clothing measuring path, collision agent、skin shader and UI data stream; retaining existing 92 Parameter。
3. **We must be autonomous.**：High-quality raw/Standard grid, identity/Emoticons data, production joints and weights, new neck interface, material art and anatomy field, permit records。
4. **Authorized risk**：MIT Overwrite only original code documents and three feature files Soft Porcelain Figure；Epic Data is available for the other EULA（It may be commercial under certain conditions but not meet the requirement of free core policy) and private Student Source unknown、SAFE-Hair Non-commercial research, selected materials pending、NeDO GPL And the dependence on the original.。45 Item A7/B10/C12/D16；77 Install Files、23 Epic Source Entry、146 Tracking assets、182 JS lock / 221 native lock entries。See Humanoit_License_Audit.json。Prohibition of the introduction of private packages without audit。
5. **Full Editor Directly Re-inspect？** No direct remodeling, original characters and fixes. profile Reliance on actual failure; priority split to reuse logic。
6. **Retention of own assets？** Yes, original generic module is already in operation in the actual grid, source hash Unchanged; full-fledged players still need interfaces/Eyes.。
7. **Avoid duplication of development？** A lot of math, hair./Decoration algorithms, static export avoid rewrite; identity, expression, bone art/Weights and ultimate QA I can’t save it.。
8. **Savings**：About 30–40%The scenario estimate for the remaining engineering workload is not a realistic survey time. Development_Time_Saving_Estimate.md。
9. **Next**：Recommendations C，A particle-by-component reuse; retaining Blender Backend. User approval only starts R1，Do not overwrite main project。

## 5. Index of results

Humanoit_Module_Inventory.json（23 Practical source code for modules, algorithms, interfaces, dependence, maturity, coupling and running evidence），Humanoit_License_Audit.json、Humanoit_Asset_Dependency_Report.md（Asset licensing），Humanoit_Topology_Coupling_Report.md（Fixed scale/UV/rig/DNA），HumanStudio_Integration_Options.md、HumanStudio_Asset_Adapter_Spec.md（Routes and contracts），Integration_POC_Report.json（Nine Validation），Development_Time_Saving_Estimate.md、Updated_HumanStudio_Roadmap.md（Estimation, Phase Doors. Attached to the actual operation, source file, Hashi, protection baseline、Script、GLB、OBJ、Blender And screenshots。

**R0 Audit and independence only POC，Not authorizing or implementing displacement of production。**
