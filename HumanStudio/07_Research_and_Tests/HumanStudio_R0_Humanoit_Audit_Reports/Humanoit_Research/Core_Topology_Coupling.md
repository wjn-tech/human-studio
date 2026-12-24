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
