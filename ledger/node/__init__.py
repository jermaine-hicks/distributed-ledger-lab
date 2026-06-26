"""Distributed ledger node package.

A small but realistic account-model blockchain node:

  - hash-linked blocks (prev-hash chaining)
  - transaction validation against an account/balance state model
  - double-spend prevention via per-account nonces
  - a deterministic mempool
  - block production
  - chain reorg / fork-choice (longest valid chain, ties broken by hash)

The package is intentionally dependency-free so it can run under a bare
``python -m pytest`` invocation.
"""

from .hashing import sha256_hex, canonical_json
from .transaction import Transaction
from .block import Block
from .state import AccountState
from .chain import Chain
from .mempool import Mempool
from .node import Node
from .network import Network
from .merkle import merkle_root, merkle_proof, verify_proof
from .serialize import chain_to_dict, chain_from_dict, chain_to_json, chain_from_json
from .simulation import Simulation

__all__ = [
    "sha256_hex",
    "canonical_json",
    "Transaction",
    "Block",
    "AccountState",
    "Chain",
    "Mempool",
    "Node",
    "Network",
    "merkle_root",
    "merkle_proof",
    "verify_proof",
    "chain_to_dict",
    "chain_from_dict",
    "chain_to_json",
    "chain_from_json",
    "Simulation",
]
