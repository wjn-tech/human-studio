# P2.3R B5 Blender 回归
只读取 `B5_input/B4/Female_Integrated_Master_V2_Batch4.blend`，不保存更改；报告和测试渲染全部写入此目录。
- `verify_body_lab.py`: 在 Blender 4.3.2 真实调用 Body Lab 的 `set_params`、原有颈口法向同步、浮点顶点/甲片写入和正中恢复。190 项接受状态（92 控制的正负端点和组合），另做 12 项预设的严检（颈口 BVH 非连接区域穿插、81 个测量面板值与直接计算重放）。
- `verify_material_lab.py`: 真实调用 Material Lab 八个显示模式，逐模式对比所有网格，验证归零前后绑定一致。不以按钮文字代替实际输出。
- `verify_source.py`: 重算 B4 实际头身指纹并比对 B4 档案；比较原始 .blend 测试前后文件哈希。
- `replay_native_oracle.py`: Python 引擎对照 R1 冻结测试样本，直接重放可接受和拒绝用例、位置差分（Float32 编码）、指甲载体和测量。与浏览器的独立验证区分，未称为 Blender UI 逐行重放。
- `render_pose_crops.py`: 四个预设的头/颈局部几何证据，统一局部镜头，不替代最终美术图。

重跑：在工作区根目录先对源 .blend 执行 `sha256sum ... > P23R_B5/blender_QA/source_before.sha256`，然后分别 `blender -b B5_input/B4/Female_Integrated_Master_V2_Batch4.blend -t 2 --python P23R_B5/blender_QA/<脚本>`；Python oracle 用 `PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 python P23R_B5/blender_QA/replay_native_oracle.py`。
