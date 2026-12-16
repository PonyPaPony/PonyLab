import os
from importlib.resources import files
from pathlib import Path

#! NOTE: Половина из тут присутствующего было придумано в 4 утра после 4-ех чашек чая и печенек

PACKAGE_NAME = "pony_lab"

def get_data_dir() -> Path:
    if "APPDATA" in os.environ:
        return Path(os.environ["APPDATA"]) / PACKAGE_NAME

    return Path.home() / ".config" / PACKAGE_NAME

DATA_DIR = get_data_dir()

REGISTRY_PATH = DATA_DIR / "registry.toml"
THEME_SETTINGS_PATH = DATA_DIR / "theme.toml"

TEMPLATE_PATH = "templates"
TEMPLATES = files(PACKAGE_NAME).joinpath(TEMPLATE_PATH)  #! NOTE: Путь к шаблонам!
TEMPLATE_PARTS = ["kind", "theme", "edition"]

#! NOTE: frozenset — неизменяемое множество уникальных элементов.
#! NOTE: В отличие от set, после создания нельзя добавлять или удалять элементы.
#! NOTE: Обеспечивает быстрый поиск через `in` и `not in` (в среднем O(1)).
#! NOTE: BANNED_PARTS проверяет имя целиком, BANNED_CHARS — символы внутри имени.
BANNED_PARTS = frozenset(("", ".", ".."))
BANNED_CHARS = frozenset(("/", "\\", "\x00"))

PATH_SEPARATORS = frozenset(("/", "\\"))

#! NOTE: Да, используется один раз. Да, можно было не выносить. Но красиво же.
HIDDEN_PREFIXES = ("_", ".")

ARGS = (*TEMPLATE_PARTS, "name") #! NOTE: кортеж доступных аргументов для команды start

THEMES = {
    "dark": {
        "title":     "bold #ff00ff",  # Magenta
        "border":    "#5555ff",       # Bright Blue
        "header":    "bold #00ff00",  # Green
        "error":     "bold #ff0000",  # Red
        "prompt":    "#00ffff",       # Cyan
        "attention": "#ffff00",       # Yellow
        "index":     "#00ffff",       # Cyan
        "option":    "#00ff00",       # Green
    },

    "light": {
        "title":     "bold #89b4fa",  # Pastel Blue
        "border":    "#a6adc8",       # Lavender Gray
        "header":    "bold #a6e3a1",  # Pastel Green
        "error":     "bold #f38ba8",  # Pastel Red
        "prompt":    "#89dceb",       # Sky Blue
        "attention": "#f9e2af",       # Pastel Yellow
        "index":     "#89dceb",       # Sky Blue
        "option":    "#a6e3a1",       # Pastel Green
    },

    "pony": {
        "title":     "bold #ff69b4",  # Hot Pink
        "border":    "#ff1493",       # Deep Pink
        "header":    "#da70d6",       # Orchid
        "error":     "bold #ff4444",  # Bright Red
        "prompt":    "#00ffff",       # Cyan
        "attention": "#ffd700",       # Gold
        "index":     "#ff80bf",       # Light Pink
        "option":    "#da70d6",       # Orchid
    },
}

DEFAULT_THEME = "pony"

STYLES = THEMES[DEFAULT_THEME]

MESSAGES = {
    "invalid_choice": ("Please choose a valid option.", "error"),
    "enter_name": ("Please enter project name: ", "prompt"),
    "confirm": ("Confirm project creation? ", "attention"),
    "await_choose": ("Choose one of the following options: ", "prompt"),
    "cancelled": ("Project creation cancelled.", "header"), # to dell
    "already_exist": ("Template already disconnected.", "header"), # to del
    "confirm_disconnect": ("Confirm project disconnect? [Y/N]: ", "attention"), # to del
    "NFDT": ("Not found disconnected templates.", "attention"),
    "NFAT": ("Not found active templates.", "attention"),
}