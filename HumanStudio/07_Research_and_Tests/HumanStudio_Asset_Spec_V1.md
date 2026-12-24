# Human Studio R1 / Unified Asset Specification 1.0.0

本规范为 Blender（资产生产、审核）与 Humanoit 衍生实时编辑器（未来运行时消费）之间的独立资产协议。**不是** Humanoit/Epic native character archive，不要求 MetaHuman DNA，不把当前美术母版拟合成第三方拓扑。原始 .blend、原始 UV、索引、人体参数库、材质、已有代码须独立保护。R1 Batch 1–2 只定义、导出、装载和检测；不是骨骼、动画、毛发、服装、动态物理新功能验收。

## 1. 包与清单

包根目录 `assets/bundle/` 下的 `manifest.json` 是唯一入口，所有 payload 文件都相对于清单目录，而不是相对于当前目录。

每条资产记录：

| 字段 | 合同 |
|---|---|
| id | 稳定唯一字符 ID；字母数字开头，后续可含字母数字、点、横杠、下划线；不以路径当身份 |
| type | 17 种 kebab-case 枚举，见下表 |
| version | 资产版本 SemVer；改变 payload 需新 revision |
| formatVersion | 资产数据格式版本，R1 支持 major 1 |
| topologyVersion | 非空的稳定拓扑版本 ID；凡有实际 mesh topology 必须存在 |
| status | available、provisional、interface-only |
| coordinateSystem | 固定 {up:Z,forward:-Y,handedness:right} |
| unit | m |
| dependencies | 实际资产 ID 数组，不重不循环且必须存在 |
| files | path、sha256、bytes、role；可用于共享同一实际文件，但同 path 的 bytes/hash 必须一致 |
| license | status、source、distributionPolicy 等证据；授权不清则 internal-only |
| generator | name、version 与可选源构建信息 |
| compatibility | 数据适配版本、依赖拓扑/语义信息、用途限制、distributionPolicy 等 |
| topology | 有 mesh 时：vertexCount、faceCount、cornerCount、signature |

状态含义：available 表示所标用途实际 payload 存在且可载入，不代表商业许可或美术终审；provisional 表示资产可技术验证但仍不得冻结或进入生产；interface-only 是接口预留，可无 payload，只能包含确为规范/文档的文件，不能附假造的 topology 或功能数据。R1 Body 使用 compatibility.topologyState=frozen；Head V2 候选使用 compatibility.topologyState=provisional 且 status=provisional。任何头部 source relief/占位部件须准确记录用途，不得把隐藏预览眼球盖或鼻孔盖做成正式解剖眼口。

## 2. 坐标、数据与拓扑

- 权威坐标：右手系、Z-up、正面 -Y、m；默认身体原点、头和颈接口均以原资产真实坐标为基准。
- 显示坐标：右手系 Y-up、正面 +Z，采用 x'=x, y'=z, z'=-y。其逆为 x=x', y=-z', z=y'；这是一项 det=+1 的旋转，保持面朝向，法线/切线 XYZ 同样旋转，切线 W 保持正负号。UV 不参与空间旋转，不翻 V，不压缩 UDIM。预览 GLB 的标准坐标及 seam-split 不是权威 canonical。
- binary arrays 完全 little-endian；positions/normal/uv/tangent/连续权重 float32，顶点与面/corner index uint32。无隐式量化或压缩，除非新 formatVersion 声明编码且兼容。
- SHA256 file hash 校验每个文件的**实际字节**；topology signature 另计算 SHA256(逐个 polygon faceCounts uint32le 字节串 + 平铺 cornerIndices uint32le 字节串)。faceCounts 顺序为权威 polygon 顺序，cornerIndices 保持每个原始 face 的 winding 与 corner 顺序。hash 不包含坐标、UV 或 vertexCount，故需额外验证各 count 字段、边界与其他文件哈希；不能仅用其判定美术一致。
- 任意同编号顶点变换由 rest 坐标重算而非运行时编辑原始资产。Morph delta 表示相对于绑定 canonical 的米制位移；所有 vertex-index payload 必须提供目标 topologyVersion/signature；运行时必须拒绝索引或拓扑版本不匹配，而不是自行最近邻传递。

### Mesh v1 binary roles

| role | 数量与域 |
|---|---|
| mesh.positions | N×3 f32，vertex |
| mesh.faceCounts | F×1 u32，polygon |
| mesh.cornerIndices | C×1 u32，polygon corner 对 canonical vertex |
| mesh.normals | N×3 f32，vertex |
| mesh.cornerNormals | C×3 f32，corner（保留 split normals） |
| mesh.uv | C×2 f32，原始 loop UV / UDIM |
| mesh.tangents | C×4 f32，xyz 与 bitangent sign |
| mesh.triangles | T×3 u32，Blender 三角化的 canonical vertex indices |
| mesh.triangleCorners | T×3 u32，原始 polygon corners |
| mesh.triangleFaces | T×1 u32，可选，所属原 face |
| mesh.faceMaterials | F×1 u32，材质槽；兼容 exporter 别名 mesh.faceMaterialIndices |
| mesh.faceSmooth | F×1 u8，可选 |
| mesh.attribute | 自定义域属性，文件中类型/宽度需由 mesh.spec 或 mesh.metadata 说明 |
| mesh.vertexGroups | JSON，顶点组名与有权重顶点 |
| mesh.spec 或 mesh.metadata | 名称、域、材质槽、UV layer、自定义属性、实际导出信息 |
| mesh.previewGLB | 预览互操作副本，不可回填 canonical topology |

运行时 UV seam 渲染行可重复，一个 canonical vertex 可映射多个 render rows；原始 mesh 几何仍唯一。法线、切线、UV 应按 loop/corner 读取，不能仅按 vertex 拼接而破坏 seam。

## 3. 17 种资产和接口（数据蓝图，未实现部分仍 interface-only）

| 资产类型 | 数据角色/约定 | 兼容与依赖 |
|---|---|---|
| character | character.definition JSON: 组件 IDs、装配用途、坐标系、选定 body/head/eyes/oral/neck/material 等引用；组合可用性 | 依赖明确版本组件；占位不可声明完整人物可导出 |
| body | mesh.* 完整 canonical 数据；高精度 Art Master 独立源引用 | 当前已验收 frozen body，UV/hash 冻结；手足甲片独立附件 |
| head | mesh.*、独立眼口/编制状态、源/Art Master 保护引用 | 当前 V2 provisional；面部身份、UV、拓扑待人工验收 |
| eye | 独立几何、eyeball/iris/cornea frame、枢轴/半径、lid 接触接口 | 绑定头部版本，不自动把预览封盖当正式组件 |
| oral | 独立牙齿/牙龈/舌/口腔几何、jaw frame/attach | 绑定头部版本；未来开合、碰撞验收 |
| morph | morph.registry、base positions/deltas/weights、参数 ID/单位/范围/依赖；稀疏或密集编码明确 | 绑定单一 canonical topologyVersion/signature；Body 现有库不变，旧头库勿套 V2 |
| material | material.definition、node recipe 或 Blender native library，PBR 通道、颜色空间及参数 | 依赖 textures 或程序化 shader 支持；不声称所有 Blender nodes 已可 web 实时重现 |
| texture | texture.content、source hash、resolution/format/colorSpace、UDIM tile/semantic channel | 许可单独追踪；几何烘焙细节绑定目标 topology/UV |
| landmark | landmark.points JSON，name/id、source region、vertex index 或 triangle+barycentric、置信度、坐标 frame | 绑定 canonical；不可靠点标 provisional，未确认则不自动设造假坐标 |
| semantic-region | region weights/labels/field metadata：name、count、domain、datatype、continuous weighting、symmetry | 绑定 canonical topology；权重更新必须依依赖规则 |
| neck-interface | neck.mapping：head/body topology pair、rim IDs 或重心映射、单位、切线/法线原则和联动策略 | 旧接口专属于旧头，V2 新映射待完成，不使用旧 joint IDs 冒充 |
| skeleton | skeleton.joints：joint IDs、name、parent、rest/bind transforms、local frame、rig profile | interface-only until verified; 不引入第三方 native rig |
| skinning | skinning.weights：CSR offsets、joint IDs、weights、目标 mesh 和 skeleton hash、归一化规则 | interface-only until weights verified |
| corrective | corrective.library：trigger、parameter/pose condition、delta targets、composition/order | 继承正式现有身体 corrective 可标实际，未来 pose corrective 仍预留 |
| hair | hair.strands/root anchors、curve offsets/segments、material/LOD/physics assignment | 绑定头皮映射；不提前生成正式生产资产 |
| clothing | clothing.pattern/mesh、seams/attachments/size/material/simulation profiles | 依赖 body shape、canonical、adapter；尚无正式新服装 |
| physics | physics.fields、proxy tet mesh/attachment、solver config/transfer map；静态组织参数与动态增量分开 | P2.2 已有数据场可实用；XPBD/FEM 或 full solver 若未接入，仍 interface-only |

类型表是未来 payload 的接口边界，不等于 17 类全部已有实际实现。统一 manifest 能登记它们，只有真实导出的文件才能标可用；保留实际数据语义，不通过假 placeholder 数值满足验收。

## 4. 安全、授权及兼容

路径严格 POSIX relative，禁止空段、.、..、绝对路径、盘符、反斜杠、URL 特殊字符、控制字符、符号链接。共享文件需同 hash、size。加载前检测所有依赖及环，再执行拓扑和数组结构检查。未审核授权的素材 license.status=internal-only（或保留明确 unknown/unverified/pending），distributionPolicy=internal-only。不得仅因为内部所有或可读就认为已获商业授权。commercial/production 校验拒绝未获商业批准、明确内部限制、未通过审批的 provisional/interface-only；还需另有实际许可证证明和人工审批，本校验不替代法律或美术审计。

## 5. 版本升级与实际命令

- 资产 SemVer 表示版本；formatVersion 表示协议；topologyVersion/signature 表示 index 契约。保持旧包不可变；新拓扑必须发新 topologyVersion，Morph/semantic/neck 等都重新验收。仅坐标变化时 topology hash 可保持，但 version+payload file hash 必须更新。
- 已实现明确的示例旧协议 0.9.0→1.0.0：type 大小写/两枚旧名称规范化、schemaVersion→formatVersion、文件 size→bytes、interface→interface-only；未知许可仍 unknown/internal-only；不推断旧 body frozen，也不将旧 head 标为通过验收；逐项复验实际文件 hash。支持 v1 本身幂等。未知版本、缺失证据或歧义值拒绝。这个迁移工具是针对元数据，不声称可以迁移历史 Blender 或 Epic 数据；没有真实 0.9 生产旧包，单元测试采用合成旧记录。
- 实际使用：

```sh
python asset_spec/asset_spec.py validate assets/bundle/manifest.json
python asset_spec/asset_spec.py validate assets/bundle/manifest.json --commercial
python asset_spec/asset_spec.py migrate legacy/manifest.json legacy/manifest_v1.json
cd asset_spec && python -m unittest -v test_asset_spec
```

验证器使用 Python 标准库；可选 JSON Schema Draft 2020-12 由 generate_schemas.py 生成，schema_test.log 是实际运行记录。JSON Schema 检查结构；Python validator 检查路径、文件、sha、依赖图、许可、mesh buffers、索引、拓扑 signature；运行时独立 loader 另行验证。测试仅代表已覆盖的输入，不能替代艺术、动画、材质、商业审批。

## 6. 实际验证证据

29/29 合成 schema/迁移/安全测试通过；其中对 faceIndices 调序后重新计算文件 hash 的伪装仍被独立 topology signature 拒绝。另对实际 head.canonical.v2 fragment 与导出 binary 成功执行完整 Python validator，19,740 vertices /19,710 faces /78,302 corners，signature a72874d42279a14406eeb39f4dc893227436410054674788300fd745b436edc8（见 head_fragment_validation.log）。这说明格式与索引一致，并不表示身份、眼口、UV 美术或 R1 后续功能通过。

对实际装配 bundle 进行了第二次完整核验：45 条资产记录、17 种类型、752 个唯一 payload 文件全部通过文件 hash/长度、JSON Schema、依赖图、实际 mesh topology signature/索引及 buffer 检查。以实际文件为基础生成 0.9 元数据测试 fixture，迁移后与原 1.0 清单等价、所有实际 payload SHA256 仍一致、原清单未改；v1→v1 幂等通过，commercial mode 如预期拒绝。详细证据见 asset_spec/actual_bundle_schema_migration_report.json 与 validate_actual_bundle.py。该旧版 fixture 是测试，不宣称历史项目拥有真正 0.9 生产包。
