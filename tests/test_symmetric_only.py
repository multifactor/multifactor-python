"""No public-key code, and no plain comparison of a secret."""

from __future__ import annotations

import re
from pathlib import Path
from typing import List

SOURCE = Path(__file__).resolve().parents[1] / "src"

# Python's public-key functions: the `cryptography` package's asymmetric
# modules and key loaders, and the usual packages that do the same.
PUBLIC_KEY = re.compile(
    r"\b(asymmetric|rsa|ec|ed25519|ed448|x25519|x448|dsa|dh|ecdsa|nacl|"
    r"load_pem_private_key|load_pem_public_key|load_der_private_key|load_der_public_key|"
    r"load_ssh_public_key|generate_private_key|Crypto\.PublicKey|Cryptodome\.PublicKey|jwcrypto|jose)\b"
)
IMPORT = re.compile(r"^\s*(?:from\s+(\S+)\s+import\s+(.+)|import\s+(.+))$")

# A secret-named value compared with == or != against anything but a literal.
# Names that only count or name a secret (a version, an id, a length) are not one.
SECRET = (
    r"\b(?!\w*(?:version|_id|ids|length|bytes|name|kind)\b)"
    r"\w*(?:secret|mac|signature|token|key|half|fingerprint|verifier)\w*(?:\[[^\]]*\])?"
)
PLAIN_COMPARISON = re.compile(rf"{SECRET}\s*(?:==|!=)\s*(?![\"'\d]|None\b)\w|\w\s*(?:==|!=)\s*{SECRET}")


def public_key_imports(text: str) -> List[str]:
    found = []
    for line in text.splitlines():
        match = IMPORT.match(line)
        if match and PUBLIC_KEY.search(" ".join(part for part in match.groups() if part)):
            found.append(line.strip())
    return found


def plain_comparisons(text: str) -> List[str]:
    return [line.strip() for line in text.splitlines() if PLAIN_COMPARISON.search(line.split("#")[0])]


def sources() -> List[Path]:
    return sorted(SOURCE.rglob("*.py"))


def test_the_check_finds_a_planted_import_and_comparison() -> None:
    assert public_key_imports("from cryptography.hazmat.primitives.asymmetric import ec\n")
    assert public_key_imports("from cryptography.hazmat.primitives.serialization import load_pem_private_key\n")
    assert public_key_imports("import nacl.signing\n")
    assert plain_comparisons("    if expected_mac == mac:\n")
    assert plain_comparisons("    return token != given\n")
    assert not plain_comparisons('    if key_id == "x":\n')
    assert not plain_comparisons("    if secret_version != current_version:\n")
    assert not plain_comparisons("    return constant_time_equal(expected, signature)\n")


def test_no_file_imports_a_public_key_function() -> None:
    assert sources()
    for path in sources():
        assert public_key_imports(path.read_text(encoding="utf-8")) == [], path


def test_no_secret_is_compared_but_in_constant_time() -> None:
    for path in sources():
        assert plain_comparisons(path.read_text(encoding="utf-8")) == [], path
