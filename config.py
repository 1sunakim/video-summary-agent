"""Project configuration for the v0.1 video summary agent."""

import os
from pathlib import Path

try:
    from dotenv import load_dotenv
except ImportError:  # pragma: no cover - dependency is declared in requirements.
    load_dotenv = None


PROJECT_ROOT = Path(__file__).resolve().parent

DATA_DIR = PROJECT_ROOT / "data"
VIDEOS_DIR = DATA_DIR / "videos"
AUDIOS_DIR = DATA_DIR / "audios"
TRANSCRIPTS_DIR = DATA_DIR / "transcripts"
OUTPUTS_DIR = DATA_DIR / "outputs"
LOGS_DIR = DATA_DIR / "logs"
PROMPTS_DIR = PROJECT_ROOT / "prompts"

SUMMARY_PROMPT_PATH = PROMPTS_DIR / "summary_prompt.md"
PROCESS_LOG_PATH = LOGS_DIR / "process_log.csv"

DEFAULT_LLM_PROVIDER = "deepseek"
DEFAULT_OPENAI_MODEL = "gpt-4o-mini"
DEFAULT_DEEPSEEK_MODEL = "deepseek-v4-flash"
DEFAULT_DEEPSEEK_BASE_URL = "https://api.deepseek.com"
DEFAULT_TRANSCRIBE_MODEL = "whisper-1"
DEFAULT_TRANSCRIBE_PROVIDER = "local"
DEFAULT_LOCAL_WHISPER_MODEL = "base"
DEFAULT_LOCAL_WHISPER_DEVICE = "cpu"
DEFAULT_LOCAL_WHISPER_COMPUTE_TYPE = "int8"
DEFAULT_LOCAL_WHISPER_LANGUAGE = "zh"
SUPPORTED_VIDEO_EXTENSIONS = {".mp4"}
SUMMARY_TYPES = ("通用总结", "学习笔记", "会议纪要", "技术教程")


def _load_env_file() -> None:
    """Load .env from the project root when python-dotenv is available."""
    if load_dotenv is not None:
        load_dotenv(PROJECT_ROOT / ".env")


def ensure_directories() -> None:
    """Create v0.1 runtime directories if they do not exist."""
    for directory in (
        VIDEOS_DIR,
        AUDIOS_DIR,
        TRANSCRIPTS_DIR,
        OUTPUTS_DIR,
        LOGS_DIR,
        PROMPTS_DIR,
    ):
        directory.mkdir(parents=True, exist_ok=True)


def ensure_project_dirs() -> None:
    """Backward-compatible alias for ensure_directories()."""
    ensure_directories()



def get_mock_mode() -> bool:
    """Return True when MOCK_MODE is enabled through environment variables."""
    _load_env_file()
    return os.getenv("MOCK_MODE", "").strip().lower() in {"1", "true", "yes", "on"}


def get_mock_summary_mode() -> bool:
    """Return True when summary generation should use local mock output."""
    _load_env_file()
    value = os.getenv("MOCK_SUMMARY_MODE")
    if value is None:
        return get_mock_mode()
    return value.strip().lower() in {"1", "true", "yes", "on"}

def get_llm_provider() -> str:
    """Read LLM_PROVIDER and return the summary model provider."""
    _load_env_file()
    provider = os.getenv("LLM_PROVIDER", DEFAULT_LLM_PROVIDER).strip().lower()
    if provider not in {"openai", "deepseek"}:
        raise ValueError("LLM_PROVIDER 只支持 openai 或 deepseek。")
    return provider


def get_openai_api_key() -> str | None:
    """Read OPENAI_API_KEY from environment variables."""
    _load_env_file()
    return os.getenv("OPENAI_API_KEY")


def get_deepseek_api_key() -> str | None:
    """Read DEEPSEEK_API_KEY from environment variables."""
    _load_env_file()
    return os.getenv("DEEPSEEK_API_KEY")


def get_llm_api_key() -> str | None:
    """Read the API key for the configured summary model provider."""
    if get_llm_provider() == "deepseek":
        return get_deepseek_api_key()
    return get_openai_api_key()


def get_llm_base_url() -> str | None:
    """Read the OpenAI-compatible base URL for the configured provider."""
    _load_env_file()
    if get_llm_provider() == "deepseek":
        return os.getenv("DEEPSEEK_BASE_URL", DEFAULT_DEEPSEEK_BASE_URL)
    return os.getenv("OPENAI_BASE_URL")


def get_default_model() -> str:
    """Read the default summary model for the configured provider."""
    _load_env_file()
    if get_llm_provider() == "deepseek":
        return os.getenv("DEEPSEEK_MODEL", DEFAULT_DEEPSEEK_MODEL)
    return os.getenv("OPENAI_MODEL", DEFAULT_OPENAI_MODEL)


def get_transcription_model() -> str:
    """Read OPENAI_TRANSCRIBE_MODEL or return the v0.1 transcription model."""
    _load_env_file()
    return os.getenv("OPENAI_TRANSCRIBE_MODEL", DEFAULT_TRANSCRIBE_MODEL)


def get_transcribe_provider() -> str:
    """Read TRANSCRIBE_PROVIDER and return local or openai."""
    _load_env_file()
    provider = os.getenv("TRANSCRIBE_PROVIDER", DEFAULT_TRANSCRIBE_PROVIDER).strip().lower()
    if provider not in {"local", "openai"}:
        raise ValueError("TRANSCRIBE_PROVIDER 只支持 local 或 openai。")
    return provider


def get_local_whisper_model() -> str:
    """Read LOCAL_WHISPER_MODEL or return the default local model name."""
    _load_env_file()
    return os.getenv("LOCAL_WHISPER_MODEL", DEFAULT_LOCAL_WHISPER_MODEL)


def get_local_whisper_device() -> str:
    """Read LOCAL_WHISPER_DEVICE or return the default device."""
    _load_env_file()
    return os.getenv("LOCAL_WHISPER_DEVICE", DEFAULT_LOCAL_WHISPER_DEVICE)


def get_local_whisper_compute_type() -> str:
    """Read LOCAL_WHISPER_COMPUTE_TYPE or return the default compute type."""
    _load_env_file()
    return os.getenv("LOCAL_WHISPER_COMPUTE_TYPE", DEFAULT_LOCAL_WHISPER_COMPUTE_TYPE)


def get_local_whisper_language() -> str | None:
    """Read LOCAL_WHISPER_LANGUAGE; blank means automatic language detection."""
    _load_env_file()
    language = os.getenv("LOCAL_WHISPER_LANGUAGE", DEFAULT_LOCAL_WHISPER_LANGUAGE).strip()
    return language or None


def get_project_paths() -> dict[str, Path]:
    """Return important project paths for diagnostics and documentation."""
    return {
        "project_root": PROJECT_ROOT,
        "data_dir": DATA_DIR,
        "videos_dir": VIDEOS_DIR,
        "audios_dir": AUDIOS_DIR,
        "transcripts_dir": TRANSCRIPTS_DIR,
        "outputs_dir": OUTPUTS_DIR,
        "logs_dir": LOGS_DIR,
        "prompts_dir": PROMPTS_DIR,
        "summary_prompt_path": SUMMARY_PROMPT_PATH,
        "process_log_path": PROCESS_LOG_PATH,
    }



