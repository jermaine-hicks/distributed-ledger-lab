"""The block chain itself: validation, state derivation and fork-choice.

A ``Chain`` is an ordered list of blocks starting at genesis. It exposes:

  * :meth:`validate` — full structural + state validation of a candidate list
    of blocks (hash links, heights, tx roots, and that every transaction
    applies cleanly to the evolving account state).
  * :meth:`derive_state` — the :class:`AccountState` implied by the blocks.
  * :meth:`is_better_than` / :func:`choose_best` — the fork-choice rule used to
    pick a canonical chain among competing forks.

Fork-choice rule (longest valid chain, deterministic tie-break):
    A chain is "better" if it is **strictly longer** (greater height of tip).
    When two valid chains have the **same height**, the tie is broken by
    preferring the tip whose block hash is **lexicographically smaller**. This
    keeps every honest node converging on the same canonical chain without any
    coordination.
"""

from __future__ import annotations

from typing import List, Optional, Sequence

from .block import Block, genesis_block
from .hashing import ZERO_HASH
from .state import AccountState, StateError


class ChainError(Exception):
    """Raised when a sequence of blocks is structurally invalid."""


class Chain:
    def __init__(self, blocks: Optional[Sequence[Block]] = None) -> None:
        if blocks is None:
            blocks = [genesis_block()]
        self.blocks: List[Block] = list(blocks)
        self.validate(self.blocks)

    # ------------------------------------------------------------------ #
    # Basic accessors
    # ------------------------------------------------------------------ #
    @property
    def height(self) -> int:
        """Height of the tip block (genesis is height 0)."""
        return self.blocks[-1].height

    @property
    def tip(self) -> Block:
        return self.blocks[-1]

    @property
    def tip_hash(self) -> str:
        return self.tip.hash()

    def __len__(self) -> int:
        return len(self.blocks)

    # ------------------------------------------------------------------ #
    # Validation
    # ------------------------------------------------------------------ #
    @staticmethod
    def validate(blocks: Sequence[Block]) -> None:
        """Validate a full chain (must start at genesis).

        Raises :class:`ChainError` on any structural problem and
        :class:`StateError` if a transaction cannot be applied.
        """
        if not blocks:
            raise ChainError("chain must contain at least the genesis block")

        first = blocks[0]
        if first.height != 0:
            raise ChainError("first block must be at height 0")
        if first.prev_hash != ZERO_HASH:
            raise ChainError("genesis prev_hash must be the zero hash")

        state = AccountState()
        prev: Optional[Block] = None
        for block in blocks:
            if prev is not None:
                if block.height != prev.height + 1:
                    raise ChainError(
                        f"non-contiguous height at {block.height}: "
                        f"previous was {prev.height}"
                    )
                if block.prev_hash != prev.hash():
                    raise ChainError(
                        f"broken hash link at height {block.height}"
                    )
            # tx_root must commit to the actual transactions
            if block.tx_root != block.recompute_tx_root():
                raise ChainError(
                    f"tx_root mismatch at height {block.height}"
                )
            # transactions must apply cleanly to the evolving state
            try:
                state.apply_block_txs(block.transactions)
            except StateError as exc:
                raise ChainError(
                    f"invalid transactions in block {block.height}: {exc}"
                ) from exc
            prev = block

    def is_valid(self) -> bool:
        try:
            self.validate(self.blocks)
            return True
        except (ChainError, StateError):
            return False

    # ------------------------------------------------------------------ #
    # State
    # ------------------------------------------------------------------ #
    def derive_state(self) -> AccountState:
        state = AccountState()
        for block in self.blocks:
            state.apply_block_txs(block.transactions)
        return state

    # ------------------------------------------------------------------ #
    # Extension
    # ------------------------------------------------------------------ #
    def can_extend_with(self, block: Block) -> bool:
        """Could ``block`` be appended directly onto this chain's tip?"""
        if block.height != self.height + 1:
            return False
        if block.prev_hash != self.tip_hash:
            return False
        if block.tx_root != block.recompute_tx_root():
            return False
        trial = self.derive_state()
        try:
            trial.apply_block_txs(block.transactions)
        except StateError:
            return False
        return True

    def extend(self, block: Block) -> None:
        if not self.can_extend_with(block):
            raise ChainError(f"cannot extend chain with block {block.height}")
        self.blocks.append(block)

    def copy(self) -> "Chain":
        clone = Chain.__new__(Chain)
        clone.blocks = list(self.blocks)
        return clone

    # ------------------------------------------------------------------ #
    # Fork choice
    # ------------------------------------------------------------------ #
    def is_better_than(self, other: "Chain") -> bool:
        """Return ``True`` if ``self`` should be preferred over ``other``.

        Longest-chain rule with a deterministic tie-break: when both tips sit
        at the same height, prefer the lexicographically smaller tip hash.
        """
        if self.height != other.height:
            return self.height > other.height
        # Same height: deterministic tie-break on tip hash. Lower hash wins so
        # every node converges on the same fork without coordination.
        return self.tip_hash > other.tip_hash


def choose_best(chains: Sequence[Chain]) -> Chain:
    """Pick the canonical chain from a set of candidate chains.

    Linear scan keeping the running best; relies on
    :meth:`Chain.is_better_than` being a total order so the result is
    independent of the input ordering.
    """
    if not chains:
        raise ValueError("no chains to choose from")
    best = chains[0]
    for candidate in chains[1:]:
        if candidate.is_better_than(best):
            best = candidate
    return best
