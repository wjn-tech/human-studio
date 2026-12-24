# Human Studio R0｜Humanoit 实际源码与集成可行性技术审计

**结论：推荐方案 C（Blender 专业后端 + 独立实时前端），按方案 A 的模块粒度逐步复用。不建议直接将原生 Humanoit 编辑器角色替换为 Human Studio。** 两个项目目标重合，原版具备相当多实际算法；卡点是角色数据、顶点及骨架规范。R0 已完成9项尝试，其中6项在独立模块/静态适配范围通过，3项部分通过；不等同完整生产级人体、自动骨骼、布料与原生编辑器可直接商用运行。

## 0. 基线与证据

- 公开源码：[azakhary/humanoit](https://github.com/azakhary/humanoit/tree/7c9c8984a696cb7cc65d9bc0a5bf421b79cc6da4)，1.2.0，commit 7c9c8984a696cb7cc65d9bc0a5bf421b79cc6da4。完整公开文件树2,370个跟踪文件已克隆；未改任何跟踪文件。路径、字节和 SHA256 清单见 Humanoit_Public_Source_Manifest.json。
- 运行：Linux x64，Node v24.24.0、npm 11.21.3、Python 3.12、Blender 4.3.2、Three.js 0.181.2、three-mesh-bvh 0.9.5、React 19.2.7、Vite 7.3.8、MCP SDK 1.32.2。npm ci（禁生命周期脚本）完成。浏览器 Chromium 158 实际 WebGL2 SwiftShader（软件渲染，非 GPU 性能基准）。
- Human Studio 冻结：P2.3R V10 UV Refined，身体92参数与原材质。自有 body43,642 vertices、head19,740 vertices 从现有用户工作文件只读恢复。原 body.npz 和 P23M archive SHA256 与历史完整保存一致；头部坐标与 UV hash 等于最后交付。头、身尚分离，不修改颈接口、不伪造绑定、不迁移主工程。见 HumanStudio_Frozen_Baseline_R0.json。
- 未获取私有 CharacterRuntime、Epic 人体、SAFE-Hair 非商用权重或不明许可美术包；独立 POC 浏览器限制本机，不向外部服务上传角色。代码和资产许可分开审核。

## 1. 真实运行

|项目|实际状态|
|---|---|
|npm ci / public web build|通过：132包、4732 modules transformed，580文件|
|npm test:public|298 项中286 pass、3 fail、9 skip。3失败为环境父路径存在 Git 标记触发私有输出保护；9跳过缺 fixture。未绕过保护、改测试或伪报全通过。|
|角色运行时专项|60项59通过、1缺私有原生表失败|
|授权与 source/web audit|通过；官方 catalogued private assets 检查未发现私有资产。并非全部资产商用批准。|
|npm run dev / test:web / 浏览器原版|失败/阻塞：缺 PrivateAssets/CharacterRuntime；旧 packages:check 0/15。静态HTTP 200 无角色。|
|Companion|HTTP、Origin 和未配对权限拒绝真实测试通过；native cloth / garment / voice 不可用。|
|自有人体 WebGL adapter|真实加载两套自主网格；实际调用原版 Morph、normal/topology、lighting、wire、export geometry。尝试原版 createStage 返回 Local character data unavailable。|

其他模块审计独立运行了选定测试（核心60通过/1缺原生数据、工具48通过/4原生表导入阻塞，脸/骨12公开测试通过，毛发/裁片29通过，授权11通过）；这些测试可能有重合，禁止相加计算总测试数或全系统通过率。详见 Runtime_Environment_Report.md、Runtime_Test_Report.json、各清单及 logs。

## 2. 实际架构

- 启动：editor.html → src/start.js / app UI → src/character 加载、session 与 surface。最新 Petite 入口 scripts/start-editor.mjs 强制 scripts/character-runtime/isolated.mjs 检查私有哈希文件。还保留 legacy Epic pack 转换流程。公开 build 与私有角色分别提供。
- 身体：src/character/student.js、direct.js、morph.js（稀疏 per-vertex 通道）与 src/epic 测量、约束、部位形变、姿态。私有模型/校准决定角色数据；solver 数学可拆，但原 tape、默认比例、区域 ID 与权重不可硬迁移。
- 头部：src/head/index.js 与 archive.js 固定 HEAD=24049、JOINTS=870、TEETH=4246、EYE=770、LASH=2144，且 body.anchor 固定54412×3；原版 face conform 实际拒绝 HS 19740 点。R0 自有9模态 patch 通过原版 createSculpt 三点控制，证明求解器与资产可拆。
- 渲染：src/studio/stage.js / figure.js → fabric、portrait、wardrobe、hair 等，依赖特定 profile skin optics、表和骨架；lighting、wire、normal、topology 相对独立。使用原版函数搭小 WebGL adapter。未来 shader 需 HS 语义、光学/皮肤通道适配，保留原材质。
- 骨骼：src/rig/combined.js、game.js、surface.js、reduce.js、animation.js。原版 body/head rig、蒙皮、ARKit pose/shape 数据与 MetaHuman 强耦合；通用 LBS/稀疏权重/降阶/坐标处理可重用。
- 局部动态：src/epic/tissue.js 实现 Stable Neo-Hookean XPBD 四面体体积约束，soft-body.js 胸臀 proxy；独立单四面体压缩后体积比0.6→1.0，未做 HS 全身体积仿真，非医学真实。
- 毛发、裁片：src/hair-studio guides/followers 曲线编辑、guide XPBD；src/clothing 二维纸样、缝边、人体锚/碰撞；Companion native solver 独立。当前毛发、裁片几何实测，非动态布料完成。
- 导出：src/studio/bake.js:exportGeometry 原版直接运行，Three GLTFExporter 同款写出路径；完整 rig-export 依赖私有表。本轮 GLB 回 Blender 保住三角、顺序、UV、canonical ID（渲染缝分裂、坐标/V方向适配）。
- 本地协议/AI：src/automation、mcp、companion；实际 Origin/配对许可保护有效。Google/Tripo/SAFE-Hair 等外部服务或模型不符合免费自主核心或需另有许可。本轮未调用。

## 3. 九项 POC

|测试|结果|具体实测|
|---|---|---|
|1 身体加载|适配通过|43642 vertices / 86988 triangles，Browser WebGL2 与原版 normals、wire、lighting|
|2 头部加载|适配通过|19740 vertices / 38882 triangles，独立自有头；V10 眉睫及审片眼盖片仍非新正式眼球|
|3 三个身体参数|适配算法通过|肩宽、腰围、腿长，HS engine 真实采样，原版 morph 求值；6端点通过，组合最大误差约0.0001333mm，归零0，非全92控制|
|4 三个面部点|适配算法通过|鼻尖、嘴角、面颊；原版 createSculpt，最大误差约0.0011mm，四固定点及170颈环不动，零参恢复、无新增翻转/退化|
|5 眼球眼睑|部分|原版 lidSurface，实际曲线27样点；外接触0mm，球前移1mm壳响应约0.05878mm；未完成完整闭合、旋转/穿插|
|6 骨骼|部分|自建临时57关节，原版 applySkin4/reduceGameRig → Godot 52关节，静息/重置最大约0.000121mm，前臂20°测试；native validateRig 拒绝 custom engine，非生产骨骼|
|7 原创毛发编辑|模块通过|实际头480 guides、20000 followers，HAI5 编解码、梳理/剪切、根贴合约5.76e−8m，48步 guide 动态；未完成 full UI/材质/角色姿态，scalpField 固定24049待适配|
|8 裁片与服装|部分|原创两裁片1306v/2422tri、46 seam pairs、38锚，原版 mesh/weld/contact；锚随身体20mm移动误差1.9e−8m，原生动态求解缺Warp，NeDO未运行|
|9 GLB 静态往返|通过|原版 exportGeometry，GLB→Blender 回导，body53320/head20544 render vertices、tri=86988/38882，坐标0mm、索引 exact、UV最大误差2.98e−8、canonical ID exact；未输出正式骨骼/动画|

验证明细与证据见 Integration_POC_Report.json 和 poc/。通过限定在独立试验范围，5/6/8 部分通过；完整原生编辑器仍阻塞，两个自主资产头颈未连接。

## 4. 逐条决策

1. **直接复用候选**：稀疏 Morph、normals/topology/expand、二维裁片网格、缝边和锚点、BVH、基本曲线编辑、导出表面处理、MCP 协议；依模块许可进一步整合。
2. **适配**：RBF landmarks、眼睑 follower 和牙列、骨架降阶/shape-dependent 权重、头皮语义、衣服测量路径、碰撞代理、skin shader 与 UI 数据流；保留现有92参数。
3. **必须自主**：高质量原始/标准网格、身份/表情数据、生产关节和权重、新头颈接口、材质艺术与解剖场、许可记录。
4. **授权风险**：MIT 仅覆盖原创代码文档及特列三张 Soft Porcelain 图；Epic 数据另有 EULA（可能在特定条件可商用，但不满足免费开源自主核心政策），私有 Student 来源不明、SAFE-Hair 限非商用研究、部分素材 pending、NeDO GPL及原生依赖各有条件。45项 A7/B10/C12/D16；77 安装文件、23 Epic 源条目、146 跟踪资产、182 JS lock / 221 native lock entries。见 Humanoit_License_Audit.json。禁止未经审计引入私有包。
5. **完整编辑器直接复用？** 不可直接换模，原始角色和固定 profile 依赖实际失败；优先拆分可复用逻辑。
6. **能否保留自有资产？** 能，原版通用模块已在实际网格运行，源 hash 未变；完整一体角色仍需接口/眼口。
7. **避免重复开发？** 大量底层数学、毛发/裁片算法、静态导出可避免重写；身份、表情、骨骼美术/权重和最终 QA 不能省。
8. **节省**：约30–40%剩余工程工作量的情景估算，不是实测工时。详细模型见 Development_Time_Saving_Estimate.md。
9. **下一步**：推荐 C，A 粒度逐组件复用；保留 Blender 后端。用户批准后才开始 R1，不覆盖主工程。

## 5. 成果索引

Humanoit_Module_Inventory.json（23模块实际源代码、算法、接口、依赖、成熟度、耦合和运行证据），Humanoit_License_Audit.json、Humanoit_Asset_Dependency_Report.md（资产许可），Humanoit_Topology_Coupling_Report.md（固定拓扑/UV/rig/DNA），HumanStudio_Integration_Options.md、HumanStudio_Asset_Adapter_Spec.md（路线和合同），Integration_POC_Report.json（九项验证），Development_Time_Saving_Estimate.md、Updated_HumanStudio_Roadmap.md（估计、阶段门）。另附实际运行、源码文件哈希、保护 baseline、脚本、GLB、OBJ、Blender 和截图。

**R0 只提交审计和独立 POC，不批准或实施生产迁移。**
