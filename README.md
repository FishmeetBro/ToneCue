# 声绪 ToneCue

**口播表达标注与剪辑辅助系统** · ELEG5772 Audio Signal Processing · 2026–27 Semester 1

ToneCue 将录音的表达标签、原始时间点和声学曲线放在同一个本地界面，帮助定位、回听、修正和导出片段标记。使用既有 emotion2vec_plus_base 模型，不训练或微调。标签描述可感知表达，不判断真实心理；SRT 是标签标记，不是逐字字幕。系统不直接生成剪辑成片。

本仓库只包含项目代码、使用文档、自动测试、真实评估记录及应用截图。**论文、课程报告、Word/PDF、报告源文件与备份均未上传。** 模型、Python 环境、用户录音、RAVDESS 原始音频及压缩包也不包含在仓库中。

## 1. 快速开始（Windows）

### 准备环境和模型

在项目根目录打开 PowerShell，使用兼容的 Python 环境：

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
Copy-Item runtime.example.json runtime.json
```

依赖是主要版本范围；已执行实验的具体环境记录在 `evaluation/environment.json`。PyTorch 与 torchaudio 应安装相互兼容的版本；不同电脑的依赖可用性及性能不保证相同。

按 [emotion2vec_plus_base 发布者页面](https://huggingface.co/emotion2vec/emotion2vec_plus_base) 的说明和许可取得模型，将完整资源放入 `models/emotion2vec_plus_base/`，或修改 `runtime.json` 指向已有目录。目录需包含 `model.pt`、`config.yaml`、`tokens.txt` 等发布资源；不要只复制一个权重文件。

`runtime.json` 示例：

```json
{
  "python": ".venv\\Scripts\\python.exe",
  "model_dir": "models/emotion2vec_plus_base"
}
```

已有环境和权重时，直接配置这两个路径，无需重复安装或下载。`runtime.json` 不纳入版本控制。

### 启动和操作

1. 双击 **启动.cmd**，保持运行窗口开启；浏览器访问 http://127.0.0.1:5773 。页面打开过早时，等待服务就绪再刷新。
2. 选择 WAV 及分段方式，点击 **导入并准备片段**。
3. 点击 **自动分析表达**。首次需要加载本地模型，等待页面显示完成或明确错误。
4. 点击片段的 **▶ 时间区间** 回听，展开 **查看声学特征**；使用人工修正下拉框更改标签，自动保存。
5. 按表达或“待确认”“已人工修正”筛选，下载 **完整 JSON / 标注 CSV / 标签 SRT**。
6. 下次从“最近的录音”继续；结束时在运行窗口按 `Ctrl+C` 停止服务。

也可从项目根目录启动：

```powershell
.\.venv\Scripts\python.exe app.py
```

若使用已有环境，替换为该环境的 Python 路径。应用仅监听本机，不能直接作为公网多人服务部署。

## 2. 功能与使用方式

| 功能 | 使用说明 |
| --- | --- |
| WAV 导入 | 保留原文件，记录原采样率、声道数、时长及 SHA256；另外生成单声道 16 kHz 分析音频。 |
| 能量与停顿分段 | 按能量和间隔生成回听区间；可用于有停顿的口播，但不保证句子边界准确。 |
| 固定 4 秒窗口 | 为连续录音提供规则时间区间；最后不足 0.25 秒的尾段不生成片段。 |
| 自动表达分析 | 输出模型原始类别和完整分数，并按固定启发式规则提供“待确认”建议。 |
| 波形与回听 | 点击总览波形跳转；点击片段按钮从该段开始回听，到结束时间请求暂停。时间始终对应原始录音。 |
| 人工修正 | 与模型原始预测分开保存；选择“使用模型建议”可清除该段的人工修正。 |
| 筛选 | 支持各类表达、待确认、已人工修正。筛选只改变显示，不删除片段。 |
| 导出 | 三种格式均导出完整项目，**不受当前筛选条件限制**。 |

支持的模型类别为：中性 neutral、愉快 happy、悲伤 sad、愤怒 angry、恐惧 fearful、厌恶 disgusted、惊讶 surprised，以及 other / unknown。“待确认 review”是界面审阅状态，不是额外训练的表达类别。

导入上限：请求 150 MB、音频 15 分钟、最多 8 声道、采样率不高于 192 kHz。建议首次用 1–5 分钟的单人口播。空文件、无效采样或无法解码的 WAV 会被拒绝；只修改文件扩展名不能完成音频格式转换。

## 3. 怎样理解分数和声学曲线

模型分数用于展示模型输出和安排审阅，**不是经过校准的正确概率**。满足以下任一条件时，模型建议显示为“待确认”：最高分小于 0.55；前两类分差小于 0.15；最高分类别为 other 或 unknown。这些是固定启发式规则，未通过对比实验验证更可靠。

特征采用 40 ms 窗、20 ms 步长，覆盖整个片段：

| 曲线 | 单位与含义 | 阅读限制 |
| --- | --- | --- |
| RMS | dBFS，描述数字音频幅度 | 不是声压级；静音数值下限为 −180 dBFS。 |
| 频谱质心 | Hz，幅度频谱的加权中心 | 静音或无有效频谱时为 null；片段摘要取有效帧中位数。 |
| 自相关基频 F0 | Hz，约 60–500 Hz 的周期估计 | 需通过幅度、相关性与完整帧门限；无有效估计时为 null，曲线留空，不表示 0 Hz。 |

基频可能出现倍频、半频和缺失。声学曲线是帮助听音的描述性观测，不能直接解释神经模型为何给出某个标签。详细公式、参数与限制见英文报告第 2 章。

## 4. 导出与本地保存

| 文件 | 适合用途 | 内容 |
| --- | --- | --- |
| JSON | 完整留档、后续程序处理 | 录音信息、时间区间、特征轨迹、模型分数、原始预测、建议及人工修正。 |
| CSV | 表格审阅、按时间查找 | 每段一行，包含源哈希、片段编号、起止秒数，以及模型、建议、修正和最终有效标签。 |
| SRT | 在支持 SRT 的剪辑工具中显示表达标记 | 原始录音时间点和中文表达标签；时间按毫秒格式化，不含逐字内容。具体兼容性需在目标剪辑工具中确认。 |

导出采用的有效标签为：**人工修正优先，否则使用模型建议**。原始模型预测仍保留在 JSON 和 CSV 中。

每次导入在 `data/<录音ID>/` 中保存 `source.wav`、`analysis.wav` 和 `project.json`。备份工作时应复制整个录音目录；仅导出的标注文件不包含可回听的原始音频。当前界面不提供删除录音的按钮。

应用只监听本机 `127.0.0.1:5773`，上传音频发送给本机服务，模型从本地目录加载。不要把该原型直接当作面向公网的多人服务部署。

## 5. 仓库目录

```text
ToneCue/
├─ app.py / core.py          本地服务、音频处理与导出
├─ static/index.html        操作界面
├─ tests/                   自动功能测试
├─ 启动.cmd                  Windows 启动入口
├─ runtime.example.json     本地配置模板
├─ requirements.txt         应用依赖范围
├─ requirements-evaluation.txt  额外评估/绘图依赖
├─ evaluation/
│  ├─ PROTOCOL.md           固定评估协议与计时定义
│  ├─ manifest.json         推理前冻结的168条清单
│  ├─ predictions.jsonl     完整分数、预测、真实标签与耗时
│  ├─ summary.json          统计结果
│  ├─ environment.json      历史实验环境及模型哈希
│  ├─ *.py                  下载、识别、统计、审计及演示脚本
│  ├─ figures/              真实结果图表
│  └─ demo/                 来源映射、应用截图、导出与验证记录
├─ logs/workflow_tests.txt  原始自动测试记录
└─ THIRD_PARTY_NOTICES.md   来源与许可说明
```

运行时会创建 `data/`，用于本地录音和标注；该目录不会上传。`evaluation/environment.json` 中的路径记录历史实验位置，不是当前运行配置；当前配置以 `runtime.json` 为准。

## 6. 已完成的真实评估

数据来自 [RAVDESS 官方记录](https://zenodo.org/records/1188976) 的 `Audio_Speech_Actors_01-24.zip`，许可为 **CC BY-NC-SA 4.0**。以种子 5772，在 24 位演员的 7 类表达中各选 1 条原始语音，正式识别前冻结 168 条清单。calm 无对应模型类别，预先排除；disgust 对应模型的 disgusted。错误样本不删除，人工修正不用于计算准确率。

| 指标 | 已保存的实测结果 |
| --- | --- |
| 原始语音数量 | 168 |
| 原始 top-1 正确数量 | 152 |
| 准确率 | 90.48% |
| 七类宏平均 F1 | 0.9043 |
| 演员聚类 bootstrap 准确率区间 | 83.93%–95.83%（10,000 次重采样） |
| 模型构造时间 | 1.500 秒 |
| generate() 总耗时 | 44.978 秒 |
| 原始音频总时长 | 613.513 秒 |
| 汇总实时因子 RTF | 0.0733（推理总时长 / 音频总时长） |
| 自动验证 | 13 项测试通过；另有浏览器端到端演示记录 |

计时来自已记录的本机 CPU 运行；generate() 耗时不等于用户导入后到完成的全部等待时间。

此评估描述固定公开模型在所选表演式英语片段上的表现。预训练数据与 RAVDESS 是否重叠未排除，因此不属于严格未见数据泛化实验，不能据此证明中文、户外或自然口播的效果。项目未执行模型训练、降噪对照或待确认机制对照，也没有实测剪辑效率提升。

## 7. 测试与实验复现

从项目根目录运行功能测试，测试使用合成输入及明确的模型替身/失败注入，不要求下载真实模型：

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

已保存的13项通过记录见 `logs/workflow_tests.txt`。截图和 JSON 验证记录见 `evaluation/demo/`。浏览器演示使用公开片段构造音轨，不能作为新增独立识别样本。

如需复现正式实验，先阅读 `evaluation/PROTOCOL.md`。在单独工作副本中安装评估依赖，配置模型，再下载官方数据：

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-evaluation.txt
.\.venv\Scripts\python.exe evaluation/download.py
.\.venv\Scripts\python.exe evaluation/evaluate.py
.\.venv\Scripts\python.exe evaluation/summarize.py
.\.venv\Scripts\python.exe evaluation/analyze_errors.py
.\.venv\Scripts\python.exe evaluation/audit_integrity.py
```

仓库已保留完成的预测。识别脚本会复用已完成 ID；直接运行不是一次全新的模型测量。真正独立重跑时，应先在工作副本备份并移出既有预测和派生结果，再执行，并核对冻结清单；不要覆盖本仓库的历史证据。全新运行仍使用相同清单与固定规则。

`evaluation/demo.py` 在原始样本提取完成后可重建构造演示音轨并验证 API；会调用真实模型。重新生成的音轨保存在 `evaluation/demo/constructed_demo.wav`，原始来源见 `source_mapping.json`。仓库不附带该音频。

## 8. 常见问题

- **无法连接页面：**检查启动窗口是否仍开启；等待服务就绪再刷新。端口5773已占用时，先确认是否已有 ToneCue 在运行。
- **找不到模型：**检查 `runtime.json` 的 `model_dir` 和资源完整性。录音及人工标注仍可使用；失败会显示错误，不会补造预测。
- **没有检测到片段：**确认录音有效及音量，再尝试固定窗模式；纯静音不会生成片段。
- **基频曲线有空缺：**表示无有效估计，不表示0 Hz；可能与静音、周期性、门限或短尾帧有关。
- **高分但标签不对：**分数不是校准概率，回听后人工修正；原始预测仍保留。
- **筛选后导出仍有全部片段：**这是当前导出行为；可在 CSV 中进一步筛选。
- **分析被关闭中断：**重启后打开已有录音，再次分析；已保存人工修正保留。

## 9. 来源、许可及贡献

最初的 speech_tagger 原型提供 Flask、分段、保存和导出基础。ToneCue 加入全片段特征与曲线、测试、固定公开数据评估、错误分析和完整演示。预训练识别器由 emotion2vec 发布者提供，项目不声称自研识别架构。

模型、依赖和数据分别适用其来源许可，见 `THIRD_PARTY_NOTICES.md`；公开可下载不表示可任意商用。开发、实验脚本、图表和文档使用了 AI 协助；统计结果来自已保存的真实模型执行。仓库内容没有代为提交课程作业。
