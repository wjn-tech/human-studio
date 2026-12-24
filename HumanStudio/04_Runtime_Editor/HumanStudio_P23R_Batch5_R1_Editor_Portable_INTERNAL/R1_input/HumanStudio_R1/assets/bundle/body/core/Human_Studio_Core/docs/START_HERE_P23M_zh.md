# Human Studio P2.3M 皮肤材质母版
这是可运行的内部审片原型，不是 AAA 最终签发版，没有进入 P2.4。

## 打开材质工程
- 整包解压，保留原 P2.3 Batch 5 包。打开 Female_Parametric_Master_P23M.blend；Character 的默认几何和 UV 保持原样。
- Blender 4.3.2：从 Preferences → Add-ons → Install from Disk 安装 Body_Lab_Addon_v02b5.zip 和 Material_Lab_v01.zip。Body Lab 的 Core 路径指向同目录 Human_Studio_Core。两块面板在 N → Human Studio。
- Material Lab 有肤色、灰模、Base Color、法线、粗糙度、SSS 因子、区域遮罩和 UV。灰模可逆；无 UV 的头部不显示伪造 UV。建议先看正面面部、耳朵、颈口和手足，然后开侧光。
- Human_Studio_Skin_Master.blend 只存材质/节点数据，可通过 Append → Material 取出；完整可用实例请使用主工程。独立节点依赖同名体表属性，直接指定到任意无属性模型不会得到同样区域色。
- 贴图包中有原 UV 的 11 个身体 UDIM。程序肤色、粗糙度和色区图与高低模正常贴图/位移/AO 分开。未把 AO 混入肤色，也未将位移接到几何输出。
- 独立烘焙试验工程若提供，需与贴图包目录一起解压。默认审片工程坚持程序材质，避免把待复核的脚趾烘焙误差呈现为通过。没有头部 UV，不存在头部 UV 烘焙贴图；三维头部着色不是伪造扫描。
- 头部、眼球和口腔为原几何上的自制材质。新皮肤图非外部扫描，原 GLB 的原图未进入节点或交付包。

## 质量边界
- 当前美术是从零制作的程序肤色与微表面。若后续需要更贴近真人的色素纹理、血管和真实毛孔，建议补授权明确的交叉偏振皮肤参考、近景微表面样本与人工修图。
- 身体限定分区烘焙可研究，不要把脚趾附近低置信的像素用于默认显示；具体瓦片与范围见 Texture_Baking_Report.json。UV 在体型变化时保持不变，极端组合的小区域仍可能拉伸。
- 色区和宏观形态跟随静态形变。程序微细节按实际米制坐标保持尺度，参数变化可能导致细节滑动；不代表动画或软组织模拟已验收。
- Unreal Engine、Unity、Godot 的着色及打包尚未验证。所有源衍生资产仍然按已有授权记录隔离，不代表可直接发行。
- 灰训练服图使用原项目的静态审片服装，不是新服装系统。

## 重现
Repro/ 包含材质构建、眼口与唇色、独立 UV 发射烘焙、微表面平铺纹理、审片灯光及原样几何验证。先在项目副本上运行。Repro/render_skin.py 默认查找相邻的 Human_Studio_Core 与 QA/Material_Review_Preset_Manifest.json，可用环境变量指定模型和输出。
