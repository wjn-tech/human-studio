# Humanoit 拓扑耦合总审计

## R0 结论及耦合图

任意 glTF 网格可作为普通渲染对象，但不能直接替换原生 Humanoit 编辑器角色，native runtime 的模型、参数、骨骼和材质存在固定合同。源码实证：

- src/head/index.js:85–86：body anchor 54412×3 固定检查；src/head/archive.js:3–4：HEAD 24049、JOINTS 870、TEETH 4246、EYE 770、LASH 2144。
- private Student runtime 还依赖 model.json、calibration.bin 与多个固定角色权重，旧 Epic pack 也有固定 DNA、UV、原始角色及绑定结构。不伪造 private manifest。
- src/character/export-surface.js 假定每一对三角属于同一四边面。HS 混合四边/三角网格不可强制走该接口；R0 独立 static exportGeometry 支持自己的渲染三角/UV split，不改 canonical。
- 原 native solveFace 对 HS 顶点数实际报 Invalid head points；native validateRig 拒绝 custom engine；browser createStage 返回 Local character data unavailable。
- 模块边界实证：morph、normals/topology/expand、exportGeometry、createSculpt、lidSurface、applySkin4/reduceGameRig、原创 hair/cloth 部分函数确实运行在自有数据上。

```mermaid
flowchart LR
 A[HS Art Master / Canonical Body + Head] --> B[HS independent asset adapter]
 B --> C[Own vertex IDs / UV / semantic regions / parameters]
 C --> D[Sparse morph + RBF + local solver]
 C --> E[Own skeleton, skin, face/eye/oral, neck mapping]
 D --> F[Render triangle, UV seam mapping]
 E --> F
 F --> G[WebGL editor + surface GLB export]
 C --> H[Hair roots / garment anchors / physical proxy]
 H --> G
 I[Private student and calibration packs] --> J[Humanoit native character loader]
 K[MetaHuman DNA + fixed 54412/24049/870] --> J
 J --> L[Native full editor / fixed face, rig, UV]
 K -. excluded as core under HS policy .-> A
```

以下包含核心与工具模块源码耦合证据。
# Humanoit 人体/头部核心拓扑耦合审计

版本：公开 Git commit 7c9c8984a696cb7cc65d9bc0a5bf421b79cc6da4，package 1.2.0。实际源代码与独立合成单元测试；未获取缺失的受限制人体资产。源码存在 ≠ 已通过美术验收 ≠ 可直接运行于 Human Studio (HS)。

## 1. 关键结论

Humanoit 原生人体并不是“任意网格输入、自动成为完整参数化人体”的引擎。完整人体参数、拟合、脸部形态、骨骼和蒙皮均依赖 Epic/MetaHuman 对应资产的索引与训练结果。应建立独立 HS adapter，而非将 HS 拟合成 Epic 网格。

- src/head/index.js:85–86 检查全身 welded body anchor 长度为 54,412×3；src/head/archive.js:3–4 固定 HEAD=24,049、JOINTS=870、TEETH=4,246、EYE=770、LASH=2,144。22 个脸部局部区域使用固定顶点及 PCA 行。
- src/character/browser.js 按 manifest revision/hash 获取数据；src/character/session.js:4–18 的隔离会话需要 model.json/calibration.bin/layout.bin/lining.bin 及 body/face/skinning/pose/detail 五套 student layer；不能通过导入任意 OBJ 自动生成。
- src/character/direct.js:1–52 私有直连组件 body/face/fitting.v8、skinning.f32、pose.f32、surface/layout 等。直接模式有拓扑布局假设，包括封闭 genus-zero quad 表面分支。src/character/isolated.js:9 验证 30 个轮廓、headCount、raw names、student 绑定及关节结构。student 是低秩线性预测编码和校准，不是可换拓扑自动学习的模型。
- src/head/coupling.js:5,68 强制 27 shared joints，前 24,049 个顶点为头部，邻接顶点 index≥HEAD 用于连接边界；src/head/weld.js:33、src/head/projection.js:6 另用固定4个投影锚点（9958、15954、2949、2970）。HS 独立头身边界不能直接替换。
- src/rig/combined.js:55 采用 27 shared / 843 unique facial joints；342 body + 870 face - 27 shared =1185 joints；src/posing/skin.js:8,31 权重预测头部字段要求 54,412 vertices /342 bones/243,038 entries/16 coeffs，并使用15 globals。不是通用自动绑骨。
- src/conform/topology.js:27,53 模板及 UV 对应；src/conform/face.js:25、src/conform/fit.js:137 将参考几何拟合至原模板；src/precision/solve/step.js:19 folded 默认原生24,049顶点。输入 HS 为参考，不等于保留 HS canonical。

## 2. 图：原生数据耦合与建议适配路径

```mermaid
flowchart TD
  MAN["character manifest/archive"] --> SURF["Epic body 54412 welded vertices / quad / tri / UV layout"]
  MAN --> STUDENT["body face skinning pose detail / learned or sparse layers"]
  SURF --> TAPES["fixed tape anchors / 30 measures"]
  SURF --> MASK["Native mask / mirror / semantic IDs"]
  SURF --> FACE["prefix 24049 head / 22 PCA patches"]
  STUDENT --> MORPH["body shape / rig / skin"]
  TAPES --> MORPH
  MASK --> MORPH
  FACE --> RBF["Face landmark / sculpt / presets"]
  MASK --> RBF
  FACE --> EYES["Eye lid jaw teeth native slices"]
  FACE --> RIG["facial rig 870 joints"]
  MORPH --> RIG
  RIG --> WELD["27 shared joints / head weld"]
  RIG --> POSE["FK IK retarget corrections"]
  MORPH --> POSE
  POSE --> DYN["Soft tissue / contact / support"]
  MASK --> DYN
  HS["Independent HS body head UV morph neck"] --> ADAPTER["Own topology semantic joints mappings"]
  ADAPTER --> GENERIC["Extract sparse morph / section / RBF / IK / XPBD kernels"]
  GENERIC --> HSOUT["Preserved HS canonical and art"]
```

## 3. 具体耦合与解除方案

| 耦合项 | 代码证据 | 不改 HS 网格的处理 |
|---|---|---|
| 顶点数量和索引 | head/archive; head/index; posing/skin header | 坚持 HS 各自 vertex order/hash，位移、权重、语义重建 |
| 面连接和三角化 | character/surface.js:3,15,46；layout/quad diagonals；sampling | 自建三角化和半边邻接，保留原面；不得移植 Epic triangle indices |
| UV/layout | character/surface.js 的 baseIndex、展 UV 焊回源、layout tiles；conform/topology | 保留 HS UV；重建 render row→canonical map，独立处理材质 seam |
| 身体语义 | epic/archive masks, sculpt/contour/torso, tapes | HS Region Map/Landmarks/measurements 权威；建立转换接口 |
| 脸部语义 | head/landmarks.js 固定 ID、mirror；head/sculpt PCA；precision offsets | 重建标志点/连续遮罩；RBF 算法可复用；PCA、眼嘴数据自主生产 |
| 骨架和蒙皮 | rig/combined；head/rig；posing/skin | 自建 HS 骨架命名、局部轴、关节参考，再移植 FK/IK/LBS、导出降阶 |
| Morph/校准 | epic/shape；character/student；head/identity | 原现有 HS 参数系统完整保留，native 数组不能直接复用 |
| MetaHuman/Epic | character/session, direct, isolated；archives；face-fit-model digest | 不引入 native 文件；授权另审；抽取可剥离源码 |
| 比例和坐标 | epic cm→m、Y-up; head/ocular mm y baseline1600 | HS Z-up/-Y front，集中验证单位与轴转换，不抄原生身高和眼球常数 |
| 头身联动 | head/coupling/weld/projection；prefix、shared joints | HS 自己的独立颈部接口；不能以 native welded range 替代 |
| physics | epic/tissue、soft-body；dynamics/engine | HS 自主代理、绑定/语义；复用 solver；避免重力重复计算 |

## 4. 复用类别（技术判断，非商业许可结论）

- 优先摘取：src/character/morph.js 稀疏 Morph；src/epic/tapes.js/sampling.js 截面采样核心；src/epic/solve.js 约束 Cholesky；src/head/precision.js Wendland RBF；src/rig/game.js 已有骨架降阶；src/rig/reduce.js 权重优化 kernel；src/posing/contact-pose.js 接触点姿态映射；src/epic/tissue.js 四面体 stable Neo-Hookean XPBD。
- 重建数据并适配：面部雕刻/平滑、身份管理、表情通道/PSD、程序化牙列/咬合、肢体 IK/动作迁移、软组织 proxy、接触压力。这些代码共享 native region、骨骼、layout 或坐标。
- 必须自主生产：HS canonical 头/身、标志点、语义和身份/表情库、骨架、蒙皮、眼睑口腔和新头颈缝映射、组织材料及物理代理数据、依赖原生资产的训练权重。
- 不宜做：利用 native conform 将已确认的 HS 美术资产拟合成 Epic canonical；勿复现 hm08 路线失败的美术取舍。

## 5. 建议 HS 适配协议（设计，不冒充完成）

Mesh：canonical hash，rest positions[N,3] 米，运行三角化，保留原始 quad connectivity/loop UV，render vertex→canonical index。
Region：HS 连续区域权重、landmark barycentric 描述、symmetry map、局部 frame；绑定拓扑 hash。
Parameter：HS 参数 ID、单位、soft/hard/conditional range、测量反馈和归一化；不暴露 Epic raw 名。
Face：HS landmark 映射、眼口锁区、颈部 pin；RBF 使用 HS 单位，修改后重检眼球。
Rig：joint names/parents/bind transforms/weights CSR，映射导出 profile；没有 skeleton 资产就不能声明已迁移。
Neck：HS neck mapping 权威，双边映射、切线/法线、身体参数变化重算。
Physics：独立 proxy tets、attachment、artist material params、surface weights；静态 settled rest 与动态增量分离。

## 6. 实际测试

独立 checkout 安装 Node 依赖后运行 10 份测试文件。共45项：44 pass、1 fail。失败在 tests/survey/surface.test.mjs 导入即 ENOENT /home/agent/Humanoit（native Epic 数据依赖），并非几何算法断言失败。详见 core_algorithm_tests.log：

```sh
node --test --test-concurrency=1 tests/character-runtime/arrays.test.mjs tests/character-runtime/student.test.mjs tests/character-runtime/mesh.test.mjs tests/character-runtime/topology.test.mjs tests/dynamics/probe-volume.test.mjs tests/rig/game.test.mjs tests/posing/contact-pose.test.mjs tests/character-runtime/centered.test.mjs tests/survey/surface.test.mjs tests/head/precision-layer.test.mjs
```

实际通过 packed mesh/typed arrays、student 预测、局部精确形变 handles（合成 native-size fixture）、Mixamo/Godot/UE5 已有骨架降阶（合成有骨骼命名输入）、姿态接触点传递及 probe volume conservation。不能扩大解释为 HS 实体高质量脸、人体、骨架或完整软组织模拟通过。15 模块源码锚点、算法、数据、依赖、成熟度及测试覆盖另见 Core_Module_Inventory.json。

### 补充测试（独立执行）

- node --test --test-concurrency=1 tests/head/dentition.test.mjs：15/15 PASS，包括两套程序化牙弓、牙龈根、滑动咬合、牙齿独立控制、舌头、颜色及便携导出。这是可复用性较高的实际证据，但不代表 HS 真实口腔无穿插。详见 core_dentition_tests.log。
- node tools_test/tissue-synthetic.mjs（从研究目录运行）：1/1 PASS。独立单四面体初始体积1.0，压缩为0.6，30步迭代及体积投影恢复1.0且 minJ=1.0。证明 kernel 在无 native 人体数据时可运行，仅最小数学测试。详见 core_tissue_synthetic.log。
- 合计：59 PASS、1 native-data import FAIL，另 1 自建单四面体断言 PASS（60 pass, 1 fail）；与独立 POC 的人体资产运行结果须分别报告。


---

# 工具侧独立耦合审计

# Humanoit R0：毛发、服装、材质、导出及编辑器耦合审计

审计基于公开仓库 commit `7c9c8984a696cb7cc65d9bc0a5bf421b79cc6da4`（package 1.2.0），未更改 Human Studio 主工程，不获取私有人体资产。源文件及函数、运行证据详见 Tools_Module_Inventory.json。

## 复用边界

|模块|可独立复用的部分|主要资产耦合|集成建议|
|---|---|---|---|
|毛发|原生曲线、笔刷、锁发、裁剪、卷曲、游戏毛发/Alembic 编码；轻量动态预览|24,049 顶点头部区间、固定高度/头心、耳代理、16642 fallback、动态 follower 的 4 个固定顶点|保留 HS；建立 scalp/耳/颈区、头部局部坐标、重心/三角形锚定和独立许可策略|
|裁片|二维单位/二次曲线、边界采样、三角化、参数及 GUI 交互|第 4 项腰围/腰高专用测量、手臂语义区域、固定纵向截面和 neck_01|将 HS 实测尺寸和语义区域桥接并校准默认裁片位置|
|缝合|独立裁片缝边、共同采样、焊接粒子、保留 UV 缝|主要是裁片自身索引，不依赖人体拓扑|优先端到端验证基础缝合，复杂褶皱和 tack 单独回归|
|布料|通用三角 BVH、轻量预览、原生模拟请求格式|拟合和碰撞裁剪坐标系；原生平台依赖与授权|自有碰撞代理，后续验证完整原生 solver；预览不等于高质量 cloth bake|
|材质|微表面、贴图组装、SSS 算法、可泛化烘焙|固定顶点数 .skin 光学属性、Epic UV/材质槽/区域/LOD|保留 P2.3M，重新生成 HS region/optics/UV 相关的数据|
|导出|Three GLTF/OBJ、通用 mesh compaction 及权重绑定基础|stage.figure 与默认 rig、MetaHuman ARKit poses、baseIndex 与材质结构|HS 数据模型 → 通用 exporter；不要伪造兼容 ARKit|
|UI|DOM/CSS 外壳和特定 widget|Project v3 engine 仅 epic/momentum，默认参数、骨骼名、项目 schema|混合式 C，先验证独立 HS backend+实时前端；整套编辑器不是仅替换 GLB 即可使用|
|MCP/AI|本地桥接、命令验证、授权和进度|默认引擎 enum / 命令 ID；可选远程 API 和专用 AI 模型|移植本地权限协议、增加 HS 独立 schema；远程付费 API 不进入免费核心|

```mermaid
flowchart LR
  HS[HS 冻结身体/头部/UV] --> A[独立资产适配接口]
  HS --> M[HS P2.3M 材质与测量/参数]
  A --> S[头皮/耳/颈语义与三角锚]
  A --> C[低分辨率碰撞代理]
  M --> P[真实尺寸和区域字段]
  S --> H[原生 hair guide/brush/follower]
  P --> D[原生二维裁片和缝边]
  D --> W[独立缝合/焊接/布料]
  C --> H
  C --> W
  A --> X[独立 GLB/OBJ export]
  M --> UI[新 HS 编辑器状态/参数 schema]
  H --> UI
  W --> UI
  UI --> MCP[本地授权 MCP]
  E[私有 Epic 数据/固定索引/原引擎资产] -. 不集成 .-> UI
```

## 必要的资产适配契约
1. 米为单位。Blender Z-up/-Y front → Humanoit Y-up/+Z front：`(x,y,z)→(x,z,-y)`（保持右手坐标系；顶点 ID 不变，仅导出三角化副本）。返回 Blender 使用逆变换；哈希校验保留资产。
2. HS Body/Head canonical 各有独立版本和哈希。三角 ID、重心权重、UV、附件 ID 要随版本存档，不建立默认 Epic 索引对照表。Hair root、cloth anchor 应引用资产 ID+三角索引+重心坐标+局部方向。动态 follower 4 个硬编码索引必须用 HS landmark 语义替换。
3. 真实测量输出 cm，HS 单位显式标注。为服装 waistHeight 提供真实 HS 腰截面；不可默用 stature*0.00615 伪称腰高实测。肩/臂/髋/颈及碰撞语义通过独立 adapter 字段提供；原固定 X/Y 阈值改为局部尺度/标志点定义。
4. Material semantics：HS 自有 skin、眼、唇、牙龈等区域重建。不能向 HS 加载默认 `.skin`（n*2 bytes 精确长度依赖）或默认几何相关 normal/displacement。UV 不动。
5. UI/MCP 项目状态增加显式 `human_studio` 引擎类型与参数 registry/version/conditional range、附件 manifest、模型哈希和权限；远程上传默认关闭。
6. 原始毛发 recipe/衣片作者身份、授权和来源写入 manifest。原代码 `researchHair` 对 strand-only 自定义毛发可能默认生成 “research only” TERMS；独立、可核查的原创数据应建立明确来源分类和独立导出规范，不得直接删除第三方限制信息或以 MIT 代替实际资产许可。

## 运行证据
- 18 组上游测试文件、52 项记录：48 通过，4 导入即失败（pattern-gathers、pattern-spacing、pattern-tacks、clothing/export）。失败来自 `src/epic/tables.js:39 → services/epic-data.mjs` 私有目录 ENOENT，并非算法已验证通过。详见 `logs/tools_modules_selected_tests.log`。说明即使低耦合算法也要切断静态 import 级联依赖。
- Test7 原生算法独立 POC：实际 HS UV refined 新头部 Blender 4.3.2 导出三角副本（19,740 顶点，38,882 三角面），原创 synthetic locks，经未修改的 native `authorHair/projector/fitShape/commitShape/children/scalpField/simulate` 产生 480 guides、20,000 followers；480/480 roots 到实际网格最大距离约 0.000118 mm，原 fallback ID16642 命中 0；宽 8%/长 30 mm 调整根位置漂移 0，最大引导点位移 30.892 mm；160×96 scalp field，13,814 非零，120 步动态均有限。源坐标/三角哈希前后一致。脚本/数据见 `tools_test`；仅原生头部毛发编辑基础链验证，不是完整绑定、实时 UI 或合法成品导出验证。
- 轻量 cloth sheet 重力、释放、抓取、动态碰撞体的 synthetic 测试通过，普通缝边共享粒子且保持 UV 的 synthetic 测试通过。原生 NeDO/Warp bake 尚未跑通验证。
- material-layout 与 screen-diffusion 仅 mocked 流程测试通过，不是实际 GPU skin 渲染。毛发 GLB/Alembic synthetic 套件通过。MCP 本地握手、权限、schema、busy 状态、discovery 和 progress 通过，不代表 HS UI 已接入。

## 路线判断
最具复用价值是毛发核心、二维裁片+缝边、通用碰撞与本地 MCP。纯通用算法工作量可显著减少，但 editor 资产耦合、毛发和服装生产级拟合、面部美术以及身体语义映射仍需自主验证。按模块引入（A），中期过渡混合（C）；暂不推荐直接替换整个 editor（B）。不使用非商业 SAFE-Hair 权重、USC HairSalon 内容或来源未确定的默认资产；原创 MIT 源码仍须尊重依赖 Apache2 等独立声明。

- Test8 原生裁片独立 POC：实际 HS P23 own body.npz 43,642 顶点/86,988 三角；原 HS measurement engine 腰围实测48.5987 cm、腰高1.150m，身高169.9937 cm。未修改原生 createPattern/meshPattern/weld/bodyColliders/updateAnchors，裙2片736顶点/1332三角/36缝对/26 anchors；上衣2片547顶点/959三角/32缝对/12 anchors，所有坐标有限且索引有效。对距体≤75mm的采样顶点均无>0.1mm穿入，最小外侧间隙约4mm，裙65顶点超查询范围；锚随刚性平移残差≤0.000042mm，原坐标及索引哈希不变。未验证全三角碰撞、衣片自交、缝合动态及专业布料求解，且未映射手臂区域 masks，仍依赖原固定截面阈值。证据见 `tools_test/HS_Pattern_Native_POC.json`。
