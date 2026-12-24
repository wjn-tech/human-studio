# Human Studio R0 后建议路线（待批准）

当前冻结点：P2.3R Batch 2 V10 UV Refined，当前 P2.3R 后续 Batch3 尚未开始。此 R0 是独立审计与试验，绝不自动合并主工程。

## 决策 Gate R0
- 用户审阅九项真实 POC、License Audit 和三种集成方案；选择是否采用 C。
- 确认允许商业复用的具体代码/资产清单，不根据 MIT 仓库标签推导全部数据权利。
- 通过后建立独立版本控制分支和清晰的 vendor notice、commit pin、依赖审计和回归基线；未批准则保持原 R0，继续原 Blender 路线。

## R1 — 通用接口与实时前端最小底座（建议优先做）
- 采用 Asset Adapter Spec，保留 body/head canonical 与原创材质的版本、哈希、语义及单位。
- 给 HS 身体参数 92 IDs 提供自己的本地 API；从已验证三参数扩展到全库的 shape keys / sparse delta preview 和 authoritative engine fallback。测量、约束、组合、reset、颈接口测试不跳过。
- 将 R0 的 WebGL adapter 原型升级为受控的正式开发前端，复用 Humanoit 合法的纯函数和少量通用 UI；不 fork 私有数据加载器，不使用真实远程 AI API。
- Exit：所有身体参数/UV/几何回归、离线运行、可撤销、错误提示、主工程保护通过。无生产模型替换。

## R2 — 继续原 P2.3R Batch3/4（专业美术仍是优先任务）
- 以当前 V10 头为唯一美术几何基准；应用通用 lidSurface + 自主眼球和眼睑语义，真实 blinking/orbit 接触检测，口腔复用生成算法时适配位置/牙弓/舌，头170点→身体294点 neck interface。
- 重新建立新头语义及移植材质，原 P2.3M skin architecture 保留；旧头几何相关 normal/displacement 不盲目套用。身体全参数回归。
- Exit：用户美术验收、灰/真实材质对照、接口动态/静态安全。未经批准不开发成批身份库。

## R3 — 自主面部参数化、独立骨骼与表情
- 重建自主头部语义基底，先鼻尖、嘴角、脸颊，再精细区域和表情正确性；RBF / local sculpt + protected regions。
- 建独立正式身体关节骨架/蒙皮权重，不使用 MetaHuman 数据；基于已证原版 applySkin4/reduceGameRig，验证转 Godot/UE/Mixamo 的自身 rig，不靠临时57关节假称可生产。
- 骨骼姿态、脸部表情、组合纠正、眼口和头颈动态测试后再进入角色身份库；美术质量仍优先。

## R4 — Hair Lab 与 Clothing Lab（并行，仅使用已许可组件）
- 先原创毛发/毛发许可来源分类、HS 头皮贴附、梳理/剪切、体型变化接触；动态毛发模块的 24,049 截断及坐标/60mm尺度限制需要适配。
- 自主纸样、body测量→裁片、seam焊缝、绑定/锚随动，后续自由/付费无关的合法 native cloth solver 专项验证（Warp 当前未安装，不计通过）。
- Exit：真实不同体型、姿态、材质的连续碰撞和可见品质审核。普通 garment prefit 不是布料模拟完成。

## R5 — 独立软组织物理和运行时/游戏集成
- 真实低分辨率体积代理/组织附着，加 XPBD 或独立 FEM，基于自主权重；不把整套高密网格投入求解、不宣称医学还原。
- GLB 的 canonical-ID、UV、坐标、渲染分裂映射保留，生产 skin/animation/material/export/runtime 正式测试，GPU 与 CPU 实机性能基准。
- MCP/AI 仅在有用户许可的本机数据和合法运行模块中调用；必须能显示实际参数、拒绝冲突、追踪操作、禁用远程 API。若未来支持云服务另行提权/授权。

每阶段都提交可重现资产、脚本、回归和审片。**本报告不是实装批准；任何生产迁移均等待用户决策。**
