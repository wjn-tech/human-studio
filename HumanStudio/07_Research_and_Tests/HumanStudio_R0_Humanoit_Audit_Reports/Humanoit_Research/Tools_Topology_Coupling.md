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
