# Human Studio R1 / Batch 3 — Native Body Runtime

**内部验收工程。原 P2.3M 及 R1 Batch1–2 源资产完全保留；尚未进入 Batch 4。**

## 运行
本包的 Native JS runtime 可独立运行，核心不需要 NumPy、Python 服务端、Humanoit 私有 CharacterRuntime、第三方 npm 模块或联网模型。

```sh
node runtime/node-body-runtime.mjs '{}'
node runtime/node-body-runtime.mjs '{"height":0.3,"waist":-0.25,"thumb_length_l":0.35}'
node tests/full_parity.mjs
node --test tests/parameters.test.mjs tests/integrity.test.mjs
node tests/runtime_benchmark.mjs
```

所有输出坐标/尺寸为米。部分指标是角度或比例。具体索引、字段意义保持 Python 原引擎的真实定义。完整参数注册表由原 P2.2–P2.3 JSON/AST 确定性生成，非手写参数列表。

通过 HTTP 本地查看浏览器独立诊断页：

```sh
python -m http.server 8765 --bind 127.0.0.1
# 浏览器打开 http://127.0.0.1:8765/diagnostics/
```

它实际执行全部 578 组原版 Python 参考案例和 Web Worker 状态测试，但**不是 Batch 5 最终编辑器**。可选复现自动 Chromium 测试：在 tests/browser_tools/ 下 npm ci --ignore-scripts，仅测试工具链，再 node run_browser.mjs。真实 Chromium 158.0.8127.0 已实测，测试工具及浏览器二进制不打包。

## API
- createBodyRuntime(reader) 或 createBrowserBodyRuntime(baseURL) 获得独立 runtime。
- model.deform(sliders[,stage]) → {v: Float64Array,h: scalar}；每次从 immutable canonical 计算，缓存返回副本。h 仅为旧 P1.8 头部刚性竖直偏移，不是新头连接。
- model.evaluate(sliders,{measurements:true,nails:true,normals:true,render:true}) 可选择性返回 81 项测量、20 个甲片、顶点/角点法线及按 canonical ID 映射的显示流（X,Z,-Y）。
- model.solve(targets,initial) 用和原引擎相同的测量路径进行真实尺寸求解，支持条件域约束、单一及耦合尺寸；targets 可以为注册参数或原测量别名，米制。
- model.rangeFor、model.createState() 支持参数域、对称开关、事务拒绝、撤销重做、预设保存/恢复。状态模型与 Body Lab 实际 float32 面板量化一致。
- body-worker-client.mjs 为浏览器 UI 预留 worker 异步调用；revision 判定结果是否最新，全部最终法线仍高质量计算。
- optional humanoit-adapter.mjs 复用 pinned MIT 原版 Float32 稀疏 helper，仅适用于线性预览通道；与 Human Studio 实际非线性/耦合/反求保持隔离。它不能替代权威形变。
- production:true 会明确拒绝内部未清权资产。

## 实际验证 evidence
- Morph_Parity_Report.json：完整 578 组 Node 对照，486 个合法、92 个应拒绝，全通过。包括全部 92 ID 的 276 个边界和中间状态、128 组合法多参数随机组合、专项非线性及左右差异、33 次物理尺寸反求。
- tests/Browser_Parity_Report.json & Browser_Runtime_QA.png：实际 Chromium 运行相同 578 组，无 Python 后端；Worker 最新 revision 验证、拒绝、重置与角点法线归零。
- tests/Normal_Update_Parity_Report.json：Blender 4.3.2 实际重新计算自定义法线，134 条锐边保留，8 组形态。中性法线逐位一致；形变后法线高精度重构 (非逐位相同)。
- tests/quality/Strict_Quality_Parity_Report.json：19 组真实运行输出与原 Blender BVH 验证完全一致，未出现新非相邻候选接触、翻转、退化或旧颈部间隙。不是所有 486 状态的逐面 BVH。
- tests/visual/R1_B3_Actual_Foot_Parity.jpg：Python 与 JS 同一非对称脚趾预设，使用 Blender 同机位脚部选择区域灰模，顶点完全一致、渲染无不同像素。不是新增脚部雕刻，也未用甲片或原始自定义法线装饰对比；继承源美术问题不在 Batch 3 修改。
- Runtime_Performance_Report.json：真实 CPU 工况。纯几何轻量；全质量角点法线约 0.17–0.2 秒，Worker 避免主线程阻塞，但未承诺编辑器 60 FPS。GPU、批量网格、最终实时渲染性能待 Batch 6。
- reference/fixtures.json + reference/geometry + reference/nails：独立 Python 参考，存储为 gzip Float32 位移。最大误差应结合参考编码（最大约 3.725e-9 m），不可误认全状态逐位 f64 比较。基准原始源文件哈希一并保存。

## 复现原模型源导出与 Blender 质检
使用原始已交付的 HumanStudio_R1_Batch1-2_INTERNAL.zip (SHA256 19530a0d344c54e5a2d3249359cc61af81d281cdf47e0877697cef84d3375bb5)，解压到同级 R1_input；源根为 R1_input/HumanStudio_R1/assets/bundle/body/core/Human_Studio_Core。
- python tests/prepare_frozen_mesh.py SOURCE_BUNDLE
- python reference/generate_reference.py --core SOURCE_CORE --output reference
- python reference/verify_reference.py --help / 查看脚本参数；原 59 源文件和 972 payload 已核验。
- 各 module 测试目录包含确定性导出及实际独立 parity，详见相应代码；测试参考源必须使用原包版本。
- node tests/export_quality_cases.mjs 后，Blender -b --python tests/quality/strict_compare.py -- SOURCE_CORE ABSOLUTE_TEST_QUALITY_DIR 运行原始 BVH；Blender -b --python tests/visual/render_foot_comparison.py -- SOURCE_CORE ABSOLUTE_TEST_VISUAL_DIR 重渲染同机位证据。

## 下一批
Batch 3 身体运行时功能及回归技术通过，尚无用户本批验收。获得批准才进入 Batch 4：模块化头身装配及审核通过的 Humanoit 适配组件。V2 头部拓扑未冻结、170 与 294 点颈部不匹配的实际问题仍待处理。正式眼口、皮肤连续性、骨骼、动画、服装及动态组织系统均未提前开发。源素材权利尚未全部确认，全部内部用途。
