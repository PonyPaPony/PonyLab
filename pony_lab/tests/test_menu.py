import pytest
import pony_lab.core.menu as menu
from unittest.mock import call
from pony_lab.exception import InvalidTemplateOptionError, NoAvailableFoldersError
from pony_lab.core.menu import (
    get_folder_names, resolve_initial, choose_connection_target, choose_theme, user_choose, get_name, get_from_menu)



@pytest.fixture
def work_space(patcher):
    path = patcher(
        menu.config,
        "TEMPLATES",
        is_path=True,
        temp_name="templates",
    )

    (path / "test" / "test2" / "test3").mkdir(parents=True)

    return path


@pytest.fixture
def connection_mocks(patcher, monkeypatch):
    data_mock = patcher(menu, "get_folder_names")
    data_disabled = patcher(menu, "get_disabled_templates")
    render_message_mock = patcher(menu.render, "message")
    render_menu_mock = patcher(menu.render, "menu")
    choose_mock = patcher(menu, "user_choose")

    monkeypatch.setattr(
        menu,
        "msg",
        {
            "NFDT": ["Test disconnected message", "yellow"],
            "NFAT": ["Test active message", "green"],
        },
    )

    return {
        "data": data_mock,
        "msg": render_message_mock,
        "disabled": data_disabled,
        "menu": render_menu_mock,
        "choose": choose_mock,
    }

@pytest.fixture
def theme_mocks(patcher, monkeypatch):
    render_theme_mock = patcher(menu.render, "set_theme")
    save_theme_mock = patcher(menu, "save_theme")

    monkeypatch.setattr(
        menu.config,
        "THEMES",
        ["pony", "dark", "light", "test"],
    )

    return {
        "theme": render_theme_mock,
        "save": save_theme_mock,
    }


@pytest.fixture
def user_choose_mocks(patcher, monkeypatch):
    render_input_mocks = patcher(menu.render, "input")
    render_message_mocks = patcher(menu.render, "message")

    monkeypatch.setattr(
        menu,
        "msg",
        {
            "await_choose": ["You're choose: ", "yellow"],
            "invalid_choice": ["Try to again: ", "red"],
        },
    )

    return {
        "input": render_input_mocks,
        "msg": render_message_mocks,
    }


@pytest.fixture
def from_menu_mock(patcher, monkeypatch):
    get_folder_mocks = patcher(menu, "get_folder_names")
    resolve_mocks = patcher(menu, "resolve_initial")
    render_menu_mocks = patcher(menu.render, "menu")
    user_mocks = patcher(menu, "user_choose")
    get_name_mocks = patcher(menu, "get_name")
    summary_mocks = patcher(menu.render, "summary")
    confirm_mocks = patcher(menu.render, "confirm")

    monkeypatch.setattr(
        menu.config,
        "TEMPLATE_PARTS",
        ["kind", "theme", "edition"],
    )

    return {
        "folder": get_folder_mocks,
        "resolve": resolve_mocks,
        "menu": render_menu_mocks,
        "user": user_mocks,
        "name": get_name_mocks,
        "sum": summary_mocks,
        "confirm": confirm_mocks,
    }


@pytest.mark.parametrize(
    "parts, expected",
    [
        ((), ["test"]),
        (("test",), ["test2"]),
        (("test", "test2"), ["test3"]),
        (("test", "test2", "test3"), []),
    ],
)
def test_get_folder_names(work_space, patcher, parts, expected):
    patcher(menu, "get_disabled_templates", return_value=set())

    result = get_folder_names(*parts)

    assert result == expected


@pytest.mark.parametrize(
    "part, initial, options",
    [
        ("Test", {"Test": "pony"}, []),
    ],
)
def test_resolve_initial_selected_not_in_options(part, initial, options):
    with pytest.raises(
        InvalidTemplateOptionError,
        match="Недопустимое значение",
    ):
        resolve_initial(part, initial, options)


@pytest.mark.parametrize(
    "part, initial, options",
    [
        ("Test", {"Test1": "pony"}, []),
    ],
)
def test_resolve_initial_part_not_in_initial(part, initial, options):
    result = resolve_initial(part, initial, options)

    assert result is None

@pytest.mark.parametrize(
    "part, initial, options, expected",
    [
        ("Test", {"Test": "pony"}, ["pony"], "pony"),
        ("Test", {"Test": "horse"}, ["horse"], "horse"),
    ],
)
def test_resolve_initial_return(part, initial, options, expected):
    result = resolve_initial(part, initial, options)

    assert result == expected


@pytest.mark.parametrize(
    "connect, expected_title",
    [
        (False, "Available Templates"),
        (True, "Disconnected"),
    ]
)
@pytest.mark.parametrize(
    "data, expected_result",
    [
        (["Test"], "Test"),
        (["Test", "Test2", "Test99"], "Test2"),
        (["Test", "Test77", "Test335"], "Test77"),
        (["Test125", "Test999", "Test777"], "Test125"),
        (["Test7", "Test77", "Test777"], "Test77"),
        (["Test7", "Test77"], None),
    ]
)
def test_choose_connection_target_with_data(
        connection_mocks,
        connect,
        expected_title,
        data,
        expected_result,
):
    connection_mocks['data'].return_value = data
    connection_mocks['disabled'].return_value = data
    connection_mocks['choose'].return_value = expected_result

    result = choose_connection_target(connect)

    expected_data = sorted(data) if connect else data

    if connect:
        connection_mocks['disabled'].assert_called_once()
        connection_mocks['data'].assert_not_called()
    else:
        connection_mocks['disabled'].assert_not_called()
        connection_mocks['data'].assert_called_once()
    connection_mocks['msg'].assert_not_called()
    connection_mocks['menu'].assert_called_once_with(expected_title, expected_data)
    connection_mocks['choose'].assert_called_once_with(expected_data)

    assert result == expected_result


@pytest.mark.parametrize(
    "connect, expected_message",
    [
        (True, ["Test disconnected message", "yellow"]),
        (False, ["Test active message", "green"]),
    ]
)
def test_templates_without_data(
        connection_mocks,
        connect,
        expected_message
):
    connection_mocks['data'].return_value = []
    connection_mocks['disabled'].return_value = []

    result = choose_connection_target(connect)

    if connect:
        connection_mocks['disabled'].assert_called_once()
        connection_mocks['data'].assert_not_called()
    else:
        connection_mocks['disabled'].assert_not_called()
        connection_mocks['data'].assert_called_once()

    connection_mocks["msg"].assert_called_once_with(*expected_message)
    connection_mocks['choose'].assert_not_called()
    connection_mocks['menu'].assert_not_called()

    assert result is None


@pytest.mark.parametrize(
    "expected",
    [
        "pony", 'test', 'light', 'dark'
    ]
)
def test_choose_theme(connection_mocks, theme_mocks, expected):
    options = ["pony", "dark", "light", "test"]

    connection_mocks['choose'].return_value = expected

    choose_theme()

    connection_mocks['menu'].assert_called_once_with("Available Themes", options)
    connection_mocks["choose"].assert_called_once_with(options)

    theme_mocks["theme"].assert_called_once_with(expected)
    theme_mocks["save"].assert_called_once_with(expected)


def test_choose_theme_without_options(
        connection_mocks,
        theme_mocks,
        monkeypatch,
        capsys
):
    monkeypatch.setattr(menu.config, "THEMES", [])

    choose_theme()
    captured = capsys.readouterr()

    connection_mocks['menu'].assert_not_called()
    connection_mocks["choose"].assert_not_called()
    theme_mocks["theme"].assert_not_called()
    theme_mocks["save"].assert_not_called()
    assert captured.out == "No themes available.\n"
    assert captured.err == ""


@pytest.mark.parametrize(
    "options, expected, user_input",
    [
        (["Test", "Test2"], "Test", "1"),
        (["Test99", "Test2", "Test789"], "Test789", "3"),
        (["Test", "Test2"], "Test2", "2")
    ]
)
def test_user_choose(user_choose_mocks, options, expected, user_input):
    expected_message = ["You're choose: ", "yellow"]
    user_choose_mocks['input'].return_value = user_input

    result = user_choose(options)

    user_choose_mocks['input'].assert_called_once_with(*expected_message)
    user_choose_mocks['msg'].assert_not_called()

    assert result == expected


def test_user_choose_invalid_input(user_choose_mocks):
    expected_message = ["Try to again: ", 'red']
    expected_input_message = ["You're choose: ", "yellow"]
    user_choose_mocks["input"].side_effect = ["", "1"]
    options = ["Test"]

    result = user_choose(options)

    assert user_choose_mocks['input'].call_count == 2
    assert user_choose_mocks['input'].call_args_list == [
        call(*expected_input_message),
        call(*expected_input_message),
    ]
    user_choose_mocks['msg'].assert_called_once_with(*expected_message)

    assert result == "Test"


def test_user_choose_invalid_range_input(user_choose_mocks):
    inputs = ["0", "99", "56", "-177", "1"]
    expected_message = ["Try to again: ", 'red']
    expected_input_message = ["You're choose: ", "yellow"]
    user_choose_mocks['input'].side_effect = inputs
    options = ["Test"]

    result = user_choose(options)

    assert user_choose_mocks['input'].call_count == len(inputs)
    assert user_choose_mocks['input'].call_args_list == [
        call(*expected_input_message) for _ in range(len(inputs))
    ]

    assert user_choose_mocks['msg'].call_count == len(inputs) - 1
    assert user_choose_mocks['msg'].call_args_list == [
        call(*expected_message) for _ in range(len(inputs) - 1)
    ]

    assert result == "Test"


@pytest.mark.parametrize(
    "data, player_input, expected",
    [
        ({"name": "test"}, None, "test"),
        ({"nm": "test"}, "test", "test"),
        ({"nm": "test"}, "test ", "test"),
        ({"nm": "test"}, " test", "test"),
        ({"nm": "test"}, " test ", "test"),
        ({"name": None}, "test", "test"),
        ({"name": ""}, None, ""),
        ({"nm": "test"}, "   ", ""),
        ({"nm": "test"}, "\t test \n", "test"),
        ({"name": " test "}, None, " test ")
    ]
)
def test_get_name(patcher, monkeypatch, data, player_input, expected):
    render_input_mock = patcher(
        menu.render,
        "input",
        return_value=player_input,
    )

    msg = ["enter: ", "red"]

    monkeypatch.setattr(menu, "msg", {"enter_name": msg})

    result = get_name(data)

    if data.get("name") is not None:
        render_input_mock.assert_not_called()
    else:
        render_input_mock.assert_called_once_with(*msg)

    assert result == expected


@pytest.mark.parametrize("confirm", [False, True])
@pytest.mark.parametrize(
    "expected_parts, expected_selected, expected_name, expected_result",
    [
        (
            # Что возвращает get_folder_names()
            [
                ["python", "javascript"],
                ["dark", "light"],
                ["2024", "2025"],
            ],

            # Что возвращает resolve_initial()
            [
                "python",
                "dark",
                "2025",
            ],

            # Что возвращает get_name()
            "my_project",

            # Итоговый словарь
            {
                "kind": "python",
                "theme": "dark",
                "edition": "2025",
                "name": "my_project",
            },
        ),
    ],
)
def test_get_from_menu_selected_is_not_none(
        from_menu_mock,
        expected_parts,
        expected_selected,
        expected_name,
        expected_result,
        confirm
):
    # Arrange — подготовка
    from_menu_mock["folder"].side_effect = expected_parts
    from_menu_mock["resolve"].side_effect = expected_selected
    from_menu_mock["name"].return_value = expected_name
    from_menu_mock["confirm"].return_value = confirm

    # Act — выполнение
    result = get_from_menu()

    # Assert — проверки
    from_menu_mock["menu"].assert_not_called()
    from_menu_mock["user"].assert_not_called()
    from_menu_mock["sum"].assert_called_once_with(expected_result)
    from_menu_mock["confirm"].assert_called_once_with()

    assert result == (expected_result if confirm else None)
    assert from_menu_mock["resolve"].call_args_list == [
        call("kind", {}, ["python", "javascript"]),
        call("theme", {}, ["dark", "light"]),
        call("edition", {}, ["2024", "2025"]),
    ]


@pytest.mark.parametrize(
    "expected_selected, expected_user_choose, expected_menu_calls",
    [
        (
            ["python", None, "2025"],
            ["dark"],
            [call("theme", ["dark", "light"])],
        ),
        (
            [None, None, "2025"],
            ["python", "dark"],
            [
                call("kind", ["python", "javascript"]),
                call("theme", ["dark", "light"]),
            ],
        ),
        (
            [None, None, None],
            ["python", "dark", "2025"],
            [
                call("kind", ["python", "javascript"]),
                call("theme", ["dark", "light"]),
                call("edition", ["2024", "2025"]),
            ],
        ),
    ],
)
def test_get_from_menu_prompts_for_missing_selections(
        from_menu_mock,
        expected_selected,
        expected_user_choose,
        expected_menu_calls
):
    from_menu_mock["folder"].side_effect = [
        ["python", "javascript"],
        ["dark", "light"],
        ["2024", "2025"],
    ]
    from_menu_mock["name"].return_value = ""
    from_menu_mock["resolve"].side_effect = expected_selected
    from_menu_mock["user"].side_effect = expected_user_choose
    from_menu_mock["confirm"].return_value = True

    initial = {}

    expected_result = {
        "kind": "python",
        "theme": "dark",
        "edition": "2025",
        "name": "dark_2025",
    }

    result = get_from_menu(initial)

    from_menu_mock["name"].assert_called_once_with(initial)
    from_menu_mock["confirm"].assert_called_once_with()
    from_menu_mock["sum"].assert_called_once_with(expected_result)

    assert from_menu_mock["menu"].call_args_list == expected_menu_calls

    expected_user_calls = [
        call(menu_call.args[1])
        for menu_call in expected_menu_calls
    ]

    assert from_menu_mock["user"].call_args_list == expected_user_calls
    assert result == expected_result
    assert from_menu_mock["folder"].call_args_list == [
        call(),
        call("python"),
        call("python", "dark"),
    ]
    assert from_menu_mock["resolve"].call_args_list == [
        call("kind", {}, ["python", "javascript"]),
        call("theme", {}, ["dark", "light"]),
        call("edition", {}, ["2024", "2025"]),
    ]


def test_raises_error_from_menu(from_menu_mock):
    from_menu_mock["folder"].return_value = []

    with pytest.raises(
        NoAvailableFoldersError,
        match="No available options for kind",
    ):
        get_from_menu()

    from_menu_mock["resolve"].assert_not_called()
    from_menu_mock["menu"].assert_not_called()
    from_menu_mock["user"].assert_not_called()
    from_menu_mock["name"].assert_not_called()
    from_menu_mock["sum"].assert_not_called()
    from_menu_mock["confirm"].assert_not_called()