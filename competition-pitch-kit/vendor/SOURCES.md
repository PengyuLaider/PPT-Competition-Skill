# 随包工具与来源

| 目录 | 版本与用处 | 上游与许可 |
| --- | --- | --- |
| oil-slide | Oil Slide 0.10.0 的 extract_pptx、measure_slide_layout、crop_asset 三个离线 Python 工具，保留原文件 | [上游仓库](https://github.com/oil-oil/oil-slide) · [MIT](oil-slide/LICENSE) |
| ag-psd | ag-psd 34.2.3 发布包的 dist/bundle.js，以 .cjs 扩展名供 Node 读写 Photoshop 源文件 | [上游仓库](https://github.com/Agamnentzar/ag-psd) · [ag-psd 许可](ag-psd/LICENSE-ag-psd) |

ag-psd 的发行文件含 base64-js、pako 和带上游声明的代码，相应声明随文件保留。 [base64-js](ag-psd/LICENSE-base64-js) · [pako](ag-psd/LICENSE-pako) · [Apache 2.0](ag-psd/LICENSE-Apache-2.0)

Vivid、asset-slicer 等可选技能由使用者的环境提供，按各自项目提供的方式取得。随包脚本的 Python 和 Node 依赖见各阶段说明。
