# Human Studio R0 Integrated route decision-making

Audit version：Humanoit 1.2.0，commit 7c9c8984a696cb7cc65d9bc0a5bf421b79cc6da4。The following is a technical assessment, not a structural migration that has been implemented:。

## Conclusions: recommendations C，But press A ♪ The particle size that falls ♪

- Put it on. Blender Leave it to the back end of professional art, carving, poking, pasting and quality review, and the audit results will be completed Humanoit Common algorithms and their editor ideas are extracted to the front end of real time. UI。Don’t just turn the originals. character loader running as an autonomous human model;do not current V10 Pull back. Epic Topology。

|Dimensions|A Module Level Migration / Blender|B Direct fork Corporate Editor + Change of character.|C Blender Backend + Independent Real-Time Frontend|
|---|---|---|---|
|Fine Arts Quality|High, complete master copy.|High risk, heavy reliance on primary calibration and assets|High, backend master and frontend preview layer|
|Development costs|, reset the embedded tool by tool|High and uncertain. loader、worker and fixed assets|Medium start, gradually reducing overall costs|
|Code reuse|High Value Pure Function/Algorithm，UI Low|High surface, but large with models.、UI Conclude|Algorithms high，UI Select by Component|
|Business authorization|Easy to isolate third-party assets|Original Private Student、Epic、research Model risk high|Segregation through asset lists, reliance on white lists and modular borders|
|Technical risks|medium and low;clipper and JS/ Python Bridge.|high; straight-to-grid to detect congestion|; to establish clear data contracts|
|Performance|Blender Interactive and Python Speed by function|Web Worker / WebGL，But fixed models do not move directly.|Front end thin Morph + Backend professional baked; actual GPU Performance undetermined|
|Cross-platform|Blender Wide platform supported|Browser Wide，Companion/native Solver Subplatform|Frontend WebGL Cross-platform，native backend Replaceable|
|Maintenanceability|Steady but repeat across languages|fork Frequent changes upstream, combination of private dependency|Fixed version, stand-alone adapter, pure module upgrade|
|Game engine compatibility|Blender Export mature, need autonomy. rig|Internal Epic rig Target not fit|GLB On the surface, get back and forth. rig Turn Godot The test is passed.|
|Soft Organization Extension|Yes. XPBD/FEM backend Separate Modularization|Original chest hips and role weights tied|Independent proxy physics layer + High Resolution Surface Map|
|AI Natural languages|Independence MCP/JSON，New UI|Original MCP Achieved, but competencies and roles schema Tie them up.|Reuse MCP Contracts of authority and orders, without passing on private assets to the outside API|

## Core algorithms that can be directly reused (product licensing still required)）

- Slight Morph Peace.、mesh normals/topology/expand、Static Lighting/Wire，Export UV seam split。They have been called directly on the autonomous grid, and are not rewrited as replacements。
- RBF / Local engraving solution mathematical tool: 3 points bound POC；The new head has to be taken care of and the base must be rebuilt.。
- Polygonal styling grids, sew-side pairing, anchor points barycentric/BVH、Curve groom . It’s already at the beginning./Do a modular validation。
- Programically dentures, local eyebrows follower、Joint Conversion、LBS and XPBD kernel; each test, still needs role matching。
- Local Permissions/MCP Communications agreements、UI General controls, project sequencing ideas; original roles to be cut/DNA Dependence, not directly copy proprietary content。

## It has to fit.

- Head landmarks、Local Base、Morph Data and parameter syntax;using RBF solver With fixed head archive Separation。
- Measurement definition and safe domain: use of existing HS Real measurement of body parameter engines, reuse of solver infrastructure instead of copying default shape。
- Inner layers of eyelids, rotor centres, oral structures, necks interface（170/294 Borders and body deformation sync）。
- Body bone joints position, partial orientation, skin skin morbid weight and correctness correction; downgrade/Export Reuseable。
- Hair-skin. scalpField Hard Encoding 24049 Interrupt and human scales, ears/Eyebrows/Headline area mapping; licence tips within the tool source code must be processed according to the commercial approval records of the exact source。
- Clothes match measuring paths, arms and torso masks, collision agents and dynamic resolution; static prepositioning≠It’s a real simulation.。
- Material retention P2.3M Nodes/Poster strategy to rebuild new header area、SSS、normal bake、UV Alignment and components; not direct package Epic Optical/Texture。

## Must be developed or retained autonomously

Automation master, all self-identity and bone animation data, facial expression./Fix the library, facial art quality, neck interface and authentication, soft tissue anatomical weight and physical agent, and business asset source records.。

## B Evidence of path blockage

Current official version npm dev Lack of access SHA Validation PrivateAssets/CharacterRuntime、Materials and Library Wait. browser adapter To the original createStage Dynamic import received Local character data unavailable；Original solveFace Verify 24049 Top Point, Actual HS 19740 failed;original validateRig Reject custom engine。Public Web build Success is not a substitute for full model editing. Rewriting these private formats is not even a valid shortcut.。

## User decision-making recommendations

Choose C，Use Conservative A→C Progressive strategy。R1 First, we’ll make the common code a candidate. License Audit A/B gating，Module testing and autonomous assets POC Enter the module integration again. Do not move the current Blender Master, no delay P2.3R The art mission for the eye and neck interface goes to a new structure that is not controlled.。
