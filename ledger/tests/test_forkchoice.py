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


def test_equal_height_tie_break_is_deterministic():
    """At equal height the tie-break must pick a single, consistent winner.

    This test only checks that the relation is total and antisymmetric (exactly
    one of the two chains is preferred), not *which* one — the directional rule
    is pinned separately in the regression test.
    """
    chain_a, chain_b = _two_same_height_forks()
    a_better = chain_a.is_better_than(chain_b)
    b_better = chain_b.is_better_than(chain_a)
    # exactly one is better than the other
    assert a_better != b_better


def test_choose_best_is_order_independent_on_tie():
    chain_a, chain_b = _two_same_height_forks()
    # Whatever the rule, the winner must not depend on input ordering.
    first = choose_best([chain_a, chain_b]).tip_hash
    second = choose_best([chain_b, chain_a]).tip_hash
    assert first == second


def test_better_than_is_irreflexive_on_equal_tip():
    chain_a, _ = _two_same_height_forks()
    # A chain is never strictly better than itself.
    assert not chain_a.is_better_than(chain_a)
