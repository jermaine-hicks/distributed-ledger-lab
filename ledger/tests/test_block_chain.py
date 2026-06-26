import pytest

from node.block import Block, genesis_block
from node.chain import Chain, ChainError
from node.hashing import ZERO_HASH
from node.transaction import Transaction, COINBASE_SENDER

from .helpers import build_block, coinbase


def test_genesis_block_shape():
    g = genesis_block()
    assert g.height == 0
    assert g.prev_hash == ZERO_HASH
    assert g.transactions == []


def test_block_hash_changes_with_prev_hash():
    g = genesis_block()
    b1 = build_block(g, [coinbase("m", 1)])
    b2 = Block(height=1, prev_hash="ff" * 32, transactions=[coinbase("m", 1)])
    assert b1.hash() != b2.hash()


def test_tx_root_commits_to_transactions():
    g = genesis_block()
    b = build_block(g, [coinbase("m", 1)])
    assert b.tx_root == b.recompute_tx_root()


def test_chain_accepts_valid_blocks():
    g = genesis_block()
    b1 = build_block(g, [coinbase("alice", 1)])
    b2 = build_block(b1, [Transaction("alice", "bob", 20, 0)])
    chain = Chain([g, b1, b2])
    assert chain.height == 2
    state = chain.derive_state()
    assert state.balance_of("alice") == 30
    assert state.balance_of("bob") == 20


def test_chain_rejects_broken_hash_link():
    g = genesis_block()
    b1 = build_block(g, [coinbase("alice", 1)])
    # forge a block whose prev_hash does not match b1
    forged = Block(height=2, prev_hash="00" * 32, transactions=[])
    with pytest.raises(ChainError):
        Chain([g, b1, forged])


def test_chain_rejects_non_contiguous_height():
    g = genesis_block()
    b1 = build_block(g, [coinbase("alice", 1)])
    skip = Block(height=3, prev_hash=b1.hash(), transactions=[])
    with pytest.raises(ChainError):
        Chain([g, b1, skip])


def test_chain_rejects_overspend():
    g = genesis_block()
    b1 = build_block(g, [coinbase("alice", 1, amount=10)])
    b2 = build_block(b1, [Transaction("alice", "bob", 999, 0)])
    with pytest.raises(ChainError):
        Chain([g, b1, b2])


def test_extend_appends_valid_block():
    chain = Chain()
    b1 = build_block(chain.tip, [coinbase("alice", 1)])
    chain.extend(b1)
    assert chain.height == 1


def test_extend_rejects_wrong_parent():
    chain = Chain()
    bad = Block(height=1, prev_hash="aa" * 32, transactions=[])
    with pytest.raises(ChainError):
        chain.extend(bad)
