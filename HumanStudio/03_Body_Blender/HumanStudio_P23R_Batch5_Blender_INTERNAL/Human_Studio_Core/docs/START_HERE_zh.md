# Human Studio · P2.3 Batch 4 静态审片版

在已验收的 Batch 3 上新增掌长、掌宽、成组指长、指间展开、足长、前掌宽、足弓高度、成组趾长。共 41 个参数。**不是逐根手指、脚趾的独立滑块，也不属于绑定或动画。** 默认母版、高精度原备份、旧身体形态及拓扑 UV 保持。单指/单趾和非对称微调留作后续候选。

## 操作
1. 全量工程中打开 `Female_Parametric_Master_v02b4.blend`，保持 Core 与工程相邻。若使用更新小包，备份旧 Core 后替换即可沿用已验收的旧 Blender 母版。
2. 退出旧会话，在 Blender 4.3.2 从磁盘安装 `Body_Lab_Addon_v02b4.zip`。按 **N → Human Studio → Body Lab**，指定对应版本 Core。高级控件可展开；手和足可单区重置。
3. 掌长、掌宽、足长、前掌宽支持输入厘米。掌宽和前掌宽用随形测量的材料截面，不是包围盒比例。足长保留既有脚跟接触域到最前趾端的矢状测量。其余滑块是美术局部形态，不给出生物学或医学足弓结论。
4. `Soft_Tissue` 内是原 Tissue Lab 工具和权重；已测试实际权重显示，不运行布料、骨骼或软体模拟。

## 重点审片
- 手：先看掌宽 -1 与指间展开 -1 单项，再看接近许可边界的窄手组合。保护原有指蹼与手腕；指甲片沿原三角载体随指端走。
- 足：先看前掌最窄、脚趾最短及最低足弓。在合理范围允许脚底接触区水平挪动，垂直高度保持。全身保持既有站姿。近景只隔离左脚显示，切除画面遮挡的其它身体部分；原脚部几何、UV 和模型文件没有裁切。另有底部对比。
- 20 片甲面沿既有重心坐标载体移动；检查基准状态可精确复原，缺少运动姿势下碰撞证据时不作保证。
- 截面间距报告是已经分开的局部环之间的投影观察，不是全模型的全局最小距离，也不保证动画中的间隙。全局静态候选由 Blender BVH 检查。
- 形态报告是自动工具的技术检查，不代替你看端点是否顺眼。Batch 5 尚未开始。

## 复跑
```sh
blender -b Female_Parametric_Master_v02b4.blend --python-exit-code 1 --python Repro/test_body_lab_batch4_blender.py -- New_UI_QA.json
python Repro/integration.py
python Repro/distal_clearance.py
blender -b --python-exit-code 1 --python Repro/render.py -- detail 0 1
blender -b --python-exit-code 1 --python Repro/render.py -- safety 0 1
blender -b --python-exit-code 1 --python Repro/render.py -- all 0 1
```
QA 中附严格报告与上一批精确回归证据。使用用户原资产的内部工作版本；没有引入外部手足模板、付费软件或新训练数据。原始重建素材的授权条件保持上一版记录。
