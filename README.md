# 视频内容总结 Agent

本项目是一个本地运行的视频内容总结 Agent。v0.1 目标是跑通单个本地 `mp4` 视频到结构化 Markdown 总结的最小闭环。

## v0.1 范围

v0.1 只实现以下能力：

1. 上传单个本地 `mp4` 视频。
2. 使用 FFmpeg 提取音频。
3. 调用语音转写模型生成 `transcript.txt`。
4. 清洗并保存转写文本。
5. 基于转写文本生成结构化总结。
6. 保存 `summary.md`。
7. 写入 CSV 处理日志。
8. 通过 Streamlit 页面完成上传、处理、展示和下载。

## 环境准备

- Python 3.10 或更高版本。
- 安装 Python 依赖：`pip install -r requirements.txt`。
- 本地安装 FFmpeg，并确保 `ffmpeg` 命令可在终端中直接运行。
- 默认使用本地 faster-whisper 做语音转写。
- 默认使用 DeepSeek 生成结构化总结；如需切回 OpenAI，可修改 `.env`。

## .env 配置

可以在项目根目录创建 `.env` 文件：

```env
LLM_PROVIDER=deepseek
DEEPSEEK_API_KEY=your_deepseek_api_key_here
DEEPSEEK_BASE_URL=https://api.deepseek.com
DEEPSEEK_MODEL=deepseek-v4-flash
OPENAI_TRANSCRIBE_MODEL=whisper-1
TRANSCRIBE_PROVIDER=local
LOCAL_WHISPER_MODEL=base
LOCAL_WHISPER_DEVICE=cpu
LOCAL_WHISPER_COMPUTE_TYPE=int8
LOCAL_WHISPER_LANGUAGE=zh
```

`LLM_PROVIDER` 用于选择总结模型供应商，支持 `deepseek` 或 `openai`。默认值为 `deepseek`。

`DEEPSEEK_API_KEY` 用于 DeepSeek 总结模型调用。

`DEEPSEEK_BASE_URL` 是 DeepSeek 的 OpenAI-compatible API 地址，默认使用 `https://api.deepseek.com`。

`DEEPSEEK_MODEL` 用于指定 DeepSeek 总结模型，默认使用 `deepseek-v4-flash`。

`OPENAI_TRANSCRIBE_MODEL` 只在 `TRANSCRIBE_PROVIDER=openai` 时用于 OpenAI 语音转写；如果使用本地 faster-whisper，可不配置。

`TRANSCRIBE_PROVIDER` 用于选择转写方式，支持 `local` 或 `openai`。默认值为 `local`。

`LOCAL_WHISPER_MODEL` 可以是模型名称，例如 `base`、`small`，也可以是本地模型目录路径。

`LOCAL_WHISPER_DEVICE`、`LOCAL_WHISPER_COMPUTE_TYPE` 和 `LOCAL_WHISPER_LANGUAGE` 用于配置本地 faster-whisper 转写。

## FFmpeg 说明

v0.1 使用 FFmpeg 从单个 `mp4` 视频中提取音频。请确保 `ffmpeg` 命令可在终端中直接运行；如果系统未检测到 FFmpeg，程序会返回清晰错误信息。

## DeepSeek 总结配置

v0.1 默认用本地 faster-whisper 完成语音转写，用 DeepSeek 完成结构化总结。DeepSeek API 兼容 OpenAI SDK，因此项目继续使用 `openai` Python 依赖，通过 `base_url` 切换到 DeepSeek。

`.env` 推荐配置：

```env
LLM_PROVIDER=deepseek
DEEPSEEK_API_KEY=your_deepseek_api_key_here
DEEPSEEK_BASE_URL=https://api.deepseek.com
DEEPSEEK_MODEL=deepseek-v4-flash
```

可选模型：

- `deepseek-v4-flash`：默认推荐，适合先跑通 v0.1。
- `deepseek-v4-pro`：可在需要更强总结质量时尝试。

如果要临时跳过真实总结调用，可以设置：

```env
MOCK_SUMMARY_MODE=true
```

## OpenAI 配置

如需切回 OpenAI 总结或使用 OpenAI 转写，可以直接通过环境变量配置：

```bash
set LLM_PROVIDER=openai
set OPENAI_API_KEY=your_api_key_here
set OPENAI_MODEL=gpt-4o-mini
set OPENAI_TRANSCRIBE_MODEL=whisper-1
```

PowerShell 可使用：

```powershell
$env:LLM_PROVIDER="openai"
$env:OPENAI_API_KEY="your_api_key_here"
$env:OPENAI_MODEL="gpt-4o-mini"
$env:OPENAI_TRANSCRIBE_MODEL="whisper-1"
```

## 本地 faster-whisper 转写模式

本地转写可以减少 OpenAI API 转写费用，并让音频转文字步骤主要在本机完成。v0.1 默认使用本地 faster-whisper 转写，后续总结仍会按当前流程调用总结模型。

安装依赖：

```bash
pip install -r requirements.txt
```

推荐模型：

- `base`：适合功能测试，下载和运行成本较低。
- `small`：中文效果通常更好，但下载体积和运行耗时会增加。

### 自动下载方式

将 `LOCAL_WHISPER_MODEL` 设置为模型名称时，faster-whisper 会在第一次运行时自动下载模型：

```env
TRANSCRIBE_PROVIDER=local
LOCAL_WHISPER_MODEL=base
LOCAL_WHISPER_DEVICE=cpu
LOCAL_WHISPER_COMPUTE_TYPE=int8
LOCAL_WHISPER_LANGUAGE=zh
```

第一次运行本地转写时，模型缓存位置由 faster-whisper / Hugging Face 默认机制管理，项目不会写死本地模型路径。

### 手动下载方式

如果希望提前下载模型，或在运行时避免联网，可以使用 Hugging Face CLI 手动下载。先确保已安装依赖，然后运行：

```bash
hf download Systran/faster-whisper-base --local-dir E:\models\faster-whisper-base
```

也可以下载 `small` 模型：

```bash
hf download Systran/faster-whisper-small --local-dir E:\models\faster-whisper-small
```

如果你的环境没有 `hf` 命令，可以尝试：

```bash
huggingface-cli download Systran/faster-whisper-base --local-dir E:\models\faster-whisper-base
```

手动下载后，在 `.env` 中把 `LOCAL_WHISPER_MODEL` 设置为本地模型目录路径：

```env
TRANSCRIBE_PROVIDER=local
LOCAL_WHISPER_MODEL=E:\models\faster-whisper-base
LOCAL_WHISPER_DEVICE=cpu
LOCAL_WHISPER_COMPUTE_TYPE=int8
LOCAL_WHISPER_LANGUAGE=zh
```

当 `LOCAL_WHISPER_MODEL` 是本地路径时，程序会检查该目录是否存在，并使用 `local_files_only=True` 加载，不会联网下载模型。

如果希望自动识别语言，可以将 `LOCAL_WHISPER_LANGUAGE` 设置为空字符串：

```env
LOCAL_WHISPER_LANGUAGE=
```

运行页面：

```bash
streamlit run app.py
```

### OpenAI 额度不足时测试流程

如果本地 faster-whisper 转写正常，但 OpenAI 返回 `insufficient_quota`，可以只模拟总结阶段：

```env
MOCK_MODE=false
MOCK_SUMMARY_MODE=true
TRANSCRIBE_PROVIDER=local
```

此模式会继续使用本地 faster-whisper 做真实转写，但总结阶段不调用 OpenAI，只生成符合 v0.1 结构的模拟 Markdown。真实总结仍需要可用的 DeepSeek 或 OpenAI API Key 和账户额度。
如需切回 OpenAI 转写：

```env
TRANSCRIBE_PROVIDER=openai
OPENAI_API_KEY=your_api_key_here
OPENAI_TRANSCRIBE_MODEL=whisper-1
```

## 运行命令

Streamlit 页面：

```bash
streamlit run app.py
```

基础设施测试：

```bash
python main.py
```

该命令会初始化数据目录，并写入一条模拟日志。

## 检查日志文件

基础设施测试完成后，检查：

```text
data/logs/process_log.csv
```

日志字段遵循 PRD 中的数据记录设计，包括 `task_id`、`video_name`、`summary_type`、`status` 和 `error_message` 等。

## 测试命令

运行全部测试：

```bash
pytest
```

只运行文本处理模块测试：

```bash
python -m pytest tests/test_text_tool.py
```

只运行视频输入模块测试：

```bash
python -m pytest tests/test_video_tool.py
```

只运行语音转写模块测试：

```bash
python -m pytest tests/test_transcribe_tool.py
```

只运行总结模块测试：

```bash
python -m pytest tests/test_summarize_tool.py
```

只运行后端主流程测试：

```bash
python -m pytest tests/test_main.py
```

只运行 Streamlit 入口测试：

```bash
python -m pytest tests/test_app.py
```

## 当前暂不支持功能

- 多视频批量处理。
- 长视频复杂自动切片。
- 视频画面理解和关键帧识别。
- 向量数据库和视频内容问答。
- 登录、权限和历史记录系统。
- Word / PDF 导出。
- 思维导图、自动剪辑或字幕回写。
- 复杂多 Agent 编排。

## 项目结构

```text
video_summary_agent/
├─ AGENTS.md
├─ PRD.md
├─ README.md
├─ requirements.txt
├─ app.py
├─ main.py
├─ config.py
├─ tools/
│  ├─ video_tool.py
│  ├─ transcribe_tool.py
│  ├─ text_tool.py
│  ├─ summarize_tool.py
│  └─ log_tool.py
├─ prompts/
│  └─ summary_prompt.md
├─ data/
│  ├─ videos/
│  ├─ audios/
│  ├─ transcripts/
│  ├─ outputs/
│  └─ logs/
└─ tests/
   ├─ test_video_tool.py
   ├─ test_text_tool.py
   ├─ test_transcribe_tool.py
   └─ test_summarize_tool.py
```

## 开发原则

- 只做 `PRD.md` 中定义的 v0.1。
- 所有项目内部路径从项目根目录派生，不写死用户本地绝对路径。
- 外部本地模型目录只从环境变量读取。
- `app.py` 只负责页面交互，不堆叠复杂业务逻辑。
- 每个工具函数只完成一个明确功能。
- 所有异常需要返回清晰错误信息，并写入日志。



## v0.1 封装说明

### 处理进度可视化

Streamlit 页面会在单视频处理过程中显示进度条和当前阶段文本。当前阶段包括保存上传视频、初始化任务、检查视频格式、提取音频、音频转写、保存转写、清洗文本、生成总结和保存总结文件。

进度由 `main.py` 的 `run_video_summary(..., progress_callback=...)` 上报，`app.py` 只负责显示 UI，不承载视频处理、转写或总结业务逻辑。

### 环境变量示例

项目提供 `.env.example` 作为配置模板。新用户可以复制一份并改名为 `.env`：

```bash
copy .env.example .env
```

PowerShell 也可以使用：

```powershell
Copy-Item .env.example .env
```

`.env` 已被 `.gitignore` 忽略，不应提交到 Git。请只在本地 `.env` 中填写真实的 `DEEPSEEK_API_KEY`、`OPENAI_API_KEY` 或本地模型路径。

### Git 提交边界

`.gitignore` 会忽略本地密钥、虚拟环境、运行产物、本地模型和大型音视频文件，包括 `.env`、`.venv/`、`models/`、`data/` 下生成的视频、音频、转写、总结和日志文件。

`data/videos/`、`data/audios/`、`data/transcripts/`、`data/outputs/` 和 `data/logs/` 目录通过 `.gitkeep` 保留目录结构，便于新用户 clone 后直接运行。
