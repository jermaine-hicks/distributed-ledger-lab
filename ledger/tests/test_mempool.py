from node.mempool import Mempool
from node.state import AccountState
from node.transaction import Transaction, COINBASE_SENDER


def _funded_state(account="alice", amount=100):
    state = AccountState()
    state.apply_tx(Transaction(COINBASE_SENDER, account, amount, 0))
    return state


def test_add_dedupes():
    pool = Mempool()
    tx = Transaction("alice", "bob", 10, 0)
    assert pool.add(tx) is True
    assert pool.add(tx) is False
    assert len(pool) == 1


def test_select_respects_nonce_order():
    pool = Mempool()
    state = _funded_state()
    t0 = Transaction("alice", "bob", 10, 0)
    t1 = Transaction("alice", "carol", 10, 1)
    # add out of order
    pool.add(t1)
    pool.add(t0)
    selected = pool.select(state)
    assert [t.nonce for t in selected] == [0, 1]


def test_select_skips_unfundable():
    pool = Mempool()
    state = _funded_state(amount=15)
    pool.add(Transaction("alice", "bob", 10, 0))
    pool.add(Transaction("alice", "carol", 10, 1))  # only 5 left after first
    selected = pool.select(state)
    assert len(selected) == 1
    assert selected[0].nonce == 0


def test_remove_confirmed():
    pool = Mempool()
    t = Transaction("alice", "bob", 10, 0)
    pool.add(t)
    pool.remove_confirmed([t])
    assert len(pool) == 0


def test_remove_invalid_drops_stale_nonce():
    pool = Mempool()
    state = AccountState()
    state.apply_tx(Transaction(COINBASE_SENDER, "alice", 100, 0))
    state.apply_tx(Transaction("alice", "bob", 10, 0))  # alice nonce now 1
    stale = Transaction("alice", "carol", 10, 0)  # nonce 0 is now in the past
    pool.add(stale)
    pool.remove_invalid(state)
    assert len(pool) == 0


def test_select_is_deterministic():
    state = _funded_state(amount=1000)
    txs = [Transaction("alice", f"r{i}", 1, i) for i in range(5)]
    p1, p2 = Mempool(), Mempool()
    for t in reversed(txs):
        p1.add(t)
    for t in txs:
        p2.add(t)
    assert [t.txid for t in p1.select(state)] == [t.txid for t in p2.select(state)]
