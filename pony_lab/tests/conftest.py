import pytest
from functools import wraps
from unittest.mock import Mock, MagicMock, create_autospec


_DEFAULT = object()  #! NOTE: отличает пропущенный return_value от явного None


def magic_patcher(func):
    #! NOTE: wraps из functools переносит метаданные оригинальной функции на обёртку: имя, документацию, аннотации и ссылку __wrapped__.
    @wraps(func)
    def wrapper(*args, **kwargs):
        orig_patcher = kwargs['patcher']  #! NOTE: Ссылка на функцию

        @wraps(orig_patcher)
        def magic_patch(*patch_args, **patch_kwargs):
            patch_kwargs.setdefault("mock_type", MagicMock)  #! NOTE: Устанавливаем дефолтное значение флагу
            return orig_patcher(*patch_args, **patch_kwargs)

        kwargs['patcher'] = magic_patch
        return func(*args, **kwargs)
    return wrapper


@pytest.fixture
def patcher(monkeypatch, tmp_path):
    def patch(
        target,
        name,
        *,
        is_path=False,
        temp_name="test.toml",
        return_value=_DEFAULT,
        value=_DEFAULT,
        mock_type=Mock,
        autospec=False
    ):
        if is_path:
            value = tmp_path / temp_name
        elif value is _DEFAULT:
            rv = mock_type() if return_value is _DEFAULT else return_value
            if autospec:
                value = create_autospec(getattr(target, name), return_value=rv)
            else:
                value = mock_type(return_value=rv)

        monkeypatch.setattr(target, name, value)
        return value

    return patch

@pytest.fixture
def get_case(patcher):
    def apply(case):
        return {
            name: patcher(module, name, **options)
            for module, targets in case.items()
            for name, options in targets.items()
        }
    return apply