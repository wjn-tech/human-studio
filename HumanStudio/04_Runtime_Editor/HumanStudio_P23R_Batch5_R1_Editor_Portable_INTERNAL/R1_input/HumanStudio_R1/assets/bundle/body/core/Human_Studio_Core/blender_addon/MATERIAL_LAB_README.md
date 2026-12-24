# Material Lab · P2.3M

在 Blender 4.3+ 打开 P2.3M 工程。启用 Material Lab 后，在 3D 视图按 **N → Human Studio → Material Lab**。点「连接 / 刷新材质」，并切换到材质预览；面板内也有视口按钮。Body Lab 独立，原有按钮和参数无需迁移。

- **写实皮肤**：原始皮肤节点组输出。
- **灰模**：统一数控灰材质，覆盖项目标记的角色对象，离开灰模自动恢复原材质槽（包括原槽是数据级还是对象级）；光源及环境原样保留。没有角色标记时仅覆盖两套皮肤。
- **基础色、法线、粗糙度、次表面散射、区域遮罩**：查看已连接的实际节点组通道；次表面散射仅是权重灰度。
- **UV 检查**：读取原 Body_UV_v14，每个 UDIM 色调不同，便于识别相邻图块；没有 UV 的头部、虹膜、口腔不伪造棋盘，也不写入 UV。
- **细节强度**：在当前工程共享调整头部和身体的 Detail Strength。
- **恢复母版材质**：退出诊断视图，恢复每套材质的初始细节强度，清理临时诊断节点。
- **预设**：保存在工程同目录的 MaterialLab_Presets；已有同名预设不会被覆盖。保存模式和细节强度，不修改身体参数。

如需手动启用：Python Console 中把当前工程旁的 Human_Studio_Core/blender_addon 加入 sys.path，执行 import material_lab; material_lab.register()。
