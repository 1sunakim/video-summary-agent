"""Tests for app.py Streamlit orchestration helpers."""

from pathlib import Path


def test_app_module_imports() -> None:
    import app

    assert callable(app.render_app)
