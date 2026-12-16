import pytest
import pony_lab.cli as cli_module
from pony_lab.cli import Render
from click.testing import CliRunner
from pony_lab.cli import cli, InvalidTemplateOptionError, ProjectError


@pytest.fixture
def runner():
    return CliRunner()


@pytest.fixture
def start_mocks(patcher):
    menu_mock = patcher(cli_module, "get_from_menu")
    build = patcher(cli_module, "build_project")

    return {
        "menu": menu_mock,
        "build": build,
    }


@pytest.fixture
def connection_mocks(patcher):
    choose_mock = patcher(
        cli_module,
        "choose_connection_target",
        return_value="Test",
    )
    disconnect_mock = patcher(cli_module, "disconnect_template")
    connect_mock = patcher(cli_module, "connect_template")

    return {
        "choose": choose_mock,
        "dis": disconnect_mock,
        "c": connect_mock,
    }


@pytest.fixture(autouse=True)
def mock_saved_theme(patcher):
    patcher(cli_module, "load_theme", return_value=None)


@pytest.mark.parametrize(
    "args",
    [
        ["-d", "-c", "-t"],
        ["-d", "-c"],
        ["-c", "-t"],
        ["-d", "-t"],
    ],
)
def test_config_flags(runner, args):
    result = runner.invoke(cli, args)

    assert result.exit_code == 2
    assert result.output.strip().endswith(
        "Error: Please use only -c or -d or -t"
    )


@pytest.mark.parametrize(
    "flag, command_name",
    [
        ("-c", "connect"),
        ("-d", "disconnect"),
        ("-t", "themes"),
    ],
)
def test_flags_invoke_commands(
    runner, patcher, flag, command_name
):
    command = cli.commands[command_name]
    mocked_callback = patcher(command, "callback")

    result = runner.invoke(cli, [flag])

    assert result.exit_code == 0
    mocked_callback.assert_called_once_with()

@pytest.mark.parametrize(
    "config",
    [
        {"kind": "test", "theme": "test", "edition": "test", "name": "test"},
        {"kind": "test", "theme": "test", "name": "test"},
        {"kind": "test", "name": "test"},
        {"name": "test"},
    ]
)
def test_cli_start_with_options(runner, start_mocks, config):
    expected_cfg = {"folders": ["Test"], "files": ["Test.txt"]}
    start_mocks['menu'].return_value = expected_cfg

    args = ["start"]

    for key, value in config.items():
        args.extend([f"--{key}", value])

    result = runner.invoke(cli, args)

    assert result.exit_code == 0

    if len(config) == 4:
        start_mocks["menu"].assert_not_called()
        start_mocks["build"].assert_called_once_with(config)
    else:
        start_mocks["menu"].assert_called_once_with(
            initial=config
        )
        start_mocks["build"].assert_called_once_with(expected_cfg)


@pytest.mark.parametrize(
    "error, expected_code",
    [
        (InvalidTemplateOptionError("Invalid option"), 2),
        (ProjectError("Project failed"), 1),
    ],
)

def test_cli_start_with_error(
    runner, start_mocks, error, expected_code
):
    config = {"kind": "test"}

    start_mocks["menu"].side_effect = error

    result = runner.invoke(
        cli, ["start", "--kind", "test"]
    )

    assert result.exit_code == expected_code
    assert str(error) in result.output

    start_mocks["menu"].assert_called_once_with(
        initial=config
    )
    start_mocks["build"].assert_not_called()


def test_cli_start_canceled(runner, start_mocks):
    start_mocks["menu"].return_value = None

    result = runner.invoke(cli, ["start"])

    assert result.exit_code == 0
    assert "Create is canceled" in result.output

    start_mocks["menu"].assert_called_once_with(initial={})
    start_mocks["build"].assert_not_called()


def test_cli_start_build_error(runner, start_mocks):
    config = {"kind": "test"}

    start_mocks['menu'].return_value = {"folders": ["Test"], "files": ["Test.txt"]}
    start_mocks['build'].side_effect = ProjectError("Project failed!")

    result = runner.invoke(
        cli, ["start", "--kind", "test"]
    )

    assert result.exit_code == 1
    assert "Project failed" in result.output

    start_mocks['menu'].assert_called_once_with(initial=config)
    start_mocks['build'].assert_called_once_with({"folders": ["Test"], "files": ["Test.txt"]})


@pytest.mark.parametrize(
    "command, expected_output, connect_flag",
    [
        ("disconnect", "Disconnect 'Test'?", False),
        ("connect", "Connect 'Test'?", True),
    ],
)
def test_disconnect_declined(
        runner,
        connection_mocks,
        command,
        expected_output,
        connect_flag
):
    result = runner.invoke(
        cli,
        [command],
        input="n\n",
    )

    assert result.exit_code == 0
    assert expected_output in result.output

    connection_mocks["choose"].assert_called_once_with(connect_flag)

    connection_mocks["dis"].assert_not_called()
    connection_mocks["c"].assert_not_called()


@pytest.mark.parametrize(
    "connected, expected_output",
    [
        (True, "Template 'Test' has been Enabled"),
        (False, "Template 'Test' already Enabled"),
    ],
)
def test_connect_output(
    runner,
    connection_mocks,
    connected,
    expected_output,
):
    connection_mocks["c"].return_value = connected

    result = runner.invoke(
        cli,
        ["connect"],
        input="y\n",
    )

    assert result.exit_code == 0
    assert expected_output in result.output

    connection_mocks["choose"].assert_called_once_with(True)
    connection_mocks["c"].assert_called_once_with("Test")
    connection_mocks["dis"].assert_not_called()


def test_disconnect_error(runner, connection_mocks):
    connection_mocks["dis"].side_effect = ProjectError(
        "Disconnect failed!"
    )

    result = runner.invoke(
        cli,
        ["disconnect"],
        input="y\n",
    )

    assert result.exit_code == 1
    assert "Disconnect failed!" in result.output

    connection_mocks["choose"].assert_called_once_with(False)
    connection_mocks["dis"].assert_called_once_with("Test")


def test_disconnect_correct(runner, connection_mocks):
    connection_mocks["choose"].return_value = "Test"

    result = runner.invoke(
        cli,
        ["disconnect"],
        input="y\n",
    )

    assert result.exit_code == 0
    assert "Template 'Test' has been Disconnected" in result.output

    connection_mocks["choose"].assert_called_once_with(False)
    connection_mocks["dis"].assert_called_once_with("Test")


@pytest.mark.parametrize(
    "command, connect_flag",
    [
        ("connect", True),
        ("disconnect", False),
    ],
)
def test_connection_without_target(
    runner, connection_mocks, command, connect_flag
):
    connection_mocks["choose"].return_value = None

    result = runner.invoke(cli, [command])

    assert result.exit_code == 0
    connection_mocks["choose"].assert_called_once_with(connect_flag)
    connection_mocks["c"].assert_not_called()
    connection_mocks["dis"].assert_not_called()

    assert "Connect " not in result.output
    assert "Disconnect " not in result.output


def test_themes_command(runner, patcher):
    mocked = patcher(cli_module, "choose_theme")

    result = runner.invoke(cli, ["themes"])

    assert result.exit_code == 0
    mocked.assert_called_once_with()


@pytest.mark.parametrize("theme", ["dark", "light", "pony", None])
def test_cli_load_theme(runner, patcher, theme):
    load_mock = patcher(
        cli_module,
        "load_theme",
        return_value=theme,
    )
    set_theme_mock = patcher(Render, "set_theme")

    result = runner.invoke(cli, [])

    assert result.exit_code == 0
    load_mock.assert_called_once_with()

    if theme is None:
        set_theme_mock.assert_not_called()
    else:
        set_theme_mock.assert_called_once_with(theme)
