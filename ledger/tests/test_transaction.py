import pytest

from node.transaction import Transaction, COINBASE_SENDER


def test_txid_is_deterministic():
    t1 = Transaction("alice", "bob", 10, 0)
    t2 = Transaction("alice", "bob", 10, 0)
    assert t1.txid == t2.txid


def test_memo_changes_txid():
    t1 = Transaction("alice", "bob", 10, 0, memo="x")
    t2 = Transaction("alice", "bob", 10, 0, memo="y")
    assert t1.txid != t2.txid


def test_coinbase_detection():
    cb = Transaction(COINBASE_SENDER, "miner", 50, 0)
    assert cb.is_coinbase
    assert not Transaction("a", "b", 1, 0).is_coinbase


def test_negative_amount_rejected():
    with pytest.raises(ValueError):
        Transaction("a", "b", -1, 0)


def test_negative_nonce_rejected():
    with pytest.raises(ValueError):
        Transaction("a", "b", 1, -1)


def test_round_trip_dict():
    t = Transaction("alice", "bob", 7, 3, memo="hi")
    assert Transaction.from_dict(t.to_dict()) == t
