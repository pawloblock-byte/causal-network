"""Cryptography adapters.

The reference build ships a DEMONSTRATION scheme only. It is HMAC-SHA256 based,
uses the standard library, and is *not* safe for anything valuable. It exists so
that the conformance suite can run on a phone without a compiler.

Production deployments MUST bind the post-quantum adapter described in S-06
(ML-DSA-65 / ML-KEM-768 or their successors). The chain records the algorithm
tag of every key, and `verify` downgrades any chain carrying the demonstrator to
a warning instead of a mainnet claim.
"""

from __future__ import annotations

import hashlib
import hmac
import secrets
from typing import Any

DEMO_ALG = "hmac-sha256-demo"
PRODUCTION_ALG = "ml-dsa-65"


def address_from_key(public_hex: str) -> str:
    core = hashlib.sha256(("addr:" + public_hex).encode()).hexdigest()[:40]
    check = hashlib.sha256(("chk:" + core).encode()).hexdigest()[:4]
    return "cn1" + core + check


def is_address(value: Any) -> bool:
    if not isinstance(value, str) or not value.startswith("cn1"):
        return False
    body = value[3:]
    if len(body) != 44 or any(c not in "0123456789abcdef" for c in body):
        return False
    core, check = body[:40], body[40:]
    return hashlib.sha256(("chk:" + core).encode()).hexdigest()[:4] == check


class DemoKey:
    """Demonstration keypair. Insecure by construction; never use in production."""

    def __init__(self, secret_hex: str | None = None) -> None:
        self.secret_hex = secret_hex or secrets.token_hex(32)
        self.public_hex = hashlib.sha256(("pub:" + self.secret_hex).encode()).hexdigest()
        self.address = address_from_key(self.public_hex)
        self.alg = DEMO_ALG

    def sign(self, message: str) -> str:
        return hmac.new(
            bytes.fromhex(self.secret_hex), ("demo-sig:" + message).encode(), hashlib.sha256
        ).hexdigest()

    def verify(self, message: str, signature: str) -> bool:
        return hmac.compare_digest(self.sign(message), signature)

    def to_dict(self) -> dict[str, Any]:
        return {
            "alg": self.alg,
            "secret": self.secret_hex,
            "public": self.public_hex,
            "address": self.address,
            "warning": "DEMONSTRATION KEY — NOT SECURE",
        }

    @staticmethod
    def from_dict(d: dict[str, Any]) -> "DemoKey":
        return DemoKey(d["secret"])
