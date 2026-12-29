"""The key is found, checked and removed, and is never put anywhere unsafe."""

from __future__ import annotations

import json
from typing import Any

import keyring
import pytest
from keyring.backend import KeyringBackend
from keyring.errors import KeyringLocked

from claimbench.cli.start import show_key
from claimbench.keys import KeyProblem, check_key, keychain, saved_key

SECRET = "sk-or-test-secret"


class Store(KeyringBackend):
    """A keychain in memory."""

    priority = 1

    def __init__(self) -> None:
        super().__init__()
        self.kept: dict[tuple[str, str], str] = {}

    def get_password(self, service: str, username: str) -> str | None:
        return self.kept.get((service, username))

    def set_password(self, service: str, username: str, password: str) -> None:
        self.kept[service, username] = password

    def delete_password(self, service: str, username: str) -> None:
        del self.kept[service, username]


class SafeStore(Store):
    """Looks like the macOS keychain."""


SafeStore.__module__ = "keyring.backends.macOS"


class Chain(KeyringBackend):
    priority = 10

    def __init__(self, *backends: KeyringBackend) -> None:
        super().__init__()
        self.backends = backends

    def get_password(self, service: str, username: str) -> str | None:
        raise AssertionError("the chain itself is never used")

    def set_password(self, service: str, username: str, password: str) -> None:
        raise AssertionError("the chain itself is never used")


@pytest.fixture
def use(monkeypatch: pytest.MonkeyPatch) -> Any:
    for name in ("CLAIMBENCH_API_KEY", "OPENROUTER_API_KEY"):
        monkeypatch.delenv(name, raising=False)

    def choose(backend: KeyringBackend) -> KeyringBackend:
        monkeypatch.setattr(keyring, "get_keyring", lambda: backend)
        return backend

    return choose


def test_the_environment_comes_first_then_the_keychain(
    use: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    use(SafeStore())
    assert saved_key() is None
    store = keychain()
    assert store and store.name == "the macOS Keychain"
    store.save(SECRET)
    assert saved_key() == (SECRET, "the macOS Keychain")
    monkeypatch.setenv("OPENROUTER_API_KEY", " from-ci \n")
    assert saved_key() == ("from-ci", "the environment variable OPENROUTER_API_KEY")


def test_an_unsafe_store_is_never_used(use: Any) -> None:
    unsafe = use(Store())
    unsafe.kept["claimbench", "openrouter"] = SECRET
    assert keychain() is None and saved_key() is None
    # In a chain, only the safe one is used, even when the unsafe one comes first.
    safe = SafeStore()
    use(Chain(unsafe, safe))
    store = keychain()
    assert store
    store.save("new")
    assert safe.kept and unsafe.kept["claimbench", "openrouter"] == SECRET


def test_a_locked_keychain_is_like_no_key(use: Any) -> None:
    class Locked(SafeStore):
        def get_password(self, service: str, username: str) -> str | None:
            raise KeyringLocked

    Locked.__module__ = SafeStore.__module__
    use(Locked())
    assert saved_key() is None


def test_show_and_remove_never_print_the_key(use: Any) -> None:
    use(SafeStore())
    said: list[str] = []
    show_key("status", said.append)
    show_key("remove", said.append)
    assert said == ["No key is set. Run: claimbench start", "There is no saved key."]
    store = keychain()
    assert store
    store.save(SECRET)
    show_key("status", said.append)
    show_key("remove", said.append)
    assert said[2:] == [
        "A key is set in the macOS Keychain.",
        "Removed the key from the macOS Keychain.",
    ]
    assert saved_key() is None


def test_checking_a_key() -> None:
    def answer(status: int, **data: Any) -> Any:
        def get(url: str, key: str) -> tuple[int, bytes]:
            assert (url, key) == ("https://openrouter.ai/api/v1/key", SECRET)
            return status, json.dumps({"data": data}).encode()

        return get

    assert check_key(SECRET, answer(200, limit_remaining=None)).left_usd is None
    assert check_key(SECRET, answer(200, limit_remaining=2.5)).left_usd == 2.5
    for status, data, why in (
        (401, {}, "does not accept"),
        (500, {}, "HTTP 500"),
        (200, {"limit_remaining": 0}, "spending limit"),
    ):
        with pytest.raises(KeyProblem, match=why) as problem:
            check_key(SECRET, answer(status, **data))
        assert SECRET not in str(problem.value)
