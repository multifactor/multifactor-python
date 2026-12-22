"""Every case of the shared file, read from that file (never copied),
through the SDK's own cryptography."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Callable, Dict, List

import pytest

from multifactor_sdk import crypto
from multifactor_sdk.crypto import Halves, PlatformCryptoError

CASES_FILE = Path(__file__).resolve().parents[3] / "packages" / "shared" / "lib" / "crypto" / "platform" / "cases.json"
CASES: Dict[str, List[Dict[str, Any]]] = json.loads(CASES_FILE.read_text(encoding="utf-8"))["cases"]

b64u = crypto.to_base64url
raw = crypto.from_base64url


def outcome(run: Callable[[], Any]) -> Dict[str, Any]:
    """A step's result, or the code of its refusal."""
    try:
        return {"result": run()}
    except PlatformCryptoError as error:
        return {"error": error.code}


def expected(case: Dict[str, Any]) -> Dict[str, Any]:
    return {"result": case.get("result")} if "error" not in case else {"error": case["error"]}


def check_api_key(case: Dict[str, Any], index: int) -> None:
    i, steps = case["input"], case["steps"]
    key = crypto.format_api_key(i["key_id"], i["sent_half"], i["kept_half"])
    assert key == steps["key"]
    assert len(key) == steps["length"]
    assert crypto.sent_part(key) == steps["sent_part"]
    assert crypto.authorization_header(key) == steps["authorization"]
    assert i["kept_half"] not in crypto.authorization_header(key)
    parsed = crypto.parse_whole_key(key)
    assert (parsed.key_id, parsed.sent, parsed.kept) == (i["key_id"], i["sent_half"], i["kept_half"])
    assert crypto.fingerprint(i["sent_half"]) == case["result"]["sent_half_fingerprint"]


def check_authorization(case: Dict[str, Any], index: int) -> None:
    credential = crypto.read_credential(case["input"]["header"])
    if credential is None:
        got: Dict[str, Any] = {"error": "unauthorized"}
    elif credential["kind"] == "whole":
        got = {"error": "key_sent_whole", "result": {"key_id": credential["key_id"]}}
    else:
        got = {"result": {"key_id": credential["key_id"], "sent_half": credential["sent"]}}
    want: Dict[str, Any] = {"result": case["result"]} if "error" not in case else {"error": case["error"]}
    if "error" in case and "result" in case:
        want["result"] = case["result"]
    assert got == want


def check_app_secret(case: Dict[str, Any], index: int) -> None:
    i = case["input"]
    if index == 0:
        locked = crypto.lock_app_secret(i["app_id"], i["key_id"], i["kept_half"], raw(i["secret"]), raw(i["iv"]))
        assert locked == case["result"]["lock"]
        assert b64u(crypto.app_secret_lock_key(i["kept_half"], i["key_id"])) == case["steps"]["lock_key"]
        assert crypto.app_secret_ad(i["app_id"], i["key_id"]).decode() == case["steps"]["associated_data"]
        opened = crypto.open_app_secret(i["app_id"], i["key_id"], i["kept_half"], case["result"]["lock"])
        assert b64u(opened) == case["result"]["opened"]
        return
    got = outcome(lambda: b64u(crypto.open_app_secret(i["app_id"], i["key_id"], i["kept_half"], i["lock"])))
    assert got == expected(case)


def check_portal(case: Dict[str, Any], index: int) -> None:
    i = case["input"]
    if index == 0:
        steps = case["steps"]
        halves = crypto.portal_halves(raw(i["secret"]), i["n"])
        share_key = crypto.grant_wrap_key(i["grant_key"], i["grant_link_id"])
        assert (halves.page_half, halves.api_half) == (steps["page_half"], steps["api_half"])
        assert b64u(share_key) == steps["share_key"]
        assert b64u(crypto.share_lock_key(halves)) == steps["share_lock_key"]
        assert b64u(crypto.session_code_key(halves)) == steps["session_code_key"]
        assert crypto.lock_share_key(halves, share_key, raw(i["iv"])) == case["result"]["share_lock"]
        assert b64u(crypto.open_share_key(halves, case["result"]["share_lock"])) == case["result"]["opened"]
        return
    halves = (
        Halves(i["page_half"], i["api_half"]) if "secret" not in i else crypto.portal_halves(raw(i["secret"]), i["n"])
    )
    assert outcome(lambda: b64u(crypto.open_share_key(halves, i["share_lock"]))) == expected(case)


def check_parallax_link(case: Dict[str, Any], index: int) -> None:
    i, steps = case["input"], case["steps"]
    key = crypto.from_hex(i["key"])
    keys = crypto.parallax_link_keys(key, i["link_id"])
    assert steps["salt"] == f"parallax-session-sync/v1:link-salt:{i['link_id']}"
    assert b64u(keys["wrap"]) == steps["wrap"]
    assert b64u(keys["auth"]) == steps["auth"]
    assert crypto.parallax_verifier(key, i["link_id"]) == case["result"]["verifier"]


def check_session_link(case: Dict[str, Any], index: int) -> None:
    i = case["input"]
    if index == 0:
        link = crypto.new_session_link(raw(i["share_key"]), i["link_id"], crypto.from_hex(i["key"]), raw(i["iv"]))
        assert {"id": link.id, "key": link.key, "verifier": link.verifier, "wrapped": link.wrapped} == case["result"]
        keys = crypto.parallax_link_keys(crypto.from_hex(i["key"]), i["link_id"])
        assert b64u(keys["wrap"]) == case["steps"]["link_wrap"]
        assert b64u(keys["auth"]) == case["steps"]["link_auth"]
        assert crypto.session_wrap_ad(i["link_id"]).decode() == case["steps"]["associated_data"]
        assert b64u(crypto.open_session_link(link.id, link.key, link.wrapped)) == i["share_key"]
        return
    got = outcome(lambda: b64u(crypto.open_session_link(i["link_id"], i["key"], i["wrapped"])))
    assert got == expected(case)


def check_session_code(case: Dict[str, Any], index: int) -> None:
    i = case["input"]
    body = {"link": i["link"], "mode": i["mode"]}
    code_key = raw(i["code_key"])
    if index == 0:
        steps = case["steps"]
        assert crypto.start_body_text(body) == steps["body_text"]
        assert crypto.start_body_hash(body) == steps["body_hash"]
        assert crypto.session_code_message(i["account"], body, i["at"], i["nonce"]) == steps["message"]
        code = crypto.session_code(code_key, i["account"], body, i["at"], i["nonce"])
        assert code == case["result"]
        assert crypto.check_session_code(code_key, i["account"], body, code)
        return
    passes = crypto.check_session_code(
        code_key, i["account"], body, {"at": i["at"], "nonce": i["nonce"], "mac": i["mac"]}
    )
    assert ({"result": True} if passes else {"error": "mismatch"}) == {"error": case["error"]}


def check_start_token(case: Dict[str, Any], index: int) -> None:
    i = case["input"]
    if "current_version" not in i and "result" in case:
        token = crypto.start_token(raw(i["secret"]), i["app_id"])
        assert token == case["result"]["start_token"]
        assert crypto.fingerprint(token) == case["result"]["fingerprint"]
        return
    token = i.get("start_token") or crypto.start_token(raw(i["secret"]), i["app_id"])

    def run() -> Dict[str, bool]:
        crypto.check_start_token(
            i.get("current_version", 2), i["current_fingerprint"], i.get("secret_version", 2), token
        )
        return {"accepted": True}

    assert outcome(run) == expected(case)


def check_envelope(case: Dict[str, Any], index: int) -> None:
    i = case["input"]
    got = outcome(lambda: b64u(crypto.open_app_secret(i["app_id"], i["key_id"], i["kept_half"], i["lock"])))
    assert got == expected(case)


def check_confirm(case: Dict[str, Any], index: int) -> None:
    i = case["input"]
    value = i.get("app_value", i.get("receipt"))
    print_ = i.get("app_value_fingerprint", i.get("receipt_fingerprint"))
    if print_ is not None:
        got = {"result": {"confirmed": True}} if crypto.matches_fingerprint(value, print_) else {"error": "mismatch"}
        assert got == expected(case)
        return
    got = outcome(lambda: crypto.fingerprint(value))
    if "error" in case:
        assert got == {"error": case["error"]}
    else:
        result = case["result"]
        assert got == {"result": result.get("app_value_fingerprint", result.get("receipt_fingerprint"))}


def check_webhook(case: Dict[str, Any], index: int) -> None:
    i = case["input"]
    if "secret" in i:
        assert case["steps"]["signed"] == f"{i['id']}.{i['timestamp']}.{i['body']}"
        assert crypto.sign_webhook(i["secret"], i["id"], i["timestamp"], i["body"]) == case["result"]["signature"]
        return

    def run() -> Dict[str, bool]:
        crypto.verify_webhook(i["secrets"], i["id"], str(i["timestamp"]), i["signature"], i["body"], i["now"])
        return {"verified": True}

    assert outcome(run) == expected(case)


def check_encoding(case: Dict[str, Any], index: int) -> None:
    assert outcome(lambda: crypto.to_hex(crypto.from_base64url(case["input"]["text"]))) == expected(case)


CHECKS: Dict[str, Callable[[Dict[str, Any], int], None]] = {
    "api_key": check_api_key,
    "authorization": check_authorization,
    "app_secret": check_app_secret,
    "portal": check_portal,
    "parallax_link": check_parallax_link,
    "session_link": check_session_link,
    "session_code": check_session_code,
    "start_token": check_start_token,
    "envelope": check_envelope,
    "confirm": check_confirm,
    "webhook": check_webhook,
    "encoding": check_encoding,
}

PARAMS = [
    pytest.param(group, index, case, id=f"{group}: {case['name']}")
    for group, cases in CASES.items()
    for index, case in enumerate(cases)
]


def test_every_group_has_a_check() -> None:
    """A group the file gains is never skipped."""
    assert sorted(CASES) == sorted(CHECKS)


@pytest.mark.parametrize(("group", "index", "case"), PARAMS)
def test_shared_case(group: str, index: int, case: Dict[str, Any]) -> None:
    CHECKS[group](case, index)
