from node.merkle import merkle_proof, verify_proof
from node.node import Node
from node.transaction import Transaction


def test_block_merkle_proves_inclusion():
    node = Node("A")
    node.produce_block()  # A: 50
    for i, who in enumerate(["bob", "carol", "dave"]):
        node.submit(Transaction("A", who, 5, i))
    block = node.produce_block()
    leaves = block.txids()
    root = block.merkle_root()
    # every transaction in the block can be proven to be included
    for i, leaf in enumerate(leaves):
        proof = merkle_proof(leaves, i)
        assert verify_proof(leaf, proof, root)


def test_foreign_txid_not_provable():
    node = Node("A")
    node.produce_block()
    node.submit(Transaction("A", "bob", 5, 0))
    block = node.produce_block()
    leaves = block.txids()
    root = block.merkle_root()
    foreign = Transaction("A", "eve", 99, 7).txid
    # a transaction not in the block cannot be verified against any proof
    for i in range(len(leaves)):
        proof = merkle_proof(leaves, i)
        assert not verify_proof(foreign, proof, root)
