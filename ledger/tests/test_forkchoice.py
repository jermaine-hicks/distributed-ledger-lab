"""Fork-choice rule tests.

The rule is: longest valid chain wins; ties (equal height) are broken by
preferring the lexicographically SMALLER tip hash so all nodes converge.
"""

from node.block import Block, genesis_block
from node.chain import Chain, choose_best

from .helpers import build_block, coinbase


def _two_same_height_forks():
    """Build two valid chains of equal height with different tip hashes."""
    g = genesis_block()
    # Fork A
    a1 = build_block(g, [coinbase("a", 1)], producer="A", nonce=1)
    chain_a = Chain([g, a1])
    # Fork B — different producer/nonce => different tip hash, same height
    b1 = build_block(g, [coinbase("b", 1)], producer="B", nonce=99)
    chain_b = Chain([g, b1])
    assert chain_a.height == chain_b.height == 1
    assert chain_a.tip_hash != chain_b.tip_hash
    return chain_a, chain_b


def test_longer_chain_wins():
    g = genesis_block()
    a1 = build_block(g, [coinbase("a", 1)], producer="A")
    short = Chain([g, a1])
    a2 = build_block(a1, [coinbase("a", 2)], producer="A")
    long = Chain([g, a1, a2])
    assert long.is_better_than(short)
    assert not short.is_better_than(long)
    assert choose_best([short, long]).tip_hash == long.tip_hash


def test_equal_height_tie_breaks_to_lower_hash():
    chain_a, chain_b = _two_same_height_forks()
    lower, higher = sorted([chain_a, chain_b], key=lambda c: c.tip_hash)
    # The chain with the lexicographically smaller tip hash must be preferred.
    assert lower.is_better_than(higher)
    assert not higher.is_better_than(lower)


def test_choose_best_is_order_independent_on_tie():
    chain_a, chain_b = _two_same_height_forks()
    winner_hash = min(chain_a.tip_hash, chain_b.tip_hash)
    assert choose_best([chain_a, chain_b]).tip_hash == winner_hash
    assert choose_best([chain_b, chain_a]).tip_hash == winner_hash


def test_better_than_is_irreflexive_on_equal_tip():
    chain_a, _ = _two_same_height_forks()
    # A chain is never strictly better than itself.
    assert not chain_a.is_better_than(chain_a)
