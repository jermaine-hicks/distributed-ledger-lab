"""Block model.

A block is a hash-linked container of ordered transactions. Its identity (the
block hash) is derived from a *header*: the height, the previous block's hash,
the merkle-ish root of its transactions, the producer id and a nonce. Because
``prev_hash`` is folded into the header, mutating any ancestor changes every
descendant's hash — that is the tamper-evidence property of the chain.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List

from .hashing import sha256_hex, ZERO_HASH
from .transaction import Transaction


def _tx_root(transactions: List[Transaction]) -> str:
    """A simple deterministic root over the transaction ids.

    Not a full Merkle tree — just a folded hash of the ordered txids, which is
    sufficient to bind the transaction set into the block header.
    """
    return sha256_hex([tx.txid for tx in transactions])


@dataclass(frozen=True)
class Block:
    height: int
    prev_hash: str
    transactions: List[Transaction]
    producer: str = "genesis"
    nonce: int = 0
    tx_root: str = field(default="", compare=True)

    def __post_init__(self) -> None:
        # Fill in tx_root if not supplied (frozen dataclass → object.__setattr__).
        if not self.tx_root:
            object.__setattr__(self, "tx_root", _tx_root(self.transactions))

    def header(self) -> Dict[str, Any]:
        return {
            "height": self.height,
            "prev_hash": self.prev_hash,
            "tx_root": self.tx_root,
            "producer": self.producer,
            "nonce": self.nonce,
        }

    def hash(self) -> str:
        return sha256_hex(self.header())

    @property
    def block_id(self) -> str:
        return self.hash()

    def to_dict(self) -> Dict[str, Any]:
        return {
            "height": self.height,
            "prev_hash": self.prev_hash,
            "tx_root": self.tx_root,
            "producer": self.producer,
            "nonce": self.nonce,
            "transactions": [tx.to_dict() for tx in self.transactions],
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Block":
        return cls(
            height=int(data["height"]),
            prev_hash=data["prev_hash"],
            transactions=[Transaction.from_dict(t) for t in data["transactions"]],
            producer=data.get("producer", "genesis"),
            nonce=int(data.get("nonce", 0)),
            tx_root=data.get("tx_root", ""),
        )

    def recompute_tx_root(self) -> str:
        return _tx_root(self.transactions)

    def txids(self) -> List[str]:
        return [tx.txid for tx in self.transactions]

    def merkle_root(self) -> str:
        """Proper binary Merkle root over this block's txids.

        Distinct from ``tx_root`` (a cheap folded hash used in the header);
        this is the root a light client uses together with an inclusion proof.
        """
        from .merkle import merkle_root

        return merkle_root(self.txids())


def genesis_block() -> Block:
    """The canonical genesis block shared by every node in the network."""
    return Block(
        height=0,
        prev_hash=ZERO_HASH,
        transactions=[],
        producer="genesis",
        nonce=0,
    )
