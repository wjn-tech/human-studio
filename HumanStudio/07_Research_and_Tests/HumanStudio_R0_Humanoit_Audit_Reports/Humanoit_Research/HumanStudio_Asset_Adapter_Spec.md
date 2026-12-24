# HS 自主人体资产适配合同（R0 草案，不冻结）

## 1. 数据层的单一真源

- Body Art Master、Body Canonical、Head Art Master V2、Head Canonical V2 都是独立资产。当前 body 43642 vertices、54627 polygons、86988 triangles；head 19740 vertices、19710 polygons、38882 triangles。各自原始 UV、顶点连接、顺序、母版文件哈希存档。原始头有意开放眼、唇、鼻孔和颈接口，禁止将渲染盖片当作正式眼口。
- 资产文件强制包含 schema_version、asset_id、canonical_version、units=m、axes、topology_sha256、vertex_index_hash、uv_hash、license_registry_revision、semantics_version。canonical 数据 positions (Float32 V×3)、face_counts/face_indices、corner_uv；source 不被 runtime overwrite。
- 渲染派生层允许三角化、法线计算、UV 缝分裂和纹理压缩，但必须储存 render_vertex_to_canonical_id，以及 triangle_to_canonical_face_id。原四边面不因导出成 GLB 消失。修改后统一由 canonical rest+参数重新派生。GLB 的 __HS_CANONICAL_ID 实测通过 Blender 往返。
- 米制右手坐标：Blender (X,Y,Z), Z-up/front−Y 到 Humanoit / Three (X,Z,−Y), Y-up/front+Z，det=+1；triangle winding 不翻转。Blender UV V-up → glTF runtime V-down，在导出时明确 V=1−V。实测实际 Blender 回导 UV 最大绝对误差 2.98e−8，坐标误差0。不是对同一份 canonical 文件重复编辑。

## 2. 参数服务

- 继续使用 HS Body_Parameter_Registry_v02.json 92 IDs、约束、条件区间、物理尺寸定义、解剖更新和测量回馈；输入为已知 参数ID:value JSON，默认全部0；拒绝未知 ID、非数值、超 hard/conditional range。
- R0 的 sampled sparse CSR：starts[V+1] Uint32、channels[K] Uint16、vectors[K×3] Float32、knobs[P] Float32。调用原版 morph()，自主原生引擎提供正负端点/必要中间形态与组合修正。Test3 三个已有参数独立±.5端点6/6精度≤0.002 mm；本次中间点和组合测试误差约0.000133mm，不证明所有92个参数为线性。生产优先用 HS 引擎 authoritative evaluate，前端可用误差验收的稀疏预览。
- 实际尺寸模式由 HS measure+solve 决定；Humanoit 求解器可选择移植其线性代数和拟合约束策略，不沿用 Epic tape ID 或参数范围。
- 状态提交版本：ParameterState→anatomy snapshot/measurement→body mesh→neck interface→head/attachments→pose/cloth/hair proxy。保持 deterministic、undo、reset、validation；暂不允许正式运行时修改 canonical topology。

## 3. 面部适配

- FaceLandmark: semantic_id、canonical_vertex/barycentric triangle anchor、local basis (X/Y/Z)、rest, mirror_pair、pin_mask、安全幅度、controls_id。FacePatch: 顶点簇与权重、稀疏或 PCA 数据、局部刚性/形态限制、protected rims、版本。
- 重建独立面部基底，使用原版 createSculpt 数学与 gizmo；R0 鼻尖/嘴角/面颊三点有 POC，但不可应用原 head archive / 24049 point / 22 patch PCA / 870 joints。自有身份预设、情绪/表情数据须重新建立。禁止导入 restricted DNA。
- Eye: 左右独立位置/中心/半径/轴、球面或椭球、上/下内外眼缘曲线及 barycentrics、睑厚度、泪点参数。原 lidSurface 的曲线采样在 R0 成功；真正独立 eyeball、眨眼、眼球转动、穿模约束与光学参数是 Batch3 后需求，不把 POC globe 当最终眼球。
- Oral: 上下唇口缘、口腔内层与接触、下颌 pivot/关节参考、牙龈牙弓/牙齿局部参数、舌头/软腭；程序化 dentition 函数可复用，但实际新头嘴部适配未验收。
- Neck Interface: 头170、身体294边界；语义锚点、法向和曲率连续映射、不同采样数过渡、body morph同步更新、头部刚体平移（需按用户已授权的范围），不缩放/重塑核心面部。当前两个文件独立，必须显式通过接缝测试再组合。

## 4. 扩展骨骼、蒙皮、姿态及物理

- RigSkeleton: joint_id, name, parent_id, rest_local/world_matrix, axis, anatomical_anchor, rotation_limit, skin influences CSR, inverse_bind, slot semantics; bind A/T pose explicit. 用户认可的自主骨架和权重未建完；R0 57→52 Godot 临时骨架仅证明降阶与 LBS 算法可适配。
- Production 阶段建立肩/肘/髋/膝/踝/手指真实关节、姿态修正和插值权重。运行时至少 4 influences per vertex，另存多权重精确数据，游戏输出按引擎规范减权。禁止强制绑定 MetaHuman 骨骼索引。
- Hair: 合法原创 groom recipes、guide roots triangle_id+barycentric、rest curve、followers、topology version、source license; 每个根随 canonical 变形，基底头皮/耳/眉/颈语义由 HS 建立。保留 source provenance、research-only 导出提示必审；不能简单删去 notice。
- Clothing: 自主纸样 2D m、边界 stitch IDs、seam pairs、panels material, attach pins barycentric、人体测量/section semantic、collision proxy、缝合图。2D meshPattern/锚点/weld 已有实测，动态模拟待可审计本地自由求解器验证。
- SoftTissue: 低分辨四面体网格、骨架附着权重、皮肤映射、碰撞对象和美术参数（非医学值）。XPBD stable Neo-Hookean 可移植内核，本阶段不改 S23 组织场、不接静态母版。创建体积代理后验证稳定性、局部体积、帧率及动态美术。
- Material: 使用 P2.3M 主材质规范，头部新 UV 与身体 UV 保持；统一 semantic slots 和单位，原版 shaders 仅审计后移植。眉睫 provisional 几何仍需自己完善生产 UV 和材质。不得把外部 Epic skin optics/texture 直接套到自有人体。

## 5. API/前端和资产安全

- Blender/Python authoritative service（本机，读写独立项目副本）；Web UI 读只读 canonical packet，修改 SceneState 版本化副本，不写入母版。Frontend Web Worker 可缓存 CSR Morph、surface normals、BVH；body eval/measurement error 验收后再加预览。MCP 可复用项目级 permission challenge、操作 schema，但默认 read-only，写项目/联网服务另行授权，输入 JSON 验证。
- AssetRegistry: asset_id, hash, origin, type, license, commercial_modify, commercial_distribution, attribution, training_provenance, scope, status. A/B 通过后方可进 build whitelist；C/D 必须阻止运行时引入。MIT 原创代码 != 私有 Student/Epic/SAFE-Hair 权重/具体美术文件。税务/法务签核不是技术 POC 可替代。
- 测试条件：source hash / vertex counts / topology / UV exact；每参数5状态、组合/重置、眼口闭合、骨骼姿态/接触、衣物/头发锚随变形、GLB回导。其中任何一项不合格，不冻结。输出报告和回归资产。R0 当前已仅在独立 test directories 执行。
