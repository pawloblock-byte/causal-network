"""Canonical serialisation and hashing.

Every hash in the protocol is taken over a canonical byte string. Two
independent implementations MUST produce the same bytes for the same value,
otherwise the identity checks in CONSTITUTION C-1 are meaningless.
"""

from __future__ import annotations

import hashlib
import json
from typing import Any

DOMAIN_EVENT = "event:"
DOMAIN_STATE = "state:"
DOMAIN_CHANGE = "change:"
DOMAIN_CERT = "cert:"
DOMAIN_NODE = "node:"


def canonical_bytes(value: Any) -> bytes:
    """Canonical JSON: sorted keys, no whitespace, UTF-8, ASCII-only."""
    return json.dumps(
        value,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=True,
        allow_nan=False,
    ).encode("utf-8")


def hash_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def hash_value(domain: str, value: Any) -> str:
    """Domain-separated digest; the prefix blocks cross-type collisions."""
    return hash_bytes(domain.encode("ascii") + canonical_bytes(value))


def tagged(domain: str, digest: str) -> str:
    return f"{domain}{digest}"


def is_digest(value: Any) -> bool:
    if not isinstance(value, str) or len(value) != 64:
        return False
    return all(c in "0123456789abcdef" for c in value)


def merkle_root(leaves: list[bytes]) -> str:
    """Deterministic Merkle root over domain-separated leaves.

    Odd nodes are promoted unchanged. An empty tree hashes the empty string so
    that the function stays total.
    """
    if not leaves:
        return hash_bytes(b"")
    level = [hash_bytes(b"\x00" + leaf) for leaf in leaves]
    while len(level) > 1:
        nxt: list[str] = []
        for i in range(0, len(level), 2):
            left = level[i]
            right = level[i + 1] if i + 1 < len(level) else left
            nxt.append(hash_bytes(b"\x01" + bytes.fromhex(left + right)))
        level = nxt
    return level[0]
