"""Tests for text_tool.py."""

from tools.text_tool import clean_transcript, read_text, save_text, split_text


def test_clean_transcript_removes_extra_blank_lines() -> None:
    raw = "  第一段   内容。\n\n\n第二段\t\t内容。\n\n第二段\t\t内容。  "

    cleaned = clean_transcript(raw)

    assert cleaned == "第一段 内容。\n\n第二段 内容。"


def test_clean_transcript_handles_empty_text() -> None:
    assert clean_transcript("") == ""
    assert clean_transcript(" \n\t ") == ""
    assert clean_transcript(None) == ""


def test_split_text_short_text() -> None:
    text = "这是一段短文本。"

    assert split_text(text, max_chars=100) == [text]


def test_split_text_long_text() -> None:
    text = "第一句。" * 20

    chunks = split_text(text, max_chars=20)

    assert len(chunks) > 1
    assert "".join(chunk.replace("\n\n", "") for chunk in chunks) == text
    assert all(len(chunk) <= 20 for chunk in chunks)


def test_save_and_read_text(tmp_path) -> None:
    output_path = tmp_path / "nested" / "transcript.txt"
    text = "保存并读取文本。"

    saved_path = save_text(text, output_path)

    assert saved_path == str(output_path)
    assert read_text(output_path) == text
