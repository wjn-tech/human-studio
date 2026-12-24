# Humanoit R0 Operational environment audit (real) checkout / build / smoke）

Audit date：2026-12-22 UTC。Independence Humanoit_Research environment;not written Human Studio Main project, not downloaded Epic、MetaHuman、SAFE-Hair、Private role/Preview list or other unauthorized role data. Tests are based on open source, official synthesis folders, blank research data catalogues and open software。

## 1. Source Lock and Environment

- Warehouse https://github.com/azakhary/humanoit.git；HEAD 7c9c8984a696cb7cc65d9bc0a5bf421b79cc6da4，v1.2.0；2026-12-21T00:42:53+04:00，Merge pull request #62 from azakhary/dev。Light clone full public file tree，2,370 tracked files；Unmodified tracked files。Source code, document should read commit。
- Linux x64 / kernel 6.18.64 / glibc 2.41；Node 24.24.0、npm 11.21.3；Python 3.12.16；Blender 4.3.2（For independence POC，Not the browser’s original dependency.）。
- npm ci --ignore-scripts --no-audit --no-fund --cache ../npm-cache Success（132 packages / 9 s）。lockfile v3，182 non-root resolved entries All from registry.npmjs.org。Platform-specific optional records Not all installed。esbuild 0.28.2、fsevents 2.3.3 Marked install-script，Unique Skip, Follow-up Actual build Success。
- Main Dependencies Three.js 0.181.2、three-mesh-bvh 0.9.5、meshoptimizer 0.25.0、React/React DOM 19.2.7、MediaPipe Tasks Vision 0.10.35、fflate 0.8.4、pako 2.1.0、Vite 7.3.8、Rollup 4.70.2、Playwright Core 1.66.0、MCP SDK 1.32.2、ws 8.23.2。Complete direct/lock List and lock SHA256 See Runtime_Test_Report.json。

### Directory and Practical Technical Documents

- src/（9.8 MB）：Browser UI And geometry./Role Algorithm；src/start.js Yes editor.html The real entrances, the modules are located in the src/epic、src/character Wait.。
- scripts/（2.3 MB）：Pack up.、fit/review、native setup、Role Package Generation/Compatible migration and publication QA；services/（628 KB）：Package directory, verification/Conversion, Projects I/O、Online service, primary resolution middle layer。
- companion/（132 KB）：Local HTTP、Matching, permission package running time, port、Windows/macOS Installer；mcp/（52 KB）：local stdio MCP And the bridge.；src/automation For Share Protocol/UI dispatcher。
- deploy/：Open static server, controlled object router and release configuration；public/（14 MB）By allowlist Release of resources, still subject to audit of third-party rights。
- tests/（4 MB）：540 individual *.test.mjs；public The subset does not depend on private role packages, and full browser integration testing relies on private legitimate files。
- docs/（3.3 MB）Full Containment browser-and-mcp.md（deploy/web.mjs/src/automation）、companion.md（companion/main.mjs/server.mjs/native.mjs）、editor.md/hair.md（Workstreams and Tools）、packages.md（scripts/character-runtime/isolated.mjs/package-catalog）、reference-fit.md（scripts/fit/scripts/precision）、usage.md（Co-source opt-in/disable Counting and Payments）、zh-CN.md（Start and translate）。README Clearly needs to be prepared for private ownership preview directory；LICENSE/LICENSES.md Independent definition code and asset clearance, as detailed in the independent authorized audit。

## 2. Access and Real Run

|Test|Result|Evidence|
|---|---|---|
|npm ci（Disable Life Cycle Script）|PASS|132 packages，9 s；logs/npm_ci.log|
|npm run licenses:check|PASS|exit 0；logs/licenses_check.log|
|npm run packages:audit -- --source-only|PASS|2370 candidate files，no catalogued private assets；logs/packages_audit_source_only.log|
|npm run test:public|PARTIAL|298 tests，286 pass、3 fail、9 skipped，30.98 s；logs/test_public.log|
|npm run build:web|PASS|Vite 7.3.8，4732 modules transformed，43.19 s；580 files / 38 MB；logs/build_web.log|
|npm run packages:audit|PASS|source 2370 + output/web 580，None catalogued private assets；logs/packages_audit_full.log|
|npm run dev -- --port 5850|BLOCKED|exit 1，ENOENT PrivateAssets/CharacterRuntime；logs/dev_missing_pack.log|
|npm run packages:check|BLOCKED (expected)|0/15 required verified，104.87 MB（Required files after conversion）；logs/packages_check.log|
|npm run test:web|BLOCKED|exit 1，localEditor() Read private runtime Root directory ENOENT，Unrun full model/UI Example；logs/test_web.log|
|Independent public static services HTTP|PASS shell only|Call Original deploy/web.mjs webServer()（No role provided manifest/object store），Listening loop back. 5872；/、/editor、/editor.html、/pack-worker.js HTTP 200；/character/manifest.json、/character/model.json、Unknown /library and /api/humanoit/projects Average 404。logs/runtime_smoke.json|
|Browser shell|PASS launch / blocked character|Playwright Real Page Display Humanoit Editor / Could not load the character files. Check the connection and try again. / Try again；pageErrors=0，logs/runtime_editor_shell.png True screenshot. No role, incomplete editor availability certificate。|
|Actual Companion Services smoke|PASS service / blocked native tools|Ring back 5868；/ 200；White list. Origin /v1/status 200 paired=false；None Origin/External Origin 403；No pairing API 401；No request for approval, download or writing。nativeCapabilities cloth/garment/voice Average unavailable：Missing NeDO/pattern solver、MetaHuman speech/Interpretor。logs/runtime_companion_smoke.json|

### 2.1 Browser Brush

System /usr/bin/chromium Packer Actual Binary /usr/lib/chromium/chromium It doesn’t exist. First time. Playwright exit 127。Playwright Core Bring your own official. headless shell Installer tries public browser software，CDN HTTP 403 Site Unavailable（logs/playwright_install.log）。So we installed the independence. npm Open packages @sparticuz/chromium@158.0.1（Packaging MIT，Bottom Chromium and third-party components are licensed; only internal research operations, no action Human Studio commercial dependence) and modern-tar@0.8.7 Total 2 packages，--ignore-scripts，Not modified humanoit/package-lock.json。Unpack execution Chromium 158.0.8127.0；Playwright Success Real Screenshot。WebGL2 It works.，ANGLE SwiftShader Device Software Rendering (unreal)GPU Performance evidence. Browser test limited to local origin，Not External AI Service uploading or requesting real-time fee services; details logs/runtime_smoke.json、logs/browser_webgl_test.json。

### 2.2 Public Test 3 fail / 9 skipped Actual attribution

Three. fail：
- tests/platform/fit-drawing-cli.test.mjs：drawing outputs cannot reuse an existing directory or follow an alias into another checkout。
- tests/platform/fit-reference.test.mjs Two.：offline preview and rotated editor scan、incomplete/stale/conflicting marks。
Original Error Choose a new private directory outside Git / Choose a private directory outside Git。Actual Executor /tmp/.git and /workspace/.git Tag exists，Node os.tmpdir()=/tmp；scripts/fit/drawing.mjs:34–41 and scripts/precision/fit-reference.mjs:61 Check parent directory tags step by step, default temporary directory triggers production protection. No control tags removed, source code modified, shield tested or forged passed。9 skipped Missing body DNA、face DNA/head archive、rig、map body、legacy table、atlas、MediaPipe fixture。Real 286 pass，I’m not supposed to call it. 298/298。Complete 540 test files Incomplete acceptance and acceptance: based on official README The current pattern requires a legitimate role. packages，Officially. public test、Individually relevant module testing, static shell、Companion and autonomous assets POC As the current round of authentication, it cannot be inferred that the full function of the real person is already operational.。

Build Success but warning en. JSON import attributes Mixed、lucide-react use client ignored、Zod PURE comment Strip、preset-parts Quiet, too./Dynamic Import、editor chunk 907.52 kB > 800 kB。Not this time. blocker；Productive performance should be further benchmarked。

## 3. Current version of private resources contracts

scripts/start-editor.mjs:44–49 Read HUMANOIT_HOME/HUMANOIT_PREVIEW_HOME Called after localModelOnly；scripts/character-runtime/isolated.mjs:5–30 Request PrivateAssets/CharacterRuntime Fixed List：sha256.json、model.json、calibration.bin、body.student、face.student、skinning.student、pose.student、detail.student。Check General Files per File、SHA256、Non-empty and upper limit 64,000,000 bytes，The abnormal link is not accepted. isolatedModel(spec,calibration,weights) Generate an agreed role。material-routes.mjs Request PrivateAssets/Materials Medium manifest.json、foot.gz、lining.bin And all of it. makeup-*.gz；PrivateAssets/Library Provision catalogued SHA256 object，Not arbitrary static directories mounted. New document browser preview First appointment 83 MB，With old pack 104.87 MB/15 File is different mode. Old pack 23 Original input from 21 individual pinned UE5.9 dependency archives；in directory groups body=40,782,164 bytes、head=112,097,784、rig=106,891,691、dna=61,470,620、maps=0（Local transformation. Groups can compress download budgets to duplicate archive，The total cannot be simply requested and downloaded for independent purposes. Runtime/*.bin、Tables/*.js/json Tie-up inspection of Hashi and fixed data structure。

No arbitrary found glTF/OBJ Official direct replacement checked inputs . Existing items compatible and custom grids are to be read together. layout、The migration table, fixed popping and weighting are not adhesive grids; autonomous popping must be constructed in a different data abstraction and adaptor. SHA/pins、No false bags, no bypassing audits or access to private resources。

## 4. Operational dependency and outward risk

- Node/Public JS：registry.npmjs.org。deploy/web.mjs Open static only HTTP、allowlist object server，Default None Companion/MCP。Unapproved manifest/object store Organisation/library Route 404（This round is measured.）。
- Companion 5868 HTTP；MCP Ring back bridge 5867/15867/25867，Independent editor 5848/5850/5872。Service Origin/Host and authorization token I’ll wrap it later./Writing，MCP code/challenge/project-scoped permission（docs/browser-and-mcp.md）。Independent status detection does not match the authorized user computer.。
- Epic UE5.9 Download：services/character-download.mjs / character-catalog.mjs / character-pins.json → cdn.unrealengine.com/dependencies；sha1 Check in motion. archive、SHA256 Inspect member，Not requested. Optional MediaPipe models storage.googleapis.com/mediapipe-models；BodyParts3D dbarchive.biosciencedbc.jp；manifest Licensed and hash，Not Downloaded。
- SAFE-Hair GitHub source、HuggingFace weights/parser、Dropbox USC-HairSalon/MediaPipe；Grouping of clearly non-commercial research（docs/companion.md、public/licenses/SAFE-Hair.txt）。Unable to use current round。
- Native cloth scripts/cloth-bake/setup.sh and Windows PowerShell Install pinned NeDO/Warp/pkgs；NeDO Blender integration GPL-3.0-or-later，Metal Part Apache2.0；Need to be reviewed separately。Windows Yes VS Build Tools/SDK，macOS Yes uv/Xcode tools。Not configured native solver。Voice Local face.bin、MetaHumanSpeech2Face/DataDefs.h、AnimationDecoder/AudioEncoder，public installer Not complete mapping。
- Online payments AI：services/wizard.mjs、hair-studio.mjs、lips.mjs Request Google Gemini Nano Banana/Vertex AI and Tripo；Remarkable key/Data and user privileges. No real calls are made during this round AI API，No user information upload。
- Install Accessible on Runtime github.com/astral-sh/uv、files.pythonhosted.org pinned core/hair wheels；It doesn’t mean that a normal editor has to pay.。
- Official stations telemetry/payment：docs/usage.md and deploy/coffee.mjs；Official origin Count、Stripe/PostHog Separation, this round is not triggered. Independent study browser Ban on external requests。

## 5. Conclusions

v1.2.0 The open layer is well built (mostly, open synthesis tests passed, real static) shell、Companion and WebGL2 Start success. private runtime It’s a complete blockage, no repair. npm/The network can solve it. No whole story. Humanoit I can squeeze my face./Clothing/Bones. Follow-up independence. POC Direct use of autonomous body and head, parameters and open generic algorithms, not forgery Epic pack；Protect main project, demonstrate module-by-module suitability。Browser/native Yeah. Human Studio The real influence is fatherhood. POC Distinction。logs/ and runtime_smoke.mjs、runtime_companion_smoke.mjs Keep running records, actual screenshots and test scripts。

### Additional focused character-runtime test
Actual implementation node --test --test-concurrency=1 tests/character-runtime/*.test.mjs，60 in item 59 pass、1 fail、0 skip，3.834 s，exit1。Loser. layout.test.mjs Yes. import services/epic-data.mjs Phase needs PrivateAssets Role Table inside（ENOENT）；Other composite tests include partial eye-sight closing, compact foot binding, quadrilateral pop-up, attitude output、UV seams/transfer Archiving the shape of the public browser; both indicate that the corresponding synthesis tests were passed and cannot replace the system-wide acceptance of the real role. logs/test_character_runtime.log。
