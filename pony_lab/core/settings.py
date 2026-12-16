import sys
import tomllib
import json
from . import config
from ..exception import ProjectError


def get_disabled_templates() -> set[str]:
    """
    Загружает имена отключённых шаблонов из TOML-реестра.

    Если реестр отсутствует, возвращает пустое множество,
    поскольку ни один шаблон ещё не был отключён.

    Returns:
        Множество имён отключённых шаблонов.
    """
    if not config.REGISTRY_PATH.exists():
        return set()

    try:
        with config.REGISTRY_PATH.open("rb") as file:
            data = tomllib.load(file)
    except tomllib.TOMLDecodeError as exc:
        print(f"Invalid TOML registry: {exc}", file=sys.stderr)
        return set()

    return set(data.get("templates", {}).get("disabled", []))

def save_theme(name: str) -> None:
    """
    Сохраняет выбранную тему оформления в TOML-файл настроек.

    Родительская директория создаётся при необходимости,
    чтобы сохранение работало даже при первом запуске.

    Имя темы кодируется через json.dumps(), чтобы корректно
    экранировать кавычки и специальные символы в строке.

    Args:
        name: Название темы для сохранения.
    """
    path = config.THEME_SETTINGS_PATH
    path.parent.mkdir(parents=True, exist_ok=True)

    path.write_text(
        f"[appearance]\ntheme = {json.dumps(name)}\n",
        encoding="utf-8",
    )


def load_theme() -> str:
    """
    Загружает выбранную тему оформления из TOML-файла.

    Возвращает тему по умолчанию, если файл отсутствует,
    повреждён или содержит некорректные настройки.

    Returns:
        Название сохранённой или дефолтной темы.
    """
    path = config.THEME_SETTINGS_PATH

    if not path.exists():
        return config.DEFAULT_THEME

    try:
        with path.open("rb") as file:
            data = tomllib.load(file)
    except tomllib.TOMLDecodeError:
        return config.DEFAULT_THEME

    appearance = data.get("appearance", {})

    if not isinstance(appearance, dict):
        return config.DEFAULT_THEME

    candidate = appearance.get("theme")

    if not isinstance(candidate, str) or candidate not in config.THEMES:
        return config.DEFAULT_THEME

    return candidate


def save_disconnected(disabled: set[str]) -> None:
    """
    Сохраняет полный набор отключённых шаблонов в TOML-реестр.

    Файл перезаписывается целиком, поскольку переданный набор
    представляет актуальное состояние реестра. Это позволяет
    не только добавлять, но и удалять отключённые шаблоны.

    Имена сортируются для стабильного порядка записи.

    Args:
        disabled: Полный набор имён отключённых шаблонов.
    """
    path = config.REGISTRY_PATH
    path.parent.mkdir(parents=True, exist_ok=True)

    values = ", ".join(json.dumps(name) for name in sorted(disabled))

    path.write_text(
        f"[templates]\ndisabled = [{values}]\n",
        encoding="utf-8",
    )


def disconnect_template(name: str) -> bool:
    """
    Отключает шаблон, добавляя его имя в реестр отключённых.

    Повторное отключение не изменяет реестр и возвращает False.
    Сохранение выполняется только при изменении списка отключённых,
    чтобы избежать ненужной записи на диск.

    Args:
        name: Имя шаблона для отключения.

    Returns:
        True, если шаблон был отключён.
        False, если он уже был отключён.

    Raises:
        ProjectError: Если директория шаблона не существует.
    """
    if not config.TEMPLATES.joinpath(name).is_dir():
        raise ProjectError(f"Template {name!r} does not exists")

    disabled = get_disabled_templates()
    if name in disabled:
        return False

    disabled.add(name)
    save_disconnected(disabled)
    return True


def connect_template(name: str) -> bool:
    """
    Подключает шаблон, удаляя его имя из реестра отключённых.

    Если шаблон не находится в реестре, возвращает False
    без повторного сохранения файла. Это предотвращает
    ненужные операции записи при отсутствии изменений.

    В отличие от disconnect_template(), существование
    директории шаблона не проверяется: операция изменяет
    только состояние реестра отключённых шаблонов.

    Args:
        name: Имя шаблона для подключения.

    Returns:
        True, если шаблон был удалён из реестра отключённых.
        False, если шаблон уже не числился отключённым.
    """
    disabled = get_disabled_templates()

    if name not in disabled:
        return False

    disabled.remove(name)
    save_disconnected(disabled)
    return True
