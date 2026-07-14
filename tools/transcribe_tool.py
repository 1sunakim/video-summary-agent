"""Speech-to-text helpers for the v0.1 workflow."""

from pathlib import Path
from typing import Any

from config import (
    TRANSCRIPTS_DIR,
    ensure_directories,
    get_local_whisper_compute_type,
    get_local_whisper_device,
    get_local_whisper_language,
    get_local_whisper_model,
    get_mock_mode,
    get_openai_api_key,
    get_transcribe_provider,
    get_transcription_model,
)


SUPPORTED_AUDIO_EXTENSIONS = {".wav", ".mp3", ".m4a", ".mp4", ".mpeg", ".mpga", ".webm"}


def transcribe_audio(audio_path: Path, model: str | None = None, client: Any | None = None) -> str:
    """Transcribe a local audio file with the configured v0.1 provider.

    v0.1 handles one extracted audio file at a time. It does not implement
    long-audio slicing, batch transcription, speaker diarization, or subtitles.
    """
    if get_mock_mode():
        _validate_audio_file(audio_path)
        return "这是 MOCK_MODE 生成的模拟转写文本。"

    provider = get_transcribe_provider()
    if provider == "local":
        return transcribe_audio_local(audio_path)
    if provider == "openai":
        return transcribe_audio_openai(audio_path, model=model, client=client)

    raise RuntimeError(f"未知转写服务提供方：{provider}")


def transcribe_audio_local(audio_path: Path) -> str:
    """Transcribe audio with local faster-whisper."""
    path = _validate_audio_file(audio_path)

    try:
        from faster_whisper import WhisperModel
    except ImportError as exc:
        raise RuntimeError("未安装 faster-whisper 依赖，请先运行 pip install -r requirements.txt。") from exc

    try:
        model_name_or_path, local_files_only = _get_local_whisper_model_args()
        whisper_model = WhisperModel(
            model_name_or_path,
            device=get_local_whisper_device(),
            compute_type=get_local_whisper_compute_type(),
            local_files_only=local_files_only,
        )
        segments, _info = whisper_model.transcribe(
            str(path),
            language=get_local_whisper_language(),
        )
        transcript = "".join(segment.text for segment in segments).strip()
    except Exception as exc:
        raise RuntimeError(f"本地 faster-whisper 转写失败，请检查模型配置和音频文件。原因：{exc}") from exc

    if not transcript:
        raise RuntimeError("本地 faster-whisper 转写失败：模型返回了空文本。")
    return transcript


def transcribe_audio_openai(audio_path: Path, model: str | None = None, client: Any | None = None) -> str:
    """Transcribe audio with the configured OpenAI transcription model."""
    path = _validate_audio_file(audio_path)
    model_name = model or get_transcription_model()
    openai_client = client or _create_openai_client()

    try:
        with path.open("rb") as audio_file:
            result = openai_client.audio.transcriptions.create(
                model=model_name,
                file=audio_file,
            )
    except OSError as exc:
        raise RuntimeError(f"读取音频文件失败：{path}，原因：{exc}") from exc
    except Exception as exc:
        raise RuntimeError(f"OpenAI 语音转写失败，请检查 API Key、网络或音频大小。原因：{exc}") from exc

    transcript = _extract_transcript_text(result).strip()
    if not transcript:
        raise RuntimeError("OpenAI 语音转写失败：模型返回了空文本。")
    return transcript


def save_transcript(transcript: str, output_dir: Path = TRANSCRIPTS_DIR, task_id: str | None = None) -> Path:
    """Save raw transcript text into data/transcripts/."""
    try:
        ensure_directories()
        output_dir = Path(output_dir)
        output_dir.mkdir(parents=True, exist_ok=True)
        filename = f"{task_id}_transcript.txt" if task_id else "transcript.txt"
        transcript_path = output_dir / filename
        transcript_path.write_text(transcript if isinstance(transcript, str) else "", encoding="utf-8")
        return transcript_path
    except OSError as exc:
        raise RuntimeError(f"保存转写文本失败：{output_dir}，原因：{exc}") from exc


def _get_local_whisper_model_args() -> tuple[str, bool]:
    """Return the faster-whisper model argument and local-only flag."""
    model_value = get_local_whisper_model().strip()
    if not model_value:
        raise ValueError("LOCAL_WHISPER_MODEL 不能为空。")

    if _looks_like_path(model_value):
        model_path = Path(model_value).expanduser()
        if not model_path.exists():
            raise FileNotFoundError(f"本地 faster-whisper 模型目录不存在：{model_path}")
        if not model_path.is_dir():
            raise ValueError(f"LOCAL_WHISPER_MODEL 指向的路径不是目录：{model_path}")
        return str(model_path), True

    return model_value, False


def _looks_like_path(value: str) -> bool:
    """Return True when LOCAL_WHISPER_MODEL appears to be a filesystem path."""
    path = Path(value)
    return path.exists() or path.is_absolute() or value.startswith(("~", ".")) or "\\" in value


def _validate_audio_file(audio_path: Path) -> Path:
    """Validate the local audio file before transcription."""
    path = Path(audio_path)
    if not path.exists():
        raise FileNotFoundError(f"音频文件不存在：{path}")
    if not path.is_file():
        raise ValueError(f"音频路径不是文件：{path}")
    if path.stat().st_size <= 0:
        raise ValueError(f"音频文件为空：{path}")
    if path.suffix.lower() not in SUPPORTED_AUDIO_EXTENSIONS:
        raise ValueError(f"不支持的音频格式：{path.suffix}")
    return path


def _create_openai_client() -> Any:
    """Create an OpenAI client using OPENAI_API_KEY from the environment."""
    api_key = get_openai_api_key()
    if not api_key:
        raise RuntimeError("未检测到 OPENAI_API_KEY，请先配置环境变量或 .env 文件。")

    try:
        from openai import OpenAI
    except ImportError as exc:
        raise RuntimeError("未安装 openai 依赖，请先运行 pip install -r requirements.txt。") from exc

    return OpenAI(api_key=api_key)


def _extract_transcript_text(result: Any) -> str:
    """Extract text from common OpenAI SDK response shapes."""
    if isinstance(result, str):
        return result
    if isinstance(result, dict):
        return str(result.get("text", ""))
    return str(getattr(result, "text", ""))


