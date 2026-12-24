# Human Studio R1 Batch 6 — 本地内部优化版

运行方式不变：解压后双击 Start_Human_Studio.bat（Node.js 20+，支持 WebGL2 的浏览器）。本地地址仍为 http://127.0.0.1:5849/R1_Batch5/editor/index.html。新资产授权审计见 R1_Batch6/third_party/LICENSE_REGISTRY.json，旧版本源文件与清单见 R1_Batch6/source_history/B5。全部原始资产保持冻结且仅供项目内部使用；不允许公共部署或商业发行。

# Human Studio R1 Batch 5 本地内测编辑器

这是私有、静态本地运行版，不需要外部服务器、账户、在线模型服务或 npm install。已附确切的 Three.js 0.181.2 必需浏览器文件；不安装、下载或包含 Humanoit 私有模型。只允许同一电脑的 loopback 地址访问。原有身体参数库和 B4 头部候选接口等资源保持字节级不变，资产授权状态仍为 internal-only。

## Windows

1. 解压整个 ZIP 到任意普通本地目录（不要只取出 R1_Batch5，四个兄弟目录必须保留）。
2. 需要电脑已安装 Node.js 20 或以上版本，以及支持 WebGL2 的现代浏览器。
3. 双击 R1_Batch5/Start_Human_Studio.bat。首次启动会核验全部文件，稍等几秒，浏览器将打开本机地址。
4. 如未自动打开，手动访问 http://127.0.0.1:5849/R1_Batch5/editor/index.html；关闭命令行窗口停止服务。

如端口被占用，在解压目录运行 node R1_Batch5/launch.mjs --port=5851 --open。防火墙无需开放入站端口，其他电脑无法访问此服务。

## macOS / Linux

在解压目录运行：sh R1_Batch5/start-human-studio.sh。或直接运行 Node 命令并手动打开提示的本地链接。

## 核验

node R1_Batch5/launch.mjs --verify

加载前检查既有 B1–B4 版本化清单原始 SHA-256，按原清单校验 R1 bundle 的 45 个组件、752 个文件以及所需 B3/B4 文件。请求时再次校验每个文件 SHA-256/字节数，拒绝符号链接、目录穿越、跨站请求和非只读方法。没有文件上传接口、外部 API、CDN 或遥测。便携版还具备全包文件清单；校验失败即停止，不会在后台“修复”或替换模型。

本软件是内部工程测试编辑器，不代表 V2 头颈、眼球、口腔、材质、骨骼、动画、毛发或服装均已美术/量产验收；禁止公共托管或商业发布未清权资产。
