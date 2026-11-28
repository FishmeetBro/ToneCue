# 数据与示例

## 普通使用

应用接受本机 WAV 文件。运行表达标注、回听、修正和导出流程不需要 RAVDESS 或其他评估数据；只需配置好本地模型。用户录音保存在 `data/`，不会随 Git 提交。

当前仓库提供示例标注 JSON/CSV/SRT、来源映射和基准结果；没有附带原始音频或模型权重。

## 获取公开评估数据

- 数据：Steven R. Livingstone 与 Frank A. Russo 发布的 RAVDESS。
- 官方入口：https://zenodo.org/records/1188976
- 使用文件：`Audio_Speech_Actors_01-24.zip`，208,468,073字节，约208.5 MB。
- MD5：`bc696df654c87fed845eb13823edef8a`。
- 许可：[CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/)。

从项目根目录下载并校验：

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-evaluation.txt
.\.venv\Scripts\python.exe evaluation/download.py
```

下载脚本检查官方文件的MD5，不会把未通过校验的部分下载当作有效数据。获取数据不要求运行模型。若已有同一压缩包，可放在 `evaluation/` 后执行脚本校验，避免重复下载。

## 复现识别基准

先阅读 [固定评估协议](../evaluation/PROTOCOL.md)，再在独立工作副本中运行：

```powershell
.\.venv\Scripts\python.exe evaluation/evaluate.py
.\.venv\Scripts\python.exe evaluation/summarize.py
.\.venv\Scripts\python.exe evaluation/analyze_errors.py
.\.venv\Scripts\python.exe evaluation/audit_integrity.py
```

识别脚本按冻结清单提取原始片段，并复用已有的完成预测。仓库已包含完整预测，因此直接执行不等于重新测量模型。独立重跑前，在工作副本备份并移出既有预测及派生结果；保持冻结清单、模型资源标识和协议不变。

基准文件各有用途：`manifest.json`记录输入及哈希；`predictions.jsonl`保存完整输出与耗时；`summary.json`保存统计；`environment.json`记录历史环境和资源哈希。环境记录中的模型路径已替换为占位标识，实际加载位置以本机 `runtime.json` 为准。

## 构造演示素材

`evaluation/demo/source_mapping.json`记录了3条公开片段的ID、原始哈希及拼接位置。派生音轨在开头及片段间加入静音，转换为单声道16 kHz；只验证标注流程，不增加独立评估样本。

下载数据并提取冻结样本后，`evaluation/demo.py`可重建音轨、调用真实模型并验证API；它会在本机创建录音项目和派生输出。生成文件为 `evaluation/demo/constructed_demo.wav`，可在界面中导入。历史浏览器检查记录保留在 `evaluation/demo/browser_verification.json`；旧版界面的截图不包含在当前分发内容中。

## 分享数据的推荐方式

| 内容 | 推荐位置 |
| --- | --- |
| 代码、配置模板、来源清单、校验值和小型标注示例 | Git 仓库 |
| 少量短演示音频 | 小文件可单独分发，附来源、许可及改动说明；目前未随仓库提供 |
| 完整 RAVDESS 压缩包与大量派生音频 | 保留官方下载入口，按需获取 |
| 模型权重 | 使用模型发布者下载渠道及其许可 |
| 用户录音、本机环境与缓存 | 保留在本机 |

RAVDESS许可允许在遵守条款时复制和改编。共享时需保留适当署名、来源与许可链接，标明改动；仅限非商业用途，改编内容按相同许可分发。这些条款适用于相应数据及其派生素材，不能替代模型或代码本身的许可。

完整压缩包超过GitHub普通Git的100 MiB单文件限制。虽然Git LFS和Release可用于大文件分发，这里保留原作者下载渠道更便于保持版本、来源和许可一致，也能让克隆仓库更轻量。

参考：[官方数据记录](https://zenodo.org/records/1188976)、[许可条款](https://creativecommons.org/licenses/by-nc-sa/4.0/)、[GitHub大文件说明](https://docs.github.com/en/repositories/working-with-files/managing-large-files/about-large-files-on-github)。
