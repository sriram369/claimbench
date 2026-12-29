"""Where the API key comes from. It is never written to a file, printed or logged.

Order: the environment (for CI and scripts), then the system keychain, then a hidden prompt.
"""

from __future__ import annotations

import json
import os
import urllib.error
import urllib.request
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from claimbench.adapters.llm import DEFAULT_BASE_URL

VARIABLES = ("CLAIMBENCH_API_KEY", "OPENROUTER_API_KEY")
SERVICE, ACCOUNT = "claimbench", "openrouter"
# Stores that the system itself encrypts. Others, such as keyrings.alt, may use a plain text file.
_SAFE = {
    "keyring.backends.macOS": "the macOS Keychain",
    "keyring.backends.Windows": "the Windows Credential Locker",
    "keyring.backends.SecretService": "the system keyring (Secret Service)",
    "keyring.backends.libsecret": "the system keyring (libsecret)",
    "keyring.backends.kwallet": "KDE Wallet",
}


class KeyProblem(RuntimeError):
    """The key is missing or does not work. The message never contains the key."""


@dataclass(frozen=True)
class Keychain:
    name: str
    _store: Any

    def read(self) -> str | None:
        found = self._store.get_password(SERVICE, ACCOUNT)
        return str(found) if found else None

    def save(self, key: str) -> None:
        self._store.set_password(SERVICE, ACCOUNT, key)

    def remove(self) -> bool:
        if self.read() is None:
            return False
        self._store.delete_password(SERVICE, ACCOUNT)
        return True


def keychain() -> Keychain | None:
    """The system's own keychain, or None if there is no safe one."""

    import keyring

    active = keyring.get_keyring()
    # A "chainer" tries several stores in turn. Look inside, so that an unsafe one is never used.
    for store in getattr(active, "backends", None) or [active]:
        name = _SAFE.get(type(store).__module__)
        if name:
            return Keychain(name, store)
    return None


def saved_key() -> tuple[str, str] | None:
    """A key that is already set up, and where it was found."""

    for variable in VARIABLES:
        if key := os.environ.get(variable, "").strip():
            return key, f"the environment variable {variable}"
    from keyring.errors import KeyringError

    try:
        store = keychain()
        found = store.read() if store else None
    except KeyringError:
        return None  # For example a locked keychain. The prompt still works.
    return (found, store.name) if store and found else None


@dataclass(frozen=True)
class KeyStatus:
    left_usd: float | None
    """What this key may still spend, or None if the key itself has no limit."""


def check_key(key: str, get: Callable[[str, str], tuple[int, bytes]] | None = None) -> KeyStatus:
    """Ask OpenRouter about the key. This calls no model."""

    status, body = (get or _get)(f"{DEFAULT_BASE_URL}/key", key)
    if status == 401:
        raise KeyProblem("OpenRouter does not accept this key")
    if status != 200:
        raise KeyProblem(f"OpenRouter could not check the key (HTTP {status}). Try again later")
    data = json.loads(body)["data"]
    left = data.get("limit_remaining")
    if left is not None and float(left) <= 0:
        raise KeyProblem("this key has reached its own spending limit on OpenRouter")
    return KeyStatus(None if left is None else float(left))


def _get(url: str, key: str) -> tuple[int, bytes]:
    request = urllib.request.Request(url, headers={"Authorization": f"Bearer {key}"})
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            return response.status, response.read()
    except urllib.error.HTTPError as error:
        return error.code, b""
    except OSError as error:
        raise KeyProblem(f"cannot reach OpenRouter: {error}") from None
