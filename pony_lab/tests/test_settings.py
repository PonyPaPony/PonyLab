import pytest
import tomllib
import json
from pathlib import Path
from pony_lab.core.settings import (
    get_disabled_templates, save_theme,
    load_theme, disconnect_template,
    connect_template, save_disconnected
)
from pony_lab.core import config
from pony_lab.exception import ProjectError


def read_toml(path: Path) -> dict:
    with path.open("rb") as file:
        return tomllib.load(file)


def test_get_disabled_templates_when_file_missing(patcher):
    patcher(config, "REGISTRY_PATH", is_path=True)
    result = get_disabled_templates()
    assert result == set()


def test_get_disabled_templates_when_file_empty(patcher):
    path = patcher(config, "REGISTRY_PATH", is_path=True)
    path.touch()
    result = get_disabled_templates()
    assert result == set()

def test_get_disabled_templates_with_values(patcher):
    path = patcher(config, "REGISTRY_PATH", is_path=True)
    path.write_text(
        '[templates]\ndisabled = ["alpha", "beta"]',
        encoding="utf-8",
    )

    result = get_disabled_templates()

    assert result == {"alpha", "beta"}


@pytest.mark.parametrize("expected", ["dark", "light", "pony"])
def test_save_theme_creates_file_with_correct_value(patcher, expected):
    path = patcher(config, "THEME_SETTINGS_PATH", is_path=True)
    save_theme(expected)
    assert path.exists()

    data = read_toml(path)

    assert data["appearance"]["theme"] == expected


@pytest.mark.parametrize("expected", ["dark", "light", "pony"])
def test_load_theme_when_file_missing(patcher, expected):
    path = patcher(config, "THEME_SETTINGS_PATH", is_path=True)
    patcher(config, "DEFAULT_THEME", value=expected)
    result = load_theme()
    assert result == expected
    assert not path.exists()

@pytest.mark.parametrize("expected", ["dark", "light", "pony"])
def test_load_theme_when_file_is_corrupted(patcher, expected):
    path = patcher(config, "THEME_SETTINGS_PATH", is_path=True)
    patcher(config, "DEFAULT_THEME", value=expected)
    path.write_text('[appearance\n theme = "dark"')

    result = load_theme()

    assert result == expected
    assert path.exists()


@pytest.mark.parametrize("expected", ["dark", 'light', "pony"])
def test_load_theme_when_file_is_correct(patcher, expected):
    path = patcher(config, "THEME_SETTINGS_PATH", is_path=True)
    path.write_text(
        f"[appearance]\ntheme = {json.dumps(expected)}",
        encoding="utf-8",
    )

    result = load_theme()
    assert result == expected
    assert path.exists()


@pytest.mark.parametrize(
    "content, expected",
    [
        ("", "pony"),
        ("[other]\ntheme = 'dark'", "pony"),
        ("[appearance]", "pony"),
        ("[appearance]\nother = 'dark'", "pony"),
        ("[appearance]\ntheme = ['neon']", "pony"),
        ("appearance = 'dark'", "pony")
    ]
)
def test_load_theme_when_keys_missing(patcher, content, expected):
    path = patcher(config, "THEME_SETTINGS_PATH", is_path=True)
    path.write_text(content, encoding="utf-8")

    result = load_theme()

    assert result == expected


@pytest.mark.parametrize(
    "content",
    [
        {"TGBot"},
        set(),
        {"TGBot", "Ubot", "Tubot", "Tvot"},
    ]
)
def test_save_disconnected(patcher, content):
    path = patcher(config, "REGISTRY_PATH", is_path=True)

    save_disconnected(content)

    assert path.exists()
    data = read_toml(path)

    assert data["templates"]["disabled"] == sorted(content)


def test_save_disconnected_creates_parent_directories(tmp_path, monkeypatch):
    path = tmp_path / "nested" / "config" / "temp.toml"

    monkeypatch.setattr(config, "REGISTRY_PATH", path)

    save_disconnected(set())

    assert path.exists()
    assert path.parent.is_dir()


def test_save_to_current_file(patcher):
    path = patcher(config, "REGISTRY_PATH", is_path=True)
    path.write_text(f'[templates]\ndisabled= ["TGBot"]\n', encoding="utf-8")

    content = {"Teleport"}
    save_disconnected(content)

    assert path.exists()
    data = read_toml(path)
    assert set(data["templates"]["disabled"]) == {"Teleport"}


@pytest.mark.parametrize(
    "content, expected, expected_disabled",
    [
        ("TGBot", False, {"TGBot"}),
        ("Ubot", True, {"TGBot", "Ubot"}),
    ]
)
def test_disconnect_template_name_in_disabled(
        patcher,
        content,
        expected,
        expected_disabled
):
    path = patcher(config, "REGISTRY_PATH", is_path=True)

    templates = patcher(config, "TEMPLATES", is_path=True, temp_name="template")
    (templates / content).mkdir(parents=True)

    path.write_text(
        '[templates]\ndisabled = ["TGBot"]\n',
        encoding="utf-8",
    )

    result = disconnect_template(content)

    assert result is expected
    assert set(read_toml(path)["templates"]["disabled"]) == expected_disabled


@pytest.mark.parametrize(
    "content, expected, expected_disabled, scenario",
    [
        ("TGBot", False, set(), '[templates]\ndisabled = []\n'),
        ("TGBot", True, set(), '[templates]\ndisabled = ["TGBot"]\n'),
        ("TGBot", True, {"Ubot"},'[templates]\ndisabled = ["TGBot", "Ubot"]\n'),
    ]
)
def test_connect_template(
    patcher,
    content,
    expected,
    expected_disabled,
    scenario,
):
    path = patcher(config, "REGISTRY_PATH", is_path=True)

    path.write_text(scenario, encoding="utf-8")

    result = connect_template(content)

    assert result is expected
    assert set(read_toml(path)["templates"]["disabled"]) == expected_disabled


def test_disconnect_template_not_exists(patcher):
    patcher(config, "TEMPLATES", is_path=True, temp_name="templates")

    with pytest.raises(ProjectError, match="Unknown"):
        disconnect_template("Unknown")


def test_get_disabled_templates_invalid_toml(patcher, capsys):
    path = patcher(config, "REGISTRY_PATH", is_path=True)
    path.write_text('[templates\ndisabled = ["TGBot"]\n')

    assert get_disabled_templates() == set()
    assert "Invalid TOML registry" in capsys.readouterr().err
