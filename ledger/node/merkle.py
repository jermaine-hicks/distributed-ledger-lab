"""Binary Merkle tree over transaction ids, with inclusion proofs.

The block's ``tx_root`` (see ``block.py``) is a *folded* hash that is cheap but
opaque: you cannot prove a single transaction is in a block without the whole
list. This module provides a proper binary Merkle tree so a light client can be
handed a compact proof that a given txid is committed under a known root.

Tree construction:
  * leaves are the txids (already hex SHA-256 strings) in block order;
  * an empty list hashes to the canonical empty root;
  * when a level has an odd number of nodes, the last node is duplicated
    (Bitcoin-style) before pairing;
  * a parent is ``sha256_hex(left + right)`` over the concatenated child hexes.

The same algorithm is mirrored in ``ts/src/merkle.ts`` so proofs verify across
languages.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import List

from .hashing import sha256_hex

EMPTY_ROOT = sha256_hex("")


def _hash_pair(left: str, right: str) -> str:
    return sha256_hex(left + right)


def merkle_root(leaves: List[str]) -> str:
    """Compute the Merkle root of an ordered list of leaf hashes."""
    if not leaves:
        return EMPTY_ROOT
    level = list(leaves)
    while len(level) > 1:
        if len(level) % 2 == 1:
            level.append(level[-1])  # duplicate the last node
        nxt: List[str] = []
        for i in range(0, len(level), 2):
            nxt.append(_hash_pair(level[i], level[i + 1]))
        level = nxt
    return level[0]


@dataclass(frozen=True)
class ProofStep:
    """One sibling on the path from a leaf to the root."""

    sibling: str
    # True if the sibling is on the right (i.e. our running hash is the left).
    sibling_is_right: bool

    def to_dict(self) -> dict:
        return {"sibling": self.sibling, "sibling_is_right": self.sibling_is_right}

    @classmethod
    def from_dict(cls, d: dict) -> "ProofStep":
        return cls(sibling=d["sibling"], sibling_is_right=bool(d["sibling_is_right"]))


def merkle_proof(leaves: List[str], index: int) -> List[ProofStep]:
    """Build an inclusion proof for ``leaves[index]``.

    Returns the ordered list of sibling steps needed to recompute the root.
    """
    if index < 0 or index >= len(leaves):
        raise IndexError("leaf index out of range")
    proof: List[ProofStep] = []
    level = list(leaves)
    idx = index
    while len(level) > 1:
        if len(level) % 2 == 1:
            level.append(level[-1])
        if idx % 2 == 0:
            sibling = level[idx + 1]
            proof.append(ProofStep(sibling=sibling, sibling_is_right=True))
        else:
            sibling = level[idx - 1]
            proof.append(ProofStep(sibling=sibling, sibling_is_right=False))
        # move up a level
        nxt: List[str] = []
        for i in range(0, len(level), 2):
            nxt.append(_hash_pair(level[i], level[i + 1]))
        level = nxt
        idx //= 2
    return proof


def verify_proof(leaf: str, proof: List[ProofStep], root: str) -> bool:
    """Verify that ``leaf`` is committed under ``root`` given ``proof``."""
    running = leaf
    for step in proof:
        if step.sibling_is_right:
            running = _hash_pair(running, step.sibling)
        else:
            running = _hash_pair(step.sibling, running)
    return running == root
