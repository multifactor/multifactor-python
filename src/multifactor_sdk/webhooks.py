"""Checking a webhook in one call, which refuses one that is more than five
minutes old.

Standard Webhooks 1.0.0: the headers ``webhook-id``, ``webhook-timestamp``
and ``webhook-signature``, and the endpoint's ``whsec_`` secret.
"""

from __future__ import annotations

import json
from typing import TYPE_CHECKING, Any, Mapping, Optional, Sequence, Union, cast

from . import crypto

if TYPE_CHECKING:
    from ._generated.models import WebhookEvent


class WebhookVerificationError(Exception):
    """A delivery that is not ours, or not now: ``code`` is ``too_old``
    (more than five minutes away), ``mismatch`` (no signature matched), or
    ``malformed`` (a header is missing, or the secret is not a ``whsec_``)."""

    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code


def _header(headers: Mapping[str, Any], name: str) -> str:
    for key, value in headers.items():
        if key.lower() == name:
            return str(value)
    raise WebhookVerificationError("malformed", f"The delivery has no {name} header.")


def verify_webhook(
    body: Union[str, bytes],
    headers: Mapping[str, Any],
    secret: Union[str, Sequence[str]],
    *,
    now: Optional[int] = None,
) -> "WebhookEvent":
    """Check a delivery, and give its event.

    ``body`` is the request's body exactly as it arrived; ``headers`` its
    headers; ``secret`` the endpoint's ``whsec_`` secret, or both secrets
    while a roll's old one still signs.
    """
    text = body.decode("utf-8") if isinstance(body, bytes) else body
    try:
        crypto.verify_webhook(
            secret,
            _header(headers, "webhook-id"),
            _header(headers, "webhook-timestamp"),
            _header(headers, "webhook-signature"),
            text,
            now,
        )
    except crypto.PlatformCryptoError as error:
        raise WebhookVerificationError(error.code, str(error)) from error
    return cast("WebhookEvent", json.loads(text))
