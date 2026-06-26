"""Shared helpers for building blocks/chains in tests."""

from __future__ import annotations

from typing import List, Optional

from node.block import Block, genesis_block
from node.chain import Chain
from node.transaction import Transaction, COINBASE_SENDER


def coinbase(to: str, height: int, amount: int = 50) -> Transaction:
    return Transaction(
        sender=COINBASE_SENDER,
        recipient=to,
        amount=amount,
        nonce=0,
        memo=f"reward:{height}",
    )


def build_block(
    parent: Block,
    txs: Optional[List[Transaction]] = None,
    producer: str = "p",
    nonce: Optional[int] = None,
) -> Block:
    height = parent.height + 1
    return Block(
        height=height,
        prev_hash=parent.hash(),
        transactions=txs or [],
        producer=producer,
        nonce=nonce if nonce is not None else height,
    )


def chain_from(blocks: List[Block]) -> Chain:
    return Chain([genesis_block()] + blocks)
