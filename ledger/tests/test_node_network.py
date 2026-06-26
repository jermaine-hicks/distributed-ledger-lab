"""Node + network simulator tests, including convergence and reorg."""

from node.network import Network
from node.node import Node, BLOCK_REWARD
from node.transaction import Transaction


def _two_node_network():
    net = Network()
    a, b = Node("A"), Node("B")
    net.add_node(a)
    net.add_node(b)
    return net, a, b


def test_node_produces_block_with_reward():
    node = Node("A")
    block = node.produce_block()
    assert block is not None
    assert node.chain.height == 1
    assert node.balance_of("A") == BLOCK_REWARD


def test_node_includes_submitted_tx():
    node = Node("A")
    node.produce_block()  # A now has BLOCK_REWARD
    node.submit(Transaction("A", "bob", 10, 0))
    node.produce_block()
    assert node.balance_of("bob") == 10
    assert node.balance_of("A") == BLOCK_REWARD * 2 - 10


def test_block_propagates_and_converges():
    net, a, b = _two_node_network()
    block = a.produce_block()
    net.broadcast("A", block)
    net.deliver_all()
    assert net.converged()
    assert b.chain.height == 1
    assert a.chain.tip_hash == b.chain.tip_hash


def test_reorg_to_longer_chain():
    net, a, b = _two_node_network()
    # B builds two blocks privately
    b1 = b.produce_block()
    b2 = b.produce_block()
    # A builds a single (shorter) block
    a1 = a.produce_block()
    assert a.chain.height == 1 and b.chain.height == 2

    # Deliver B's fork to A. A must reorg onto the longer chain.
    net.broadcast("B", b1)
    net.broadcast("B", b2)
    net.deliver_all()
    assert a.chain.height == 2
    assert a.chain.tip_hash == b.chain.tip_hash


def test_full_convergence_after_competing_forks():
    net, a, b = _two_node_network()
    a.produce_block()
    b.produce_block()
    # both broadcast their height-1 tips; the tie-break must drive both to the
    # same canonical chain
    net.broadcast("A", a.chain.tip)
    net.broadcast("B", b.chain.tip)
    net.deliver_all()
    assert net.converged()
