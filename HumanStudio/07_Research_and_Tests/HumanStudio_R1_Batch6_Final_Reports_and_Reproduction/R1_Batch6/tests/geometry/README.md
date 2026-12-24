# Human Studio R1 Batch6 独立完整性与几何质量复核

本目录测试实际 B6 运行时，而非继续使用旧 B3 测试结果。保留三套输入：B6_Work/R1_Batch3 是待验运行时，B6_reference/R1_Batch3/reference 是此前冻结的 578 项独立 Python oracle，B6_baseline 中的 P2.3M Python 源身体 engine 和 validation/quality.py 是 Blender 严格复核基准。此前任何项目文件均不由本测试修改。

## 复现（在三套输入都已恢复的工作区）

```sh
node R1_Batch6/tests/geometry/full_b6_parity.mjs
python R1_Batch6/tests/geometry/verify_source_nails.py
node R1_Batch6/tests/geometry/verify_runtime_nails.mjs
node R1_Batch6/tests/geometry/export_strict_inputs.mjs
bash R1_Batch6/tests/geometry/run_strict.sh 2
```

Blender 4.3.2（真实 mathutils BVHTree；原始 quality.py strict=True）与 NumPy，不依赖新增软件包。严格测试原始 JS 输出 f64 文件可由 exporter 原样重建，清单 `strict_inputs/cases.json` 记录每个实际 geometry SHA256 及源运行时 SHA256。为降低交付体积，约159 MB 运行时临时 f64 文件不包含在报告包，已保存为独立本地 QA 中间数据；需要时重建后执行 strict_compare.py。

## 结果

- 578 个原始 oracle case 全部回归：486 合法、92 预期拒绝；92 项独立控制覆盖；128 组 LHS 合法组合；所有形态、81 项实际测量、20 个甲片、原有尺寸反解和拒绝事务保持原始规则。最大身体/甲片位置差约 3.725e-9 m（Float32 delta oracle 量化），测量最大误差约 4.441e-13 SI，反解目标误差最大 0.21 mm。冻结原始 9 个 body mesh buffer SHA256 全部比对；UV/面角/三角/映射及顶点归零保持。
- 159 组实际 B6 JS 输出（128 LHS、13 targeted、17 asymmetry、1 neutral）全部用 original quality.py strict=True 检查。与 original Python engine 对照；数组逐坐标完全相同且头部偏移完全相同的样本只需执行一次严格 QA，否则两个输入分别执行严格 QA。159/159 两端均通过、无回归；源 Python vs JS 最大顶点误差 1.3877788e-17 m，头部竖直位移最大误差 0。所有 BVH 非邻接候选数均为 0（neutral=0），无继承新增缺陷。
- 20 个源甲片（17,320 顶点）对应原始 canonical/nails.npz 的 rest/triangle/barycentric 绑定数组逐项完全一致，运行时默认甲片 SHA 也完全一致。注意本测试不等价于甲片皮肤连续碰撞验证。

## 验收边界

这是真实固定拓扑静态几何检查，并非未经审查的全身运动、自相交时序、动态接触、头身材质、独立 V2 新头颈接缝或视觉验收。旧头部颈环仅以 P1.8 刚性 offset 验证；不能将其 0 mm 当成当前 V2 候选头的真实接缝。没有改变参数范围、母版、模型、UV 或美术形态。此阶段性能优化不得改变解剖及结果，任何后续更换算法都应重新跑这些测试。
