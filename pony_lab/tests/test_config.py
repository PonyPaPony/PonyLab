import pytest
from pathlib import Path
from pony_lab.core import config


def test_get_data_dir_with_appdata(monkeypatch, tmp_path):
    monkeypatch.setenv("APPDATA", str(tmp_path))

    assert config.get_data_dir() == tmp_path / "pony_lab"


def test_get_data_dir_without_appdata(monkeypatch, tmp_path):
    monkeypatch.delenv("APPDATA", raising=False)
    monkeypatch.setattr(Path, "home", lambda: tmp_path)

    assert config.get_data_dir() == tmp_path / ".config" / "pony_lab"