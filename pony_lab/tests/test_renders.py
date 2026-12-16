import pytest
from io import StringIO
from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.text import Text
from pony_lab.core.renders import Render
import pony_lab.core.renders as renders


EXPECTED_PROMPT_STYLE = "#00ffff"
EXPECTED_BORDER_STYLE = "#ff1493"


@pytest.fixture
def render(patcher):
    patcher(renders, "Console")
    return Render()


@pytest.fixture
def render_io(monkeypatch):
    output = StringIO()
    console = Console(file=output, force_terminal=False)
    monkeypatch.setattr("pony_lab.core.renders.Console", lambda: console)
    return Render(), output


@pytest.mark.parametrize(
    "msg, style, expected_style",
    [
        ("test", "error", "bold #ff4444"),
        ("test", "custom", "custom"),
        ("test", "", ""),
    ]
)
def test_rich_message_func(render, msg, style, expected_style):
    render.message(msg, style)

    render.console.print.assert_called_once_with(msg, style=expected_style)


def test_rich_message_output(render_io):
    render, output = render_io
    render.message("test", "error")
    assert output.getvalue() == "test\n"


@pytest.mark.parametrize(
    "msg, style, exp_style",
    [
        ("test1", "error", "bold #ff4444"),
        ("test2", "custom", "custom"),
        ("test3", "", ""),
    ]
)
def test_rich_input_func(render, msg, style, exp_style):
    """
    Проверяет корректность передачи сообщения и стиля в Console.input,
    а также возврат полученного пользовательского ввода.
    """
    render.console.input.return_value = "test"
    result = render.input(msg, style)

    render.console.input.assert_called_once()
    text = render.console.input.call_args.args[0]

    assert isinstance(text, Text)
    assert text.plain == msg
    assert text.style == exp_style
    assert result == "test"


@pytest.mark.parametrize(
    "title, options",
    [
        ("Test", ["start", "stop", "keep", "back", "forward"]),
        ("Test2", ["start", "stop"]),
        ("Test3", []),
        ("main MENU", ["start", "exit"]),
    ]
)
def test_rich_menu_func(render, title, options):
    render.menu(title, options)

    render.console.print.assert_called_once()

    table = render.console.print.call_args.args[0]

    assert isinstance(table, Table)
    assert table.title == title.title()
    assert [col.header for col in table.columns] == ["№", "Option"]
    assert len(table.rows) == len(options)


@pytest.mark.parametrize(
    "title, options",
    [
        ("Test", ["start", "stop", "keep", "back", "forward"]),
        ("Test2", ["start", "stop"]),
        ("Test3", []),
        ("main MENU", ["start", "exit"]),
    ]
)
def test_rich_menu_output(render_io, title, options):
    render, output = render_io

    render.menu(title, options)

    result = output.getvalue()

    assert title.title() in result
    for option in options:
        assert option in result
    for i in range(1, len(options) + 1):
        assert str(i) in result
    for i, option in enumerate(options, start=1):
        assert f"│ {i} │ {option}" in result


@pytest.mark.parametrize(
    "content",
    [
        ({"name": "Pony", "version": "1.0"}),
        ({"name": "Test"}),
        ({"name": "rony", "version": "1.7"}),
    ]
)
def test_summary_func(render, content):
    render.summary(content)

    render.console.print.assert_called_once()
    panel = render.console.print.call_args.args[0]

    assert isinstance(panel, Panel)
    assert panel.title == "Project configuration"
    assert panel.border_style == EXPECTED_BORDER_STYLE

    expected = "\n".join(
            f"[{EXPECTED_PROMPT_STYLE}]{key}:[/] {value}"
            for key, value in content.items()
        )

    assert panel.renderable == expected


@pytest.mark.parametrize(
    "content",
    [
        ({"name": "Pony", "version": "1.0"}),
        ({"name": "Test"}),
        ({"name": "rony", "version": "1.7"}),
    ]
)
def test_summary_output(render_io, content):
    render, output = render_io

    render.summary(content)

    result = output.getvalue()

    assert "Project configuration" in result

    for key, value in content.items():
        assert f"{key}: {value}" in result


@pytest.mark.parametrize(
    "name, expected",
    [
        ("phantom", {"title": "red", "border": "blue"}),
        ("ghost", {"title": "green", "border": "yellow"}),
    ]
)
def test_set_theme(monkeypatch, name, expected):
    fake_themes = {
        "phantom": {"title": "red", "border": "blue"},
        "ghost": {"title": "green", "border": "yellow"},
    }

    monkeypatch.setattr("pony_lab.core.config.THEMES", fake_themes)
    monkeypatch.setattr("pony_lab.core.config.DEFAULT_THEME", "default")
    monkeypatch.setattr("pony_lab.core.config.STYLES", {})

    Render.set_theme(name)

    assert renders.config.STYLES == expected

def test_set_theme_invalid(monkeypatch):
    monkeypatch.setattr(
        "pony_lab.core.config.THEMES", {"phantom": {"title": "red"}}
    )

    with pytest.raises(ValueError, match="Unknown theme: missing"):
        Render.set_theme("missing")


@pytest.mark.parametrize("answer", [True, False])
def test_confirm(patcher, render, answer):
    ask_mock = patcher(renders.Confirm, "ask", return_value=answer)

    result = render.confirm()

    ask_mock.assert_called_once()

    args, kwargs = ask_mock.call_args
    question = args[0]

    assert isinstance(question, Text)
    assert question.plain == "Confirm project creation? "
    assert question.style == "#ffd700"

    assert kwargs["console"] is render.console
    assert kwargs["default"] is False
    assert result is answer


@pytest.mark.parametrize(
    "text, variables, expected",
    [
        ("{{PROJECT_NAME}}", {"PROJECT_NAME": "TEST_NAME"}, "TEST_NAME"),
        ("Hello, {{NAME}}!", {"NAME": "Pony"}, "Hello, Pony!"),
        (
            "{{NAME}} v{{VERSION}}",
            {"NAME": "Pony", "VERSION": "1.0"},
            "Pony v1.0",
        ),
        ("No placeholders", {"NAME": "Pony"}, "No placeholders"),
        ("{{NAME}}", {}, "{{NAME}}"),
        ("{{NAME}} and {{NAME}}", {"NAME": "Pony"}, "Pony and Pony"),
        ("{{USER}} {{BANNED}}",
         {"USER": "Anatoly", "BANNED": "Has been banned"},
         "Anatoly Has been banned")
    ],
)
def test_placeholders_func(render, text, variables, expected):
    result = render.placeholders(text, variables)

    assert result == expected