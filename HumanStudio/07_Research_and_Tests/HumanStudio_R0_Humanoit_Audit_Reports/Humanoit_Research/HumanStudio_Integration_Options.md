# Human Studio R0 集成路线决策

审计版本：Humanoit 1.2.0，commit 7c9c8984a696cb7cc65d9bc0a5bf421b79cc6da4。以下是技术评估，不是已实施的架构迁移。

## 结论：推荐 C，但按 A 的粒度落地

把 Blender 留作专业美术、雕刻、拓扑、贴图烘焙和质量复核的后端，把经过审计的 Humanoit 通用算法及其编辑器思想提取到实时前端。先完成面部、眼口和自主骨架适配，再考虑更大 UI。不要直接把原生 character loader 当作自主人模的运行时；不把当前 V10 拉回 Epic 拓扑。

|维度|A 模块级迁移 / Blender|B 直接 fork 整体编辑器 + 换角色|C Blender 后端 + 独立实时前端|
|---|---|---|---|
|美术质量|高，完全沿用已有母版|高风险，强依赖原生校准和资产|高，后端母版和前端预览分层|
|开发成本|中，逐个工具重写嵌入|高且不确定，要拆 loader、worker 和固定资产|中等起步，逐步降低整体成本|
|代码复用|高价值纯函数/算法，UI 低|表面高，但大量与模型、UI 耦合|算法高，UI 按组件选取|
|商业授权|容易隔离第三方资产|原私有 Student、Epic、research 模型风险高|通过资产清单、依赖白名单和模块边界隔离|
|技术风险|中低；插件宿主与 JS/ Python 桥接|高；直接换网格实测阻塞|中；要建立明确的数据合同|
|性能|Blender 交互与 Python 速度依功能|Web Worker / WebGL，但固定模型加速不直接迁移|前端稀疏 Morph + 后端专业烘焙；实际 GPU 性能未测|
|跨平台|Blender 支持的平台广|浏览器广，Companion/native Solver 分平台|前端 WebGL 跨平台，native backend 可替换|
|可维护性|稳定但跨语言重复|fork 上游频繁变化、私有依赖耦合重|固定版本、独立适配器、纯模块升级|
|游戏引擎兼容|Blender 导出成熟，需自主 rig|内置 Epic rig 目标未适配|GLB 表面往返已证，独立 rig 转 Godot 试验通过|
|软组织扩展|可将 XPBD/FEM backend 单独模块化|原生胸臀代理和角色权重绑定|独立代理物理层 + 高分辨率表面映射|
|AI 自然语言|独立 MCP/JSON，需新 UI|原 MCP 已实现，但权限和角色 schema 各自绑定|复用 MCP 权限和命令合同，不传私有资产到外部 API|

## 直接可复用的核心算法（仍需产品许可证检查）

- 稀疏 Morph 求和、mesh normals/topology/expand、静态 Lighting/Wire，导出 UV seam split。它们已在自主网格上直接调用，非重写替代。
- RBF / 局部雕刻求解数学工具：已有三点约束 POC；新头自有权重及基底必须重新建。
- 多边形裁片网格、缝边配对、锚点 barycentric/BVH、曲线 groom 的原生编辑数学。已在实际头/身做模块级验证。
- 程序化牙列、局部眼睑曲面 follower、关节转换、LBS 以及 XPBD 内核；各有测试，仍需角色适配。
- 本地权限/MCP 通讯协议、UI 通用控件、项目序列化思想；需切断原角色/DNA 依赖，不直接复制专有内容。

## 必须适配

- 头部 landmarks、局部基底、Morph 数据和参数语义；把 RBF solver 与固定 head archive 分离。
- 测量定义和安全域：使用现有 HS 身体参数引擎真实测量，复用求解基础结构而非复制默认体型。
- 眼睑内层、旋转中心、口腔结构、头颈 interface（170/294 边界及身体变形同步）。
- 身体骨骼关节定位、局部朝向、蒙皮权重及正确性修正；降阶/导出可复用。
- 毛发头皮 scalpField 的硬编码 24049 截断和人体尺度，耳/眉/头皮区域映射；工具源代码内许可证提示须根据确切来源的可商用审批记录处理。
- 衣服拟合测量路径、手臂和躯干遮罩、碰撞代理以及动态求解；静态预摆放≠真实穿着模拟。
- 材质保留 P2.3M 节点/贴图策略，重建新头部区域图、SSS、normal bake、UV 对齐和各组件材质；不直接套 Epic 光学/纹理。

## 必须自主开发或保留

自主母版、全部自有身份和骨骼动画数据、面部表情/修正库、面部美术质量、头颈接口及验证、软组织解剖权重和物理代理、商业资产来源记录。外部模型和素材不清晰时逐项阻断。

## B 路径的实证阻塞

当前版本官方 npm dev 缺少经过 SHA 校验的 PrivateAssets/CharacterRuntime、Materials 及 Library 等。独立 browser adapter 对原生 createStage 动态导入实际收到 Local character data unavailable；原版 solveFace 校验 24049 顶点，实际 HS 19740 失败；原版 validateRig 拒绝 custom engine。公开 Web build 成功不能替代完整模型编辑校验。改写这些私有格式甚至伪造输入都不是正当捷径。

## 用户决策建议

选 C，采用保守 A→C 渐进策略。R1 先把通用代码列为候选依赖，通过 License Audit A/B gating，单元测试和自主资产 POC 再进入模块集成。不动当前 Blender 母版，不延后 P2.3R 眼口和颈接口美术任务到某个不可控新架构。需要明确批准后方可合并任何生产代码。
