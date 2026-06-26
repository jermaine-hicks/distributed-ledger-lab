import os

import pytest

from node.node import Node
from node.transaction import Transaction
from node.serialize import (
    chain_to_dict,
    chain_from_dict,
    chain_to_json,
    chain_from_json,
    save_chain,
    load_chain,
)


def _sample_chain():
    node = Node("A")
    node.produce_block()
    node.submit(Transaction("A", "bob", 10, 0))
    node.produce_block()
    return node.chain


def test_round_trip_preserves_tip_hash():
    chain = _sample_chain()
    rebuilt = chain_from_dict(chain_to_dict(chain))
    assert rebuilt.tip_hash == chain.tip_hash
    assert rebuilt.height == chain.height


def test_round_trip_preserves_every_block_hash():
    chain = _sample_chain()
    rebuilt = chain_from_dict(chain_to_dict(chain))
    for a, b in zip(chain.blocks, rebuilt.blocks):
        assert a.hash() == b.hash()


def test_json_round_trip():
    chain = _sample_chain()
    rebuilt = chain_from_json(chain_to_json(chain))
    assert rebuilt.tip_hash == chain.tip_hash


def test_round_trip_preserves_balances():
    chain = _sample_chain()
    rebuilt = chain_from_dict(chain_to_dict(chain))
    assert rebuilt.derive_state().balances == chain.derive_state().balances


def test_unsupported_version_rejected():
    with pytest.raises(ValueError):
        chain_from_dict({"version": 99, "blocks": []})


def test_tampered_tip_rejected():
    chain = _sample_chain()
    data = chain_to_dict(chain)
    data["tip"] = "ff" * 32
    with pytest.raises(ValueError):
        chain_from_dict(data)


def test_save_and_load(tmp_path):
    chain = _sample_chain()
    path = os.path.join(tmp_path, "chain.json")
    save_chain(chain, path)
    loaded = load_chain(path)
    assert loaded.tip_hash == chain.tip_hash
