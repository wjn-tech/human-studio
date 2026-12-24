# R1 Batch 4: Minimal upstream render/export dependency and license audit

The actual public Humanoit pin is 1.2.0 / `7c9c8984a696cb7cc65d9bc0a5bf421b79cc6da4`. This audit covers only the exact minimal selected code and pinned dependency, **not** a blanket validation of the rest of Humanoit. Source hashes and byte lengths are compared against the frozen R0 source manifest; the original source URL is kept per record. No private asset files, weights, or character data are included in the selected upstream subtree.

## Actual sources and import closure

| Original source | Scope | Imports |
|---|---|---|
| `src/math/mesh.js` | Exact original generic normals/topology, other generic math helpers available | none |
| `src/studio/rig-light.js` | Exact original light creation | Three, close-light, softbox |
| `src/studio/close-light.js` | Exact original support | Three, key-flag |
| `src/studio/key-flag.js` | Exact original procedural flag/light support | Three |
| `src/studio/softbox.js` | Exact original shadow filter helpers | none |
| `src/studio/wire.js` | Exact original generic wire display | Three |
| `src/studio/bake.js` | Exact **reference** source (not imported whole) | Three, fabric |
| `export-geometry.mjs` | Derived module: unchanged `expandAttribute` and `exportGeometry` function-byte slice, with original Three import only | Three |

The unchanged root MIT LICENSE is present in each render/export directory. All nine original files (seven code, two notices) and the derived exact function slice pass independent verification. The generic GLB surface export functions accept explicit base-index mappings, triangle indices, positions, normals, and UVs; the dormant original branch for `engine==='epic'` does not fetch Epic data. It is not a license for Epic artwork. Review adapter input for Human Studio-owned mapping and avoid using that legacy Epic convention.

The full `bake.js` must **not** be imported: `fabric.js` alone imports 28 dependencies including `packFetch`, `fetchRuntime`, legacy Epic shading and private skin/material library. That source was only inspected and removed; no material bake/skin texture migration or icon/image transfer is claimed. The current B4 static export does not depend on it. Keep the original bake source for provenance/reproduction only, not as a loaded runtime module.

`three@0.181.2` has exact npm lock integrity identical to R0 and actual installed package MIT metadata. Original Three LICENSE copied to `third_party/npm_three_LICENSE`. The actual render/export closure imports Three and `three/addons/exporters/GLTFExporter.js`; no other runtime npm package installed. Runtime distribution should use a lockfile install or needed closure; do not bundle the entire optional Three examples/libs codec/media tree as blanket audited source. Dependencies for the browser test or Blender inspection are not production dependencies.

Actual independent import smoke: Node imported original geometry, lighting, wire and extracted export functions plus GLTFExporter; printed Three REVISION 181 and all module exports without accessing any private package. This is static import verification, separate from rendering/geometry round-trip tests elsewhere in B4.

## Exclusions

- private runtime/character student packs and calibration/model/weights
- private Materials/Library payloads
- legacy Epic DNA, morph, body/head, skins, joints, and pose tables
- research-only SAFE-Hair weights, private/NC hair data and face models
- unverified NeDO checkpoint/native simulation stack
- icons, thumbnails, stock clothing, skin or hair assets outside established asset provenance.

None of these assets were fetched or copied by this audit. The public chosen upstream files have original source and license evidence; the MIT notice applies only to the selected code. Do not embed unknown upstream model/morph/mesh assets by using a framework API.

## R0 partial status (actual archived result, not new B4 status)

1. Full native editor remained blocked by missing private CharacterRuntime and fixed asset coupling. Error: `Error: Local character data unavailable`.
2. Eye/lid: reusable generic `lidSurface` demonstrated bounded surface following, but provisional globes had residual errors, `fitEyes`/ocularFit depends on fixed anchor maps; no complete ocular rig, no rotation/collision certification. Simulated closure changed anchors only, and mids remained 4.36/4.35 mm separated. B4 cannot upgrade this to production eye integration.
3. Rig: temporary own 57-joint skeleton was reduced to 52 using upstream game profiles, but `validateRig` rejected custom settings (`Unsupported local rig settings.`). Native buildRig/identity/posedRig depend on Epic structures (342/870 joints). No production skin weights, retarget animation, joint deformation stress, or head-neck interface repair. B4 should keep rigs optional and out of scope.
4. Garment: original two-panel pattern created and attached to actual HS body; native solver probe failed `ModuleNotFoundError: No module named 'warp'`. NeDO checkpoint and native dependency rights unresolved; 46 paired seam constraints/weld and 38 anchors are not dynamic drape, collision, pressure or deformation certification. No B4 cloth simulation.
5. R0 export was a static surface GLB round-trip; production rig and texture baking not verified. B4 still distinguishes static render geometry and export from future rig/material integrations.

## Reproduction

```sh
python third_party/build_registry.py --r0 /path/to/HumanStudio_R1/research/R0
```

This script fails closed on mismatched byte length/hash, unknown upstream paths, incomplete static relative-import closure, unexpected npm version/lock integrity, smuggled non-code upstream assets, missing notice, or accidental inclusion of private-coupled fabric.js in release. Derived export function text must be exactly preserved. See generated `Third_Party_Dependency_Registry.json` for per-file SHA-256, scope, URLs, license conditions and the complete archived R0 blocker details.
