"""Main workflow entry for the v0.1 video summary agent."""

from datetime import datetime
from pathlib import Path
from typing import Any, Callable

from config import PROCESS_LOG_PATH, ensure_directories
from tools.log_tool import build_log_data, create_task_id, write_process_log
from tools.summarize_tool import save_summary, summarize_transcript
from tools.text_tool import clean_transcript
from tools.transcribe_tool import save_transcript, transcribe_audio
from tools.video_tool import check_video_format, extract_audio


ProgressCallback = Callable[[int, str], None]


def _report_progress(progress_callback: ProgressCallback | None, percent: int, message: str) -> None:
    """Report workflow progress to an optional UI callback."""
    if progress_callback is not None:
        progress_callback(percent, message)


def run_video_summary(
    video_path: Path,
    summary_type: str = "通用总结",
    progress_callback: ProgressCallback | None = None,
) -> dict[str, Any]:
    """Run the v0.1 single-video summary workflow."""
    _report_progress(progress_callback, 5, "初始化处理任务")
    ensure_directories()
    task_id = create_task_id()
    start_time = datetime.now().isoformat(timespec="seconds")
    end_time = ""
    video_path = Path(video_path)
    audio_path: Path | None = None
    transcript_path: Path | None = None
    summary_path: Path | None = None

    try:
        _report_progress(progress_callback, 10, "检查视频格式")
        check_video_format(video_path)
        video_size = video_path.stat().st_size if video_path.exists() else ""
        _report_progress(progress_callback, 20, "提取视频音频")
        audio_path = extract_audio(video_path)
        _report_progress(progress_callback, 40, "转写音频内容")
        transcript = transcribe_audio(audio_path)
        _report_progress(progress_callback, 55, "保存转写文本")
        transcript_path = save_transcript(transcript, task_id=task_id)
        _report_progress(progress_callback, 65, "清洗转写文本")
        clean_text = clean_transcript(transcript)
        _report_progress(progress_callback, 80, "生成结构化总结")
        summary_markdown = summarize_transcript(clean_text, summary_type)
        _report_progress(progress_callback, 90, "保存总结文件")
        summary_path = save_summary(summary_markdown, task_id=task_id)
        end_time = datetime.now().isoformat(timespec="seconds")

        write_process_log(
            build_log_data(
                task_id=task_id,
                video_name=video_path.name,
                video_size=video_size,
                video_duration="",
                summary_type=summary_type,
                audio_path=str(audio_path),
                transcript_path=str(transcript_path),
                summary_path=str(summary_path),
                start_time=start_time,
                end_time=end_time,
                status="success",
                error_message="",
            )
        )

        _report_progress(progress_callback, 100, "处理完成")
        return {
            "task_id": task_id,
            "status": "success",
            "video_path": str(video_path),
            "audio_path": str(audio_path),
            "transcript_path": str(transcript_path),
            "summary_path": str(summary_path),
            "error_message": "",
        }
    except Exception as exc:
        end_time = datetime.now().isoformat(timespec="seconds")
        error_message = str(exc)
        write_process_log(
            build_log_data(
                task_id=task_id,
                video_name=video_path.name,
                video_size=video_path.stat().st_size if video_path.exists() and video_path.is_file() else "",
                video_duration="",
                summary_type=summary_type,
                audio_path=str(audio_path) if audio_path else "",
                transcript_path=str(transcript_path) if transcript_path else "",
                summary_path=str(summary_path) if summary_path else "",
                start_time=start_time,
                end_time=end_time,
                status="failed",
                error_message=error_message,
            )
        )
        return {
            "task_id": task_id,
            "status": "failed",
            "video_path": str(video_path),
            "audio_path": str(audio_path) if audio_path else "",
            "transcript_path": str(transcript_path) if transcript_path else "",
            "summary_path": str(summary_path) if summary_path else "",
            "error_message": error_message,
        }


def test_basic_infrastructure() -> dict[str, str]:
    """Create directories and write one simulated process log row."""
    ensure_directories()
    task_id = create_task_id()
    timestamp = datetime.now().isoformat(timespec="seconds")
    log_data = build_log_data(
        task_id=task_id,
        video_name="sample.mp4",
        video_size="0",
        video_duration="",
        summary_type="通用总结",
        audio_path="",
        transcript_path="",
        summary_path="",
        start_time=timestamp,
        end_time=timestamp,
        status="success",
        error_message="basic infrastructure test",
    )
    write_process_log(log_data)

    return {
        "status": "success",
        "task_id": task_id,
        "log_path": str(PROCESS_LOG_PATH),
    }


def main() -> None:
    """Run the basic infrastructure smoke test."""
    result = test_basic_infrastructure()
    print(f"status={result['status']}")
    print(f"task_id={result['task_id']}")
    print(f"log_path={result['log_path']}")


if __name__ == "__main__":
    main()
