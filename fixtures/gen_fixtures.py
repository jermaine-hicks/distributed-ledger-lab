"""Generate shared JSON fixtures used by both the Python and TS test suites.

Run from the repo root:  python fixtures/gen_fixtures.py
"""

import json
import os
import sys

HERE = os.path.dirname(__file__)
sys.path.insert(0, os.path.join(HERE, "..", "ledger"))

from node.block import genesis_block  # noqa: E402
from node.merkle import merkle_proof, merkle_root  # noqa: E402
from node.node import Node  # noqa: E402
from node.transaction import Transaction  # noqa: E402


def build():
    # A small canonical chain produced deterministically.
    node = Node("A")
    node.produce_block()  # height 1: A gets 50
    node.submit(Transaction("A", "bob", 20, 0))
    node.produce_block()  # height 2: A -> bob 20

    g = genesis_block()
    sample_tx = Transaction("alice", "bob", 7, 3, memo="hi")

    # A standalone Merkle fixture: a set of leaves, the root, and an inclusion
    # proof for one leaf, so the TS implementation can verify cross-language.
    leaves = [Transaction("x", "y", i, i).txid for i in range(5)]
    proof_index = 2
    merkle_fixture = {
        "leaves": leaves,
        "root": merkle_root(leaves),
        "proof_index": proof_index,
        "proof": [s.to_dict() for s in merkle_proof(leaves, proof_index)],
    }

    return {
        "merkle": merkle_fixture,
        "genesis": {
            "block": g.to_dict(),
            "hash": g.hash(),
        },
        "sample_transaction": {
            "tx": sample_tx.to_dict(),
            "txid": sample_tx.txid,
        },
        "chain": {
            "blocks": [b.to_dict() for b in node.chain.blocks],
            "tip_hash": node.chain.tip_hash,
            "balances": dict(node.chain.derive_state().balances),
        },
    }


def main():
    data = build()
    out = os.path.join(HERE, "sample_chain.json")
    with open(out, "w", encoding="utf-8") as fh:
        json.dump(data, fh, indent=2, sort_keys=True)
        fh.write("\n")
    print(f"wrote {out}")


if __name__ == "__main__":
    main()
