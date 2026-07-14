"""Tests for summarize_tool.py."""

from pathlib import Path
import sys
from types import SimpleNamespace

import pytest

from tools.summarize_tool import (
    build_summary_prompt,
    ensure_summary_structure,
    load_summary_prompt,
    save_summary,
    summarize_transcript,
    build_mock_summary,
    _create_llm_client,
)


COMPLETE_SUMMARY = """# 视频内容总结

## 1. 一句话概括
这是概括。

## 2. 核心观点
- 观点一

## 3. 结构化笔记
- 笔记

## 4. 时间轴总结 / 内容阶段总结
- 阶段

## 5. 关键词
关键词

## 6. 可执行建议
建议

## 7. 不确定内容说明
无
"""


class DummyCompletions:
    def __init__(self, content: str = COMPLETE_SUMMARY) -> None:
        self.calls = []
        self.content = content

    def create(self, **kwargs):
        self.calls.append(kwargs)
        return SimpleNamespace(
            choices=[SimpleNamespace(message=SimpleNamespace(content=self.content))]
        )


class DummyClient:
    def __init__(self, content: str = COMPLETE_SUMMARY) -> None:
        self.chat = SimpleNamespace(completions=DummyCompletions(content=content))



def test_create_llm_client_uses_deepseek_base_url(monkeypatch) -> None:
    calls = []

    class FakeOpenAI:
        def __init__(self, **kwargs) -> None:
            calls.append(kwargs)

    monkeypatch.setitem(sys.modules, "openai", SimpleNamespace(OpenAI=FakeOpenAI))
    monkeypatch.setenv("LLM_PROVIDER", "deepseek")
    monkeypatch.setenv("DEEPSEEK_API_KEY", "test-deepseek-key")
    monkeypatch.setenv("DEEPSEEK_BASE_URL", "https://api.deepseek.com")

    _create_llm_client()

    assert calls[0]["api_key"] == "test-deepseek-key"
    assert calls[0]["base_url"] == "https://api.deepseek.com"

def test_load_summary_prompt(tmp_path) -> None:
    prompt_path = tmp_path / "summary_prompt.md"
    prompt_path.write_text("类型：【总结类型】\n文本：【转写文本】", encoding="utf-8")

    assert load_summary_prompt(prompt_path) == "类型：【总结类型】\n文本：【转写文本】"


def test_build_summary_prompt_replaces_placeholders() -> None:
    prompt = build_summary_prompt("类型：【总结类型】\n文本：【转写文本】", "清洗文本", "学习笔记")

    assert "学习笔记" in prompt
    assert "清洗文本" in prompt
    assert "【总结类型】" not in prompt
    assert "【转写文本】" not in prompt


def test_summarize_transcript_uses_client_and_model(tmp_path) -> None:
    prompt_path = tmp_path / "summary_prompt.md"
    prompt_path.write_text("类型：【总结类型】\n文本：【转写文本】", encoding="utf-8")
    client = DummyClient()

    summary = summarize_transcript("清洗后的转写文本", "通用总结", prompt_path, model="test-model", client=client)

    assert "# 视频内容总结" in summary
    call = client.chat.completions.calls[0]
    assert call["model"] == "test-model"
    assert call["messages"][1]["content"].find("清洗后的转写文本") != -1



def test_summarize_transcript_mock_mode_skips_openai(monkeypatch, tmp_path) -> None:
    prompt_path = tmp_path / "summary_prompt.md"
    prompt_path.write_text("Prompt", encoding="utf-8")
    monkeypatch.setenv("MOCK_SUMMARY_MODE", "true")

    summary = summarize_transcript("这是一段转写文本", "通用总结", prompt_path, client=None)

    assert "# 视频内容总结" in summary
    assert "MOCK_MODE 模拟总结" in summary
    assert "## 7. 不确定内容说明" in summary


def test_build_mock_summary_has_required_sections() -> None:
    summary = build_mock_summary("转写文本", "学习笔记")

    assert "# 视频内容总结" in summary
    assert "## 1. 一句话概括" in summary
    assert "## 7. 不确定内容说明" in summary

def test_summarize_transcript_mock_summary_mode_does_not_require_mock_mode(monkeypatch, tmp_path) -> None:
    prompt_path = tmp_path / "summary_prompt.md"
    prompt_path.write_text("Prompt", encoding="utf-8")
    monkeypatch.setenv("MOCK_MODE", "false")
    monkeypatch.setenv("MOCK_SUMMARY_MODE", "true")

    summary = summarize_transcript("本地 whisper 真实转写文本", "通用总结", prompt_path)

    assert "MOCK_MODE 模拟总结" in summary
    assert "本地 whisper 真实转写文本" in summary
def test_summarize_transcript_rejects_empty_text(tmp_path) -> None:
    prompt_path = tmp_path / "summary_prompt.md"
    prompt_path.write_text("Prompt", encoding="utf-8")

    with pytest.raises(ValueError, match="转写文本为空"):
        summarize_transcript("  ", "通用总结", prompt_path, client=DummyClient())


def test_ensure_summary_structure_adds_missing_sections() -> None:
    summary = ensure_summary_structure("只有一点内容")

    assert summary.startswith("# 视频内容总结")
    assert "## 1. 一句话概括" in summary
    assert "## 7. 不确定内容说明" in summary


def test_save_summary(tmp_path) -> None:
    summary_path = save_summary("# 视频内容总结\n", tmp_path, task_id="task123")

    assert summary_path == tmp_path / "task123_summary.md"
    assert summary_path.read_text(encoding="utf-8") == "# 视频内容总结\n"




