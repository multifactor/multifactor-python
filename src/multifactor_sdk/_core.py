"""How every call reaches the API.

JSON over ``https://api.multifactor.com/v1`` (or ``MULTIFACTOR_API_URL``), the
key's sent half as a bearer token and never the kept half, a retry key on
every call that makes something, long lists a page at a time, and one error
shape.
"""

from __future__ import annotations

import json
import os
import random
import re
import time
import uuid
from dataclasses import dataclass
from email.utils import parsedate_to_datetime
from typing import Any, Callable, Dict, Generic, Iterator, List, Mapping, Optional, TypeVar
from urllib.parse import quote

import httpx

from ._generated.version import VERSION

DEFAULT_API_URL = "https://api.multifactor.com/v1"
"""The API's address. Each call's path carries its version, ``/v1/...``."""

ERRORS_PAGE = "https://multifactor.com/docs/api/errors"

_KEY_ID = "[a-z2-7]{12}"
_HALF = "[A-Za-z0-9_-]{43}"
_WHOLE_KEY = re.compile(rf"^mf_({_KEY_ID})\.({_HALF})\.({_HALF})$")
_SENT_PART = re.compile(rf"^mf_({_KEY_ID})\.({_HALF})$")

T = TypeVar("T")


class MultifactorError(Exception):
    """An answer from the API that is not a success.

    It carries the API's code, its sentence, and the code's entry on the
    errors page; ``402`` and ``429`` add which limit, the count now, what is
    allowed, and when it starts again; ``429`` also gives Retry-After.
    """

    def __init__(self, status: int, body: Dict[str, Any], retry_after: Optional[float] = None) -> None:
        self.status = status
        self.code: str = body["code"]
        self.docs_url: str = body["docs_url"]
        self.limit: Optional[str] = body.get("limit")
        self.used: Optional[int] = body.get("used")
        self.allowed: Optional[int] = body.get("allowed")
        self.resets_at: Optional[str] = body.get("resets_at")
        self.retry_after = retry_after
        self.body = body
        super().__init__(f"{body['message']} ({self.code}: {self.docs_url})")

    @property
    def message(self) -> str:
        """The API's sentence."""
        return str(self.body["message"])


class MultifactorConnectionError(Exception):
    """The API could not be reached, or did not answer in time."""


class InvalidApiKeyError(ValueError):
    """What was given is not a Multifactor API key. The message never repeats it."""


@dataclass(frozen=True)
class ApiKey:
    """An API key: ``mf_<id>.<sent half>.<kept half>``.

    Every call sends ``mf_<id>.<sent half>`` and nothing more: the kept half
    never leaves the developer's server, and a whole key is never sent.
    """

    id: str
    """The key's short id, safe to show."""
    sent: str
    """What every call sends: ``mf_<id>.<sent half>``."""
    kept: Optional[str]
    """The half that is never sent, which opens the app's secret. None when
    the SDK was given only the sent part."""

    def __repr__(self) -> str:
        return f"ApiKey(id={self.id!r})"


def parse_api_key(value: str) -> ApiKey:
    """Read a key as given."""
    key = value.strip()
    whole = _WHOLE_KEY.match(key)
    if whole:
        key_id, sent, kept = whole.groups()
        return ApiKey(key_id, f"mf_{key_id}.{sent}", kept)
    part = _SENT_PART.match(key)
    if part:
        key_id, sent = part.groups()
        return ApiKey(key_id, f"mf_{key_id}.{sent}", None)
    raise InvalidApiKeyError(
        "That is not a Multifactor API key. A key starts with mf_; copy it again from the console's API keys page."
    )


def api_origin(address: str) -> str:
    """The address calls are made under: the given one without a trailing
    ``/`` or ``/v1``, since each call's path starts with its version."""
    address = address.rstrip("/")
    return address[: -len("/v1")] if address.endswith("/v1") else address


def _env(name: str) -> Optional[str]:
    value = os.environ.get(name)
    return value if value else None


def _segment(value: str) -> str:
    """One path parameter, encoded."""
    return quote(str(value), safe="")


def error_from_response(status: int, text: str, retry_after_header: Optional[str]) -> MultifactorError:
    """Reads an error answer. One that is not the API's shape (a proxy's page,
    say) still becomes a MultifactorError, with the code ``http_<status>``, or
    ``rate_limited`` for a ``429``: one IP address that calls too often is
    refused before the API, which can then add no code."""
    retry_after = _parse_retry_after(retry_after_header)
    try:
        parsed = json.loads(text)
    except ValueError:
        parsed = None
    inner = parsed.get("error") if isinstance(parsed, dict) else None
    if isinstance(inner, dict) and isinstance(inner.get("code"), str) and isinstance(inner.get("message"), str):
        body = dict(inner)
        if not isinstance(body.get("docs_url"), str):
            body["docs_url"] = f"{ERRORS_PAGE}#{body['code']}"
        return MultifactorError(status, body, retry_after)
    limited = status == 429
    return MultifactorError(
        status,
        {
            "code": "rate_limited" if limited else f"http_{status}",
            "message": f"The API answered {status} without an error of its own.",
            "docs_url": f"{ERRORS_PAGE}#rate_limited" if limited else ERRORS_PAGE,
        },
        retry_after,
    )


def _parse_retry_after(value: Optional[str]) -> Optional[float]:
    if value is None:
        return None
    try:
        seconds = float(value)
        return seconds if seconds >= 0 else None
    except ValueError:
        pass
    try:
        return max(0.0, parsedate_to_datetime(value).timestamp() - time.time())
    except (TypeError, ValueError):
        return None


def _backoff(attempt: int) -> float:
    base = min(8.0, 0.5 * 2**attempt)
    return base / 2 + random.random() * (base / 2)


class Page(Generic[T]):
    """One page of a list call: ``data`` and ``next_cursor``.

    Iterating a page gives every item of the list, page by page.
    """

    def __init__(self, body: Mapping[str, Any], fetch_page: Callable[[str], "Page[T]"]) -> None:
        self.data: List[T] = list(body.get("data") or [])
        self.next_cursor: Optional[str] = body.get("next_cursor")
        self._fetch_page = fetch_page

    def has_next_page(self) -> bool:
        return bool(self.next_cursor)

    def next_page(self) -> "Page[T]":
        """The next page; raises when there is none."""
        if not self.has_next_page():
            raise IndexError("This is the last page.")
        return self._fetch_page(self.next_cursor)  # type: ignore[arg-type]

    def pages(self) -> Iterator["Page[T]"]:
        """This page and every one after it."""
        page: Page[T] = self
        while True:
            yield page
            if not page.has_next_page():
                return
            page = page.next_page()

    def __iter__(self) -> Iterator[T]:
        for page in self.pages():
            yield from page.data

    def __repr__(self) -> str:
        return f"Page(data={self.data!r}, next_cursor={self.next_cursor!r})"


class ApiClient:
    """Sends the calls. ``Multifactor`` makes one; a developer rarely needs it."""

    def __init__(
        self,
        api_key: Optional[str] = None,
        *,
        base_url: Optional[str] = None,
        max_retries: int = 2,
        timeout: float = 60.0,
        http_client: Optional[httpx.Client] = None,
    ) -> None:
        key = api_key if api_key is not None else _env("MULTIFACTOR_API_KEY")
        if key is None:
            raise InvalidApiKeyError("No API key: pass api_key, or set MULTIFACTOR_API_KEY.")
        self._key = parse_api_key(key)
        self.base_url = api_origin(base_url or _env("MULTIFACTOR_API_URL") or DEFAULT_API_URL)
        self.max_retries = max_retries
        self._http = http_client or httpx.Client(timeout=timeout)
        self._owns_http = http_client is None

    @property
    def api_key(self) -> ApiKey:
        """The key as this client holds it: its id, the sent part, and the kept half."""
        return self._key

    def close(self) -> None:
        if self._owns_http:
            self._http.close()

    def request(
        self,
        method: str,
        path: str,
        *,
        query: Optional[Mapping[str, Any]] = None,
        body: Any = None,
        idempotent: bool = False,
        idempotency_key: Optional[str] = None,
    ) -> Any:
        """One call. A call that makes something carries a retry key, made
        here when none is given, and kept across this call's own retries."""
        key = (idempotency_key or str(uuid.uuid4())) if idempotent else None
        headers = {
            "accept": "application/json",
            "authorization": f"Bearer {self._key.sent}",
            "user-agent": f"multifactor-sdk-python/{VERSION}",
        }
        content: Optional[bytes] = None
        if body is not None:
            headers["content-type"] = "application/json"
            content = json.dumps(body, separators=(",", ":")).encode()
        if key is not None:
            headers["idempotency-key"] = key
        params = [
            (name, _query_value(item))
            for name, value in (query or {}).items()
            if value is not None
            for item in (value if isinstance(value, (list, tuple)) else [value])
        ]
        # Safe to send again: a read, a removal, or a call with a retry key.
        safe = method in ("GET", "DELETE") or key is not None
        url = f"{self.base_url}{path}"
        attempt = 0
        while True:
            try:
                response = self._http.request(method, url, params=params, headers=headers, content=content)
            except httpx.TransportError as error:
                if safe and attempt < self.max_retries:
                    time.sleep(_backoff(attempt))
                    attempt += 1
                    continue
                raise MultifactorConnectionError(f"Could not reach the Multifactor API at {self.base_url}.") from error
            if response.is_success:
                if response.status_code == 204 or not response.content:
                    return None
                return response.json()
            error = error_from_response(response.status_code, response.text, response.headers.get("retry-after"))
            wait = self._retry_wait(error, safe, attempt)
            if wait is None:
                raise error
            time.sleep(wait)
            attempt += 1

    def list(self, method: str, path: str, *, query: Optional[Mapping[str, Any]] = None) -> Page[Any]:
        """The first page of a list call, and the way to its next."""

        def fetch(cursor: Optional[str]) -> Page[Any]:
            asked = dict(query or {})
            if cursor is not None:
                asked["cursor"] = cursor
            return Page(self.request(method, path, query=asked), fetch)

        return fetch(None)

    def _retry_wait(self, error: MultifactorError, safe: bool, attempt: int) -> Optional[float]:
        if attempt >= self.max_retries:
            return None
        if error.status == 429:
            # A refused call changed nothing, so it is always safe to send
            # again, when the wait is short enough to be worth it.
            seconds = error.retry_after if error.retry_after is not None else _backoff(attempt)
            return seconds if seconds <= 60 else None
        if safe and error.status in (502, 503, 504):
            return _backoff(attempt)
        return None


def _query_value(value: Any) -> str:
    if value is True:
        return "true"
    if value is False:
        return "false"
    return str(value)
