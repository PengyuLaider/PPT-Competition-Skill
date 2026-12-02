# PPT 大赛 Skill

给 Codex 一个参赛想法，它会对照本届规则，从立项和查证开始，做出申报材料、可编辑的路演 PPT、分层海报和答辩稿。已有项目也能从任意阶段接手。

**[下载 Skill 安装包](docs/downloads/competition-pitch-kit.zip?raw=1)**　·　**[打开中文使用页](https://pengyulaider.github.io/PPT-Competition-Skill/)**　·　**[下载可修改的完整样例](docs/downloads/campus-repair.zip?raw=1)**

![同一个校园报修示例的两页路演稿和一张竖版宣传图](docs/media/showcase.webp)

## 一分钟开始

1. 下载上面的 ZIP，解压得到 `competition-pitch-kit` 文件夹。
2. 将整个文件夹放入个人 Codex Skills 目录。通常是 `~/.codex/skills/`，设置过 `CODEX_HOME` 时用该目录下的 `skills/`。确认最终层级为 `skills/competition-pitch-kit/SKILL.md`。
3. 在比赛工作目录开启新的 Codex 聊天，粘贴下面这段话，把方括号换成你的想法。有通知、评分表或旧材料时一并提供。

```text
用 $competition-pitch-kit 准备这次比赛。我的 idea 是［谁在什么场景遇到什么问题，我们想怎样解决］。
请先建立竞赛工作台，找到本届要求并核实资料，再推进申报书、图表、海报、可编辑 PPT 和答辩稿。
每完成一项，给我看进度条和对应的文件。视觉方向由你提出，我先看代表样稿。
```

## 从手头已有的东西开始

| 你现在有什么 | 可以直接这样说 | 会拿到什么 |
| --- | --- | --- |
| 只有一个想法 | “先判断谁会用、已有替代方案、怎样用最小成本验证。” | 项目卡、按问题整理的来源、可行性判断和验证计划 |
| 赛事通知和一堆旧资料 | “区分本届要求与历史材料，把有效证据写进规定模板。” | 倒排清单、证据台账、可编辑申报件、原始数据和图源索引 |
| 对海报有大致偏好 | “先用真实标题出两种构图，选中后我想单改标题、署名和产品图。” | 真实内容样稿、修改记录、分层 PSD 和所需送印件 |
| 已有定稿图或旧 PPT | “照批准稿拆层，文字、配图和图表分别能改。” | 原生 PPTX、素材及数据、逐页对象检查和放映备份 |
| 已到答辩前 | “按现场时长排练，把最可能的追问指到原始证据。” | 分页讲稿、计时表、问答卡、演示备份和归档导航 |

## 先试改一页

公开样例采用虚构的“校园扫码报修”任务。题设给出两组各 5 单，转派数分别为 3 单和 1 单，用于演示怎样说明基线、分母与适用范围。

| 文件 | 可以试什么 |
| --- | --- |
| [两页路演稿 · PPTX](docs/downloads/campus-repair.pptx?raw=1) | 改主标题、移动流程节点；在第二页编辑图表数据并保存 |
| [宣传图源稿 · PSD](docs/downloads/campus-repair.psd?raw=1) | 修改标题文字，分别隐藏流程图或数据组，检查无字底图 |
| [完整样例 · ZIP](docs/downloads/campus-repair.zip?raw=1) | 查看题设、报名简介、90 秒答辩提示、CSV、逐页对象、海报图层清单和重建素材 |

## 制作流程

1. **立项与调研。** 把评分点对应到交付物，找到谁使用、谁付费、用什么证据支持主张。
2. **材料与图。** 锁定来源、适用范围和单位，再写说明书、市场分析和短简介。数据图从原表重绘，示意图讲清输入、处理和输出。
3. **定稿与改稿。** 在真实项目内容上选构图。把“背景用上一版”“缩小团队署名”等意见记录到具体对象，再给整页和局部预览。
4. **可编辑文件。** 海报用具名图层、文字层和净底；PPT 用原生文字、形状、图片、表格与带工作簿的图表。按用户约定检查保真度和编辑范围。
5. **现场与交接。** 把每页配上时间和证据，准备离线备份。分别列出要交给组委会、上台放映和下一届接着修改的文件。

## 工具与运行环境

工作流可直接由 Codex 执行。随包命令使用 Python 3.10+；图像与 PPT 组装需要 Pillow 和 python-pptx，写 PSD 还需要 Node.js。已有 Codex 桌面工作区依赖时可直接选用其解释器。安装额外的 Vivid、asset-slicer 等技能可以扩展制图与拆件。

在仓库根目录可以先试两条命令。第一条建立工作台，第二条报告每一页的原生对象与内嵌图表数据。

```sh
python competition-pitch-kit/scripts/project.py init my-contest --idea "校园报修单自动分流"
python competition-pitch-kit/scripts/audit_deck.py docs/downloads/campus-repair.pptx
```

在普通桌面环境单独运行制图脚本时，先用 `python -m pip install Pillow python-pptx` 安装 Python 绘图依赖。Windows 管道若显示乱码，可在 `python` 后加 `-X utf8`。

入口和各阶段操作说明见 [SKILL.md](competition-pitch-kit/SKILL.md)。可直接查阅 [证据与写作](competition-pitch-kit/references/materials.md)、[风格与修改](competition-pitch-kit/references/art-direction.md)、[分层 PSD](competition-pitch-kit/references/poster.md)、[可编辑 PPT](competition-pitch-kit/references/slides.md) 和 [答辩归档](competition-pitch-kit/references/defense.md)。

原创 Skill、脚本、公开示例与站点采用 MIT。包内收录 Oil Slide 的三个离线工具，以及用于 PSD 读写的 ag-psd 发行文件与相关许可。 [MIT 许可证](LICENSE) · [第三方来源与许可](competition-pitch-kit/vendor/SOURCES.md)
