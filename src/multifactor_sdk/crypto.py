"""The developer platform's cryptography, by hand.

The same steps as the shared module (``packages/shared/lib/crypto/platform``),
which its shared cases pin, and which every SDK runs unchanged. Symmetric
only: AES-256-GCM, HKDF-SHA-384, HMAC-SHA-384 and SHA-384, with
SHA-256 kept where an older format fixes it (Parallax's link format and the
Standard Webhooks signature). No public-key code. AES-GCM and HKDF come from
the ``cryptography`` package; HMAC and the hashes from the standard library.

Binary values travel as base64url without padding, except where a standard
fixes another form (Parallax's keys and verifiers are lower-case hex; a
Standard Webhooks secret and signature are base64 with padding).
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import os
import re
import time
from dataclasses import dataclass
from typing import Any, Dict, Mapping, Optional, Sequence, Union

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.hkdf import HKDF

PLATFORM_V1 = "multifactor.platform.v1"
LABELS = {
    "app_secret": f"{PLATFORM_V1} app-secret",
    "page_half": f"{PLATFORM_V1} page-half",
    "api_half": f"{PLATFORM_V1} api-half",
    "share_lock": f"{PLATFORM_V1} share-lock",
    "session_code": f"{PLATFORM_V1} session-code",
    "start_token": f"{PLATFORM_V1} start-token",
}
SESSION_CODE_V1 = "multifactor.session.v1"
METHOD_AES256GCM = "mf.v1.aes256gcm"
SECRET_BYTES = 32
CODE_KEY_BYTES = 48
IV_BYTES = 12
WEBHOOK_TOLERANCE_SECONDS = 5 * 60
PARALLAX_DOMAIN = "parallax-session-sync/v1"
BASE32_LOWER = "abcdefghijklmnopqrstuvwxyz234567"
KEY_PREFIX = "mf_"
WEBHOOK_SECRET_PREFIX = "whsec_"

_KEY_ID = re.compile(r"[a-z2-7]{12}")
_HALF = re.compile(r"[A-Za-z0-9_-]{43}")
_LINK_ID = re.compile(r"[a-z2-7]{16}")


class PlatformCryptoError(Exception):
    """Why a step refused: ``malformed``, ``unknown_method``, ``wrong_key``,
    ``key_sent_whole``, ``mismatch``, ``secret_replaced`` or ``too_old``."""

    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code


Envelope = Dict[str, str]
"""A locked value: ``{"m": method, "iv": ..., "ct": ...}``, iv and ct
base64url, ct the ciphertext followed by GCM's 16-byte tag."""

# ---------------------------------------------------------------- encoding


def to_base64url(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).decode().rstrip("=")


def from_base64url(text: str) -> bytes:
    """Strict: padding, ``+``, ``/``, white space, or a length no encoding
    gives are refused, so each value has one spelling."""
    if not isinstance(text, str) or not re.fullmatch(r"[A-Za-z0-9_-]*", text) or len(text) % 4 == 1:
        raise PlatformCryptoError("malformed", "Not base64url.")
    data = base64.urlsafe_b64decode(text + "=" * ((4 - len(text) % 4) % 4))
    # A last character with unused bits set decodes, but is a second
    # spelling of the same bytes: refuse it.
    if to_base64url(data) != text:
        raise PlatformCryptoError("malformed", "Not base64url.")
    return data


def to_base64(data: bytes) -> str:
    return base64.b64encode(data).decode()


def from_base64(text: str) -> bytes:
    try:
        return base64.b64decode(text, validate=True)
    except (ValueError, TypeError) as error:
        raise PlatformCryptoError("malformed", "Not base64.") from error


def to_hex(data: bytes) -> str:
    return data.hex()


def from_hex(text: str) -> bytes:
    """Lower-case hex only, as Parallax writes its keys."""
    if not re.fullmatch(r"(?:[0-9a-f]{2})*", text):
        raise PlatformCryptoError("malformed", "Not lower-case hex.")
    return bytes.fromhex(text)


def decode_secret(text: str, length: int = SECRET_BYTES) -> bytes:
    """A base64url value that must decode to exactly ``length`` bytes."""
    data = from_base64url(text)
    if len(data) != length:
        raise PlatformCryptoError("malformed", f"Expected {length} bytes, got {len(data)}.")
    return data


def constant_time_equal(left: Union[str, bytes], right: Union[str, bytes]) -> bool:
    """Equal in time that depends only on the lengths."""
    a = left.encode() if isinstance(left, str) else left
    b = right.encode() if isinstance(right, str) else right
    return hmac.compare_digest(a, b)


def random_base32(length: int) -> str:
    """``length`` symbols of BASE32_LOWER: 256 is a multiple of 32, so
    ``byte % 32`` is uniform."""
    return "".join(BASE32_LOWER[byte % 32] for byte in os.urandom(length))


# ---------------------------------------------------------------- primitives


def _hkdf(algorithm: hashes.HashAlgorithm, ikm: bytes, salt: bytes, info: str, length: int) -> bytes:
    # An empty salt is HashLen zero bytes, as RFC 5869 says; the package
    # takes None for that.
    return HKDF(algorithm=algorithm, length=length, salt=salt or None, info=info.encode()).derive(ikm)


def hkdf_sha384(ikm: bytes, salt: bytes, info: str, length: int = SECRET_BYTES) -> bytes:
    return _hkdf(hashes.SHA384(), ikm, salt, info, length)


def sha384(data: bytes) -> bytes:
    return hashlib.sha384(data).digest()


def hmac_sha384(key: bytes, message: bytes) -> bytes:
    return hmac.new(key, message, hashlib.sha384).digest()


def fingerprint(value: str) -> str:
    """The fingerprint of a 32-byte value sent as base64url: base64url of the
    SHA-384 of its bytes."""
    return to_base64url(sha384(decode_secret(value)))


def matches_fingerprint(value: str, expected: str) -> bool:
    """Whether ``value`` has ``expected`` as its fingerprint, in constant
    time. A value not in its form never matches."""
    try:
        actual = fingerprint(value)
    except PlatformCryptoError:
        return False
    return constant_time_equal(actual, expected)


# ---------------------------------------------------------------- envelopes


def lock(key: bytes, plaintext: bytes, ad: bytes = b"", iv: Optional[bytes] = None) -> Envelope:
    """Lock with a fresh random IV. Only the shared cases pass one: an IV
    must never repeat under one key."""
    iv = os.urandom(IV_BYTES) if iv is None else iv
    if len(key) != SECRET_BYTES or len(iv) != IV_BYTES:
        raise PlatformCryptoError("malformed", "A 32-byte key, a 12-byte IV.")
    ct = AESGCM(key).encrypt(iv, plaintext, ad)
    return {"m": METHOD_AES256GCM, "iv": to_base64url(iv), "ct": to_base64url(ct)}


def unlock(key: bytes, envelope: Mapping[str, Any], ad: bytes = b"") -> bytes:
    """Open a locked value. Refuses an unknown method before anything else."""
    if not isinstance(envelope, Mapping) or not all(isinstance(envelope.get(part), str) for part in ("m", "iv", "ct")):
        raise PlatformCryptoError("malformed", "Not a locked value.")
    if envelope["m"] != METHOD_AES256GCM:
        raise PlatformCryptoError("unknown_method", f"Unknown method {envelope['m']!r}.")
    iv = from_base64url(envelope["iv"])
    ct = from_base64url(envelope["ct"])
    if len(key) != SECRET_BYTES or len(iv) != IV_BYTES or len(ct) < 16:
        raise PlatformCryptoError("malformed", "Not a locked value.")
    try:
        return AESGCM(key).decrypt(iv, ct, ad)
    except InvalidTag as error:
        raise PlatformCryptoError("wrong_key", "The locked value did not open.") from error


# ---------------------------------------------------------------- the API key


@dataclass(frozen=True)
class ParsedKey:
    key: str
    key_id: str
    sent: str
    kept: str

    def __repr__(self) -> str:
        return f"ParsedKey(key_id={self.key_id!r})"


def format_api_key(key_id: str, sent: str, kept: str) -> str:
    if not (_KEY_ID.fullmatch(key_id) and _HALF.fullmatch(sent) and _HALF.fullmatch(kept)):
        raise PlatformCryptoError("malformed", "Not an API key's parts.")
    decode_secret(sent)
    decode_secret(kept)
    return f"{KEY_PREFIX}{key_id}.{sent}.{kept}"


def parse_whole_key(key: str) -> ParsedKey:
    match = re.fullmatch(r"mf_([a-z2-7]{12})\.([A-Za-z0-9_-]{43})\.([A-Za-z0-9_-]{43})", key)
    if not match:
        raise PlatformCryptoError("malformed", "Not an API key.")
    key_id, sent, kept = match.groups()
    decode_secret(sent)
    decode_secret(kept)
    return ParsedKey(key, key_id, sent, kept)


def sent_part(key: str) -> str:
    """What the SDK sends: ``mf_<key id>.<sent half>``, never the kept half."""
    parsed = parse_whole_key(key)
    return f"{KEY_PREFIX}{parsed.key_id}.{parsed.sent}"


def authorization_header(key: str) -> str:
    return f"Bearer {sent_part(key)}"


def read_credential(header: Optional[str]) -> Optional[Dict[str, str]]:
    """Read an ``Authorization`` header, as our API does: None for anything
    that does not parse; ``{"kind": "whole", "key_id"}`` for a whole key;
    ``{"kind": "sent", "key_id", "sent"}`` for the sent part."""
    if not isinstance(header, str):
        return None
    match = re.fullmatch(r"Bearer (mf_\S*)", header)
    if not match:
        return None
    parts = match.group(1)[len(KEY_PREFIX):].split(".")
    key_id = parts[0]
    if not _KEY_ID.fullmatch(key_id):
        return None
    if len(parts) >= 3:
        return {"kind": "whole", "key_id": key_id}
    if len(parts) != 2 or not _HALF.fullmatch(parts[1]):
        return None
    try:
        decode_secret(parts[1])
    except PlatformCryptoError:
        return None
    return {"kind": "sent", "key_id": key_id, "sent": parts[1]}


# ---------------------------------------------------------------- the app's secret


def app_secret_lock_key(kept: str, key_id: str) -> bytes:
    return hkdf_sha384(decode_secret(kept), key_id.encode(), LABELS["app_secret"])


def app_secret_ad(app_id: str, key_id: str) -> bytes:
    return f"{app_id}\n{key_id}".encode()


def lock_app_secret(app_id: str, key_id: str, kept: str, secret: bytes, iv: Optional[bytes] = None) -> Envelope:
    if len(secret) != SECRET_BYTES:
        raise PlatformCryptoError("malformed", "An app's secret is 32 bytes.")
    return lock(app_secret_lock_key(kept, key_id), secret, app_secret_ad(app_id, key_id), iv)


def open_app_secret(app_id: str, key_id: str, kept: str, locked: Mapping[str, Any]) -> bytes:
    secret = unlock(app_secret_lock_key(kept, key_id), locked, app_secret_ad(app_id, key_id))
    if len(secret) != SECRET_BYTES:
        raise PlatformCryptoError("malformed", "An app's secret is 32 bytes.")
    return secret


# ---------------------------------------------------------------- a portal's halves


def new_portal_salt() -> str:
    """``n``: the portal's random 32 bytes, base64url. Not a secret."""
    return to_base64url(os.urandom(SECRET_BYTES))


@dataclass(frozen=True)
class Halves:
    page_half: str
    """Through the developer's page into the window, base64url."""
    api_half: str
    """Through our API, which hands it once to the window, base64url."""


def portal_halves(secret: bytes, n: str) -> Halves:
    if len(secret) != SECRET_BYTES:
        raise PlatformCryptoError("malformed", "An app's secret is 32 bytes.")
    salt = decode_secret(n)
    return Halves(
        to_base64url(hkdf_sha384(secret, salt, LABELS["page_half"])),
        to_base64url(hkdf_sha384(secret, salt, LABELS["api_half"])),
    )


def _joined(halves: Halves) -> bytes:
    return decode_secret(halves.page_half) + decode_secret(halves.api_half)


def share_lock_key(halves: Halves) -> bytes:
    return hkdf_sha384(_joined(halves), b"", LABELS["share_lock"])


def lock_share_key(halves: Halves, share_key: bytes, iv: Optional[bytes] = None) -> Envelope:
    if len(share_key) != SECRET_BYTES:
        raise PlatformCryptoError("malformed", "A share's key is 32 bytes.")
    return lock(share_lock_key(halves), share_key, b"", iv)


def open_share_key(halves: Halves, locked: Mapping[str, Any]) -> bytes:
    share_key = unlock(share_lock_key(halves), locked)
    if len(share_key) != SECRET_BYTES:
        raise PlatformCryptoError("malformed", "A share's key is 32 bytes.")
    return share_key


# ---------------------------------------------------------------- Parallax's link format


def parallax_link_keys(key: bytes, link_id: str) -> Dict[str, bytes]:
    """Parallax's ``deriveLinkKeys``: HKDF-SHA-256 into a wrap key and an auth key."""
    if len(key) != SECRET_BYTES:
        raise PlatformCryptoError("malformed", "A link's key is 32 bytes.")
    salt = f"{PARALLAX_DOMAIN}:link-salt:{link_id}".encode()
    return {
        "wrap": _hkdf(hashes.SHA256(), key, salt, f"{PARALLAX_DOMAIN}:link-wrap", SECRET_BYTES),
        "auth": _hkdf(hashes.SHA256(), key, salt, f"{PARALLAX_DOMAIN}:link-auth", SECRET_BYTES),
    }


def parallax_verifier(key: bytes, link_id: str) -> str:
    """Lower-case hex SHA-256 of the auth key."""
    return hashlib.sha256(parallax_link_keys(key, link_id)["auth"]).hexdigest()


def grant_wrap_key(grant_key_hex: str, grant_link_id: str) -> bytes:
    """The share's key: the grant's wrap key."""
    key = from_hex(grant_key_hex)
    if len(key) != SECRET_BYTES:
        raise PlatformCryptoError("malformed", "A link's key is 64 hex.")
    return parallax_link_keys(key, grant_link_id)["wrap"]


def session_wrap_ad(session_link_id: str) -> bytes:
    return f"{PARALLAX_DOMAIN}:wrapped-grant:{session_link_id}".encode()


@dataclass(frozen=True)
class SessionLink:
    id: str
    """The link's id, the host label of its address."""
    key: str
    """The session's key, 64 lower-case hex. Never sent to our API."""
    verifier: str
    wrapped: Envelope

    def __repr__(self) -> str:
        return f"SessionLink(id={self.id!r})"


def new_session_link(
    share_key: bytes,
    link_id: Optional[str] = None,
    key: Optional[bytes] = None,
    iv: Optional[bytes] = None,
) -> SessionLink:
    """Make a session link from the share's key. The SDK does this itself:
    our API never sees the session's key."""
    if len(share_key) != SECRET_BYTES:
        raise PlatformCryptoError("malformed", "A share's key is 32 bytes.")
    link_id = random_base32(16) if link_id is None else link_id
    if not _LINK_ID.fullmatch(link_id):
        raise PlatformCryptoError("malformed", "Not a link id.")
    key = os.urandom(SECRET_BYTES) if key is None else key
    wrap = parallax_link_keys(key, link_id)["wrap"]
    wrapped = lock(wrap, share_key, session_wrap_ad(link_id), iv)
    return SessionLink(link_id, to_hex(key), parallax_verifier(key, link_id), wrapped)


def open_session_link(link_id: str, key_hex: str, wrapped: Mapping[str, Any]) -> bytes:
    wrap = parallax_link_keys(from_hex(key_hex), link_id)["wrap"]
    return unlock(wrap, wrapped, session_wrap_ad(link_id))


# ---------------------------------------------------------------- the keyed code


def session_code_key(halves: Halves) -> bytes:
    return hkdf_sha384(_joined(halves), b"", LABELS["session_code"], CODE_KEY_BYTES)


def start_body_text(body: Mapping[str, Any]) -> str:
    link = body["link"]
    wrapped = link["wrapped"]
    return "\n".join([link["id"], link["verifier"], wrapped["m"], wrapped["iv"], wrapped["ct"], body["mode"]])


def start_body_hash(body: Mapping[str, Any]) -> str:
    return to_base64url(sha384(start_body_text(body).encode()))


def session_code_message(account: str, body: Mapping[str, Any], at: int, nonce: str) -> str:
    if isinstance(at, bool) or not isinstance(at, int) or at < 0:
        raise PlatformCryptoError("malformed", "A time in whole seconds.")
    return "\n".join([SESSION_CODE_V1, account, body["link"]["id"], start_body_hash(body), str(at), nonce])


def session_code(
    code_key: bytes,
    account: str,
    body: Mapping[str, Any],
    at: Optional[int] = None,
    nonce: Optional[str] = None,
) -> Dict[str, Any]:
    """``{"at", "nonce", "mac"}``: HMAC-SHA-384 of the message."""
    at = int(time.time()) if at is None else at
    nonce = to_base64url(os.urandom(16)) if nonce is None else nonce
    message = session_code_message(account, body, at, nonce)
    return {"at": at, "nonce": nonce, "mac": to_base64url(hmac_sha384(code_key, message.encode()))}


def check_session_code(code_key: bytes, account: str, body: Mapping[str, Any], code: Mapping[str, Any]) -> bool:
    try:
        expected = session_code(code_key, account, body, code["at"], code["nonce"])
    except (PlatformCryptoError, KeyError, TypeError):
        return False
    return constant_time_equal(expected["mac"], str(code.get("mac", "")))


# ---------------------------------------------------------------- the start token


def start_token(secret: bytes, app_id: str) -> str:
    if len(secret) != SECRET_BYTES:
        raise PlatformCryptoError("malformed", "An app's secret is 32 bytes.")
    return to_base64url(hkdf_sha384(secret, app_id.encode(), LABELS["start_token"]))


def check_start_token(current_version: int, current_fingerprint: str, secret_version: int, token: str) -> None:
    """Our API's check of a start's proof."""
    if secret_version != current_version:
        raise PlatformCryptoError(
            "secret_replaced", "This app's secret was replaced. Start sessions with the current secret."
        )
    if not matches_fingerprint(token, current_fingerprint):
        raise PlatformCryptoError("mismatch", "The start token does not match.")


def new_one_time_value() -> str:
    """32 random bytes, base64url: a phone app's one-time value."""
    return to_base64url(os.urandom(SECRET_BYTES))


# ---------------------------------------------------------------- Standard Webhooks


def _webhook_key(secret: str) -> bytes:
    if not secret.startswith(WEBHOOK_SECRET_PREFIX):
        raise PlatformCryptoError("malformed", "A webhook secret starts whsec_.")
    key = from_base64(secret[len(WEBHOOK_SECRET_PREFIX):])
    if not 24 <= len(key) <= 64:
        raise PlatformCryptoError("malformed", "A webhook secret is 24 to 64 bytes.")
    return key


def sign_webhook(secret: str, id: str, timestamp: Union[int, str], body: str) -> str:
    """``v1,`` and the base64 HMAC-SHA-256 of ``<id>.<timestamp>.<body>``."""
    signed = f"{id}.{timestamp}.{body}".encode()
    return "v1," + to_base64(hmac.new(_webhook_key(secret), signed, hashlib.sha256).digest())


def verify_webhook(
    secrets: Union[str, Sequence[str]],
    id: str,
    timestamp: str,
    signature: str,
    body: str,
    now: Optional[int] = None,
) -> None:
    """Check a delivery: the timestamp within five minutes of ``now``, and
    any one signature of the header made with any one of the secrets.
    Raises ``too_old`` or ``mismatch``."""
    now = int(time.time()) if now is None else now
    if not re.fullmatch(r"\d+", timestamp) or abs(now - int(timestamp)) > WEBHOOK_TOLERANCE_SECONDS:
        raise PlatformCryptoError("too_old", "The webhook's timestamp is too old or too new.")
    offered = [part for part in signature.split(" ") if part]
    for secret in [secrets] if isinstance(secrets, str) else list(secrets):
        expected = sign_webhook(secret, id, timestamp, body)
        for candidate in offered:
            if constant_time_equal(candidate, expected):
                return
    raise PlatformCryptoError("mismatch", "No webhook signature matched.")

