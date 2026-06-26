"""Account state model.

``AccountState`` tracks every account's balance and next expected nonce. It is
the authority that decides whether a transaction is *applicable* (the sender can
afford it and the nonce is exactly the next one expected). Applying a block
walks its transactions in order, mutating balances and bumping nonces.

The state is rebuilt from scratch whenever the chain reorganizes, so it must be
cheaply clonable and deterministic.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, Iterable, List

from .transaction import Transaction


class StateError(Exception):
    """Raised when a transaction cannot be applied to the current state."""


@dataclass
class AccountState:
    balances: Dict[str, int] = field(default_factory=dict)
    # next expected nonce per account
    nonces: Dict[str, int] = field(default_factory=dict)

    def clone(self) -> "AccountState":
        return AccountState(dict(self.balances), dict(self.nonces))

    def balance_of(self, account: str) -> int:
        return self.balances.get(account, 0)

    def nonce_of(self, account: str) -> int:
        return self.nonces.get(account, 0)

    def can_apply(self, tx: Transaction) -> bool:
        """Pure predicate: would ``tx`` apply cleanly to the current state?"""
        try:
            self._check(tx)
            return True
        except StateError:
            return False

    def _check(self, tx: Transaction) -> None:
        if tx.is_coinbase:
            # Coinbase mints coins; no balance or nonce constraints on sender.
            return
        expected_nonce = self.nonce_of(tx.sender)
        if tx.nonce != expected_nonce:
            raise StateError(
                f"bad nonce for {tx.sender}: got {tx.nonce}, "
                f"expected {expected_nonce}"
            )
        if self.balance_of(tx.sender) < tx.amount:
            raise StateError(
                f"insufficient funds for {tx.sender}: "
                f"balance {self.balance_of(tx.sender)} < amount {tx.amount}"
            )

    def apply_tx(self, tx: Transaction) -> None:
        """Apply a single transaction, mutating the state in place."""
        self._check(tx)
        if not tx.is_coinbase:
            self.balances[tx.sender] = self.balance_of(tx.sender) - tx.amount
            self.nonces[tx.sender] = self.nonce_of(tx.sender) + 1
        self.balances[tx.recipient] = self.balance_of(tx.recipient) + tx.amount

    def apply_block_txs(self, transactions: Iterable[Transaction]) -> None:
        """Apply every transaction in a block, in order.

        Either the whole block applies or none of it does: we validate against a
        clone first, then commit.
        """
        txs: List[Transaction] = list(transactions)
        trial = self.clone()
        for tx in txs:
            trial.apply_tx(tx)
        # commit
        self.balances = trial.balances
        self.nonces = trial.nonces
