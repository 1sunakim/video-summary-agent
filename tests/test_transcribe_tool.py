"""Tests for transcribe_tool.py."""

import sys
from types import SimpleNamespace

import pytest

import tools.transcribe_tool as transcribe_module
from tools.transcribe_tool import save_transcript, transcribe_audio


class DummyTranscriptions:
    def __init__(self, text: str = "转写文本") -> None:
        self.calls = []
        self.text = text

    def create(self, model, file):
        self.calls.append({"model": model, "filename": file.name})
        return SimpleNamespace(text=self.text)


class DummyClient:
    def __init__(self, text: str = "转写文本") -> None:
        self.audio = SimpleNamespace(transcriptions=DummyTranscriptions(text=text))


class FakeWhisperModel:
    calls = []

    def __init__(self, model_name_or_path, **kwargs) -> None:
        self.calls.append({"model_name_or_path": model_name_or_path, **kwargs})

    def transcribe(self, audio_path, language=None):
        return [SimpleNamespace(text="本地转写文本")], SimpleNamespace(language=language)


def _install_fake_faster_whisper(monkeypatch) -> None:
    FakeWhisperModel.calls = []
    monkeypatch.setitem(sys.modules, "faster_whisper", SimpleNamespace(WhisperModel=FakeWhisperModel))


def test_transcribe_audio_uses_client_and_model(monkeypatch, tmp_path) -> None:
    audio_path = tmp_path / "sample.wav"
    audio_path.write_bytes(b"fake wav")
    client = DummyClient(text="这是转写结果。")
    monkeypatch.setenv("TRANSCRIBE_PROVIDER", "openai")

    transcript = transcribe_audio(audio_path, model="test-transcribe-model", client=client)

    assert transcript == "这是转写结果。"
    assert client.audio.transcriptions.calls[0]["model"] == "test-transcribe-model"
    assert client.audio.transcriptions.calls[0]["filename"].endswith("sample.wav")


def test_transcribe_audio_rejects_missing_audio(monkeypatch, tmp_path) -> None:
    monkeypatch.setenv("TRANSCRIBE_PROVIDER", "openai")

    with pytest.raises(FileNotFoundError, match="音频文件不存在"):
        transcribe_audio(tmp_path / "missing.wav", client=DummyClient())


def test_transcribe_audio_rejects_empty_audio(monkeypatch, tmp_path) -> None:
    audio_path = tmp_path / "empty.wav"
    audio_path.write_bytes(b"")
    monkeypatch.setenv("TRANSCRIBE_PROVIDER", "openai")

    with pytest.raises(ValueError, match="为空"):
        transcribe_audio(audio_path, client=DummyClient())


def test_transcribe_audio_rejects_unsupported_format(monkeypatch, tmp_path) -> None:
    audio_path = tmp_path / "sample.txt"
    audio_path.write_text("not audio", encoding="utf-8")
    monkeypatch.setenv("TRANSCRIBE_PROVIDER", "openai")

    with pytest.raises(ValueError, match="不支持"):
        transcribe_audio(audio_path, client=DummyClient())


def test_transcribe_audio_rejects_empty_result(monkeypatch, tmp_path) -> None:
    audio_path = tmp_path / "sample.wav"
    audio_path.write_bytes(b"fake wav")
    monkeypatch.setenv("TRANSCRIBE_PROVIDER", "openai")

    with pytest.raises(RuntimeError, match="空文本"):
        transcribe_audio(audio_path, client=DummyClient(text="  "))


def test_transcribe_audio_local_provider_calls_local_entry(monkeypatch, tmp_path) -> None:
    audio_path = tmp_path / "sample.wav"
    audio_path.write_bytes(b"fake wav")
    calls = []

    monkeypatch.setenv("TRANSCRIBE_PROVIDER", "local")
    monkeypatch.setattr(transcribe_module, "transcribe_audio_local", lambda path: calls.append(path) or "本地转写")

    assert transcribe_audio(audio_path) == "本地转写"
    assert calls == [audio_path]


def test_transcribe_audio_local_model_name_allows_download(monkeypatch, tmp_path) -> None:
    audio_path = tmp_path / "sample.wav"
    audio_path.write_bytes(b"fake wav")
    _install_fake_faster_whisper(monkeypatch)

    monkeypatch.setenv("LOCAL_WHISPER_MODEL", "base")
    monkeypatch.setenv("LOCAL_WHISPER_DEVICE", "cpu")
    monkeypatch.setenv("LOCAL_WHISPER_COMPUTE_TYPE", "int8")
    monkeypatch.setenv("LOCAL_WHISPER_LANGUAGE", "zh")

    assert transcribe_module.transcribe_audio_local(audio_path) == "本地转写文本"
    assert FakeWhisperModel.calls[0]["model_name_or_path"] == "base"
    assert FakeWhisperModel.calls[0]["local_files_only"] is False


def test_transcribe_audio_local_path_uses_local_files_only(monkeypatch, tmp_path) -> None:
    audio_path = tmp_path / "sample.wav"
    audio_path.write_bytes(b"fake wav")
    model_dir = tmp_path / "faster-whisper-base"
    model_dir.mkdir()
    _install_fake_faster_whisper(monkeypatch)

    monkeypatch.setenv("LOCAL_WHISPER_MODEL", str(model_dir))
    monkeypatch.setenv("LOCAL_WHISPER_DEVICE", "cpu")
    monkeypatch.setenv("LOCAL_WHISPER_COMPUTE_TYPE", "int8")
    monkeypatch.setenv("LOCAL_WHISPER_LANGUAGE", "")

    assert transcribe_module.transcribe_audio_local(audio_path) == "本地转写文本"
    assert FakeWhisperModel.calls[0]["model_name_or_path"] == str(model_dir)
    assert FakeWhisperModel.calls[0]["local_files_only"] is True


def test_transcribe_audio_local_path_requires_existing_directory(monkeypatch, tmp_path) -> None:
    audio_path = tmp_path / "sample.wav"
    audio_path.write_bytes(b"fake wav")
    _install_fake_faster_whisper(monkeypatch)

    monkeypatch.setenv("LOCAL_WHISPER_MODEL", str(tmp_path / "missing-model"))

    with pytest.raises(RuntimeError, match="模型目录不存在"):
        transcribe_module.transcribe_audio_local(audio_path)


def test_transcribe_audio_openai_provider_calls_openai_entry(monkeypatch, tmp_path) -> None:
    audio_path = tmp_path / "sample.wav"
    audio_path.write_bytes(b"fake wav")
    calls = []

    monkeypatch.setenv("TRANSCRIBE_PROVIDER", "openai")
    monkeypatch.setattr(
        transcribe_module,
        "transcribe_audio_openai",
        lambda path, model=None, client=None: calls.append((path, model, client)) or "OpenAI 转写",
    )

    assert transcribe_audio(audio_path, model="whisper-test", client="client") == "OpenAI 转写"
    assert calls == [(audio_path, "whisper-test", "client")]


def test_transcribe_audio_mock_mode_skips_providers(monkeypatch, tmp_path) -> None:
    audio_path = tmp_path / "sample.wav"
    audio_path.write_bytes(b"fake wav")

    monkeypatch.setenv("MOCK_MODE", "true")
    monkeypatch.setattr(transcribe_module, "transcribe_audio_local", lambda path: pytest.fail("should not call local"))
    monkeypatch.setattr(transcribe_module, "transcribe_audio_openai", lambda path: pytest.fail("should not call openai"))

    assert "模拟转写文本" in transcribe_audio(audio_path)


def test_save_transcript(tmp_path) -> None:
    transcript_path = save_transcript("原始转写文本", tmp_path, task_id="task123")

    assert transcript_path.name == "task123_transcript.txt"
    assert transcript_path.read_text(encoding="utf-8") == "原始转写文本"
