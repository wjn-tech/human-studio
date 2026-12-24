# Human Studio R0 技术审计与独立 POC 交付

先读 Humanoit_Architecture_Review.md（总决策）；Integration_POC_Report.json（9项实测细节）；Humanoit_License_Audit.json（资产级商业授权清单）；HumanStudio_Integration_Options.md（方案A/B/C）。

## 工程保全与源代码

本研究与 Human Studio 主工程分离。冻结版本为 P2.3R Batch2 V10 UV Refined；原版 Blend（资料空间文件 Female_Head_Canonical_V2_UV_Refined.blend）及 P23M 身体完整 Core INTERNAL.zip 必须保留。HumanStudio_Frozen_Baseline_R0.json 记录两个独立资料空间交付件和实际 SHA256；原 Source Mesh/highpoly/模型备份已在历史交付中保护。研究包含只读提取的 canonical 位置、连接、UV 和参数采样数据，用于重现 POC，不替换资产。R0 不将任何组件自动加进产品。

完整公开源代码实际已克隆到 humanoit/，commit 7c9c8984a696cb7cc65d9bc0a5bf421b79cc6da4，原树未改动。Humanoit_Public_Source_Manifest.json 记录2370跟踪文件、体积、SHA256，方便重建。用户可以从该 pinned commit 的官方仓库重新取得完整公开文件；我们不把其中未获分发授权的图片/模型/数据或第三方原生包重新打包为商用资产。不要视 README 中的项目级 MIT 为全部文件许可证。实际使用的第三方代码仍须附许可证与 notice。

建议在独立目录执行：
    git clone https://github.com/azakhary/humanoit.git humanoit
    git -C humanoit checkout 7c9c8984a696cb7cc65d9bc0a5bf421b79cc6da4
    cd humanoit
    npm ci --ignore-scripts --no-audit --no-fund
    npm run test:public

原生 dev 需要合法私有 runtime，本轮未获取或伪造，真实失败日志在 logs/dev_missing_pack.log；公开 build:web 成功。不要尝试用不明来源数据解决。

## 重现自主资产 POC

poc/assets 中独立只读提取的二进制数组和 adapter_manifest.json 已包含自有皮肤和预览组件的必要映射/参数基底。本轮回退适配前端在 localhost 5849：poc/core/index.html, adapter.js, vite.config.mjs。依赖来自已 pin 的 humanoit/node_modules，链接或配置该目录后启动 Vite。实际浏览器证据使用本地 Chromium + Playwright，capture.mjs 中需指定本机可用的 executablePath。未附浏览器二进制或 npm 缓存。

以下命令在研究目录执行：
    node poc/core/test_morph.mjs
    node poc/core/export_glb.mjs
    blender -b -P poc/core/blender_roundtrip.py

如需从原资产重新生成二进制数据：恢复 body Core zip 并解压到 poc/assets/retained_body，再用 Blender 指向 V10 UV Refined 运行 poc/core/extract_head.py；Python 执行 prepare_body_assets.py。需要浏览器显示原审片眉睫/眼盖片时额外执行 extract_head_preview.py。此步骤只能读源，不保存原始主工程。

各子目录的 README 和 JSON 报告记录独立 face/eye/rig、hair/cloth tests 的执行方式，只在隔离目录运行。发丝、裁片、临时骨骼为 POC；不是生产美术资产。来源标记和授权审批均以 R0 审计报告为准。

## 交付结构

- 用户指定十项 .md / .json：完整技术审计、风险/拓扑/可复用性和路线、时间估算。
- Runtime_Environment_Report.md / Runtime_Test_Report.json / source manifest / baseline protection。
- Core/Tools 模块清单、logs/、测试脚本、POC 输出的静态表面 GLB/OBJ、Blender 回导、截图、原创毛发和裁片实验。
- 公开原版完整编辑器未能启动（缺合法私有角色资源），适配器独立真实运行。九项尝试的限定范围通过6，部分通过3；全部均未视为正式生产系统验收。
