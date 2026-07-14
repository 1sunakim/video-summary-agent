"""Tests for video_tool.py."""

from io import BytesIO
from pathlib import Path
from types import SimpleNamespace

import pytest

from tools.video_tool import check_video_format, extract_audio, save_uploaded_video


class DummyUpload(BytesIO):
    """Small file-like object that mimics Streamlit UploadedFile.name."""

    def __init__(self, name: str, content: bytes) -> None:
        super().__init__(content)
        self.name = name


def test_check_video_format_accepts_mp4(tmp_path) -> None:
    video_path = tmp_path / "sample.mp4"
    video_path.write_bytes(b"fake video")

    check_video_format(video_path)


def test_check_video_format_rejects_non_mp4(tmp_path) -> None:
    video_path = tmp_path / "sample.mov"
    video_path.write_bytes(b"fake video")

    with pytest.raises(ValueError, match="mp4"):
        check_video_format(video_path)


def test_check_video_format_rejects_empty_file(tmp_path) -> None:
    video_path = tmp_path / "empty.mp4"
    video_path.write_bytes(b"")

    with pytest.raises(ValueError, match="为空"):
        check_video_format(video_path)


def test_save_uploaded_video_writes_unique_mp4(tmp_path) -> None:
    uploaded_file = DummyUpload("../课程 视频.mp4", b"fake video")

    saved_path = save_uploaded_video(uploaded_file, tmp_path)

    assert saved_path.parent == tmp_path
    assert saved_path.suffix == ".mp4"
    assert saved_path.exists()
    assert saved_path.read_bytes() == b"fake video"
    assert ".." not in saved_path.name


def test_save_uploaded_video_rejects_invalid_format(tmp_path) -> None:
    uploaded_file = DummyUpload("sample.avi", b"fake video")

    with pytest.raises(ValueError, match="mp4"):
        save_uploaded_video(uploaded_file, tmp_path)


def test_extract_audio_builds_ffmpeg_command(monkeypatch, tmp_path) -> None:
    video_path = tmp_path / "sample.mp4"
    video_path.write_bytes(b"fake video")
    output_dir = tmp_path / "audios"
    captured = {}

    def fake_run(command, capture_output, text, check):
        captured["command"] = command
        audio_path = output_dir / "sample.wav"
        audio_path.parent.mkdir(parents=True, exist_ok=True)
        audio_path.write_bytes(b"fake wav")
        return SimpleNamespace(returncode=0, stdout="", stderr="")

    monkeypatch.setattr("tools.video_tool.subprocess.run", fake_run)

    audio_path = extract_audio(video_path, output_dir)

    assert audio_path == output_dir / "sample.wav"
    assert audio_path.read_bytes() == b"fake wav"
    assert captured["command"][0] == "ffmpeg"
    assert "-vn" in captured["command"]


def test_extract_audio_handles_ffmpeg_failure(monkeypatch, tmp_path) -> None:
    video_path = tmp_path / "sample.mp4"
    video_path.write_bytes(b"fake video")

    def fake_run(command, capture_output, text, check):
        return SimpleNamespace(returncode=1, stdout="", stderr="bad input")

    monkeypatch.setattr("tools.video_tool.subprocess.run", fake_run)

    with pytest.raises(RuntimeError, match="音频提取失败"):
        extract_audio(video_path, tmp_path / "audios")
