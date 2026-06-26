"""A single ledger node.

A :class:`Node` owns a canonical :class:`Chain`, a :class:`Mempool`, and a pool
of *known blocks* it has heard about (indexed by hash). It can:

  * accept transactions into its mempool;
  * produce a new block on top of its current tip;
  * ingest a block announced by a peer, attempt to (re)assemble the best valid
    chain from everything it knows, and reorg onto it if that chain beats its
    current one.

Reorg handling is the interesting part: a node may receive blocks out of order
or on a competing fork, so it keeps every block it has seen and, on each
ingest, recomputes the best chain reachable from genesis.
"""

from __future__ import annotations

from typing import Dict, List, Optional

from .block import Block, genesis_block
from .chain import Chain, choose_best
from .mempool import Mempool
from .transaction import Transaction, COINBASE_SENDER

BLOCK_REWARD = 50
MAX_TXS_PER_BLOCK = 100


class Node:
    def __init__(self, node_id: str) -> None:
        self.node_id = node_id
        self.chain = Chain()
        self.mempool = Mempool()
        # Every block we have ever seen, keyed by its hash. Genesis is shared.
        g = genesis_block()
        self.known_blocks: Dict[str, Block] = {g.hash(): g}

    # ------------------------------------------------------------------ #
    # Transactions
    # ------------------------------------------------------------------ #
    def submit(self, tx: Transaction) -> bool:
        return self.mempool.add(tx)

    # ------------------------------------------------------------------ #
    # Block production
    # ------------------------------------------------------------------ #
    def produce_block(self, coinbase_to: Optional[str] = None) -> Optional[Block]:
        """Assemble a block from the mempool on top of the current tip.

        Returns the new block (already applied to this node's chain) or
        ``None`` if there is nothing to include.
        """
        state = self.chain.derive_state()
        selected = self.mempool.select(state, limit=MAX_TXS_PER_BLOCK)

        reward_to = coinbase_to or self.node_id
        coinbase = Transaction(
            sender=COINBASE_SENDER,
            recipient=reward_to,
            amount=BLOCK_REWARD,
            nonce=0,
            memo=f"reward:{self.chain.height + 1}",
        )
        txs: List[Transaction] = [coinbase] + selected

        block = Block(
            height=self.chain.height + 1,
            prev_hash=self.chain.tip_hash,
            transactions=txs,
            producer=self.node_id,
            nonce=self.chain.height + 1,
        )
        self.chain.extend(block)
        self.known_blocks[block.hash()] = block
        self.mempool.remove_confirmed(selected)
        self.mempool.remove_invalid(self.chain.derive_state())
        return block

    # ------------------------------------------------------------------ #
    # Block ingest / reorg
    # ------------------------------------------------------------------ #
    def receive_block(self, block: Block) -> bool:
        """Ingest a block heard from a peer.

        Returns ``True`` if this node's canonical chain changed as a result.
        """
        if block.hash() in self.known_blocks:
            return False
        self.known_blocks[block.hash()] = block
        return self._reconsider()

    def _reconsider(self) -> bool:
        """Rebuild the best valid chain from all known blocks and adopt it."""
        candidates = self._assemble_candidate_chains()
        if not candidates:
            return False
        best = choose_best(candidates)
        if best.tip_hash != self.chain.tip_hash:
            old_tip = self.chain.tip_hash
            self.chain = best
            self._rebuild_mempool_after_reorg()
            return best.tip_hash != old_tip
        return False

    def _assemble_candidate_chains(self) -> List[Chain]:
        """Build every valid chain that can be assembled from known blocks.

        Each block whose ``prev_hash`` resolves to a known parent forms a link;
        we materialize a chain for every tip (a block that nobody builds on) and
        keep only the ones that validate.
        """
        by_hash = self.known_blocks
        children: Dict[str, List[str]] = {}
        for h, blk in by_hash.items():
            children.setdefault(blk.prev_hash, []).append(h)

        # Tips are blocks that have no children among known blocks.
        tips = [h for h in by_hash if h not in children]

        chains: List[Chain] = []
        for tip in tips:
            seq: List[Block] = []
            cursor: Optional[str] = tip
            ok = True
            while cursor is not None and cursor in by_hash:
                blk = by_hash[cursor]
                seq.append(blk)
                if blk.height == 0:
                    cursor = None
                else:
                    cursor = blk.prev_hash
            seq.reverse()
            if not seq or seq[0].height != 0:
                ok = False
            if ok:
                try:
                    chains.append(Chain(seq))
                except Exception:
                    # not a valid chain — skip
                    pass
        return chains

    def _rebuild_mempool_after_reorg(self) -> None:
        """After a reorg, prune confirmed/invalid txs from the mempool."""
        state = self.chain.derive_state()
        confirmed = set()
        for block in self.chain.blocks:
            for tx in block.transactions:
                confirmed.add(tx.txid)
        for tx in self.mempool.all():
            if tx.txid in confirmed:
                self.mempool.remove_confirmed([tx])
        self.mempool.remove_invalid(state)

    # ------------------------------------------------------------------ #
    # Introspection
    # ------------------------------------------------------------------ #
    def balance_of(self, account: str) -> int:
        return self.chain.derive_state().balance_of(account)

    def snapshot(self) -> Dict[str, object]:
        state = self.chain.derive_state()
        return {
            "node_id": self.node_id,
            "height": self.chain.height,
            "tip": self.chain.tip_hash,
            "balances": dict(state.balances),
        }
