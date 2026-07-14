"""CSV process logging helpers."""

import csv
import secrets
from datetime import datetime
from typing import Any

from config import PROCESS_LOG_PATH, ensure_directories


LOG_FIELDS = (
    "task_id",
    "video_name",
    "video_size",
    "video_duration",
    "summary_type",
    "audio_path",
    "transcript_path",
    "summary_path",
    "start_time",
    "end_time",
    "status",
    "error_message",
)


def create_task_id() -> str:
    """Create a unique task ID without relying on external storage."""
    timestamp = datetime.now().strftime("%Y%m%d%H%M%S")
    suffix = secrets.token_hex(4)
    return f"{timestamp}_{suffix}"


def build_log_data(
    task_id: str = "",
    video_name: str = "",
    video_size: str | int = "",
    video_duration: str | float = "",
    summary_type: str = "",
    audio_path: str = "",
    transcript_path: str = "",
    summary_path: str = "",
    start_time: str = "",
    end_time: str = "",
    status: str = "",
    error_message: str = "",
    **extra_fields: Any,
) -> dict[str, str]:
    """Build a process log row using the PRD v0.1 data fields."""
    data = {
        "task_id": task_id,
        "video_name": video_name,
        "video_size": video_size,
        "video_duration": video_duration,
        "summary_type": summary_type,
        "audio_path": audio_path,
        "transcript_path": transcript_path,
        "summary_path": summary_path,
        "start_time": start_time,
        "end_time": end_time,
        "status": status,
        "error_message": error_message,
    }
    data.update({key: value for key, value in extra_fields.items() if key in LOG_FIELDS})
    return {field: str(data.get(field, "")) for field in LOG_FIELDS}


def write_process_log(log_data: dict[str, Any]) -> None:
    """Append a processing record to data/logs/process_log.csv."""
    try:
        ensure_directories()
        log_file_exists = PROCESS_LOG_PATH.exists()
        row = build_log_data(**log_data)

        with PROCESS_LOG_PATH.open("a", newline="", encoding="utf-8-sig") as file:
            writer = csv.DictWriter(file, fieldnames=LOG_FIELDS)
            if not log_file_exists:
                writer.writeheader()
            writer.writerow(row)
    except OSError as exc:
        raise RuntimeError(f"写入处理日志失败：{PROCESS_LOG_PATH}，原因：{exc}") from exc
    except Exception as exc:
        raise RuntimeError(f"处理日志数据失败：{exc}") from exc
