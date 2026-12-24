# Human Studio R1 / Unified Asset Specification 1.0.0

This instruction is Blender（) and Humanoit Independent asset agreement between derivative real-time editor (for future running time consumption)。**No, it’s not.** Humanoit/Epic native character archive，No request. MetaHuman DNA，Do not create the current master art to be synthesized into third-party scaling. .blend、Original UV、Indexes, human parameter libraries, materials, existing codes, need to be protected independently。R1 Batch 1–2 Definition, export, loading and detection only; not receiving and receiving new functions of bones, animation, hair, clothing, dynamic physics。

## 1. Packages and lists

Blank Directory `assets/bundle/` Down `manifest.json` It’s the only way in, all of it. payload Files are relative to the list directory, not to the current directory。

Each asset record：

| Fields | Contracts |
|---|---|
| id | Stable Unique Character ID；Letter numbers begin with the following, which may include letters, points, bars, underlineds; not as a path |
| type | 17 Plant kebab-case Number of names, as shown in the table below: |
| version | Asset version SemVer；Change payload New revision |
| formatVersion | Asset data format version，R1 Support major 1 |
| topologyVersion | Non-empty stabilization scaleup ID；♪ Where there’s real ♪ mesh topology It has to be there. |
| status | available、provisional、interface-only |
| coordinateSystem | Fixed {up:Z,forward:-Y,handedness:right} |
| unit | m |
| dependencies | Actual assets ID array, no recycle and must exist |
| files | path、sha256、bytes、role；Available for sharing the same actual document, but same path of bytes/hash It has to be consistent. |
| license | status、source、distributionPolicy - We wait for evidence; we don’t have a clear mandate. internal-only |
| generator | name、version Build information with optional sources |
| compatibility | Data-adapted version, reliance on scaling/Semantic information, use limits、distributionPolicy Wait. |
| topology | Yes. mesh Time：vertexCount、faceCount、cornerCount、signature |

Status Meaning：available Indicates the actual purpose of the object payload Existence and removable, not representing commercial licence or final art；provisional Indicates that assets are technically verifiable but are not subject to freezing or entry into production；interface-only It’s an interface. It’s not. payload，Only include what is a norm./Document files, not faked topology or functional data。R1 Body Use compatibility.topologyState=frozen；Head V2 Candidate compatibility.topologyState=provisional and status=provisional。Any head. source relief/The placeholder must accurately record its use and must not make a formal eye-section of the hidden eye-eye or nostrils.。

## 2. Coordinates, data and pouncers

- Authority coordinates: right hand band、Z-up、Heads -Y、m；Default body origin, head and neck interfaces are based on the original asset ’ s true coordinates。
- Display coordinates: right hand band Y-up、Heads +Z，Adopt x'=x, y'=z, z'=-y。And its evil deeds x=x', y=-z', z=y'；This is... det=+1 ♪ The rotation, keep your face on the line, the line ♪/Cut Threads XYZ Same thing. Cut the wire. W Keep positive and negative.。UV No space rotation, no turning. V，No compression UDIM。Preview GLB Standard coordinates and seam-split Not authority. canonical。
- binary arrays Total little-endian；positions/normal/uv/tangent/Continuous weight float32，Top & & & Top/corner index uint32。No hidden quantification or compression unless new formatVersion Declaration code and compatible。
- SHA256 file hash Verify every file**Actual bytes**；topology signature Uncount SHA256(Individual polygon faceCounts uint32le Bytes + Tiled cornerIndices uint32le Bytes)。faceCounts Authority in order polygon Order，cornerIndices Keep every original face of winding and corner Order。hash Do not contain coordinates、UV or vertexCount，Additional verification is required count Fields, boundaries and other documents; they cannot be used to determine the consistency of fine arts。
- Any change in the numbering vertex by rest Coordinates Redecorate instead of Run-time Edit Original Assets。Morph delta Means to bind canonical ;all vertex-index payload It’s got to be a goal. topologyVersion/signature；Runs without matching index or pampered version, rather than being passed by your immediate neighbour。

### Mesh v1 binary roles

| role | Number and Field |
|---|---|
| mesh.positions | N×3 f32，vertex |
| mesh.faceCounts | F×1 u32，polygon |
| mesh.cornerIndices | C×1 u32，polygon corner Yeah. canonical vertex |
| mesh.normals | N×3 f32，vertex |
| mesh.cornerNormals | C×3 f32，corner（Preserve split normals） |
| mesh.uv | C×2 f32，Original loop UV / UDIM |
| mesh.tangents | C×4 f32，xyz and bitangent sign |
| mesh.triangles | T×3 u32，Blender Triangulated. canonical vertex indices |
| mesh.triangleCorners | T×3 u32，Original polygon corners |
| mesh.triangleFaces | T×1 u32，Optional, belong to the original face |
| mesh.faceMaterials | F×1 u32，material slots;compatibility exporter Alias mesh.faceMaterialIndices |
| mesh.faceSmooth | F×1 u8，Optional |
| mesh.attribute | Custom domain properties, file type/Width to be determined by mesh.spec or mesh.metadata Annotations |
| mesh.vertexGroups | JSON，Toppoint Group Name and Right to Heavy Peak |
| mesh.spec or mesh.metadata | Name, domain, material slot、UV layer、Custom Properties, Actual Export Information |
| mesh.previewGLB | Preview of interoperable copies, not available for return filling canonical topology |

Run-time UV seam Rendering lines can be repeated, one canonical vertex Mapable Multiple render rows；Original mesh Geometrics are still the only. The legal line, the cut-off line.、UV By loop/corner Read, not just press vertex Cracked and broken. seam。

## 3. 17 Assets and interfaces (data blueprint, not achieved) interface-only）

| Type of asset | Data Role/A promise. | Compatibility and dependency |
|---|---|---|
| character | character.definition JSON: Component IDs、assembly uses, coordinates, selected body/head/eyes/oral/neck/material etc. references;group usability | Relying on a clear version component; full-time person in position to export |
| body | mesh.* Complete canonical data;high accuracy Art Master Independent Source Reference | Current accepted and accepted frozen body，UV/hash Freezing;separate attachments to the foot and foot |
| head | mesh.*、Independent eye./Status of preparation, source/Art Master Protect Quotes | Current V2 provisional；Face identity、UV、Toto is waiting for manual inspection. |
| eye | Independent Geometry、eyeball/iris/cornea frame、Central/Radius、lid Contact interface | Tie header versions and not automatically treat preview covers as formal components |
| oral | Independent teeth./Toothbite./Telecommunications/Oral Geometry、jaw frame/attach | Head-banded version; future opening, collision inspection |
| morph | morph.registry、base positions/deltas/weights、Parameter ID/Units/Scope/Dependence; thin or dense coding clear | Tie Single canonical topologyVersion/signature；Body The existing library is the same. The old one is the same. V2 |
| material | material.definition、node recipe or Blender native library，PBR Channels, Colour Spaces and Parameters | Dependency textures or proceduralization shader supporting;does not claim all Blender nodes Already web Real time recurrence |
| texture | texture.content、source hash、resolution/format/colorSpace、UDIM tile/semantic channel | Allows separate tracking; geometric baker details bound to target topology/UV |
| landmark | landmark.points JSON，name/id、source region、vertex index or triangle+barycentric、Confidence, Coordinates frame | Tie canonical；Unreliable pointer provisional，Unconfirmed without automatic false coordinates |
| semantic-region | region weights/labels/field metadata：name、count、domain、datatype、continuous weighting、symmetry | Tie canonical topology；Weight update must be based on the rules of reliance |
| neck-interface | neck.mapping：head/body topology pair、rim IDs Or a gravity map, unit, cut wire./The rule of law and the linkage strategy | The old interface belongs to the old head.，V2 New mapping to be completed, not old joint IDs Counterfeit |
| skeleton | skeleton.joints：joint IDs、name、parent、rest/bind transforms、local frame、rig profile | interface-only until verified; Do not introduce third parties native rig |
| skinning | skinning.weights：CSR offsets、joint IDs、weights、Objective mesh and skeleton hash、Rule of Normalization | interface-only until weights verified |
| corrective | corrective.library：trigger、parameter/pose condition、delta targets、composition/order | To inherit the body that is now in its proper form. corrective Realizable, future pose corrective Still set aside. |
| hair | hair.strands/root anchors、curve offsets/segments、material/LOD/physics assignment | Tighten the head; no advance generation of formal production assets |
| clothing | clothing.pattern/mesh、seams/attachments/size/material/simulation profiles | Dependency body shape、canonical、adapter；No official new clothes. |
| physics | physics.fields、proxy tet mesh/attachment、solver config/transfer map；Static organizational parameters separated from dynamic increments | P2.2 Existing data fields are operational；XPBD/FEM or full solver If not reached, still interface-only |

The type chart is the future. payload , which is not equal to 17 All categories have been practically achieved. manifest They can be registered, only the authentic exported file can be marked; the actual data syntax is retained without false placeholder Value meets acceptance。

## 4. Security, authorization and compatibility

Strict Path POSIX relative，Ban Space、.、..、Absolute path, disc, back slash、URL Special characters, control characters, symbols links. Share files must be identical hash、size。Check all dependencies and rings before loading, and then perform pounces and array structural checks. license.status=internal-only（or reservation unknown/unverified/pending），distributionPolicy=internal-only。Commercial authorization may not be deemed to be obtained solely because of internal ownership or readability。commercial/production Checks of denials of commercial approval, clarification of internal restrictions, non-approvals provisional/interface-only；There is also a requirement for physical licensing and manual clearance, which does not replace legal or art audits。

## 5. Version Upgrade and Actual Commands

- Assets SemVer As Version；formatVersion Express protocol；topologyVersion/signature Organisation index Contract. Keep the old bag unchanged; new ones must be made. topologyVersion，Morph/semantic/neck Re-admissible. Only when coordinates change topology hash I can keep it, but... version+payload file hash Must Update。
- Clear examples of old protocols achieved 0.9.0→1.0.0：type Case/Two old names.、schemaVersion→formatVersion、Documentation size→bytes、interface→interface-only；Unknown licence still unknown/internal-only；Don’t extrapolate old body frozen，And it’s not old. head Mark as receiving and inspection; cross-checking actual documents hash。Support v1 The migration tool is for metadata, and does not claim to be able to migrate history. Blender or Epic data;no real 0.9 Production of old packages, unit testing using synthetic old records。
- Actual use：

```sh
python asset_spec/asset_spec.py validate assets/bundle/manifest.json
python asset_spec/asset_spec.py validate assets/bundle/manifest.json --commercial
python asset_spec/asset_spec.py migrate legacy/manifest.json legacy/manifest_v1.json
cd asset_spec && python -m unittest -v test_asset_spec
```

Authenticator Use Python standard libraries;optional JSON Schema Draft 2020-12 By generate_schemas.py Generate，schema_test.log It’s a run record.。JSON Schema Checking Structure；Python validator Check Paths, Files、sha、Dependency diagrams, permissions、mesh buffers、Indexes, puffs. signature；Run-time Independence loader Separately verify. Tests represent only the input that is covered and are not a substitute for art, animation, material, commercial approval。

## 6. Practical validation of evidence

29/29 Synth schema/Migration/Security test passed; yes faceIndices Recalculate files after & & sequence hash The disguise is still independent. topology signature Reject. head.canonical.v2 fragment and Export binary Successfully execute complete Python validator，19,740 vertices /19,710 faces /78,302 corners，signature a72874d42279a14406eeb39f4dc893227436410054674788300fd745b436edc8（See head_fragment_validation.log）。This indicates that the format is consistent with the index and does not mean identity, eye.、UV Fine arts or R1 Follow-up function passed.。

For actual assembly bundle Second complete verification performed：45 Recording of assets、17 Type、752 One. payload All files are valid hash/Length、JSON Schema、Dependency charts, actual mesh topology signature/Indexes and buffer Check. Generate on the basis of actual files 0.9 Metadata testing fixture，Post-removal and original 1.0 List equivalent, all actual payload SHA256 Still consistent, original list unchanged；v1→v1 Wait till we pass.，commercial mode If you refuse, see more detailed evidence. asset_spec/actual_bundle_schema_migration_report.json and validate_actual_bundle.py。The old version fixture It’s a test. It doesn’t claim that the history project has real. 0.9 Production kits。
