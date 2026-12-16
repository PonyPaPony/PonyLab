from rich.console import Console
from rich.table import Table
from rich.text import Text
from rich.prompt import Confirm
from rich.panel import Panel
from rich.markup import escape
from . import config


class Render:
    def __init__(self):
        self.console = Console()

    def menu(self, title:str, options: list[str]) -> None:
        table = Table(
            title=title.title(),
            title_style=config.STYLES["title"],
            border_style=config.STYLES["border"],
            header_style=config.STYLES["header"],
        )

        table.add_column("№", style=config.STYLES["index"])
        table.add_column("Option", style=config.STYLES["option"])

        for i, option in enumerate(options, start=1):
            table.add_row(str(i), option)

        self.console.print(table)

    def message(self, message: str, style: str = "") -> None:
        self.console.print(message, style=config.STYLES.get(style, style))

    def input(self, message: str, style: str = "") -> str:
        return  self.console.input(Text(message, style=config.STYLES.get(style, style)))

    def summary(self, parts: dict[str, str]) -> None:
        style = config.STYLES["prompt"]
        content = "\n".join(
            f"[{style}]{key}:[/] {escape(str(value))}"
            for key, value in parts.items()
        )

        self.console.print(
            Panel(
                content,
                title="Project configuration",
                border_style=config.STYLES["border"],
            )
        )


    def confirm(self) -> bool:
        text, style = config.MESSAGES["confirm"]
        question = Text(
            text=text,
            style=config.STYLES[style],
        )

        return Confirm.ask(question, console=self.console, default=False)

    @staticmethod
    def placeholders(text: str, variables: dict[str, str]) -> str:
        for key, value in variables.items():
            text = text.replace("{{" + key + "}}", value)

        return text

    @staticmethod
    def set_theme(name: str) -> None:
        if name not in config.THEMES:
            raise ValueError(f"Unknown theme: {name}")

        config.STYLES = config.THEMES[name]