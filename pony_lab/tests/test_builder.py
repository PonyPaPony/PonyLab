import pytest
import pony_lab.core.builder as builder
from pathlib import Path
from unittest.mock import Mock, create_autospec
from pony_lab.core.builder import Project, build_project, ProjectError


@pytest.fixture
def project_directory(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    return tmp_path

@pytest.fixture
def project_mock(tmp_path):
    project = Project("Test")
    project.ctx = Mock()
    project.ctx.project = tmp_path

    return project


@pytest.fixture
def create_mocks(patcher):
    safe_mock = patcher(Project, "is_safe_name")
    folder_mock = patcher(Project, "create_folders")
    file_mock = patcher(Project, "_populate_files")

    return {
        "safe": safe_mock,
        "folders": folder_mock,
        "files": file_mock,
    }

@pytest.fixture
def project_data(tmp_path):
    config = {"kind": "test", "theme": "test", "edition": "test", "name": "Test"}
    source = tmp_path / "template"
    source.mkdir()
    return config, source


@pytest.fixture
def builder_mock(patcher, monkeypatch):
    disable_templates = patcher(builder, "get_disabled_templates")
    scan_mock = patcher(Project, "scan_template")

    project_mock = create_autospec(Project.create_project)
    monkeypatch.setattr(Project, "create_project", project_mock)

    patcher(builder.config, "TEMPLATES", is_path=True, temp_name=".")

    return {
        "disable": disable_templates,
        "scan": scan_mock,
        "create": project_mock,
    }


@pytest.mark.parametrize(
    "name, expected_result",
    [
        ("Test", True),
        ("_", True),
        ("my-project", True),
        ("project.py", True),

        ("CON", False),
        ("con", False),
        ("CON.txt", False),
        ("con.py", False),
        ("COM1.log", False),
        ("LPT9.txt", False),

        ("", False),
        (".", False),
        ("..", False),
        (" ", False),
        ("project ", False),
        ("project.", False),

        ("../escape", False),
        ("nested/project", False),
        ("CON/NUL.py", False),

        ("project:name", False),
        ("project?name", False),
        ("project*name", False),
        ("project\\name", False),

        ("project\nname", False),
        ("project\tname", False),
        ("project\x00name", False),

        ("CON .txt", False),
        ("CONIN$", False),
        ("CONOUT$", False),
        ("COM¹", False),
        ("LPT²", False),
        ("foo/../bar", False),
        ("foo\\..\\bar", False),
        ("project\x7fname", False),
    ],
)
def test_is_safe_name(project_directory, name, expected_result):
    result = Project.is_safe_name(name)

    assert result is expected_result


def test_is_safe_name_symlink(tmp_path, monkeypatch):
    base = tmp_path / "Pony"
    base.mkdir()

    outside = tmp_path / "NotPony"
    outside.mkdir()


    link = base / "PinkPony"
    try:
        link.symlink_to(outside, target_is_directory=True)
    except OSError:
        pytest.skip("symlinks not supported (need admin or Developer Mode)")

    monkeypatch.chdir(base)
    assert Project.is_safe_name("PinkPony") is False


@pytest.mark.parametrize(
    "folders, files",
    [
        (["src", "src/core"],["src/core/builder.py", "src/main.py", "README.md"]),
        (["Test"],["Test.txt"]),
        ([],["Test.py", "test.txt", "test.sav"]),
        ([],[]),
    ],
)
def test_scan_template(project_directory, folders, files):
    for folder in folders:
        (project_directory / folder).mkdir(
            parents=True,
            exist_ok=True,
        )

    for file in files:
        path = project_directory / file
        path.parent.mkdir(parents=True, exist_ok=True)
        path.touch()

    result = Project.scan_template(project_directory)

    assert set(result["folders"]) == set(folders)
    assert set(result["files"]) == set(files)

def test_get_variables():
    cfg = {"name": "PinkPony"}

    result = Project.get_variables(cfg)

    assert result == {"PROJECT_NAME": "PinkPony"}


def test_create_folders(project_mock, tmp_path):
    folders = [
        "Test",
        "Test/TPest2",
        "Test377",
        "Test377/TestPonyPrest111",
    ]
    project_mock.ctx.instruction = {"folders": folders}

    project_mock.create_folders()

    for folder in folders:
        assert (tmp_path / folder).is_dir()


def test_create_folders_permission_error(project_mock, tmp_path, monkeypatch):
    project_mock.ctx.instruction = {"folders": ["NoAccess"]}

    def fake_mkdir(self, *args, **kwargs):
        raise PermissionError("Access denied")

    monkeypatch.setattr(Path, "mkdir", fake_mkdir)

    with pytest.raises(ProjectError, match="Permission Error") as exc_info:
        project_mock.create_folders()

    assert isinstance(exc_info.value.__cause__, PermissionError)


def test_populate_files(project_mock, tmp_path):
    files = [
        "Test.py",
        "Test.txt",
        "tEst.Json",
        "Test.sav",
    ]
    content = "{{PROJECT_NAME}} Test_content"
    placeholders = {"PROJECT_NAME": "Tester"}

    source = tmp_path / "template"
    source.mkdir()

    destination = tmp_path / "project"
    destination.mkdir()

    for file in files:
        (source / file).write_text(content, encoding="utf-8")

    project_mock.ctx.source = source
    project_mock.ctx.project = destination
    project_mock.ctx.instruction = {"files": files}
    project_mock.ctx.variables = placeholders

    project_mock._populate_files()

    for file in files:
        assert (destination / file).read_text(encoding="utf-8") == "Tester Test_content"


def test_populate_files_bytes(project_mock, tmp_path):
    filename = "Test.sav"
    content = b"\xff\xfe\x80\x00"

    source = tmp_path / "template"
    source.mkdir()

    destination = tmp_path / "project"
    destination.mkdir()

    (source / filename).write_bytes(content)

    project_mock.ctx.source = source
    project_mock.ctx.project = destination
    project_mock.ctx.instruction = {"files": [filename]}
    project_mock.ctx.variables = {}

    project_mock._populate_files()

    assert (destination / filename).read_bytes() == content


def test_create_project_not_safe_name(create_mocks, project_mock, tmp_path):
    config = {"kind": "test", "theme": "test", "edition": "test", "name": "CON.txt"}
    source = tmp_path / "template"

    project_mock.name = "CON.txt"
    create_mocks['safe'].return_value = False

    with pytest.raises(ProjectError, match="Project Name Error"):
        project_mock.create_project(config, source)

    create_mocks["safe"].assert_called_once_with("CON.txt")
    create_mocks["folders"].assert_not_called()
    create_mocks["files"].assert_not_called()
    assert not (tmp_path / "Test").is_dir()


def test_create_project_correct_name(
        create_mocks,
        project_mock,
        project_data,
        tmp_path,
        monkeypatch
):
    monkeypatch.chdir(tmp_path)
    create_mocks["safe"].return_value = True

    project_mock.create_project(*project_data)

    create_mocks['safe'].assert_called_once_with("Test")
    create_mocks['folders'].assert_called_once()
    create_mocks['files'].assert_called_once()

    assert (tmp_path / "Test").is_dir()
    assert project_mock.ctx.project == tmp_path / "Test"
    assert project_mock.ctx.source == project_data[-1]
    assert project_mock.ctx.instruction == {}
    assert project_mock.ctx.variables == {"PROJECT_NAME": "Test"}


def test_create_project_exists(
        create_mocks,
        project_mock,
        project_data,
        tmp_path,
        monkeypatch
):
    monkeypatch.chdir(tmp_path)
    (tmp_path / "Test").mkdir()
    create_mocks['safe'].return_value = True

    with pytest.raises(ProjectError, match="Project already exists:") as error:
        project_mock.create_project(*project_data)

    assert (tmp_path / "Test").is_dir()
    assert isinstance(error.value.__cause__, FileExistsError)

    create_mocks['folders'].assert_not_called()
    create_mocks['files'].assert_not_called()


@pytest.mark.parametrize(
    "side_throw", ["folders", "files"]
)
def test_create_project_rollback_on_interrupt(
        create_mocks,
        project_mock,
        project_data,
        tmp_path,
        monkeypatch,
        side_throw
):
    monkeypatch.chdir(tmp_path)

    create_mocks['safe'].return_value = True
    create_mocks[side_throw].side_effect = KeyboardInterrupt()

    with pytest.raises(KeyboardInterrupt):
        project_mock.create_project(*project_data)

    assert not (tmp_path / "Test").exists()
    create_mocks["folders"].assert_called_once()

    if side_throw == "folders":
        create_mocks["files"].assert_not_called()
    else:
        create_mocks["files"].assert_called_once()


def test_create_project_context_error(
        create_mocks,
        project_mock,
        project_data,
        tmp_path,
        monkeypatch,
        patcher
):
    monkeypatch.chdir(tmp_path)

    create_mocks['safe'].return_value = True

    context_mock = patcher(builder, "Context")
    context_mock.side_effect = KeyboardInterrupt()

    with pytest.raises(KeyboardInterrupt):
        project_mock.create_project(*project_data)

    assert not (tmp_path / "Test").exists()

    create_mocks["folders"].assert_not_called()
    create_mocks["files"].assert_not_called()


def test_build_project_kind_is_banned(builder_mock, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    config = {"kind": "test", "theme": "test", "edition": "test", "name": "Test"}

    builder_mock['disable'].return_value = {"test"}

    with pytest.raises(ProjectError, match="Template 'test' is disconnected"):
        build_project(config)

    builder_mock["disable"].assert_called_once_with()
    builder_mock['scan'].assert_not_called()
    builder_mock['create'].assert_not_called()


def test_build_project_source_is_file(builder_mock, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    config = {"kind": "test", "theme": "test", "edition": "test", "name": "Test"}
    source = tmp_path / config["kind"] / config["theme"] / config["edition"]
    source.parent.mkdir(parents=True)
    source.touch()

    builder_mock['disable'].return_value = {}

    with pytest.raises(ProjectError, match= "Template not found: test/test/test"):
        build_project(config)

    builder_mock["disable"].assert_called_once_with()
    builder_mock['scan'].assert_not_called()
    builder_mock['create'].assert_not_called()


def test_build_project_correct_done(builder_mock, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    config = {"kind": "test", "theme": "test", "edition": "test", "name": "Test"}
    source = tmp_path / config["kind"] / config["theme"] / config["edition"]
    instruction = {
        "folders": ["test/test/test"],
        "files": ["test.py"],
    }
    source.mkdir(parents=True)

    builder_mock['disable'].return_value = {}
    builder_mock["scan"].return_value = instruction

    build_project(config)

    builder_mock["disable"].assert_called_once_with()
    builder_mock["scan"].assert_called_once_with(source)

    instance = builder_mock["create"].call_args.args[0]

    assert isinstance(instance, Project)
    assert instance.name == config["name"]

    builder_mock["create"].assert_called_once_with(
        instance, config, source, **instruction
    )


@pytest.mark.parametrize(
    "part",
    [
        "",
        ".",
        "..",
        "../secret",
        "foo/bar",
        r"foo\bar",
        "/tmp",
        "\x00",
    ],
)
def test_unsafe_source_parts(part):
    assert not Project.is_safe_source_part(part)