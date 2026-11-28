# 声绪 ToneCue

**让口播素材更容易定位、回听和整理。**

ToneCue 是一个在本机运行的口播表达标注工具。导入 WAV 后，可以按原始时间轴分段、生成表达标签、查看声学曲线、回听并修正片段，再导出 JSON、CSV 或 SRT 标记，辅助后续剪辑。

- **原始时间轴**：分段、回听和导出均对应原录音的位置。
- **自动标签与人工修正**：复用 emotion2vec_plus_base；原始预测和人工修正分别保存。
- **可听、可看、可筛选**：波形定位、片段回听、RMS/频谱质心/基频曲线，以及表达类别筛选。
- **本地工作流**：录音和标注保存在本机；服务监听 `127.0.0.1:5773`。
- **通用导出**：JSON 留档、CSV 表格审阅、SRT 表达标记。

标签描述听起来的表达方式，不推断真实心理状态。SRT 只含表达标签，不提供逐字转写；ToneCue 不直接输出剪辑成片。

## 快速开始

### 1. 获取项目和安装依赖

在 Windows PowerShell 中运行：

```powershell
git clone https://github.com/FishmeetBro/ToneCue.git
cd ToneCue
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
Copy-Item runtime.example.json runtime.json
```

已有兼容环境时可以直接使用。PyTorch 和 torchaudio 需要相互兼容；历史基准环境见 [environment.json](evaluation/environment.json)，依赖文件给出主要版本范围。

### 2. 配置本地模型

从 [emotion2vec_plus_base 发布者页面](https://huggingface.co/emotion2vec/emotion2vec_plus_base) 按其说明与许可取得完整模型资源。放入 `models/emotion2vec_plus_base/`，或把 `runtime.json` 指向已有资源：

```json
{
  "python": ".venv\\Scripts\\python.exe",
  "model_dir": "models/emotion2vec_plus_base"
}
```

模型目录需包含 `model.pt`、`config.yaml`、`tokens.txt` 等配套文件。模型权重不随仓库分发；本地配置、环境和录音不纳入版本控制。

### 3. 启动并标注

双击 **启动.cmd**，或在项目根目录运行：

```powershell
.\.venv\Scripts\python.exe app.py
```

浏览器打开 **http://127.0.0.1:5773**。首次分析需加载模型；若页面先于服务打开，稍后刷新即可。

1. 选择 WAV，选择“能量与停顿分段”或“固定 4 秒窗口”，点击 **导入并准备片段**。
2. 点击 **自动分析表达**，等待进度完成。
3. 点击片段的 **▶ 时间区间** 回听，展开 **查看声学特征**；通过下拉框人工修正标签。
4. 按类别、待确认或已修正状态筛选，然后下载 **完整 JSON / 标注 CSV / 标签 SRT**。
5. 下次从“最近的录音”继续工作；在运行窗口按 `Ctrl+C` 停止服务。

## 使用要点

| 项目 | 行为 |
| --- | --- |
| 输入 | WAV；最多150 MB、15分钟、8声道，采样率不高于192 kHz。 |
| 分段 | 能量模式定位活动区间；固定窗模式每4秒一段，省略不足0.25秒的末尾。边界不保证对应句子。 |
| 标签 | neutral、happy、sad、angry、fearful、disgusted、surprised、other、unknown。 |
| 待确认 | 固定启发式规则产生的审阅建议，不是额外表达类别，也不是可靠性保证。 |
| 人工修正 | 自动保存；选择“使用模型建议”可清除修正。原预测始终保留。 |
| 导出范围 | 始终导出完整录音的全部片段，筛选只影响界面显示。 |
| 有效标签 | 人工修正优先，否则使用模型建议。 |
| 本地保存 | `data/<录音ID>/` 包含原音频、分析音频和标注；备份时复制整个录音目录。 |

分数不是校准后的正确概率。40 ms窗、20 ms步长的声学曲线用于辅助听音；基频空缺表示没有有效估计，不表示0 Hz。特征不是模型决策的因果解释。算法参数与缺失条件可查阅 [core.py](core.py)。

## 示例与数据

直接导入自己的 WAV 即可使用，**运行应用不需要下载评估数据集**。数据准备、示例来源及共享方式见 [数据指南](docs/DATA.md)。

仓库保留了168条公开语音的冻结清单、完整预测和统计：准确率90.48%，七类宏F1为0.9043。结果来自表演式英语数据，预训练重叠未排除；不能据此保证中文、户外或自然口播效果。详细条件见 [评估协议](evaluation/PROTOCOL.md) 和 [统计结果](evaluation/summary.json)。

## 测试与结构

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

自动测试覆盖时间坐标、导出、持久化、重采样、缺失值和异常输入等流程；不需要真实模型。历史结果见 [测试记录](logs/workflow_tests.txt)。

```text
app.py / core.py          本地服务、音频处理与导出
static/                  操作界面
tests/                   自动测试
docs/                    数据与使用说明
evaluation/              基准协议、清单、预测、统计与复现脚本
runtime.example.json     本地配置模板
requirements*.txt        应用与评估依赖
```

## 常见问题

- **页面无法连接**：检查启动窗口是否仍开启；确认5773端口是否已有实例运行。
- **找不到模型**：核对 `runtime.json` 的路径及模型配套文件；录音与人工标注仍可使用。
- **没有检测到片段**：检查录音和音量，再尝试固定窗模式；纯静音不会生成片段。
- **标签分数高但不合适**：回听后人工修正，原预测会保留。
- **分析中断**：重启后打开已有录音，再次分析；已保存修正保留。

## 来源与许可

ToneCue 使用 emotion2vec、FunASR、PyTorch、NumPy、SciPy、SoundFile 和 Flask 等资源；初始应用基础来自 speech_tagger。具体来源、数据条款与开发贡献见 [第三方声明](THIRD_PARTY_NOTICES.md)。模型、数据与各项依赖适用各自许可。
