"""Deterministic mempool.

The mempool holds pending transactions that have not yet been included in a
block. It is deterministic: given the same set of pending transactions and the
same account state, :meth:`select` always returns the same ordered batch. That
determinism is what lets independent nodes produce comparable blocks in tests.

Selection rules:
  * transactions are grouped by sender and ordered by ascending nonce so that a
    sender's nonce sequence is never broken;
  * across senders, candidates are ordered by ``(sender, nonce)`` for a stable,
    reproducible ordering;
  * only transactions that currently *apply* to the evolving state are taken,
    and once a block's transactions are confirmed they are removed from the
    pool.
"""

from __future__ import annotations

from typing import Dict, List

from .state import AccountState
from .transaction import Transaction


class Mempool:
    def __init__(self) -> None:
        # keyed by txid to dedupe
        self._txs: Dict[str, Transaction] = {}

    def __len__(self) -> int:
        return len(self._txs)

    def add(self, tx: Transaction) -> bool:
        """Add a transaction. Returns ``False`` if it was already present."""
        if tx.txid in self._txs:
            return False
        self._txs[tx.txid] = tx
        return True

    def add_many(self, txs: List[Transaction]) -> None:
        for tx in txs:
            self.add(tx)

    def contains(self, tx: Transaction) -> bool:
        return tx.txid in self._txs

    def all(self) -> List[Transaction]:
        return list(self._txs.values())

    def select(self, state: AccountState, limit: int = 100) -> List[Transaction]:
        """Choose an ordered, applicable batch of transactions for a block.

        Walks transactions in a deterministic ``(sender, nonce, txid)`` order,
        applying each against a trial copy of ``state`` so that a sender's nonce
        chain is respected and no transaction that would fail is included.
        """
        trial = state.clone()
        ordered = sorted(
            self._txs.values(),
            key=lambda t: (t.sender, t.nonce, t.txid),
        )
        selected: List[Transaction] = []
        # Repeated passes let a later (higher-nonce) tx become applicable once
        # its predecessor has been provisionally applied in an earlier pass.
        progress = True
        while progress and len(selected) < limit:
            progress = False
            for tx in ordered:
                if tx in selected:
                    continue
                if len(selected) >= limit:
                    break
                if trial.can_apply(tx):
                    trial.apply_tx(tx)
                    selected.append(tx)
                    progress = True
        return selected

    def remove_confirmed(self, txs: List[Transaction]) -> None:
        """Drop transactions that have been confirmed in a block."""
        for tx in txs:
            self._txs.pop(tx.txid, None)

    def remove_invalid(self, state: AccountState) -> None:
        """Prune transactions that can never apply (stale nonce, etc.).

        A transaction whose nonce is *below* the sender's current expected nonce
        can never be applied again and is dropped.
        """
        for txid, tx in list(self._txs.items()):
            if tx.is_coinbase:
                continue
            if tx.nonce < state.nonce_of(tx.sender):
                self._txs.pop(txid, None)
