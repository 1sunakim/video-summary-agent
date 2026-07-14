"""Transcript cleaning and text file helpers."""

import re
from pathlib import Path
from typing import Any


_SENTENCE_END_RE = re.compile(r"(?<=[。！？!?；;])")


def clean_transcript(transcript: str) -> str:
    """Clean raw transcript text without changing its core meaning."""
    if not isinstance(transcript, str):
        return ""

    normalized = transcript.replace("\r\n", "\n").replace("\r", "\n").strip()
    if not normalized:
        return ""

    cleaned_lines: list[str] = []
    previous_line = ""
    for raw_line in normalized.split("\n"):
        line = re.sub(r"[ \t\f\v]+", " ", raw_line).strip()
        if not line:
            continue
        if line == previous_line:
            continue
        cleaned_lines.append(line)
        previous_line = line

    return "\n\n".join(cleaned_lines)


def split_text(text: str, max_chars: int = 6000) -> list[str]:
    """Split text into ordered chunks no longer than max_chars when possible."""
    if not isinstance(text, str):
        return []

    cleaned = text.strip()
    if not cleaned:
        return []

    if max_chars <= 0:
        raise ValueError("max_chars must be greater than 0.")

    if len(cleaned) <= max_chars:
        return [cleaned]

    chunks: list[str] = []
    current = ""

    for paragraph in _split_paragraphs(cleaned):
        if len(paragraph) > max_chars:
            for sentence_chunk in _split_long_paragraph(paragraph, max_chars):
                current = _append_or_flush(chunks, current, sentence_chunk, max_chars)
            continue

        current = _append_or_flush(chunks, current, paragraph, max_chars)

    if current:
        chunks.append(current)

    return chunks


def save_text(text: str, output_path: Any) -> str:
    """Save text to output_path using UTF-8 and return the saved path."""
    path = Path(output_path)
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text if isinstance(text, str) else "", encoding="utf-8")
        return str(path)
    except OSError as exc:
        raise RuntimeError(f"保存文本失败：{path}，原因：{exc}") from exc


def read_text(input_path: Any) -> str:
    """Read text from input_path using UTF-8."""
    path = Path(input_path)
    if not path.exists():
        raise FileNotFoundError(f"文本文件不存在：{path}")
    if not path.is_file():
        raise IsADirectoryError(f"文本路径不是文件：{path}")

    try:
        return path.read_text(encoding="utf-8")
    except OSError as exc:
        raise RuntimeError(f"读取文本失败：{path}，原因：{exc}") from exc


def _split_paragraphs(text: str) -> list[str]:
    """Split text by blank lines while preserving paragraph order."""
    return [part.strip() for part in re.split(r"\n\s*\n+", text) if part.strip()]


def _split_long_paragraph(paragraph: str, max_chars: int) -> list[str]:
    """Split an overlong paragraph by sentence punctuation, then by length."""
    parts = [part.strip() for part in _SENTENCE_END_RE.split(paragraph) if part.strip()]
    if not parts:
        parts = [paragraph]

    chunks: list[str] = []
    current = ""
    for part in parts:
        if len(part) > max_chars:
            if current:
                chunks.append(current)
                current = ""
            chunks.extend(part[index : index + max_chars] for index in range(0, len(part), max_chars))
            continue
        current = _append_or_flush(chunks, current, part, max_chars)

    if current:
        chunks.append(current)

    return chunks


def _append_or_flush(chunks: list[str], current: str, next_text: str, max_chars: int) -> str:
    """Append next_text to current chunk or flush current when it would overflow."""
    separator = "\n\n" if current else ""
    candidate = f"{current}{separator}{next_text}"
    if len(candidate) <= max_chars:
        return candidate

    if current:
        chunks.append(current)
    return next_text
