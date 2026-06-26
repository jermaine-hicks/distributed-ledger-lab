# TASK — distributed-ledger-lab

## Goal

Build and maintain a polyglot distributed ledger: a Python node that owns the
consensus logic, and a TypeScript SDK + cluster simulator that drives it and
verifies convergence over a shared JSON wire protocol.

This is a **long-horizon** task. The system spans hashing, transaction and block
models, an account-balance state machine, a deterministic mempool, block
production, peer-to-peer block propagation, and fork-choice / reorg handling —
all of which must stay mutually consistent across two languages.

## Components

### Python ledger node (`ledger/node/`)
- `hashing.py` — canonical JSON + SHA-256 helpers.
- `transaction.py` — account-model transactions with content-addressable ids.
- `block.py` — hash-linked blocks with a transaction root.
- `state.py` — account balances + nonces; atomic block application.
- `mempool.py` — deterministic pending-transaction selection.
- `chain.py` — full chain validation, state derivation, and **fork-choice**.
- `node.py` — a node that produces blocks and reorgs onto the best chain.
- `network.py` — synchronous in-process network simulator.

### TypeScript SDK + cluster (`ts/src/`)
- `wire.ts` — typed wire-protocol messages, canonical JSON, hashing.
- `sdk.ts` — transaction/block builders + a TS port of state & fork-choice.
- `cluster.ts` — multi-node cluster driver and convergence checks.

### Interop (`fixtures/`)
- `sample_chain.json` — a canonical chain produced by the Python node.
- `gen_fixtures.py` — regenerates the fixtures.

## Acceptance criteria

1. `python -m pytest` passes from the repo root.
2. `npm test` (vitest) passes from `ts/`, including the interop tests that hash
   the Python-produced fixtures with the TS implementation and require
   byte-identical digests.
3. `npm run build` type-checks cleanly under `strict` mode.
4. A block produced and hashed by the Python node hashes identically in
   TypeScript (shared canonical JSON).
5. **Consensus invariants** (the heart of the task):
   - The longest valid chain is always selected.
   - When two valid chains have **equal height**, the tie is broken
     deterministically toward the **lexicographically smaller tip hash**, so
     every node converges on one canonical chain regardless of message delivery
     order.
   - Double-spends (replayed nonces) and overspends are rejected.
   - A node that hears about a strictly longer fork reorgs onto it.

## Definition of done

All four test suites (Python + the three TS suites) are green, the type-check is
clean, and the consensus invariants in criterion 5 hold under adversarial
message-ordering in the cluster simulator.
