import shutil
import ntpath
from dataclasses import dataclass
from importlib.resources.abc import Traversable
from pathlib import Path
from pony_lab.exception import ProjectError
from pony_lab.core import config
from pony_lab.core.renders import Render
from pony_lab.core.settings import get_disabled_templates


@dataclass
class Context:
    project: Path
    source: Traversable
    instruction:  dict[str, list[str]]
    variables: dict[str, str]


class Project:
    def __init__(self, name):
        self.name = name
        self.ctx: Context | None = None
        self.render = Render()

    @staticmethod
    def is_safe_source_part(part: str) -> bool:
        return (
                isinstance(part, str)
                and part not in config.BANNED_PARTS
                and not any(char in part for char in config.BANNED_CHARS)
        )

    @staticmethod
    def is_safe_name(name: str) -> bool:
        """
        Проверяет безопасность имени создаваемого проекта.

        Имя должно быть непустым, не входить в PATH_SEPARATORS
        и указывать на непосредственную дочернюю директорию
        текущей рабочей директории.
        """
        if not name or name.endswith((".", " ")):
            return False

        if any(char in name for char in config.PATH_SEPARATORS):
            return False

        if ntpath.isreserved(name) or not name.isprintable():
            return False

        base = Path.cwd().resolve()
        project = (base / name).resolve()


        return project.parent == base

    @staticmethod
    def scan_template(source: Traversable) -> dict[str, list[str]]:
        instruction: dict[str, list[str]] = {"folders": [], "files": []} #! NOTE: Коробка

        def walk(directory, relative: Path=Path()):
            #! NOTE: Товар
            for item in directory.iterdir():
                path = relative / item.name

                #! NOTE: Расфасовочка
                if item.is_dir():
                    instruction['folders'].append(path.as_posix())
                    walk(item, path)

                elif item.is_file():
                    instruction['files'].append(path.as_posix())

        walk(source) #! NOTE: Упаковочка
        return instruction


    @staticmethod
    def get_variables(cfg):
        return {
            "PROJECT_NAME": cfg["name"],
        }

    def create_folders(self):
        folders = self.ctx.instruction.get("folders", [])

        for folder in folders:
            path = self.ctx.project / folder

            try:
                path.mkdir(parents=True, exist_ok=True)
            except PermissionError as error:
                raise ProjectError(f"Permission Error: {path}") from error


    def _populate_files(self):
        """Копирует файлы шаблона в проект.

        В текстовых файлах заменяет плейсхолдеры, бинарные копирует без изменений.
        """
        for filename in self.ctx.instruction['files']:
            template = self.ctx.source.joinpath(filename)
            destination = self.ctx.project / filename

            try:
                data = template.read_text(encoding="utf-8")
            except UnicodeDecodeError:
                destination.write_bytes(template.read_bytes())
            else:
                to_write = self.render.placeholders(data, self.ctx.variables)
                destination.write_text(to_write, encoding="utf-8")


    def create_project(self, cfg, source, **instruction):
        """Создаёт проект и заполняет его файлами шаблона.

        Проверяет имя и запрещает перезапись существующего проекта.
        При ошибке во время заполнения удаляет созданную директорию.
        """
        if not self.is_safe_name(self.name):
            raise ProjectError(f"Project Name Error: {self.name!r}")

        project = (Path.cwd() / self.name).resolve()

        try:
            project.mkdir(parents=True, exist_ok=False)
        except FileExistsError as error:
            raise ProjectError(f"Project already exists: {project}") from error

        try:
            #! NOTE: Контекст внутри трай чтобы обеспечить откат не только при ошибках создания файлов
            self.ctx = Context(
                project=project,
                instruction=instruction,
                source=source,
                variables=self.get_variables(cfg)
            )

            self.create_folders()
            self._populate_files()
        except BaseException:
            #! NOTE: Откатываемся даже при апокалипсисе
            shutil.rmtree(project, ignore_errors=True)
            raise


def build_project(cfg: dict):
    kind, theme, edition, name = (
        cfg[key] for key in config.ARGS
    )

    if not all(
        Project.is_safe_source_part(part)
        for part in (kind, theme, edition)
    ):
        raise ProjectError("Invalid template path")

    if kind in get_disabled_templates():
        raise ProjectError(
            f"Template {kind!r} is disconnected"
        )

    source = config.TEMPLATES.joinpath(kind, theme, edition)

    if not source.is_dir():
        raise ProjectError(f"Template not found: {kind}/{theme}/{edition}")

    instruction = Project.scan_template(source)
    project = Project(name)
    project.create_project(cfg, source, **instruction)