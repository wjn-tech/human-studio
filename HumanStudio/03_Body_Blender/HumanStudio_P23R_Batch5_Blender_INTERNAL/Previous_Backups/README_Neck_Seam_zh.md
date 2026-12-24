# Human Studio P2.3R Batch 3 · 接缝局部收尾
保留已被阶段性接受的后颈双侧轮廓。针对下颌下方和颈部侧后残留的横向细折痕进行局部修整，不重新设计颈部。
- 将 170/294 点接口在计算中虚拟合并，在局部曲面进行加权二次曲面拟合、仅沿实际表面法向修正；再将修订结果写回原独立网格，保留拓扑及 UV。头部约 2,315 点局部修正，最大约 0.188 mm；中间桥最大约 0.114 mm。
- 在该局部窄带以实际拟合曲面法线减少不必要的三角片着色条纹，桥接继续同步两端实际法线。头部窄带之外使用正常自动法线；相邻面因局部坐标移动可能有微小变化。原身体坐标、全部身体角点法线及其余网格坐标保持完全一致。此前尝试的身体法线更新造成新暗纹，已主动舍弃，未纳入此版。
- 实际 Blender 同角度灰模渲染中，颈部横向深浅折痕明显减弱，保留自然下颌至前颈曲面。强灰模光线下仍可能见轻微曲面变化，不将静态技术通过冒充最终美术验收。
- 中性头/颈桥无非预期自相交、翻转/退化；同身体的非接缝交叠为 0，两端位置间距 0 mm。190 组 Body Lab 参数、12 组严格颈部交叠测试通过；参数归零准确恢复，最大间距 0.000058 mm。

文件：
- Female_Integrated_Master_V2_NeckSeamRefined.blend（完整集成，安装同目录 Body Lab V2 插件，Core 同目录）
- Female_Head_Canonical_V2_NeckSeamRefined.blend（独立头部组件）
- Fairing_QA.json、Normal_Scope_Report.json、Neck_Seam_Body_Regression.json
- Renders/、V2_Neck_Seam_Before_After.jpg（真实渲染）
- Neck_Seam_Refinement/：实际脚本和精确坐标补丁。
原后颈双侧版已保存为 HumanStudio_P23R_Batch3_NeckSidesRefined_INTERNAL.zip，SHA-256 0a28ec982156755133bd680edbab201dbc9639c7b758b8fda93e03cd1052880c，不覆盖。重现可将之前包解压至 Neck_R3/revised/，将本次脚本复制到同级 Neck_R4/work/，对旧完整集成文件运行 extract.py，Python 执行 fair_seam.py，Blender 后台运行 apply_render.py、regression.py、verify_normal_scope.py。内部候选，商业授权状态及 Batch4 前验收限制保持不变。
