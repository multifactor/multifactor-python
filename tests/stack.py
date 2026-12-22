"""The test stack's values (``npm run sdks:test-stack``, sdks/test-stack.mjs).

The stack's address and key must be there in CI, where the job starts the
stack: without them a test fails. A value the stack gives only once another
part has landed (a connected account, the webhook inbox), and a route that
answers ``not_implemented`` because its part has not landed on this branch,
skip the test that needs them and say why, until
``MULTIFACTOR_TEST_NO_SKIPS`` is set: then every test must run.
"""

from __future__ import annotations

import os
from contextlib import contextmanager
from typing import Iterator

import pytest

from multifactor_sdk import MultifactorError

ALWAYS = ("MULTIFACTOR_TEST_API_URL", "MULTIFACTOR_TEST_API_KEY")


def _skip(message: str) -> None:
    if os.environ.get("MULTIFACTOR_TEST_NO_SKIPS"):
        pytest.fail(f"{message}: MULTIFACTOR_TEST_NO_SKIPS is set, so every test runs")
    pytest.skip(message)


def need(*names: str) -> None:
    missing = [name for name in names if not os.environ.get(name)]
    if not missing:
        return
    message = f"needs {', '.join(missing)} from the test stack (npm run sdks:test-stack)"
    if os.environ.get("CI") and any(name in ALWAYS for name in missing):
        pytest.fail(f"{message}: the job starts the stack")
    _skip(message)


@contextmanager
def built(route: str) -> Iterator[None]:
    """A call to a route this branch may not serve yet: `not_implemented` skips."""
    try:
        yield
    except MultifactorError as error:
        if error.code != "not_implemented":
            raise
        _skip(f"{route} answers not_implemented on this branch")


def value(name: str) -> str:
    return os.environ.get(name, "")
