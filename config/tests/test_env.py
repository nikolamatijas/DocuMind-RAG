import pytest
from django.core.exceptions import ImproperlyConfigured

from config.env import get_env_variable


def test_returns_value(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("SOME_SETTING", "value")

    assert get_env_variable("SOME_SETTING") == "value"


def test_missing_variable_names_itself(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("SOME_SETTING", raising=False)

    with pytest.raises(ImproperlyConfigured, match="SOME_SETTING"):
        get_env_variable("SOME_SETTING")


def test_empty_variable_is_missing(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("SOME_SETTING", "")

    with pytest.raises(ImproperlyConfigured, match="SOME_SETTING"):
        get_env_variable("SOME_SETTING")
