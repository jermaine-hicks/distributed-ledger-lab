"""Deterministic hashing helpers shared by the whole node.

Hashes must be reproducible across machines and across the Python/TypeScript
boundary, so every structure is serialized through :func:`canonical_json`
before being hashed. Canonical JSON means:

  * object keys sorted lexicographically
  * no insignificant whitespace
  * UTF-8 encoding

This matches the canonicalization used by the TypeScript SDK
(``ts/src/wire.ts``) so a block hashed on either side yields the same digest.
"""

from __future__ import annotations

import hashlib
import json
from typing import Any


def canonical_json(value: Any) -> str:
    """Serialize ``value`` to a canonical, stable JSON string.

    Sorting keys and stripping whitespace guarantees that two semantically
    equal structures always produce byte-identical output (and therefore the
    same hash).
    """
    return json.dumps(
        value,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
    )


def sha256_hex(value: Any) -> str:
    """Return the hex SHA-256 of the canonical JSON encoding of ``value``.

    ``value`` may be a raw ``str`` (hashed directly as UTF-8) or any
    JSON-serializable structure (canonicalized first).
    """
    if isinstance(value, str):
        payload = value.encode("utf-8")
    else:
        payload = canonical_json(value).encode("utf-8")
    return hashlib.sha256(payload).hexdigest()


# The hash that a block at height 0 (genesis) points back to.
ZERO_HASH = "0" * 64
