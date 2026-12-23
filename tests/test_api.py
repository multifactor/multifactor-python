"""The SDK against the real API, on the stack that
``sdks/test-stack.mjs`` boots: ``MULTIFACTOR_TEST_API_URL`` and
``MULTIFACTOR_TEST_API_KEY``. No mocks: every request reaches the real API
Worker and a real Postgres. httpx's own event hook records what each request
carried, so the test can say no call ever sent the key's kept half.
"""

from __future__ import annotations

import json
import os
import time
import urllib.request
import uuid
from typing import Any, Dict, List

import httpx
import pytest

from multifactor_sdk import (
    CALLS,
    Multifactor,
    MultifactorBase,
    MultifactorError,
    parse_api_key,
    verify_webhook,
)
from multifactor_sdk.crypto import new_portal_salt

from stack import built, need, value

API_URL = value("MULTIFACTOR_TEST_API_URL")
API_KEY = value("MULTIFACTOR_TEST_API_KEY")


@pytest.fixture(autouse=True)
def _stack() -> None:
    need("MULTIFACTOR_TEST_API_URL", "MULTIFACTOR_TEST_API_KEY")

ERRORS_PAGE = "https://multifactor.com/docs/api/errors"

# A well-formed id for each path parameter, as TypeScript's test uses.
EXAMPLE_IDS = {
    "service_id": "svc_00000000000000000000000000000000",
    "portal_id": "prt_000000000000",
    "account_id": "acc_000000000000",
    "session_id": "ses_000000000000",
    "endpoint_id": "we_000000000000",
    "event_id": "evt_000000000000",
    "delivery_id": "wd_000000000000",
}

# The two phone calls are tested against their real routes with the window.
PHONE_CALLS = {"portals.confirm"}


class Recorded:
    """Every request the SDK made, as it left: its method, path and headers."""

    def __init__(self) -> None:
        self.requests: List[httpx.Request] = []

    def client(self, api_key: str, base: type = Multifactor, max_retries: int = 0) -> Any:
        sdk = base(api_key, base_url=API_URL, max_retries=max_retries)
        sdk.client._http = httpx.Client(timeout=60, event_hooks={"request": [self.requests.append]})
        return sdk


def test_every_call_reaches_its_route_and_every_refusal_has_the_one_error_shape() -> None:
    recorded = Recorded()
    sdk = recorded.client(API_KEY, MultifactorBase)  # type: ignore[arg-type]
    reached: List[str] = []
    for entry in CALLS:
        target: Any = sdk
        for attribute in entry["attributes"][:-1]:
            target = getattr(target, attribute)
        method = getattr(target, entry["attributes"][-1])
        args: List[Any] = [EXAMPLE_IDS[name] for name in entry["path_params"]]
        if entry["input"] in ("body", "both"):
            args.append({})
        try:
            method(*args)
        except MultifactorError as error:
            assert error.message != "There is no such call.", entry["operation_id"]
            assert error.code.replace("_", "").isalpha(), entry["operation_id"]
            assert error.docs_url == f"{ERRORS_PAGE}#{error.code}", entry["operation_id"]
        reached.append(entry["operation_id"])
    assert reached == [entry["operation_id"] for entry in CALLS]
    # Every call's request reached its own route.
    routes = {(request.method, request.url.path) for request in recorded.requests}
    for entry in CALLS:
        path = entry["route"]
        for name in entry["path_params"]:
            path = path.replace("{" + name + "}", EXAMPLE_IDS[name])
        assert (entry["http_method"], path) in routes, entry["operation_id"]
    assert_only_the_sent_part(recorded, API_KEY)  # type: ignore[arg-type]


def assert_only_the_sent_part(recorded: Recorded, key: str) -> None:
    """No request carried the key's kept half: each sent `mf_<id>.<sent half>`."""
    parsed = parse_api_key(key)
    assert recorded.requests
    for request in recorded.requests:
        assert request.headers["authorization"] == f"Bearer {parsed.sent}"
        assert parsed.kept not in str(request.url)
        assert parsed.kept not in request.content.decode("utf-8", "replace")
        for value in request.headers.values():
            assert parsed.kept not in value


def test_a_list_comes_a_page_at_a_time_and_iterating_reads_every_page() -> None:
    recorded = Recorded()
    sdk = recorded.client(API_KEY)  # type: ignore[arg-type]
    # The stack's own catalog of services, which every page of one list reads.
    whole = [service["id"] for service in sdk.services.list(limit=100).data]
    assert len(whole) >= 2, "the stack lists at least two services: two pages of one"
    first = sdk.services.list(limit=1)
    assert len(first.data) == 1
    assert first.has_next_page()
    ids = [service["id"] for service in sdk.services.list(limit=1)]
    assert ids[: len(whole)] == whole
    assert len(ids) == len(set(ids))
    assert any(request.url.params.get("cursor") for request in recorded.requests)
    assert_only_the_sent_part(recorded, API_KEY)  # type: ignore[arg-type]


def test_a_call_that_makes_something_carries_a_retry_key_and_the_same_key_gives_the_same_answer() -> None:
    recorded = Recorded()
    sdk = recorded.client(API_KEY)  # type: ignore[arg-type]
    retry_key = str(uuid.uuid4())
    url = f"https://retry-{uuid.uuid4().hex[:8]}.example.com/hooks"
    with built("POST /v1/webhook_endpoints"):
        first = sdk.webhook_endpoints.create({"url": url}, idempotency_key=retry_key)
    again = sdk.webhook_endpoints.create({"url": url}, idempotency_key=retry_key)
    other = sdk.webhook_endpoints.create({"url": url})
    try:
        assert again["id"] == first["id"]
        assert other["id"] != first["id"]
        creates = [request for request in recorded.requests if request.method == "POST"]
        assert [request.headers["idempotency-key"] for request in creates[:2]] == [retry_key, retry_key]
        assert creates[2].headers["idempotency-key"] not in ("", retry_key)
    finally:
        for endpoint in {first["id"], other["id"]}:
            sdk.webhook_endpoints.delete(endpoint)


def test_an_unknown_id_is_a_multifactor_error_with_the_apis_code_sentence_and_docs_link() -> None:
    sdk = Multifactor(API_KEY, base_url=API_URL, max_retries=0)
    with pytest.raises(MultifactorError) as refused:
        sdk.services.get(EXAMPLE_IDS["service_id"])
    assert refused.value.status == 404
    assert refused.value.code == "not_found"
    assert refused.value.docs_url == f"{ERRORS_PAGE}#not_found"
    assert f"(not_found: {ERRORS_PAGE}#not_found)" in str(refused.value)


def test_a_key_our_api_never_made_is_refused_as_unauthorized() -> None:
    import base64
    import secrets as random

    def half() -> str:
        return base64.urlsafe_b64encode(random.token_bytes(32)).decode().rstrip("=")

    key_id = "".join(random.choice("abcdefghijklmnopqrstuvwxyz234567") for _ in range(12))
    sdk = Multifactor(f"mf_{key_id}.{half()}.{half()}", base_url=API_URL, max_retries=0)
    with pytest.raises(MultifactorError) as refused:
        sdk.services.list()
    assert (refused.value.status, refused.value.code) == (401, "unauthorized")


def test_a_call_that_cloudflare_refuses_for_its_ip_address_is_rate_limited_too() -> None:
    need("MULTIFACTOR_TEST_LIMITED_URL")
    sdk = Multifactor(API_KEY, base_url=value("MULTIFACTOR_TEST_LIMITED_URL"), max_retries=0)
    with pytest.raises(MultifactorError) as refused:
        sdk.services.list()
    assert (refused.value.status, refused.value.code) == (429, "rate_limited")
    assert refused.value.docs_url == f"{ERRORS_PAGE}#rate_limited"
    assert refused.value.retry_after == 60


def test_a_portal_is_made_with_its_halves_by_the_sdk_alone() -> None:
    recorded = Recorded()
    sdk = recorded.client(API_KEY)  # type: ignore[arg-type]
    with built("POST /v1/portals"):
        portal = sdk.portals.create({"purpose": "connect", "access": "read_only"})
    assert portal["id"].startswith("prt_")
    assert len(portal["page_half"]) == len(new_portal_salt())
    sent = json.loads(next(r for r in recorded.requests if r.url.path == "/v1/portals").content)
    assert set(sent) >= {"n", "api_half", "secret_version"}
    # The page's half never goes to our API for a portal opened in a page.
    assert "page_half" not in sent
    sdk.portals.cancel(portal["id"])
    assert_only_the_sent_part(recorded, API_KEY)  # type: ignore[arg-type]


ACCOUNT = value("MULTIFACTOR_TEST_ACCOUNT")


def test_a_session_starts_from_the_sdk_alone_with_its_address_key_cookie_and_header() -> None:
    need("MULTIFACTOR_TEST_ACCOUNT")
    recorded = Recorded()
    # The start waits out the API's limit on new sessions a minute (5 per
    # account), as the SDK does by default (Retry-After): the job runs this
    # suite once per Python, back to back, on the stack's one account.
    sdk = recorded.client(API_KEY, max_retries=2)  # type: ignore[arg-type]
    with built("POST /v1/sessions"):
        session = sdk.sessions.start({"account": ACCOUNT})
    try:
        assert session["id"].startswith("ses_")
        assert len(session.key) == 64
        assert session.cookie["name"] == "__Host-plx-session-sync-key"
        assert session.cookie["value"] == session.key
        assert session.cookie["host"] == httpx.URL(session.address).host
        assert session.header == {"name": "x-multifactor-session-key", "value": session.key}
        # Our API never saw the session's key.
        for request in recorded.requests:
            assert session.key not in request.content.decode("utf-8", "replace")
        assert "key" not in json.loads(json.dumps(session))
    finally:
        assert session.end()["status"] == "ended"
    assert_only_the_sent_part(recorded, API_KEY)  # type: ignore[arg-type]


INBOX = value("MULTIFACTOR_TEST_WEBHOOK_INBOX")
HOOK_URL = value("MULTIFACTOR_TEST_WEBHOOK_URL")


def test_a_webhook_from_the_real_sender_is_accepted_and_refused_once_more_than_five_minutes_old() -> None:
    need("MULTIFACTOR_TEST_WEBHOOK_URL", "MULTIFACTOR_TEST_WEBHOOK_INBOX")
    sdk = Multifactor(API_KEY, base_url=API_URL, max_retries=0)
    with built("POST /v1/webhook_endpoints"):
        endpoint = sdk.webhook_endpoints.create({"url": HOOK_URL, "events": "all"})  # type: ignore[typeddict-item]
    try:
        delivery = sdk.webhook_endpoints.test(endpoint["id"])
        received: Dict[str, Any] = {}
        for _ in range(60):
            with urllib.request.urlopen(INBOX) as answer:  # noqa: S310 - the local stack's inbox.
                for item in json.load(answer):
                    if delivery["event"] in item["body"]:
                        received = item
            if received:
                break
            time.sleep(1)
        assert received, "the stack's sender delivered nothing"
        headers = received["headers"]
        timestamp = int(next(v for k, v in headers.items() if k.lower() == "webhook-timestamp"))
        event = verify_webhook(received["body"], headers, endpoint["secret"], now=timestamp + 1)
        assert event["id"] == delivery["event"]
        with pytest.raises(Exception) as old:
            verify_webhook(received["body"], headers, endpoint["secret"], now=timestamp + 301)
        assert getattr(old.value, "code", None) == "too_old"
    finally:
        sdk.webhook_endpoints.delete(endpoint["id"])
