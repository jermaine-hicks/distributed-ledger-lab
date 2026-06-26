import pytest

from node.state import AccountState, StateError
from node.transaction import Transaction, COINBASE_SENDER


def test_coinbase_credits_recipient():
    state = AccountState()
    state.apply_tx(Transaction(COINBASE_SENDER, "alice", 50, 0))
    assert state.balance_of("alice") == 50


def test_transfer_moves_balance_and_bumps_nonce():
    state = AccountState()
    state.apply_tx(Transaction(COINBASE_SENDER, "alice", 50, 0))
    state.apply_tx(Transaction("alice", "bob", 30, 0))
    assert state.balance_of("alice") == 20
    assert state.balance_of("bob") == 30
    assert state.nonce_of("alice") == 1


def test_insufficient_funds_rejected():
    state = AccountState()
    state.apply_tx(Transaction(COINBASE_SENDER, "alice", 10, 0))
    with pytest.raises(StateError):
        state.apply_tx(Transaction("alice", "bob", 50, 0))


def test_bad_nonce_rejected():
    state = AccountState()
    state.apply_tx(Transaction(COINBASE_SENDER, "alice", 50, 0))
    # alice's next expected nonce is 0; using 5 must fail
    with pytest.raises(StateError):
        state.apply_tx(Transaction("alice", "bob", 1, 5))


def test_double_spend_same_nonce_blocked():
    state = AccountState()
    state.apply_tx(Transaction(COINBASE_SENDER, "alice", 100, 0))
    state.apply_tx(Transaction("alice", "bob", 60, 0))
    # Replaying nonce 0 again must fail (double-spend protection)
    with pytest.raises(StateError):
        state.apply_tx(Transaction("alice", "carol", 60, 0))


def test_apply_block_is_atomic():
    state = AccountState()
    state.apply_tx(Transaction(COINBASE_SENDER, "alice", 50, 0))
    good = Transaction("alice", "bob", 20, 0)
    bad = Transaction("alice", "carol", 999, 1)  # overspends
    with pytest.raises(StateError):
        state.apply_block_txs([good, bad])
    # nothing committed
    assert state.balance_of("alice") == 50
    assert state.balance_of("bob") == 0


def test_clone_is_independent():
    state = AccountState()
    state.apply_tx(Transaction(COINBASE_SENDER, "alice", 50, 0))
    clone = state.clone()
    clone.apply_tx(Transaction("alice", "bob", 10, 0))
    assert state.balance_of("alice") == 50
    assert clone.balance_of("alice") == 40
