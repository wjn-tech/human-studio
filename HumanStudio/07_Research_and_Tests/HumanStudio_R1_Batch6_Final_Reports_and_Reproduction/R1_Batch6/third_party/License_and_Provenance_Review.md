# R1 Batch 6 | 资产、来源和商业授权复核

## 核心结论

R1 B6 是内部编辑器优化版本，不是商业发行许可的获得。原 45 个资产（752 个文件）仍然按 R1 B1–2 的原始清单标记 internal-only。B6 未新增人物模型、材质、Morph 数据或 AI 权重。编辑器达到工程阶段的功能验证，不代表新头模、颈部、眼口及相关材质获得最终美术验收。

### 分开记录两条人物美术来源

- 身体：初始 AI 三维重建模型 20261221004810_3d2db7ae.glb 的既有项目来源，经 P2.3M 内部母版和后续 R1 抽取传承。未重新下载原始 AI GLB，具体生成服务、模型版本、输出商用权和参考图版权尚未确认；身体及派生纹理/指甲/形态数据继续 internal-only。
- 新 V2 头部：原始用户资料文件 20261222130955_b8f52e94.glb，项目文件引用 ID libfile_fde3_f-8cb0884a382c8191b1e27e010b78ace9_e0bdaaea1c6c819181fa1d31399cc7a1。当前 R1 实际冻结候选从 Female_Head_Canonical_V2_UV_Refined.blend 提取；本次审计未重新取得、未重构原始 GLB，未确认其 AI 生成商、模型版本、真实原始许可证或参考图片权利。不得从身体、旧头模或用户提供文件这一事实推定 V2 商业权利。新头部来源须作为独立审核项。

商业化之前必须确认各自对应的生成工具及版本、当时生效的输出条款、输入/参考素材权利、训练或输出约束、衍生资产的游戏内分发权和必要署名。这是阻断商业发行的实际缺口。

## 代码复用与可分发性

仅复用已由 R0 确认、实际核对固定提交 7c9c8984a696cb7cc65d9bc0a5bf421b79cc6da4 的 MIT 原创通用代码。8 个原始代码文件：可选稀疏 Morph kernel、6 个网格/灯光/线框模块、作为静态导出来源的原始 bake.js；原文件逐一比对官方仓库归档原始哈希。派生 export-geometry.mjs 保留精确函数片段，拆除了私有素材/着色路径。完整 MIT 通知保留。该授权只覆盖这些代码，并不自动覆盖项目其他素材或 AI 模型。

Three.js 固定 0.181.2，锁文件 integrity 与 R0/B4 一致，6 个必要文件严格选出（core/module、OrbitControls、GLTFExporter、LICENSE、package.json）；没有捆绑未经审计的例子、解码器、可选原生包。原始许可证要求随复制/发行代码保留。B6 优化仅针对 Human Studio 自有胶合代码、网格法线、编辑器和资产加载器具体 fork，所有旧代码版本保存于分离的源历史。

测试工具 Chromium/Playwright/Blender/Python/NumPy 等不作为生产依赖附带进便携 ZIP，版本及 npm integrity 记录在 License Registry。运行所需 Node.js 20+ 与现代浏览器由用户环境提供，不附解释器或浏览器二进制。

## 排除项与技术边界

未引入 Humanoit 私有 CharacterRuntime、student 模型标定、私有 Materials/Library、Epic MetaHuman DNA/骨骼/Morph/皮肤、SAFE-Hair 非商用权重与 USC 数据、NeDO 未查明授权的 checkpoint 或原生物理求解器。当前 V2 预览依然是独立候选头部，不能声称已经修复新颈部/眼睑/口腔；头部源贴图仅做原有资产归档，未套旧脸纹理。无正式骨骼权重、表情、服装或毛发模块生产验证。

内部编辑器采用 loopback-only 本地静态服务，保留精确白名单、文件大小/哈希核验，请求路径约束、Host 约束和跨站拒绝。禁止公共托管和商业发布。所有代码可商用的结论与本项目人物资产尚未清权的结论并存，不相互替代。

## 可复现工具

- audit_baseline.py：原 B5 ZIP 完整 SHA、每个归档文件和解压文件的 SHA，原 45 个资产/752 个文件，明确排除局部 QA 自动生成且未列入原清单的 Python 缓存。
- build_license_registry.py：逐资产记录、原始源码和 MIT notice 比对、Three 精确依赖、QA 依赖单列。
- finalize_release.py：仅允许批准的 B6 指定源代码改动，冻结旧源/清单，重新生成隔离分支清单及启动器固定 SHA，保留全部原始人物数据字节并验证最终 ZIP。
