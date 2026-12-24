# Humanoit R0｜资产依赖与授权边界审计

**审计点**：公开仓库 azakhary/humanoit，commit `7c9c8984a696cb7cc65d9bc0a5bf421b79cc6da4`，package 1.2.0。本报告基于该提交的实际文件、目录和本地单元测试；不把 README 宣传、历史版本或网页在线效果当作完整本地运行的证明。配套 `Humanoit_License_Audit.json` 记录 45 项资产级决策、77 项安装清单、23 项 Epic 输入、146 个仓库资产路径、182 项 npm 锁定依赖以及 221 条原生平台 wheel 锁记录。A/B/C/D 指 Human Studio **当前采购及集成政策**，不是对第三方所有可能用途的法律判决。

## 1. 最新公开源码并非自包含人物编辑器

当前入口不是过去的 Epic 安装流程。实际源码关系如下：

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
      deploy/web.mjs → 仅受控静态资源/API 路由
  浏览器 src/character/isolated.js → model / components / student 推理
  Companion → 单独进程、明确配对；可选研究工具和服务
```

- `scripts/start-editor.mjs:localEditor` 在未设置 home 时明确报错，设置路径但未提供完整 private runtime 也不能自动生成真正人物。它先构造合法本地模型 API，后执行 Vite build。构建成功不等于人物可编辑。
- `scripts/character-runtime/isolated.mjs` 对运行时目录/文件名/散列/链接及字节进行校验。这不是可以把 Human Studio GLB 随意改名填入的格式。
- `scripts/character-runtime/student/isolated.mjs` 的实际学生模型准备流程依赖私有 Review/学习中间文件、原始几何、网格、骨架、面部 PCA 和多个模型权重。公开算法和权重的训练源、资产链不是同一法律对象。没有证据证明当前 student 权重完全自主、可公开授权或与旧 Epic 资产完全独立；也不能仅凭目录名断言全部来自 Epic。归类 D。
- `src/character/isolated.js` 明确检查标定后的网格顶点、每个 patch 的索引、原始控制空间、30 个 contour、固定关节及 pose 的 215 维输入；替换 Human Studio 自主拓扑必须重建这些接口或者绕开原始 student 模块，不是仅转 GLB。
- `scripts/character-runtime/material-routes.mjs` 对目录 exact inventory、每个真实文件、SHA-256、64MB 上限进行校验。皮肤、足部、口腔 lining、妆容蒙版不能自然视为 Humanoit MIT 附带授权。
- `services/library-preview.mjs`、`services/feature-objects.mjs`、`services/package-store.mjs` 表明默认特征/素材库以散列和字节数暴露，不由公共 Git checkout 供应。散列是完整性证明，不是版权证明。
- 可选旧项目迁移 `scripts/character-runtime/local-compatibility.mjs` 同样需要额外的 ProjectMigration 私有资料；不能借兼容入口逃避资产核查。
- `.gitignore` 明确忽略 PrivateAssets、Studies、Research、Runtime、Tables、Models/二进制权重、GLB/OBJ/Blend、多个生成的 JSON、纹理和参考图，以及持久化私有凭据。Git checkout 不能代表完整作者私有工作区。

## 2. 历史 Epic UE 5.9 人物包：真实可审计，但不能默认运行或纳入 Human Studio

`services/character-catalog.mjs` 读取 `services/character-pins.json` 和 `services/pack-files.json`，固定 Epic UE 源 revision `6f69c116a96f7664f770d8b5cb6e05ca9cc33a09`，publisher Epic Games，显示许可 Unreal Engine EULA · 5.9。通过 Node 实际 import catalog，得到下表。各组可能重复使用 archive；全组去重合计 **145,746,981 bytes（约139 MiB）**，输入 23 个文件、21 个不同压缩 archive。

|组|输入数|该组归档字节|生成输出|
|---|---:|---:|---|
|body|1|40,782,164|`Runtime/epic/form-v1.bin`|
|head|11|112,097,784|`Runtime/head/model-v1.bin`|
|rig|11|106,891,691|`Runtime/posing/skin-v1.bin`, `Runtime/head/conform-v1.bin`, `Runtime/epic/custom-masks.bin`, `Runtime/presets/regions-v1.bin`, `Tables/conform/custom/{presets.js,curves.js}`, `Tables/rig/mapping.json`|
|dna|10|61,470,620|`Runtime/dna/{assembly-v1.bin,face-v1.bin}`, `Runtime/epic/state-lods.bin`, `Tables/posing/solver-data.js`|
|maps|0|0|`Runtime/studio/{epic.ao,epic.skin}`（从上游模型本地烘焙）|

`services/pack-files.json` 的完整 77 个条目不全是启动必需文件，包含可选人物贴图、预览、人体研究库等；见 JSON 中的逐文件库存。包安装／转换流程：

1. UI 向固定包路由提交 ID，显示单独许可和来源（`src/epic/export-terms.js`、`src/app/asset-terms.js`）。
2. `services/character-download.mjs` 从固定 `https://cdn.unrealengine.com/dependencies` 下载 pinned archive，拒绝自定义 URL，校验发布包 SHA-1 和文件 SHA-256。
3. `services/character-install.mjs` 在 staging 构建派生格式、校验几何包输出后再更换当前版本。
4. 导出 OBJ 并不意味着源拓扑消失；程序明确区分 OBJ、GLB、custom fit、角色数据和资产条款，仍有继承关系。

**本审计没有下载 Epic 包、接受 EULA 或利用私有接口。** C 类只表示不符合用户要求的免费、开放且明确可商用核心资产路线，**不表示**当代 MetaHuman 本身一律禁止商用或只能在 Unreal 使用：当前官方 EULA（含 MetaHuman 相关 §8、Epic 后代技术产品 §7 条件）与较旧 Content License Addendum 适用范围、版本和开放软件标准均有差异。本次不替用户接受任何条款，不把“允许其他引擎”推导成“可任意向第三方分发原始/派生 DNA、训练权重、模型与编辑器”。不能将这些数据作为 Human Studio 自主训练数据。若将来用户选择 Epic 商用路线，需要独立合规评审具体版本、获取渠道、Release Form/披露/产品条款及可能的 royalties。

### 源代码也有来源检查点
根 LICENSE 的 MIT 有明确范围。 `docs/packages.md` 的 Release review 明确列出 `src/epic/solve.js`、`src/epic/ranges.js`、`src/portrait/lash-color.js`、`src/dna/face.js` 需 provenance review。对这些函数不能不加区分地声称已审计可直接复制；D，待代码版权来源独立确认。

## 3. 非 Epic 模块及资产决策

|组件|归类|结论|
|---|---|---|
|项目原创 MIT 代码/文档|A|仅限明确授权范围，不包含所有 artwork 或数据；保留版权声明和许可证。使用通用算法的优先候选。|
|Soft Porcelain 材质三张 PNG（颜色、灰度、法线）|A|仓库明确授权这一特定集合，合计 16,927,423 bytes，其他图片/缩略图不是同一许可。仍需建立与自研皮肤 UV 的技术适配。|
|NixieFX MIT、GroomLab Curl Apache-2.0、AnyHair 上游 Apache-2.0、SeparableSSS BSD 风格源码|A|逐项保留上游 LICENSE/NOTICE，注明变更；预编译 WASM 作为单独 B 类核对链接依赖。|
|MediaPipe 视觉任务与模型、BodyParts3D CC BY 4.0、MHR Apache 上游|B|各自独立授权和来源；MHR 上游许可可复核，但本项目私有 studio map/重新打包的来源不由 Apache 自动覆盖；人体解剖图谱非医学真值。|
|公开毛发/服装/角色预设缩略图、Lexi/Sora05/ShadowBlonde/Footsie2、银饰、本地 Library 实体|D|公开展示、目录 distributable 标志以及允许在编辑器内使用均不能证明当前项目有游戏分发权；资产须逐件有权利凭证。优先自制替代。|
|SAFE-Hair/研究型毛发、USC-HairSalon 研究资产、非商用 face parsing|C|code/weights/data 许可异质；SAFE-Hair 代码 Apache 不改变研究权重 CC BY-NC，不能用于当前商业生产。|
|NeDO/NeDO-Metal cloth bake、Warp|B|固定源码 commit、GPL/Apache/原生依赖义务分别核验，GPL 模块作为独立工具/进程时仍不得自动推断无义务，模型 checkpoint 与训练数据 D。|
|私有 MetaHuman speech runtime / 其它私有预训练权重|D|源码可分析但无实际私有资料来源，禁集成。|
|Gemini、Tripo 等外部 API|D|不是开源核心方案，服务条款、费用、数据处理与输出许可另审；未向外发送 Human Studio 资产。|

选配平台：`services/safe-hair-python.mjs` 明确配套 Python wheel runtime 支持 macOS 14 ARM/x64 和 Windows x64；Linux 当前不支持该自动安装路径。代码按平台估算额外 payload 约 365/550/3,020 MB，Windows CUDA 依赖远大于 Mac。 `services/managed-python.mjs` 固定 uv 0.12.23、Python 3.12.15；`services/character-tools/*.txt` 与 `services/hair-python/*.txt` 固定平台 wheel 及哈希，不能把所有 CUDA/cuDNN/MSVC 原生库当开源。NeDO setup 依赖 numpy 2.5.5、scipy 1.18.1、warp-lang 1.18.0 等；本审计未下载安装研究/求解权重。

npm 锁定版本清单实际读取：182 项版本，MIT 159、OFL-1.1 6、Apache-2.0 2、BSD-3-Clause 3、ISC 10、BSD-2-Clause 1、MIT AND Zlib 1；132 项已安装条目许可字段与锁清单比对零不一致。此结论是 npm 元数据核对，不构成所有文件版本的完整律师审阅；native notices（Emscripten、musl、LLVM、Eigen、TFLite 等）仍需要实际发布构建的链接清单。注意未验证 CUDA 等闭源额外 wheel 的再分发条件。

## 4. 实际测试

- 在公开 checkout 上以 Node 运行 `node --test tests/app/licenses.test.mjs`：5/5 PASS。涵盖 notices 固定文本与包版本、Editor 出处、单独下载协议、防止绕过拒绝及导出披露。
- `node --test tests/hair-studio/export-terms.test.mjs`：6/6 PASS。涵盖拒绝后阻断导出、原创与导入发型、有条件记忆、研究毛发导出过滤、隐藏发型检查、仅匹配认可发丝 digest。
- `node --input-type=module` 实际 import catalog，并计算独立包计数和去重字节数如上。
- 详细原始测试日志：`license_notice_tests.log`。模拟 DOM 同意仅是单元测试，不代表用户真实接受条款，也未下载任何私有或非商用权重。

## 5. 对 Human Studio 的推荐隔离接口

1. 现有身体/头部/Morph/UV/材质保留原目录和哈希；以只读副本向独立 POC 暂存，不接入上游私有版权数据。
2. 将 A 类通用算法与用户资产绑在 Human Studio Adapter：输入单位/轴/拓扑版本与哈希、身体/头部独立网格、解剖标志点、区域权重、颈部映射、参数注册和 shape delta；运行时只读，输出形变副本。
3. 用自主模型生成碰撞代理、毛囊锚点、服装缝边和动画测试 rig；替换 student/legacy DNA/素材预览入口。所有未知资产默认拒绝，不以空文件伪造 digest。
4. B 类需先固定版本、保留许可证/NOTICE、记录发布时的义务、验证商业分发；C/D 禁进入生产和训练，待单独批准、取得明确权利再升级。
5. 任何第三方 GLB/OBJ、发型、纹理、形态权重、骨骼或服装数据进入资产库，都要记录来源、精确哈希、许可、商用及修改/游戏内分发、署名/开源、其他限制，并复核 AI 数据授权。现有 Human Studio AI 美术源资产原始服务条款仍须保留独立记录。

## 6. 官方原始来源（对应 JSON 中证据字段）

- Humanoit 公开源：<https://github.com/azakhary/humanoit/tree/7c9c8984a696cb7cc65d9bc0a5bf421b79cc6da4>；根 LICENSE、`public/licenses/index.html`、`docs/packages.md`、README、package.json、lockfile。
- Epic 当前 UE EULA：<https://www.unrealengine.com/eula/unrealengine>；MetaHuman：<https://www.metahuman.com/license>；较旧内容协议：<https://www.unrealengine.com/eula/content>。
- MHR：<https://github.com/facebookresearch/MHR>；BodyParts3D 的 CC BY 4.0：<https://creativecommons.org/licenses/by/4.0/>。
- NeDO Blender notices（固定版本）：<https://github.com/Ni-zav/nedo-blender/blob/50feb2ca5fa6e9c20010ca0a78c32f7b3c757720/THIRD_PARTY_NOTICES.md>；NeDO-Metal：<https://github.com/eDeveloperOZ/NeDO-Metal/blob/6322482fb651c9f0c5016c982587b8d3acc442a2/LICENSE>。
- NVIDIA Warp：<https://github.com/NVIDIA/warp/blob/main/LICENSE.md>。

**结论：源码商业复用价值明显，但不能依赖项目默认的人体、AI 模型或服饰素材；应该优先适配编辑器中不依赖原始人物身份与顶点索引的通用模块。** 独立 POC 应区分浏览器基础渲染成功、移植代码成功、真正完整原始功能运行成功三种不同验收级别。
