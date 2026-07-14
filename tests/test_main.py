"""Tests for main.py workflow orchestration."""

from pathlib import Path

import main as main_module


def test_run_video_summary_success(monkeypatch, tmp_path) -> None:
    video_path = tmp_path / "sample.mp4"
    video_path.write_bytes(b"fake video")
    audio_path = tmp_path / "sample.wav"
    transcript_path = tmp_path / "transcript.txt"
    summary_path = tmp_path / "summary.md"
    logs = []

    monkeypatch.setattr(main_module, "create_task_id", lambda: "task123")
    monkeypatch.setattr(main_module, "check_video_format", lambda path: None)
    monkeypatch.setattr(main_module, "extract_audio", lambda path: audio_path)
    monkeypatch.setattr(main_module, "transcribe_audio", lambda path: " 原始  转写文本 ")
    monkeypatch.setattr(main_module, "save_transcript", lambda text, task_id=None: transcript_path)
    monkeypatch.setattr(main_module, "clean_transcript", lambda text: "原始 转写文本")
    monkeypatch.setattr(main_module, "summarize_transcript", lambda text, summary_type: "# 视频内容总结\n")
    monkeypatch.setattr(main_module, "save_summary", lambda text, task_id=None: summary_path)
    monkeypatch.setattr(main_module, "write_process_log", lambda row: logs.append(row))

    result = main_module.run_video_summary(video_path, "通用总结")

    assert result["status"] == "success"
    assert result["task_id"] == "task123"
    assert result["audio_path"] == str(audio_path)
    assert result["transcript_path"] == str(transcript_path)
    assert result["summary_path"] == str(summary_path)
    assert logs[0]["status"] == "success"
    assert logs[0]["summary_type"] == "通用总结"


def test_run_video_summary_failure_writes_log(monkeypatch, tmp_path) -> None:
    video_path = tmp_path / "sample.mp4"
    video_path.write_bytes(b"fake video")
    logs = []

    monkeypatch.setattr(main_module, "create_task_id", lambda: "task123")
    monkeypatch.setattr(main_module, "check_video_format", lambda path: None)

    def fail_extract(path: Path) -> Path:
        raise RuntimeError("音频提取失败")

    monkeypatch.setattr(main_module, "extract_audio", fail_extract)
    monkeypatch.setattr(main_module, "write_process_log", lambda row: logs.append(row))

    result = main_module.run_video_summary(video_path, "通用总结")

    assert result["status"] == "failed"
    assert "音频提取失败" in result["error_message"]
    assert logs[0]["status"] == "failed"
    assert "音频提取失败" in logs[0]["error_message"]


def test_run_video_summary_reports_progress(monkeypatch, tmp_path) -> None:
    video_path = tmp_path / "sample.mp4"
    video_path.write_bytes(b"fake video")
    audio_path = tmp_path / "sample.wav"
    transcript_path = tmp_path / "transcript.txt"
    summary_path = tmp_path / "summary.md"
    progress_events = []

    monkeypatch.setattr(main_module, "create_task_id", lambda: "task123")
    monkeypatch.setattr(main_module, "check_video_format", lambda path: None)
    monkeypatch.setattr(main_module, "extract_audio", lambda path: audio_path)
    monkeypatch.setattr(main_module, "transcribe_audio", lambda path: "原始转写文本")
    monkeypatch.setattr(main_module, "save_transcript", lambda text, task_id=None: transcript_path)
    monkeypatch.setattr(main_module, "clean_transcript", lambda text: "原始转写文本")
    monkeypatch.setattr(main_module, "summarize_transcript", lambda text, summary_type: "# 视频内容总结\n")
    monkeypatch.setattr(main_module, "save_summary", lambda text, task_id=None: summary_path)
    monkeypatch.setattr(main_module, "write_process_log", lambda row: None)

    result = main_module.run_video_summary(
        video_path,
        "通用总结",
        progress_callback=lambda percent, message: progress_events.append((percent, message)),
    )

    assert result["status"] == "success"
    assert progress_events[0] == (5, "初始化处理任务")
    assert progress_events[-1] == (100, "处理完成")
    assert any(message == "提取视频音频" for _, message in progress_events)
