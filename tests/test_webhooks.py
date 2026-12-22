"""Checking a webhook in one call: Standard Webhooks'
published test vector, and the five-minute window."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from multifactor_sdk import WebhookVerificationError, verify_webhook

VECTORS = json.loads(
    (Path(__file__).resolve().parents[2] / "standard-webhooks-vectors.json").read_text(encoding="utf-8")
)["vectors"]


def headers(vector: dict, signature: str | None = None) -> dict:
    return {
        "Webhook-Id": vector["id"],
        "Webhook-Timestamp": vector["timestamp"],
        "Webhook-Signature": signature or vector["signature"],
    }


@pytest.mark.parametrize("vector", VECTORS, ids=[vector["name"] for vector in VECTORS])
def test_a_published_vector_is_accepted(vector: dict) -> None:
    event = verify_webhook(vector["body"], headers(vector), vector["secret"], now=int(vector["timestamp"]) + 10)
    assert event == json.loads(vector["body"])


@pytest.mark.parametrize("vector", VECTORS, ids=[vector["name"] for vector in VECTORS])
def test_more_than_five_minutes_old_is_refused(vector: dict) -> None:
    timestamp = int(vector["timestamp"])
    verify_webhook(vector["body"].encode(), headers(vector), vector["secret"], now=timestamp + 300)
    with pytest.raises(WebhookVerificationError) as refused:
        verify_webhook(vector["body"], headers(vector), vector["secret"], now=timestamp + 301)
    assert refused.value.code == "too_old"


@pytest.mark.parametrize("vector", VECTORS, ids=[vector["name"] for vector in VECTORS])
def test_a_changed_body_or_secret_is_refused(vector: dict) -> None:
    now = int(vector["timestamp"])
    with pytest.raises(WebhookVerificationError) as changed:
        verify_webhook(vector["body"] + " ", headers(vector), vector["secret"], now=now)
    assert changed.value.code == "mismatch"
    with pytest.raises(WebhookVerificationError) as wrong:
        verify_webhook(vector["body"], headers(vector), "whsec_" + "A" * 32, now=now)
    assert wrong.value.code == "mismatch"


def test_a_missing_header_is_refused() -> None:
    vector = VECTORS[0]
    with pytest.raises(WebhookVerificationError) as refused:
        verify_webhook(vector["body"], {"webhook-id": vector["id"]}, vector["secret"])
    assert refused.value.code == "malformed"
