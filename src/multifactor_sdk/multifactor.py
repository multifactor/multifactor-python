"""The SDK's one class.

It has every call of the API (``MultifactorBase``, made from the document),
and makes by itself what only the API key's kept half can: a portal's two
halves, and a session's link, keyed code, and start token. An app never
needs the command to do any of it.
"""

from __future__ import annotations

import threading
from dataclasses import dataclass
from typing import Any, Dict, Mapping, Optional

from . import crypto
from ._core import ApiClient, MultifactorError
from ._generated.client import MultifactorBase
from ._generated.resources import AccountsResource, PortalsResource, SessionsResource
from .session import StartedSession

_FILLED_PORTAL = ("n", "api_half", "page_half", "secret_version")
_FILLED_START = ("link", "code", "secret_version", "start_token")


@dataclass(frozen=True)
class OpenedSecret:
    app_id: str
    version: int
    secret: bytes

    def __repr__(self) -> str:
        return f"OpenedSecret(app_id={self.app_id!r}, version={self.version})"


class AppSecrets:
    """The app's secret. Our API hands each key its locked
    copy of every version of the app's secret; the SDK opens a version with
    the key's kept half, which never leaves this process. The secret is kept
    in memory only, for as long as the client lives."""

    def __init__(self, client: ApiClient, accounts: AccountsResource) -> None:
        self._client = client
        self._accounts = accounts
        self._locks: Optional[Dict[str, Any]] = None
        self._opened: Dict[int, bytes] = {}
        self._mutex = threading.Lock()

    def forget(self) -> None:
        """Read the locks again: after the app's secret was replaced."""
        with self._mutex:
            self._locks = None
            self._opened.clear()

    def _read(self, again: bool = False) -> Dict[str, Any]:
        with self._mutex:
            if self._locks is None or again:
                self._locks = dict(self._accounts.secret_locks())
            return self._locks

    def current(self) -> OpenedSecret:
        """The app's current secret."""
        locks = self._read()
        version = int(locks["secret_version"])
        return OpenedSecret(locks["app"], version, self.version(version))

    def version(self, version: int) -> bytes:
        """One version of the app's secret: the one a share's halves came from."""
        if version in self._opened:
            return self._opened[version]
        kept = self._client.api_key.kept
        if kept is None:
            raise ValueError(
                "This call needs the whole API key, with its kept half: the SDK uses that half to open the app's secret, and never sends it."
            )
        locks = self._read()
        entry = next((lock for lock in locks["locks"] if lock["version"] == version), None)
        if entry is None:
            # A version made since the locks were read: read them once more.
            locks = self._read(again=True)
            entry = next((lock for lock in locks["locks"] if lock["version"] == version), None)
        if entry is None:
            raise crypto.PlatformCryptoError(
                "malformed", f"This key holds no lock for version {version} of the app's secret."
            )
        secret = crypto.open_app_secret(locks["app"], locks["key"], kept, entry["lock"])
        self._opened[version] = secret
        return secret


def _secret_replaced(error: Exception) -> bool:
    return isinstance(error, MultifactorError) and error.code == "secret_replaced"


class Portals(PortalsResource):
    def __init__(self, client: ApiClient, secrets: AppSecrets) -> None:
        super().__init__(client)
        self._secrets = secrets

    def create(  # type: ignore[override]
        self, body: Mapping[str, Any], *, idempotency_key: Optional[str] = None
    ) -> Dict[str, Any]:
        """Make a portal: the SDK picks its ``n``, derives its two halves from
        the app's current secret, and sends our API its half (both, for a
        ``phone`` portal). The answer carries ``page_half`` for the
        developer's page to hand the window; a phone portal has none."""
        given = {name: value for name, value in body.items() if name not in _FILLED_PORTAL}
        phone = given.get("form") == "phone"
        for attempt in range(2):
            current = self._secrets.current()
            n = crypto.new_portal_salt()
            halves = crypto.portal_halves(current.secret, n)
            sent: Dict[str, Any] = {
                **given,
                "n": n,
                "api_half": halves.api_half,
                "secret_version": current.version,
            }
            if phone:
                sent["page_half"] = halves.page_half
            try:
                # A new body is a new call: it carries a retry key of its own.
                portal = super().create(sent, idempotency_key=idempotency_key if attempt == 0 else None)  # type: ignore[arg-type]
            except MultifactorError as error:
                if attempt > 0 or not _secret_replaced(error):
                    raise
                self._secrets.forget()
                continue
            return {**portal, "page_half": None if phone else halves.page_half}
        raise AssertionError("unreachable")


class Sessions(SessionsResource):
    def __init__(self, client: ApiClient, secrets: AppSecrets, accounts: AccountsResource) -> None:
        super().__init__(client)
        self._secrets = secrets
        self._accounts = accounts

    def start(  # type: ignore[override]
        self, body: Mapping[str, Any], *, idempotency_key: Optional[str] = None
    ) -> StartedSession:
        """Start a session on a connected account: one visit, by one browser.
        The SDK opens the share with the halves of its own
        version of the app's secret, makes the session's link and key itself
        (our API never sees the key), proves the start with the
        share's keyed code, and sends the start token of the app's current
        secret."""
        given = {name: value for name, value in body.items() if name not in _FILLED_START}
        account = self._accounts.get(given["account"])
        share_secret = self._secrets.version(int(account["secret_version"]))
        halves = crypto.portal_halves(share_secret, account["n"])
        share_key = crypto.open_share_key(halves, account["share_key"])
        code_key = crypto.session_code_key(halves)
        mode = given.get("mode") or "browser"
        for attempt in range(2):
            link = crypto.new_session_link(share_key)
            start_link = {"id": link.id, "verifier": link.verifier, "wrapped": link.wrapped}
            code = crypto.session_code(code_key, account["id"], {"link": start_link, "mode": mode})
            current = self._secrets.current()
            sent = {
                **given,
                "mode": mode,
                "link": start_link,
                "code": code,
                "secret_version": current.version,
                "start_token": crypto.start_token(current.secret, current.app_id),
            }
            try:
                session = super().start(sent, idempotency_key=idempotency_key if attempt == 0 else None)  # type: ignore[arg-type]
            except MultifactorError as error:
                if attempt > 0 or not _secret_replaced(error):
                    raise
                self._secrets.forget()
                continue
            return StartedSession(session, link.key, self)
        raise AssertionError("unreachable")


class Multifactor(MultifactorBase):
    """Every call of the API, by resource, and what the SDK does by itself
    with the key's kept half (portals' halves, starting sessions).

    ``Multifactor()`` reads ``MULTIFACTOR_API_KEY``, and calls
    ``https://api.multifactor.com/v1`` or ``MULTIFACTOR_API_URL``.
    """

    portals: Portals
    sessions: Sessions

    def __init__(
        self,
        api_key: Optional[str] = None,
        *,
        base_url: Optional[str] = None,
        max_retries: int = 2,
        timeout: float = 60.0,
    ) -> None:
        super().__init__(api_key, base_url=base_url, max_retries=max_retries, timeout=timeout)
        self._secrets = AppSecrets(self.client, self.accounts)
        self.portals = Portals(self.client, self._secrets)
        self.sessions = Sessions(self.client, self._secrets, self.accounts)
