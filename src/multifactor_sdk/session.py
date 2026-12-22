"""A started session, and the ways in that it offers.

The cookie a browser tool sets before it opens the address, the one header a
tool that keeps no cookies sends with every request, and the key a tool that
can only open an address and type types on the session's own key page. The
address alone opens nothing: each way needs the key. With Playwright
for Python, ``attach(page)`` does it in one line.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any, Dict, Mapping, Optional
from urllib.parse import urlsplit

if TYPE_CHECKING:
    from ._generated.resources import SessionsResource

SESSION_COOKIE = "__Host-plx-session-sync-key"
"""Parallax's key cookie: ``__Host-``, so ``Secure``, ``Path=/``, and no
``Domain``; ``HttpOnly``; ``SameSite=Lax``."""

SESSION_HEADER = "x-multifactor-session-key"
"""The header a tool that keeps no cookies sends."""

RESTORE_PATH = "/_parallax/plugin/session-sync/restore"
"""Parallax's page that a session's first visit opens on: it puts the
account's stored data in the browser, then moves on to the site."""

RESTORE_TIMEOUT_MS = 150_000
"""How long that page may take: it moves on after two minutes at most."""


class SessionClaimedError(Exception):
    """Someone else opened the session first. The SDK has ended
    it; ``ip`` and ``browser`` are whoever claimed it, as the API reports them."""

    def __init__(self, session_id: str, ip: str, browser: str) -> None:
        self.session_id = session_id
        self.ip = ip
        self.browser = browser
        super().__init__(
            f"Session {session_id} was already claimed by {browser} at {ip}, so the SDK ended it. Start a new session."
        )


class StartedSession(Dict[str, Any]):
    """The session as the API answered it (a dict, like every answer), and
    its key, which is not in the dict, so a log of the session holds no key."""

    def __init__(self, session: Mapping[str, Any], key: str, sessions: "SessionsResource") -> None:
        super().__init__(session)
        self._key = key
        self._sessions = sessions

    @property
    def key(self) -> str:
        """The session's key, 64 hex: the cookie's value, the header's, and
        what a tool types on the session's key page. Our API never saw it."""
        return self._key

    @property
    def address(self) -> str:
        return str(self["address"])

    @property
    def host(self) -> str:
        """The session's own host, from the address our API answered: never a
        fixed domain, since each stage has its own."""
        return urlsplit(self.address).netloc

    @property
    def cookie(self) -> Dict[str, Any]:
        """The cookie a browser tool sets before it opens the address."""
        return {
            "name": SESSION_COOKIE,
            "value": self._key,
            "host": self.host,
            "path": "/",
            "secure": True,
            "http_only": True,
            "same_site": "Lax",
        }

    @property
    def header(self) -> Dict[str, str]:
        """The one header a tool that keeps no cookies sends with every
        request. It opens only a session started with ``mode: "header"``."""
        return {"name": SESSION_HEADER, "value": self._key}

    def end(self) -> Dict[str, Any]:
        """End the session now (``ended_by_app``)."""
        return self._sessions.end(str(self["id"]))  # type: ignore[return-value]

    def refresh(self) -> Dict[str, Any]:
        """The session as the API has it now."""
        return self._sessions.get(str(self["id"]))  # type: ignore[return-value]

    def attach(self, page: Any) -> Any:
        """Set the session's cookie on a Playwright page's browser, and open
        the address. It returns once the site's own page has
        loaded, signed in. Closing that browser ends the session.
        If someone else claimed the session first, the SDK ends
        it and raises SessionClaimedError with their IP address and browser.
        Returns the address's response."""
        self._raise_if_claimed()
        context = page.context
        context.add_cookies(
            [
                {
                    # By address, not domain: a `__Host-` cookie has no Domain.
                    "name": SESSION_COOKIE,
                    "value": self._key,
                    "url": f"https://{self.host}/",
                    "secure": True,
                    "httpOnly": True,
                    "sameSite": "Lax",
                }
            ]
        )
        context.on("close", lambda _context: self._end_quietly())
        response = page.goto(self.address)
        if response is not None and response.status in (401, 403, 409, 410):
            self._raise_if_claimed()
        # The first visit opens on the restore page: wait for the site's own.
        page.wait_for_url(
            lambda url: urlsplit(url).path != RESTORE_PATH,
            wait_until="commit",
            timeout=RESTORE_TIMEOUT_MS,
        )
        page.wait_for_load_state()
        return response

    def _raise_if_claimed(self) -> None:
        now = self.refresh()
        claimed: Optional[Mapping[str, Any]] = now.get("claimed_by")
        if claimed:
            self._end_quietly()
            raise SessionClaimedError(str(self["id"]), str(claimed["ip"]), str(claimed["browser"]))

    def _end_quietly(self) -> None:
        if self.get("status") == "ended":
            return
        try:
            ended = self.end()
            self.update(ended)
        except Exception:  # noqa: BLE001 - the session may have ended already.
            pass

    def __repr__(self) -> str:
        return f"StartedSession({dict.__repr__(self)})"
