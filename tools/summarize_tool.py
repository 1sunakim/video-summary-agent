"""Markdown summary generation helpers."""

from pathlib import Path
from typing import Any

from config import OUTPUTS_DIR, SUMMARY_PROMPT_PATH, ensure_directories, get_default_model, get_llm_api_key, get_llm_base_url, get_llm_provider, get_mock_summary_mode


REQUIRED_SUMMARY_SECTIONS = (
    "## 1. 一句话概括",
    "## 2. 核心观点",
    "## 3. 结构化笔记",
    "## 4. 时间轴总结 / 内容阶段总结",
    "## 5. 关键词",
    "## 6. 可执行建议",
    "## 7. 不确定内容说明",
)


def load_summary_prompt(prompt_path: Path = SUMMARY_PROMPT_PATH) -> str:
    """Load the v0.1 summary prompt template from a project-relative path."""
    path = Path(prompt_path)
    if not path.exists():
        raise FileNotFoundError(f"总结 Prompt 文件不存在：{path}")
    if not path.is_file():
        raise IsADirectoryError(f"总结 Prompt 路径不是文件：{path}")

    try:
        content = path.read_text(encoding="utf-8")
    except OSError as exc:
        raise RuntimeError(f"读取总结 Prompt 失败：{path}，原因：{exc}") from exc

    if not content.strip():
        raise RuntimeError(f"总结 Prompt 文件为空：{path}")
    return content


def summarize_transcript(
    clean_transcript: str,
    summary_type: str,
    prompt_path: Path = SUMMARY_PROMPT_PATH,
    model: str | None = None,
    client: Any | None = None,
) -> str:
    """Generate a structured Markdown summary from cleaned transcript text."""
    if not isinstance(clean_transcript, str) or not clean_transcript.strip():
        raise ValueError("转写文本为空，无法生成总结。")
    if not isinstance(summary_type, str) or not summary_type.strip():
        summary_type = "通用总结"

    if get_mock_summary_mode():
        return build_mock_summary(clean_transcript, summary_type)

    prompt = build_summary_prompt(load_summary_prompt(prompt_path), clean_transcript, summary_type)
    llm_client = client or _create_llm_client()
    model_name = model or get_default_model()

    try:
        response = llm_client.chat.completions.create(
            model=model_name,
            messages=[
                {"role": "system", "content": "你是一个专业的视频内容总结 Agent。"},
                {"role": "user", "content": prompt},
            ],
            temperature=0.2,
        )
    except Exception as exc:
        raise RuntimeError(f"总结生成失败，请重新尝试。原因：{exc}") from exc

    summary = _extract_summary_text(response).strip()
    if not summary:
        raise RuntimeError("总结生成失败：模型返回了空内容。")

    return ensure_summary_structure(summary)



def build_mock_summary(clean_transcript: str, summary_type: str) -> str:
    """Build a PRD-shaped mock summary without calling OpenAI."""
    preview = clean_transcript.strip().replace("\n", " ")[:160]
    summary = f"""# 视频内容总结

## 1. 一句话概括
MOCK_MODE 模拟总结：该视频的转写文本已生成，当前未调用 OpenAI 总结模型。

## 2. 核心观点
- 当前总结类型：{summary_type.strip() or "通用总结"}
- 本内容为模拟输出，用于在无 OpenAI 额度时验证 v0.1 流程。
- 真实观点需要关闭 MOCK_MODE 并使用可用的 OpenAI API Key 生成。

## 3. 结构化笔记
- 已完成音频转写文本输入。
- 转写文本预览：{preview or "无可用预览"}

## 4. 时间轴总结 / 内容阶段总结
- 模拟阶段：已接收转写文本，但未进行真实语义总结。

## 5. 关键词
MOCK_MODE、本地流程、转写文本、结构化总结、OpenAI 额度

## 6. 可执行建议
- 如需真实总结，请确认 OpenAI 账户有可用额度。
- 如只需测试流程，可保持 MOCK_MODE=true。
- 如需本地真实总结，需要后续接入本地文本模型，当前 v0.1 暂未实现。

## 7. 不确定内容说明
该结果为模拟总结，不代表视频真实内容。
"""
    return ensure_summary_structure(summary)

def build_summary_prompt(prompt_template: str, clean_transcript: str, summary_type: str) -> str:
    """Fill the v0.1 summary prompt placeholders."""
    return (
        prompt_template.replace("【总结类型】", summary_type.strip() or "通用总结")
        .replace("【转写文本】", clean_transcript.strip())
    )


def ensure_summary_structure(summary_markdown: str) -> str:
    """Ensure the generated Markdown contains the PRD-required sections."""
    summary = summary_markdown.strip()
    if not summary.startswith("# 视频内容总结"):
        summary = f"# 视频内容总结\n\n{summary}"

    missing_sections = [section for section in REQUIRED_SUMMARY_SECTIONS if section not in summary]
    if missing_sections:
        additions = "\n\n".join(f"{section}\n不确定" for section in missing_sections)
        summary = f"{summary}\n\n{additions}"

    return f"{summary}\n"


def save_summary(summary_markdown: str, output_dir: Path = OUTPUTS_DIR, task_id: str | None = None) -> Path:
    """Save generated Markdown summary as summary.md."""
    try:
        ensure_directories()
        output_dir = Path(output_dir)
        output_dir.mkdir(parents=True, exist_ok=True)
        filename = f"{task_id}_summary.md" if task_id else "summary.md"
        summary_path = output_dir / filename
        summary_path.write_text(summary_markdown if isinstance(summary_markdown, str) else "", encoding="utf-8")
        return summary_path
    except OSError as exc:
        raise RuntimeError(f"保存总结文件失败：{output_dir}，原因：{exc}") from exc


def _create_llm_client() -> Any:
    """Create an OpenAI-compatible client for the configured summary provider."""
    provider = get_llm_provider()
    api_key = get_llm_api_key()
    if not api_key:
        env_name = "DEEPSEEK_API_KEY" if provider == "deepseek" else "OPENAI_API_KEY"
        raise RuntimeError(f"未检测到 {env_name}，请先配置环境变量或 .env 文件。")

    try:
        from openai import OpenAI
    except ImportError as exc:
        raise RuntimeError("未安装 openai 依赖，请先运行 pip install -r requirements.txt。") from exc

    base_url = get_llm_base_url()
    if base_url:
        return OpenAI(api_key=api_key, base_url=base_url)
    return OpenAI(api_key=api_key)


def _extract_summary_text(response: Any) -> str:
    """Extract text from common chat completion response shapes."""
    if isinstance(response, str):
        return response
    if isinstance(response, dict):
        choices = response.get("choices", [])
        if choices:
            message = choices[0].get("message", {})
            return str(message.get("content", ""))
        return str(response.get("content", ""))

    choices = getattr(response, "choices", [])
    if choices:
        first_choice = choices[0]
        message = getattr(first_choice, "message", None)
        if isinstance(message, dict):
            return str(message.get("content", ""))
        return str(getattr(message, "content", ""))
    return str(getattr(response, "content", ""))



