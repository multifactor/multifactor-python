"""``session.attach(page)`` with Playwright for Python,
on the test stack's real session: the cookie lands on the session's host with
its attributes, the address opens, closing the browser ends the session, and
a session someone else claimed ends with their IP address and browser.

The session's address is on Parallax's session domain, which the test stack
plays at MULTIFACTOR_TEST_SESSION_SITE: the browser reaches the session's host
there, never the real one. Each test ends its session however it ends, so none
is left running on the stack's one account."""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager

import pytest
from playwright import sync_api

from multifactor_sdk import Multifactor, SessionClaimedError, StartedSession

from stack import need, value

API_URL = value("MULTIFACTOR_TEST_API_URL")
API_KEY = value("MULTIFACTOR_TEST_API_KEY")
ACCOUNT = value("MULTIFACTOR_TEST_ACCOUNT")
SESSION_SITE = value("MULTIFACTOR_TEST_SESSION_SITE")


@pytest.fixture(autouse=True)
def _stack() -> None:
    need(
        "MULTIFACTOR_TEST_API_URL",
        "MULTIFACTOR_TEST_API_KEY",
        "MULTIFACTOR_TEST_ACCOUNT",
        "MULTIFACTOR_TEST_SESSION_SITE",
    )


@contextmanager
def started() -> Iterator[StartedSession]:
    # The start waits out the API's limit on new sessions a minute (5 per
    # account), as the SDK does by default (Retry-After): the job runs this
    # suite once per Python, back to back, on the stack's one account.
    session = Multifactor(API_KEY, base_url=API_URL, max_retries=2).sessions.start({"account": ACCOUNT})  # type: ignore[arg-type, typeddict-item]
    try:
        yield session
    finally:
        session.end()


def browser_for(playwright: sync_api.Playwright, session: StartedSession) -> sync_api.Browser:
    """Chromium that reaches the session's host at the stack's session site."""
    return playwright.chromium.launch(args=[f"--host-resolver-rules=MAP {session.host} {SESSION_SITE}"])


def test_attach_sets_the_cookie_opens_the_address_and_closing_the_browser_ends_the_session() -> None:
    with started() as session, sync_api.sync_playwright() as playwright:
        browser = browser_for(playwright, session)
        context = browser.new_context(ignore_https_errors=True)
        page = context.new_page()
        session.attach(page)
        # The site's own page, past the restore page the visit opens on.
        assert page.url == session.address.rstrip("/") + "/"
        [cookie] = [c for c in context.cookies(f"https://{session.host}/") if c["name"] == "__Host-plx-session-sync-key"]
        assert cookie["value"] == session.key
        assert cookie["domain"] == session.host.split(":")[0]
        assert cookie["path"] == "/"
        assert cookie["secure"] is True
        assert cookie["httpOnly"] is True
        assert cookie["sameSite"] == "Lax"
        browser.close()
        assert session.refresh()["status"] == "ended"


def test_a_session_someone_else_claimed_ends_with_their_ip_address_and_browser() -> None:
    with started() as session, sync_api.sync_playwright() as playwright:
        browser = browser_for(playwright, session)
        first = browser.new_context(ignore_https_errors=True).new_page()
        session.attach(first)
        second = browser.new_context(ignore_https_errors=True).new_page()
        with pytest.raises(SessionClaimedError) as claimed:
            session.attach(second)
        assert claimed.value.ip
        assert claimed.value.browser
        assert claimed.value.ip in str(claimed.value)
        browser.close()
        assert session.refresh()["status"] == "ended"
