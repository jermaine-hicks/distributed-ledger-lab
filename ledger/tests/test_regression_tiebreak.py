"""Regression test: equal-height fork-choice tie-break direction.

The documented consensus rule (README / TASK / the docstring on
``Chain.is_better_than``) is: when two valid chains have the SAME height, the
canonical one is the chain whose tip hash is **lexicographically smaller**. The
TypeScript SDK (`ts/src/sdk.ts::isBetterThan`) implements the same rule, so the
two languages must agree on the winner.

This test pins that direction explicitly. It currently FAILS on `main` because
the tie-break prefers the *larger* tip hash instead of the smaller one, which
makes the Python node diverge from the documented rule and from the TS SDK.
"""

from node.block import genesis_block
from node.chain import Chain, choose_best

from .helpers import build_block, coinbase


def _two_same_height_forks():
    g = genesis_block()
    a1 = build_block(g, [coinbase("a", 1)], producer="A", nonce=1)
    b1 = build_block(g, [coinbase("b", 1)], producer="B", nonce=99)
    chain_a = Chain([g, a1])
    chain_b = Chain([g, b1])
    assert chain_a.height == chain_b.height == 1
    assert chain_a.tip_hash != chain_b.tip_hash
    return chain_a, chain_b


def test_equal_height_tie_break_prefers_lower_tip_hash():
    chain_a, chain_b = _two_same_height_forks()
    lower, higher = sorted([chain_a, chain_b], key=lambda c: c.tip_hash)

    # The chain with the lexicographically SMALLER tip hash must win.
    assert lower.is_better_than(higher), (
        "tie-break must prefer the lower tip hash"
    )
    assert not higher.is_better_than(lower)

    # choose_best must land on the lower-hash tip, regardless of input order.
    expected = min(chain_a.tip_hash, chain_b.tip_hash)
    assert choose_best([chain_a, chain_b]).tip_hash == expected
    assert choose_best([chain_b, chain_a]).tip_hash == expected
