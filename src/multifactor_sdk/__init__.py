"""Multifactor's SDK for Python: ``pip install multifactor-sdk``.

Every call of the API, by resource (generated from the API's document into
``_generated``), and what the SDK does by itself with the key's kept half:
portals' halves, and starting sessions.
"""

from ._core import (
    DEFAULT_API_URL,
    ApiClient,
    ApiKey,
    InvalidApiKeyError,
    MultifactorConnectionError,
    MultifactorError,
    Page,
    parse_api_key,
)
from ._generated.calls import CALLS, CallEntry
from ._generated.client import MultifactorBase
from ._generated.version import VERSION
from ._generated.models import *  # noqa: F403
from .multifactor import Multifactor
from .session import SESSION_COOKIE, SESSION_HEADER, SessionClaimedError, StartedSession
from .webhooks import WebhookVerificationError, verify_webhook

__version__ = VERSION

__all__ = [
    "CALLS",
    "DEFAULT_API_URL",
    "SESSION_COOKIE",
    "SESSION_HEADER",
    "VERSION",
    "ApiClient",
    "ApiKey",
    "CallEntry",
    "InvalidApiKeyError",
    "Multifactor",
    "MultifactorBase",
    "MultifactorConnectionError",
    "MultifactorError",
    "Page",
    "SessionClaimedError",
    "StartedSession",
    "WebhookVerificationError",
    "parse_api_key",
    "verify_webhook",
]
