# Humanoit R0｜Asset dependence and authorized border audits

**Audit Point**：Open warehouse azakhary/humanoit，commit `7c9c8984a696cb7cc65d9bc0a5bf421b79cc6da4`，package 1.2.0。The report is based on the actual documents, catalogues and local module tests submitted; no README The online effects of advocacy, historical versions or web pages are used as proof of full local operation. `Humanoit_License_Audit.json` Records 45 Asset class decisions、77 List of items installed、23 Item Epic Input、146 Path to warehouse assets、182 Item npm Lock dependency and 221 A primary platform wheel Lock Record。A/B/C/D Finger. Human Studio **Current procurement and integration policy**，Not a legal judgement on all possible uses of third parties。

## 1. The latest open source is not a character editor.

The current entrance is not past. Epic Install process. Actual source relationship is as follows:：

```text
npm run dev
  scripts/start-editor.mjs
    localEditor()
      HUMANOIT_HOME / web env HUMANOIT_PREVIEW_HOME
      scripts/character-runtime/isolated.mjs
        PrivateAssets/CharacterRuntime/
          model.json, calibration.bin, body.student, face.student
          skinning.student, pose.student, detail.student, sha256.json
        scripts/character-runtime/material-routes.mjs
          PrivateAssets/Materials/
            manifest.json, foot.gz, lining.bin, makeup-<maskNames>.gz
        services/library-preview.mjs → PrivateAssets/Library/<digest>
      deploy/web.mjs → Controlled static resources only/API Route
  Browser src/character/isolated.js → model / components / student Inference
  Companion → Individual processes, clear matching; optional research tools and services
```

- `scripts/start-editor.mjs:localEditor` In Unset home , set the path without complete private runtime It doesn’t automatically create a real person. It builds a legitimate local model. API，Post-implementation Vite build。Build success does not amount to the character to edit。
- `scripts/character-runtime/isolated.mjs` For Run-time Directory/Filename/hash/Link and byte validation. This is not a way to get Human Studio GLB Any format to be filled in。
- `scripts/character-runtime/student/isolated.mjs` The actual student model preparation process depends on private ownership Review/Learning intermediate files, raw geometry, grids, skeletons, facials PCA The source of training and the chain of assets for open algorithms and weights are not the same legal objects. There is no evidence of current student Full autonomy, public authorization or resemblance of weight Epic Assets are completely independent; it is not possible to assert that they are all from a catalogue name alone Epic。Category D。
- `src/character/isolated.js` Check clearly the marked grid vertex, each patch Indexes, original control space、30 individual contour、Fixed joints and pose of 215 dimensions input;replacement Human Studio Auto-crop must rebuild these interfaces or bypass the original. student Module, not just turn GLB。
- `scripts/character-runtime/material-routes.mjs` Right Directory exact inventory、Every real file、SHA-256、64MB The upper limit is checked. Skin, foot, mouth. lining、The masked face is not natural. Humanoit MIT Attached authorization。
- `services/library-preview.mjs`、`services/feature-objects.mjs`、`services/package-store.mjs` Show Default Characteristics/The material library is exposed in hash and byte numbers, not public Git checkout Supply. Hash is proof of integrity, not copyright.。
- Optional old items migration `scripts/character-runtime/local-compatibility.mjs` It’s just as much extra. ProjectMigration Private information; non-obligation of access to assets to avoid asset verification。
- `.gitignore` Clear Ignore PrivateAssets、Studies、Research、Runtime、Tables、Models/Binary weight、GLB/OBJ/Blend、Multiple Generated JSON、Texture and reference maps, and durable private documentation。Git checkout Not representing the full author’s private workspace。

## 2. History Epic UE 5.9 Personal kits: real auditable, but not defaulted or included Human Studio

`services/character-catalog.mjs` Read `services/character-pins.json` and `services/pack-files.json`，Fixed Epic UE Source revision `6f69c116a96f7664f770d8b5cb6e05ca9cc33a09`，publisher Epic Games，Show permissions Unreal Engine EULA · 5.9。Pass Node Actual import catalog，Get the following table. Groups may repeat archive；Group to retotal **145,746,981 bytes（About 139 MiB）**，Input 23 A file、21 Different compression archive。

|Group|Number of inputs|The group archive bytes|Generate Output|
|---|---:|---:|---|
|body|1|40,782,164|`Runtime/epic/form-v1.bin`|
|head|11|112,097,784|`Runtime/head/model-v1.bin`|
|rig|11|106,891,691|`Runtime/posing/skin-v1.bin`, `Runtime/head/conform-v1.bin`, `Runtime/epic/custom-masks.bin`, `Runtime/presets/regions-v1.bin`, `Tables/conform/custom/{presets.js,curves.js}`, `Tables/rig/mapping.json`|
|dna|10|61,470,620|`Runtime/dna/{assembly-v1.bin,face-v1.bin}`, `Runtime/epic/state-lods.bin`, `Tables/posing/solver-data.js`|
|maps|0|0|`Runtime/studio/{epic.ao,epic.skin}`（Local bake from upstream models）|

`services/pack-files.json` Complete 77 Not all entries are required to initiate the necessary documents, including optional person stickers, previews, human research banks, etc.; JSON . Package installation/conversion process：

1. UI Submit to Fixed Packed Route ID，Show separate permissions and sources（`src/epic/export-terms.js`、`src/app/asset-terms.js`）。
2. `services/character-download.mjs` From Fixed `https://cdn.unrealengine.com/dependencies` Download pinned archive，Reject Custom URL，Verify Release Package SHA-1 and files SHA-256。
3. `services/character-install.mjs` Yes. staging Build derivative format, verify geometric package output before replacing current version。
4. Export OBJ It doesn’t mean the source is gone; the procedure is clearly distinguished. OBJ、GLB、custom fit、Role data and asset clauses, still inheritance relationships。

**This audit was not downloaded Epic Package, acceptance. EULA or using private interfaces。** C Classes are free, open and clear commercial core asset routes that are not in line with user requirements，**Not**Contemporary MetaHuman It’s not allowed to be commercial in itself or only Unreal Use: Current official EULA（Ham MetaHuman Relevant §8、Epic Future generations of technological products §7 (Current) Content License Addendum There are differences in the scope of application, the version and the open software standards. This time, no terms are accepted for users, no terms are used.“Allow other engines”Initiating“Free distribution of original to third parties/Pumpkin. DNA、Training weights, models and editors”。We can’t use these data as a Human Studio Training data for self-training. If future users choose Epic Commercial route, with specific versions of and access to required independent compliance review、Release Form/Disclosure/Product terms and possible royalties。

### The source code has a source check point.
Root LICENSE of MIT There’s a clear range.。 `docs/packages.md` of Release review Clear list `src/epic/solve.js`、`src/epic/ranges.js`、`src/portrait/lash-color.js`、`src/dna/face.js` Yes provenance review。These functions cannot be claimed to be audited for direct reproduction without distinction；D，To be independently confirmed by code copyright source。

## 3. Non- Epic Modules and asset decision-making

|Component|Category|Conclusions|
|---|---|---|
|Original project MIT Code/Document|A|Only clear mandates, not all artwork or data; retain copyright statements and licences.。|
|Soft Porcelain Three pieces of material. PNG（Colour, Grayscale, Line of Law）|A|The warehouse explicitly authorized this particular pool, total 16,927,423 bytes，Other pictures/Thumbnails are not the same as permits. UV Technical fit。|
|NixieFX MIT、GroomLab Curl Apache-2.0、AnyHair Upstream Apache-2.0、SeparableSSS BSD Style Source|A|Keep upstream on a line-by-line basis LICENSE/NOTICE，Indicate changes;pre-edited WASM As a separate B Class check links depend。|
|MediaPipe Visual tasks and models、BodyParts3D CC BY 4.0、MHR Apache Upstream|B|Individual independent mandates and sources；MHR Upstream permits may be reviewed, but the project is private studio map/The source of the repackaging is impossible. Apache Autocover;human anatomy spectrometers non-medical true。|
|Open hair./Clothing/Role Preset Thumbnail、Lexi/Sora05/ShadowBlonde/Footsie2、Silver, local Library Entities|D|Public displays, directories distributable The logo and the permission to use it in the editor do not prove that the current item has a game distribution right; the asset must have a document of entitlement per item.。|
|SAFE-Hair/Research hair.、USC-HairSalon Research assets, non-commercial face parsing|C|code/weights/data Allow Alien；SAFE-Hair Code Apache Do not change the weight of research CC BY-NC，Not for current commercial production。|
|NeDO/NeDO-Metal cloth bake、Warp|B|Fixed Source commit、GPL/Apache/Native dependency obligations are verified separately，GPL Module as a stand-alone tool/Process cannot be automatically extrapolated from non-obligation, model checkpoint Data on training D。|
|Private MetaHuman speech runtime / Other private pre-training weights|D|Source code is analytical but no actual private source, integration is forbidden。|
|Gemini、Tripo Wait outside API|D|Not open core programme, service terms, fees, data processing and export permits to be reviewed separately; not sent out Human Studio Assets。|

Selection Platform：`services/safe-hair-python.mjs` Clear Match Python wheel runtime Support macOS 14 ARM/x64 and Windows x64；Linux This auto-installation path is not currently supported. The code estimates additional items by platform payload About 365/550/3,020 MB，Windows CUDA Much more dependent than Mac。 `services/managed-python.mjs` Fixed uv 0.12.23、Python 3.12.15；`services/character-tools/*.txt` and `services/hair-python/*.txt` Fixed platform wheel And Hash, not all of it. CUDA/cuDNN/MSVC The original bank is open.。NeDO setup Dependency numpy 2.5.5、scipy 1.18.1、warp-lang 1.18.0 etc.; no installation studies downloaded from this audit/Solve weight。

npm Locked version list to actually read：182 Item Version，MIT 159、OFL-1.1 6、Apache-2.0 2、BSD-3-Clause 3、ISC 10、BSD-2-Clause 1、MIT AND Zlib 1；132 Item installed entry permission fields are not aligned to locklists. This conclusion is that npm Metadata reconciliation, which does not constitute full counsel review of all document versions；native notices（Emscripten、musl、LLVM、Eigen、TFLite . Note that the list of built links is not validated CUDA Additional to close source wheel conditions for distribution。

## 4. Actual tests

- In public. checkout Top Node Run `node --test tests/app/licenses.test.mjs`：5/5 PASS。Coverage notices Fixed Text & Package Version、Editor Outlet, downloading protocols individually, preventing circumvention of refusals and export disclosures。
- `node --test tests/hair-studio/export-terms.test.mjs`：6/6 PASS。Covers export blockage after refusal, original and imported hairstyle, conditional memory, research hair export filter, hidden hair type check, matching only recognized hairlines digest。
- `node --input-type=module` Actual import catalog，And calculate the number of separate packages and the number of deweighted bytes as above。
- Detailed original test log：`license_notice_tests.log`。Simulation DOM Consent is only a module test, does not represent a genuine acceptance of the terms by the user, nor does it download any private or non-commercial weights。

## 5. Yeah. Human Studio ..recommended quarantine interface

1. Existing body/Head/Morph/UV/Material to maintain original catalogue and Hash; to be independent with read-only copies POC Retain, not accessing upstream private copyright data。
2. Will A Common class algorithm tied to user asset Human Studio Adapter：Enter Unit/Axis/The pampered version of the body with Hash./Head independent grid, anatomical marker points, regional weights, neck mapping, parameter registration and shape delta；Only read on run, output-forming copy。
3. Generate collision agents, fur bag anchors, clothing edges and animation tests using autonomous models rig；Replace student/legacy DNA/Materials preview portal. All unknown assets are defaulted on refusal and are not forged with empty files digest。
4. B Classes require fixed versions, licence retention/NOTICE、Obligations at time of publication of records, certification of commercial distribution；C/D Access to production and training is prohibited and is subject to individual approval and clear rights before upgrading。
5. Any third party GLB/OBJ、Hair, texture, form weight, bone or clothing data enter the asset bank, recording source, accurate Hashi, permission, commercial and modified/Distribution, signature in game/Open sources, other restrictions and review AI Data authorization. Available Human Studio AI The original service terms for the art-source asset remain independent records。

## 6. Official original sources (reciprocal) JSON Middle evidence field）

- Humanoit Open Source：<https://github.com/azakhary/humanoit/tree/7c9c8984a696cb7cc65d9bc0a5bf421b79cc6da4>；Root LICENSE、`public/licenses/index.html`、`docs/packages.md`、README、package.json、lockfile。
- Epic Current UE EULA：<https://www.unrealengine.com/eula/unrealengine>；MetaHuman：<https://www.metahuman.com/license>；Older Content Agreements：<https://www.unrealengine.com/eula/content>。
- MHR：<https://github.com/facebookresearch/MHR>；BodyParts3D of CC BY 4.0：<https://creativecommons.org/licenses/by/4.0/>。
- NeDO Blender notices（Fixed Version）：<https://github.com/Ni-zav/nedo-blender/blob/50feb2ca5fa6e9c20010ca0a78c32f7b3c757720/THIRD_PARTY_NOTICES.md>；NeDO-Metal：<https://github.com/eDeveloperOZ/NeDO-Metal/blob/6322482fb651c9f0c5016c982587b8d3acc442a2/LICENSE>。
- NVIDIA Warp：<https://github.com/NVIDIA/warp/blob/main/LICENSE.md>。

**Conclusion: The commercial reuse value of the source code is clear, but cannot rely on the human body by default of the project、AI Model or clothing material; generic modules in the appropriate editor that do not depend on the original person ’ s identity and top index should be given priority。** Independence POC It should distinguish between three different levels of acceptance for browser base rendering success, port code success, and true integrity original functionality success。
