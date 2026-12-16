from . import config
from ..exception import InvalidTemplateOptionError, NoAvailableFoldersError
from .renders import Render
from .settings import get_disabled_templates, save_theme

msg = config.MESSAGES
render = Render()

def get_folder_names(*parts: str) -> list[str]:
    """
    Возвращает отсортированные имена вложенных директорий.

    Исключает служебные папки на всех уровнях,
    а отключённые шаблоны — только в корне templates/.
    """
    disabled = get_disabled_templates() if not parts else set()
    return sorted(
        item.name
        for item in config.TEMPLATES.joinpath(*parts).iterdir()
        if (
            item.is_dir()
            and not item.name.startswith(config.HIDDEN_PREFIXES)
            and (parts or item.name not in disabled)
        )
    )

def resolve_initial(part: str, initial: dict[str, str], options: list[str]):
    if part in initial:
        selected = initial[part]

        if selected not in options:
            raise InvalidTemplateOptionError(
                f"Недопустимое значение {selected!r} для {part}"
            )

        return selected
    return None

def choose_connection_target(connect: bool) -> str | None:
    title = "Disconnected" if connect else "Available Templates"
    message = "NFDT" if connect else "NFAT"
    data = sorted(get_disabled_templates()) if connect  else get_folder_names()

    if not data:
        render.message(*msg[message])
        return None

    render.menu(title, data)
    return user_choose(data)

def choose_theme() -> None:
    options = list(config.THEMES)
    if not options:
        print("No themes available.")
        return
    render.menu("Available Themes", options)
    user = user_choose(options)
    render.set_theme(user)
    save_theme(user)

def user_choose(options: list[str]) -> str:
    while True:
        try:
            user = int(render.input(*msg['await_choose']))
        except ValueError:
            pass
        else:
            if 1 <= user <= len(options):
                return options[user - 1]

        render.message(*msg["invalid_choice"])

def get_name(initial: dict[str, str]) -> str | None:
    return (
        render.input(*msg["enter_name"]).strip()
        if initial.get("name") is None
        else initial.get("name")
    )


def get_from_menu(initial: dict[str, str] | None = None) -> dict[str, str] | None:
    """Собирает конфигурацию проекта через интерактивное меню.

    Использует значения из initial, а недостающие запрашивает
    у пользователя.

    Возвращает словарь параметров или None при отказе
    от подтверждения создания.
    """
    initial = initial or {}
    parts = {}

    for part in config.TEMPLATE_PARTS:
        options = get_folder_names(*parts.values())

        if not options:
            raise NoAvailableFoldersError(
                f"No available options for {part}"
            )

        selected = resolve_initial(part, initial, options)

        if selected is None:
            render.menu(part, options)
            selected = user_choose(options)

        parts[part] = selected

    name = get_name(initial)
    parts["name"] = name or f"{parts["theme"]}_{parts["edition"]}".lower().strip()

    render.summary(parts)
    if not render.confirm():
        return None

    return parts