# AGENTS.md

## 1. 项目目标

本项目是一个视频内容总结 Agent。

当前阶段只实现 v0.1 最小可行版本，目标是跑通以下完整链路：

1. 用户上传本地 mp4 视频文件。
2. 系统提取视频中的音频。
3. 系统将音频转写为文本。
4. 系统清洗并保存转写文本。
5. 系统根据转写文本生成结构化总结。
6. 系统展示总结结果，并导出 Markdown 文件。

本项目第一版优先追求流程可复现、结构清晰、功能边界明确，不追求复杂功能完整。

---

## 2. 核心依据

所有开发任务必须优先遵循项目根目录中的 `PRD.md`。

如果 `PRD.md` 与用户最新指令冲突，以用户最新指令为准。

如果需求不明确，先提出问题或给出合理假设，不要擅自扩大功能范围。

---

## 3. 当前版本范围

当前只实现 `PRD.md` 中定义的 v0.1 功能。

v0.1 必须包含：

1. 本地单视频上传。
2. mp4 格式检查。
3. 使用 FFmpeg 提取音频。
4. 调用语音转写模型生成 transcript.txt。
5. 清洗转写文本。
6. 生成结构化总结。
7. 保存 summary.md。
8. 写入处理日志。
9. 提供 Streamlit 页面完成上传、处理、展示和下载。

---

## 4. 暂不实现内容

当前版本不要主动实现以下功能：

1. 多视频批量处理。
2. 长视频复杂自动切片。
3. 视频画面理解。
4. 关键帧识别。
5. 向量数据库。
6. 基于视频内容的问答系统。
7. 用户登录和权限管理。
8. 历史记录系统。
9. Word / PDF 导出。
10. 思维导图生成。
11. 自动剪辑或字幕回写。
12. 复杂多 Agent 编排。

如果发现这些功能有价值，只能写入后续建议，不要直接实现。

---

## 5. 技术栈约束

优先使用以下技术：

1. Python
2. Streamlit
3. FFmpeg
4. OpenAI API
5. Markdown 文件输出
6. CSV 日志记录

不引入不必要的复杂框架。

新增依赖必须写入 `requirements.txt`。

---

## 6. 推荐项目结构

项目结构应优先按照以下形式创建：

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
   └─ test_summarize_tool.py