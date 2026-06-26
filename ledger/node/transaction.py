"""Transaction model.

The ledger uses an *account* model (like Ethereum) rather than a UTXO model.
Each transaction moves ``amount`` units from ``sender`` to ``recipient`` and
carries a ``nonce``: the sequence number the sender expects this transaction to
occupy. Nonces start at 0 and must increase by exactly one per account; this is
what prevents replay / double-spend of the same transaction.

A special sender ``"COINBASE"`` mints new coins (block reward) and is exempt
from balance and nonce checks.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict

from .hashing import sha256_hex

COINBASE_SENDER = "COINBASE"


@dataclass(frozen=True)
class Transaction:
    """An immutable value transfer between two accounts."""

    sender: str
    recipient: str
    amount: int
    nonce: int
    # Free-form tag used by tests/fixtures to make transactions distinguishable
    # even when sender/recipient/amount/nonce collide.
    memo: str = ""

    def __post_init__(self) -> None:
        if self.amount < 0:
            raise ValueError("transaction amount must be non-negative")
        if self.nonce < 0:
            raise ValueError("transaction nonce must be non-negative")

    @property
    def is_coinbase(self) -> bool:
        return self.sender == COINBASE_SENDER

    def to_dict(self) -> Dict[str, Any]:
        """Wire representation. Field order is irrelevant (canonical JSON)."""
        return {
            "sender": self.sender,
            "recipient": self.recipient,
            "amount": self.amount,
            "nonce": self.nonce,
            "memo": self.memo,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Transaction":
        return cls(
            sender=data["sender"],
            recipient=data["recipient"],
            amount=int(data["amount"]),
            nonce=int(data["nonce"]),
            memo=data.get("memo", ""),
        )

    def hash(self) -> str:
        """Stable content hash, used as the transaction id."""
        return sha256_hex(self.to_dict())

    @property
    def txid(self) -> str:
        return self.hash()
