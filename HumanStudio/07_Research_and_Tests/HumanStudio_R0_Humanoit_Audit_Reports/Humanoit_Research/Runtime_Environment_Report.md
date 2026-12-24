# Humanoit R0 运行环境审计（真实 checkout / build / smoke）

审计日期：2026-12-22 UTC。独立 Humanoit_Research 环境；未写入 Human Studio 主工程，未下载 Epic、MetaHuman、SAFE-Hair、私人角色/预览清单或其他未授权角色数据。测试使用公开源码、官方合成夹具、空白研究数据目录及公开软件依赖。

## 1. 源码锁定及环境

- 仓库 https://github.com/azakhary/humanoit.git；HEAD 7c9c8984a696cb7cc65d9bc0a5bf421b79cc6da4，v1.2.0；2026-12-21T00:42:53+04:00，Merge pull request #62 from azakhary/dev。浅克隆完整公开文件树，2,370 tracked files；未修改 tracked files。目录中的源码、文档均对应该 commit。
- Linux x64 / kernel 6.18.64 / glibc 2.41；Node 24.24.0、npm 11.21.3；Python 3.12.16；Blender 4.3.2（供独立 POC，不是浏览器原生依赖）。
- npm ci --ignore-scripts --no-audit --no-fund --cache ../npm-cache 成功（132 packages / 9 s）。lockfile v3，182 non-root resolved entries 全来自 registry.npmjs.org。平台特定 optional records 不全安装。esbuild 0.28.2、fsevents 2.3.3 标有 install-script，统一跳过，后续实际 build 成功。
- 主依赖 Three.js 0.181.2、three-mesh-bvh 0.9.5、meshoptimizer 0.25.0、React/React DOM 19.2.7、MediaPipe Tasks Vision 0.10.35、fflate 0.8.4、pako 2.1.0、Vite 7.3.8、Rollup 4.70.2、Playwright Core 1.66.0、MCP SDK 1.32.2、ws 8.23.2。完整 direct/lock 清单及 lock SHA256 见 Runtime_Test_Report.json。

### 目录与实际技术文档

- src/（9.8 MB）：浏览器 UI 和几何/角色算法；src/start.js 为 editor.html 的真实入口，各模块位于 src/epic、src/character 等。
- scripts/（2.3 MB）：打包、fit/review、native setup、角色包生成/兼容迁移及发布 QA；services/（628 KB）：包目录、校验/转换、项目 I/O、在线服务、原生求解中间层。
- companion/（132 KB）：本地 HTTP、配对、许可包运行时、端口、Windows/macOS 安装器；mcp/（52 KB）：local stdio MCP 和桥接；src/automation 为共享协议/UI dispatcher。
- deploy/：公开静态服务器、受控对象路由与发布配置；public/（14 MB）由 allowlist 发布资源，仍须审计第三方权利。
- tests/（4 MB）：540 个 *.test.mjs；public 子集不依赖私有角色包，完整浏览器集成测试依赖私有合法文件。
- docs/（3.3 MB）完整包含 browser-and-mcp.md（deploy/web.mjs/src/automation）、companion.md（companion/main.mjs/server.mjs/native.mjs）、editor.md/hair.md（工作流与工具）、packages.md（scripts/character-runtime/isolated.mjs/package-catalog）、reference-fit.md（scripts/fit/scripts/precision）、usage.md（同源 opt-in/disable 计数与支付）、zh-CN.md（启动和翻译）。README 明确需要已准备的私有 preview directory；LICENSE/LICENSES.md 独立定义代码和各资产许可，详见独立授权审计件。

## 2. 入口与真实运行

|测试|结果|证据|
|---|---|---|
|npm ci（禁用生命周期脚本）|PASS|132 packages，9 s；logs/npm_ci.log|
|npm run licenses:check|PASS|exit 0；logs/licenses_check.log|
|npm run packages:audit -- --source-only|PASS|2370 candidate files，no catalogued private assets；logs/packages_audit_source_only.log|
|npm run test:public|PARTIAL|298 tests，286 pass、3 fail、9 skipped，30.98 s；logs/test_public.log|
|npm run build:web|PASS|Vite 7.3.8，4732 modules transformed，43.19 s；580 files / 38 MB；logs/build_web.log|
|npm run packages:audit|PASS|source 2370 + output/web 580，无 catalogued private assets；logs/packages_audit_full.log|
|npm run dev -- --port 5850|BLOCKED|exit 1，ENOENT PrivateAssets/CharacterRuntime；logs/dev_missing_pack.log|
|npm run packages:check|BLOCKED (expected)|0/15 required verified，104.87 MB（转换后的必需文件）；logs/packages_check.log|
|npm run test:web|BLOCKED|exit 1，localEditor() 读取 private runtime 根目录时 ENOENT，未跑完整模型/UI 用例；logs/test_web.log|
|独立公开静态服务实际 HTTP|PASS shell only|调用原始 deploy/web.mjs webServer()（不提供角色 manifest/object store），监听环回 5872；/、/editor、/editor.html、/pack-worker.js HTTP 200；/character/manifest.json、/character/model.json、未知 /library 和 /api/humanoit/projects 均404。logs/runtime_smoke.json|
|浏览器 shell|PASS launch / blocked character|Playwright 真实页面显示 Humanoit Editor / Could not load the character files. Check the connection and try again. / Try again；pageErrors=0，logs/runtime_editor_shell.png 真实截图。无角色，非完整编辑器可用性证明。|
|实际 Companion 服务 smoke|PASS service / blocked native tools|环回 5868；/ 200；白名单 Origin /v1/status 200 paired=false；无 Origin/外部 Origin 403；未配对包 API 401；未发审批、下载或写请求。nativeCapabilities cloth/garment/voice 均 unavailable：缺 NeDO/pattern solver、MetaHuman speech/解释器。logs/runtime_companion_smoke.json|

### 2.1 浏览器排障

系统 /usr/bin/chromium 包装器实际二进制 /usr/lib/chromium/chromium 不存在，第一次 Playwright exit 127。Playwright Core 自带官方 headless shell 安装器尝试公用浏览器软件，CDN HTTP 403 Site Unavailable（logs/playwright_install.log）。于是安装独立 npm 公开软件包 @sparticuz/chromium@158.0.1（包装包标 MIT，底层 Chromium 及第三方组件另有许可证；仅内部研究运行，不作为 Human Studio 商业依赖集成），与 modern-tar@0.8.7 共 2 packages，--ignore-scripts，未改 humanoit/package-lock.json。解包执行 Chromium 158.0.8127.0；Playwright 成功真实截图。WebGL2 有效，ANGLE SwiftShader Device 软件渲染（非实际GPU性能证据）。浏览器测试限制到本地 origin，未向外部 AI 服务上传资料或请求真实付费服务；详见 logs/runtime_smoke.json、logs/browser_webgl_test.json。

### 2.2 Public 测试 3 fail / 9 skipped 的实际归因

三条 fail：
- tests/platform/fit-drawing-cli.test.mjs：drawing outputs cannot reuse an existing directory or follow an alias into another checkout。
- tests/platform/fit-reference.test.mjs 两例：offline preview and rotated editor scan、incomplete/stale/conflicting marks。
原始错误 Choose a new private directory outside Git / Choose a private directory outside Git。实际执行器 /tmp/.git 与 /workspace/.git 标记存在，Node os.tmpdir()=/tmp；scripts/fit/drawing.mjs:34–41 和 scripts/precision/fit-reference.mjs:61 逐级检查父目录标记，默认临时目录触发生产保护。没有删除控制标记、修改源码、屏蔽测试或伪造通过。9 skipped 为缺 body DNA、face DNA/head archive、rig、map body、legacy table、atlas、MediaPipe fixture。真实 286 pass，不应称 298/298。完整 540 test files 未全量验收：依据官方 README 当前模式需要合法角色 packages，以官方 public test、单独相关模块测试、静态 shell、Companion 和自主资产 POC 作为本轮验证范围，不可推断真实人物全功能已运行。

Build 成功但警告含 JSON import attributes 混用、lucide-react use client ignored、Zod PURE comment 剥离、preset-parts 同时静/动态导入、editor chunk 907.52 kB > 800 kB。均非本次 blocker；生产性能应进一步基准测试。

## 3. 当前版本的私人资源合同

scripts/start-editor.mjs:44–49 读取 HUMANOIT_HOME/HUMANOIT_PREVIEW_HOME 后调用 localModelOnly；scripts/character-runtime/isolated.mjs:5–30 要求 PrivateAssets/CharacterRuntime 固定清单：sha256.json、model.json、calibration.bin、body.student、face.student、skinning.student、pose.student、detail.student。每文件检查常规文件、SHA256、非空且上限64,000,000 bytes，不接受异常链接。随后 isolatedModel(spec,calibration,weights) 生成约定角色。material-routes.mjs 要求 PrivateAssets/Materials 中 manifest.json、foot.gz、lining.bin 及全部 makeup-*.gz；PrivateAssets/Library 提供 catalogued SHA256 object，非任意静态目录挂载。文档所称新 browser preview 首次约83 MB，与旧pack 104.87 MB/15文件是不同模式。旧pack 23原始输入来自21个 pinned UE5.9 dependency archives；目录中 groups body=40,782,164 bytes、head=112,097,784、rig=106,891,691、dna=61,470,620、maps=0（本地转化）。各组压缩下载预算可能重复 archive，不可简单求和为独立下载总量。生成 Runtime/*.bin、Tables/*.js/json 绑定检查哈希与固定数据结构。

未发现任意 glTF/OBJ 官方直接替换上述 checked inputs 的入口。现有项目兼容和自定义网格拟合仍读取原 layout、迁移表、固定拓扑和权重，不是任意网格即插即用；自主拓扑必须另构数据抽象和适配器。保留数据缺失和授权障碍，不猜 SHA/pins、不生成伪包、不绕过审核或取得私人资源。

## 4. 运行依赖与外发风险

- Node/公开 JS：registry.npmjs.org。deploy/web.mjs 仅公开静态 HTTP、allowlist object server，默认无 Companion/MCP。缺获批 manifest/object store 时角色/library 路由404（本轮实测）。
- Companion 5868 HTTP；MCP 环回 bridge 5867/15867/25867，独立于 editor 5848/5850/5872。服务经 Origin/Host 和授权 token 后才能包/写入，MCP code/challenge/project-scoped permission（docs/browser-and-mcp.md）。独立状态探测不等同授权操作用户电脑。
- Epic UE5.9 下载：services/character-download.mjs / character-catalog.mjs / character-pins.json → cdn.unrealengine.com/dependencies；sha1 检查展开 archive、SHA256 检查 member，未请求。可选 MediaPipe models storage.googleapis.com/mediapipe-models；BodyParts3D dbarchive.biosciencedbc.jp；manifest 有许可与 hash，未下载。
- SAFE-Hair GitHub source、HuggingFace weights/parser、Dropbox USC-HairSalon/MediaPipe；组合明确仅非商用研究（docs/companion.md、public/licenses/SAFE-Hair.txt）。本轮未启用。
- Native cloth scripts/cloth-bake/setup.sh 与 Windows PowerShell 安装 pinned NeDO/Warp/pkgs；NeDO Blender integration GPL-3.0-or-later，Metal 部分 Apache2.0；需分别审查。Windows 需 VS Build Tools/SDK，macOS 需 uv/Xcode tools。未配置 native solver。Voice 需要本地 face.bin、MetaHumanSpeech2Face/DataDefs.h、AnimationDecoder/AudioEncoder，public installer 不提供完整 mapping。
- 在线付费 AI：services/wizard.mjs、hair-studio.mjs、lips.mjs 请求 Google Gemini Nano Banana/Vertex AI 与 Tripo；须显式 key/数据及用户权限。本轮未调用任何真实 AI API，更无用户资料上传。
- 运行时安装可访问 github.com/astral-sh/uv、files.pythonhosted.org pinned core/hair wheels；不代表普通编辑器必然需付费。
- 官方站 telemetry/payment：docs/usage.md 与 deploy/coffee.mjs；官方 origin 计数、Stripe/PostHog 分离，本轮未触发。独立研究 browser 禁止外部请求。

## 5. 结论

v1.2.0 公开层构建良好（公开合成测试大部分通过，真实静态 shell、Companion 与 WebGL2 启动成功）。缺合法的关键 private runtime 是根本阻塞，非修 npm/网络即可解决。不可宣称整个 Humanoit 已能捏脸/服装/骨骼。后续独立 POC 需直接使用自主身体和头部、参数及公开通用算法，不伪造 Epic pack；保护主工程、逐模块证明可适配。Browser/native 对 Human Studio 的真实影响以父级 POC 区分。logs/ 和 runtime_smoke.mjs、runtime_companion_smoke.mjs 保留运行记录、实际截图与测试脚本。

### Additional focused character-runtime test
实际执行 node --test --test-concurrency=1 tests/character-runtime/*.test.mjs，60 项中 59 pass、1 fail、0 skip，3.834 s，exit1。失败的 layout.test.mjs 在 import services/epic-data.mjs 阶段需要 PrivateAssets 内的角色表（ENOENT）；未下载或模拟私有表。其他合成测试含局部眼睑闭合、紧凑足部绑定、四边形拓扑检查、姿态输出、UV seams/transfer 与公开浏览器形状归档；均仅说明相应合成测试通过，不能代替真人角色全系统验收。见 logs/test_character_runtime.log。
