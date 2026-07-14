"""Video file validation, upload saving, and audio extraction helpers."""

import re
import secrets
import subprocess
from datetime import datetime
from pathlib import Path
from typing import Any

from config import AUDIOS_DIR, SUPPORTED_VIDEO_EXTENSIONS, VIDEOS_DIR, ensure_directories


_MAX_SAFE_STEM_LENGTH = 80


def check_video_format(video_path: Path) -> None:
    """Validate that video_path points to a supported v0.1 mp4 file."""
    path = Path(video_path)

    if not path.name:
        raise ValueError("未检测到视频文件，请重新上传。")

    if path.suffix.lower() not in SUPPORTED_VIDEO_EXTENSIONS:
        raise ValueError("当前仅支持 mp4 格式。")

    if path.exists():
        if not path.is_file():
            raise ValueError(f"视频路径不是文件：{path}")
        if path.stat().st_size <= 0:
            raise ValueError(f"视频文件为空：{path}")


def save_uploaded_video(uploaded_file: Any, target_dir: Path = VIDEOS_DIR) -> Path:
    """Save an uploaded mp4 video with a unique filename.

    The function only persists the uploaded bytes. It does not inspect video
    streams or perform any v0.2 long-video processing.
    """
    if uploaded_file is None:
        raise ValueError("未检测到视频文件，请重新上传。")

    original_name = _get_uploaded_filename(uploaded_file)
    check_video_format(Path(original_name))
    video_bytes = _read_uploaded_bytes(uploaded_file)
    if not video_bytes:
        raise ValueError("视频文件为空，请重新上传。")

    try:
        ensure_directories()
        target_dir = Path(target_dir)
        target_dir.mkdir(parents=True, exist_ok=True)
        target_path = target_dir / _build_unique_video_name(original_name)
        target_path.write_bytes(video_bytes)
        return target_path
    except OSError as exc:
        raise RuntimeError(f"保存视频文件失败：{target_dir}，原因：{exc}") from exc


def extract_audio(video_path: Path, output_dir: Path = AUDIOS_DIR) -> Path:
    """Extract wav audio from a single mp4 video using FFmpeg.

    v0.1 only extracts one audio file from one uploaded video. It does not
    implement long-video slicing, keyframes, visual understanding, or subtitles.
    """
    video_path = Path(video_path)
    output_dir = Path(output_dir)
    check_video_format(video_path)
    if not video_path.exists():
        raise FileNotFoundError(f"视频文件不存在：{video_path}")

    try:
        ensure_directories()
        output_dir.mkdir(parents=True, exist_ok=True)
        audio_path = output_dir / f"{video_path.stem}.wav"
        command = [
            "ffmpeg",
            "-y",
            "-i",
            str(video_path),
            "-vn",
            "-acodec",
            "pcm_s16le",
            "-ar",
            "16000",
            "-ac",
            "1",
            str(audio_path),
        ]
        result = subprocess.run(command, capture_output=True, text=True, check=False)
    except FileNotFoundError as exc:
        raise RuntimeError("系统未检测到 FFmpeg，请先安装并配置环境变量。") from exc
    except OSError as exc:
        raise RuntimeError(f"音频提取失败，无法执行 FFmpeg：{exc}") from exc

    if result.returncode != 0:
        error_output = (result.stderr or result.stdout or "未知 FFmpeg 错误").strip()
        raise RuntimeError(f"音频提取失败，请检查视频文件是否损坏。FFmpeg 信息：{error_output}")

    if not audio_path.exists() or audio_path.stat().st_size <= 0:
        raise RuntimeError(f"音频提取失败，未生成有效音频文件：{audio_path}")

    return audio_path


def _get_uploaded_filename(uploaded_file: Any) -> str:
    """Get a safe original filename from Streamlit or file-like uploads."""
    filename = getattr(uploaded_file, "name", "") or ""
    filename = Path(str(filename)).name
    if not filename:
        raise ValueError("未检测到视频文件名，请重新上传。")
    return filename


def _read_uploaded_bytes(uploaded_file: Any) -> bytes:
    """Read uploaded content from common upload object shapes."""
    if isinstance(uploaded_file, bytes):
        return uploaded_file

    if hasattr(uploaded_file, "getbuffer"):
        return bytes(uploaded_file.getbuffer())

    if hasattr(uploaded_file, "read"):
        content = uploaded_file.read()
        if isinstance(content, str):
            return content.encode("utf-8")
        return bytes(content)

    raise TypeError("无法读取上传视频内容，请使用文件对象或 Streamlit 上传对象。")


def _build_unique_video_name(original_name: str) -> str:
    """Build a unique mp4 filename while keeping a readable source stem."""
    path = Path(original_name)
    safe_stem = re.sub(r"[^A-Za-z0-9._-]+", "_", path.stem).strip("._-")
    if not safe_stem:
        safe_stem = "video"
    safe_stem = safe_stem[:_MAX_SAFE_STEM_LENGTH]
    timestamp = datetime.now().strftime("%Y%m%d%H%M%S")
    suffix = secrets.token_hex(4)
    return f"{timestamp}_{suffix}_{safe_stem}.mp4"
