import click
from pony_lab.core.renders import Render
from pony_lab.core.settings import load_theme
from pony_lab.core.menu import get_from_menu, choose_connection_target, choose_theme
from pony_lab.core.builder import build_project
from pony_lab.exception import InvalidTemplateOptionError, ProjectError
from pony_lab.core.settings import disconnect_template, connect_template
from pony_lab.core.cli_settings import invoke_command_check, both_flag_one_time, with_options



@click.group(invoke_without_command=True)
@click.option("-t", "--themes", "theme_flag", is_flag=True)
@click.option("-d", "--disconnect", "disconnect_flag", is_flag=True)
@click.option("-c", "--connect", "connect_flag", is_flag=True)
@click.pass_context
def cli(ctx, disconnect_flag, connect_flag, theme_flag):
    saved_theme = load_theme()

    if saved_theme is not None:
        Render.set_theme(saved_theme)

    if disconnect_flag or connect_flag or theme_flag:
        both_flag_one_time(disconnect_flag, connect_flag, theme_flag)
        invoke_command_check(ctx.invoked_subcommand)

        if disconnect_flag:
            ctx.invoke(disconnect)
        elif theme_flag:
            ctx.invoke(themes)
        else:
            ctx.invoke(connect)

        return

    if ctx.invoked_subcommand is None:
        click.echo(ctx.get_help())


@cli.command(help="Create the new project from template.")
@with_options
def start(**kwargs):
    """Создаёт проект из шаблона.

    Недостающие параметры запрашивает через интерактивное меню.
    При отмене создание проекта не выполняется.
    """
    provided = {
        key: value
        for key, value in kwargs.items()
        if value is not None
    }

    if len(provided) == len(kwargs):
        config = provided
    else:
        try:
            config = get_from_menu(initial=provided)
        except InvalidTemplateOptionError as error:
            raise click.UsageError(str(error)) from error
        except ProjectError as error:
            raise click.ClickException(str(error)) from error

    if config is None:
        click.echo("Create is canceled")
        return

    try:
        build_project(config)
    except ProjectError as error:
        raise click.ClickException(str(error)) from error


@cli.command(help="Disable template")
def disconnect():
    name = choose_connection_target(False)

    if name is None:
        return

    if not click.confirm(f"Disconnect {name!r}? "):
        return

    try:
        disconnect_template(name)
    except ProjectError as error:
        raise click.ClickException(str(error)) from error

    click.echo(f"Template {name!r} has been Disconnected")

@cli.command(help="Enable template")
def connect():
    name = choose_connection_target(True)

    if name is None:
        return

    if not click.confirm(f"Connect {name!r}? "):
        return

    if connect_template(name):
        click.echo(f"Template {name!r} has been Enabled")
    else:
        click.echo(f"Template {name!r} already Enabled")


@cli.command(help="Choose theme for menu")
def themes():
    choose_theme()


if __name__ == '__main__': # pragma: no cover
    try:
        cli(standalone_mode=False)
    except (KeyboardInterrupt, click.Abort):
        click.echo("\nOperation is canceled", err=True)
        raise SystemExit(1)
    except click.ClickException as error:
        error.show()
        raise SystemExit(error.exit_code)