import click

OPTION_HELP = {
    "kind": "Тип создаваемого проекта.",
    "theme": "Тема или категория шаблона.",
    "edition": "Вариант шаблона.",
    "name": "Имя создаваемого проекта.",
}

OPTIONS = {
    "kind": "k",
    "theme": "t",
    "edition": "e",
    "name": "n",
}


def with_options(func):
    """
    Применяет к функции набор CLI-опций,
    определённых в OPTIONS и OPTION_HELP.
    """
    for name, short in reversed(list(OPTIONS.items())):
        func = click.option(
            f"--{name}",
            f"-{short}",
            type=str,
            help=OPTION_HELP.get(name, ""),
        )(func)
    return func


def invoke_command_check(command):
    if command is not None:
        raise click.UsageError(
            "Flags cannot be used together with other commands."
        )


def both_flag_one_time(disconnect_flag, connect_flag, theme_flag=False):
    flags = (disconnect_flag, connect_flag, theme_flag)

    if sum(flags) > 1:
        raise click.UsageError(
            "Please use only -c or -d or -t"
        )